#!/usr/bin/env python3
"""Frame-match check: does each Premiere timeline frame show the SOURCE time we intended? (premiere-recipes.md §6)

    python3 -I frame_match.py JOBS.tsv --out match.tsv [--window 1.5] [--step 0.1] [--tol 0.25] [--jobs 6]
    python3 -I frame_match.py selftest

JOBS.tsv columns: name, png (a frame Premiere exported from the timeline: QE exportFramePNG), src (the media file),
t (intended source time in seconds), lut (optional .cube applied to the source the way the clip has it on the timeline).
For each job the source is decoded by ffmpeg around t (+-window, `step` apart), every frame is compared with the Premiere
frame (black bars cropped; 0/90/180/270 rotation and the Premiere fill crop tried, because vertical clips are rotated and
pillarboxed or cropped to fill), and the best-matching time is reported.
Verdicts: PASS (best match within tol of t), PASS_STATIC (within tol, but the picture barely changes, so timing is weak),
STATIC_AMBIGUOUS (near-static shot: cannot be timed by picture, report apart), FAIL (a clear match elsewhere), *_POORMATCH
(even the best frame differs a lot: wrong clip, wrong LUT or wrong framing).

Why this exists: an XML round-trip cannot catch a wrong in point, because Premiere exports back exactly what it was given.
On PROJECT-E every slowed clip started at 0.4x its intended time and only this check caught it (learnings 2026-12-11).
Cost: Premiere needs ~1.2-2.2 s per exported frame and is blocked meanwhile: check a sample (every hero + one per clip
type and speed) unless the editor asks for all, and say how long it will take before starting.
"""
import csv, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

COLS = ["name", "t", "t_best", "err_s", "d_best", "d_at_t", "contrast", "rot", "verdict"]


def _np():
    import numpy as np
    from PIL import Image
    return np, Image


def probe_wh(p):
    j = json.loads(subprocess.run([_common.ffprobe(), "-v", "error", "-select_streams", "v:0", "-show_streams",
                                   "-of", "json", p], capture_output=True, text=True).stdout or "{}")
    s = (j.get("streams") or [{}])[0]
    w, h = int(s.get("width", 0)), int(s.get("height", 0))
    rot = next((int(float(d.get("rotation", 0))) for d in s.get("side_data_list", []) if "rotation" in d), 0)
    return (h, w) if rot % 180 else (w, h)  # ffmpeg auto-rotates flagged files (FX3): size the decode upright too


def decode(src, t0, dur, step, lut=""):
    np, _ = _np()
    w, h = probe_wh(src); ow = 256; oh = max(2, int(round(h * ow / max(w, 1) / 2)) * 2)
    vf = f"fps={round(1 / step)},scale={ow}:{oh}"
    if lut:
        vf += f",format=rgb48le,lut3d=file='{lut}':interp=tetrahedral"
    vf += ",format=rgb24"
    t0 = max(0.0, t0)
    raw = subprocess.run([_common.ffmpeg(), "-v", "error", "-ss", f"{t0:.4f}", "-i", src, "-t", f"{dur:.4f}", "-vf", vf,
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (ow * oh * 3)
    # ffmpeg auto-rotates files with a display-matrix flag (Sony FX3): the frames come back upright, as Premiere shows them
    return [np.frombuffer(raw[k * ow * oh * 3:(k + 1) * ow * oh * 3], np.uint8).reshape(oh, ow, 3) for k in range(n)], t0


def crop_black(a):
    np, _ = _np()
    m = a.max(axis=2) > 10
    rows, cols = np.where(m.mean(axis=1) > 0.02)[0], np.where(m.mean(axis=0) > 0.02)[0]
    if len(rows) < 8 or len(cols) < 8:
        return a
    return a[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def _z(a, size):
    np, Image = _np()
    g = np.asarray(Image.fromarray(a).convert("L").resize(size, Image.BILINEAR), dtype=np.float32)
    return (g - g.mean()) / (g.std() + 1e-6)


def variants(a, aspect):
    np, _ = _np()
    for r in (0, 90, 180, 270):
        c = np.rot90(a, r // 90)
        h, w = c.shape[:2]
        if w / h > aspect * 1.01:   # Premiere fill: crop the overflow (e.g. DCI 4096x2160 rotated into 2160x3840)
            cw = int(round(h * aspect)); x = (w - cw) // 2; c = c[:, x:x + cw]
        elif w / h < aspect / 1.01:
            ch = int(round(w / aspect)); y = (h - ch) // 2; c = c[y:y + ch]
        yield r, c


def match(job, window, step, tol):
    np, Image = _np()
    tl = np.asarray(Image.open(job["png"]).convert("RGB"))
    P = crop_black(tl); ph, pw = P.shape[:2]
    size = (64, max(8, round(64 * ph / pw))) if pw >= ph else (max(8, round(64 * pw / ph)), 64)
    Pz = _z(P, size); asp = pw / ph; t = float(job["t"])
    frames, t0 = decode(job["src"], t - window, 2 * window + step / 2, step, job.get("lut", ""))
    if not frames:
        return dict(verdict="DECODE_FAIL")
    best = None
    for k, f in enumerate(frames):
        for r, c in variants(f, asp):
            d = float(np.abs(Pz - _z(c, size)).mean())
            if best is None or d < best[0]:
                best = (d, k, r)
    rot = best[2]
    d = [float(np.abs(Pz - _z(next(c for rr, c in variants(f, asp) if rr == rot), size)).mean()) for f in frames]
    times = [t0 + k * step for k in range(len(frames))]
    kb = int(np.argmin(d)); ki = int(np.argmin([abs(x - t) for x in times]))
    med = float(np.median(d)); contrast = (med - d[kb]) / (med + 1e-6); err = times[kb] - t
    if abs(err) <= tol:
        v = "PASS" if contrast >= 0.08 else "PASS_STATIC"
    else:
        v = "STATIC_AMBIGUOUS" if contrast < 0.08 or d[ki] - d[kb] < 0.03 else "FAIL"
    if d[kb] > 0.6:
        v += "_POORMATCH"
    return dict(t_best=round(times[kb], 3), err_s=round(err, 3), d_best=round(d[kb], 3), d_at_t=round(d[ki], 3),
                contrast=round(contrast, 3), rot=rot, verdict=v)


def run(jobs_path, out, window, step, tol, n):
    jobs = list(csv.DictReader(open(jobs_path, newline=""), delimiter="\t"))
    with ThreadPoolExecutor(n) as ex:
        res = list(ex.map(lambda j: match(j, window, step, tol), jobs))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS, delimiter="\t", extrasaction="ignore"); w.writeheader()
        for j, r in zip(jobs, res):
            w.writerow(dict(name=j["name"], t=j["t"], **r))
    from collections import Counter
    c = Counter(r["verdict"] for r in res)
    print(f"{len(res)} frames: {dict(c)} -> {out}")
    return 0 if not any(r["verdict"].startswith("FAIL") or r["verdict"] == "DECODE_FAIL" for r in res) else 2


def selftest():
    np, Image = _np()
    d = tempfile.mkdtemp(prefix="fm_")
    src = os.path.join(d, "src.mp4")
    subprocess.run([_common.ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24000/1001:duration=8",
                    "-pix_fmt", "yuv420p", src], check=True)
    # a "Premiere frame": the source frame at 3.0 s, rotated -90 and pillarboxed into a 16:9 frame (as in a stringout)
    png0 = os.path.join(d, "f.png")
    subprocess.run([_common.ffmpeg(), "-v", "error", "-ss", "3.0", "-i", src, "-frames:v", "1",
                    "-vf", "transpose=2,scale=-2:360,pad=640:360:(ow-iw)/2:0", png0], check=True)
    rows = [("on_time", png0, 3.0, "PASS"), ("late_in_point", png0, 4.2, "FAIL")]
    bad = 0
    for name, png, t, want in rows:
        r = match(dict(name=name, png=png, src=src, t=t), 1.5, 0.1, 0.25)
        ok = r["verdict"].split("_POOR")[0] == want
        bad += not ok
        print(("ok  " if ok else "FAIL"), name, r)
    print(f"selftest {len(rows) - bad}/{len(rows)}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        sys.exit(selftest())
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs"); ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=float, default=1.5); ap.add_argument("--step", type=float, default=0.1)
    ap.add_argument("--tol", type=float, default=0.25); ap.add_argument("--jobs", type=int, default=6, dest="n")
    a = ap.parse_args()
    sys.exit(run(a.jobs, a.out, a.window, a.step, a.tol, a.n))
