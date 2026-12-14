#!/usr/bin/env python3
"""Render the 3-frame grade sheets for the visual grading pass (best-of.md; assets/briefs/grade_brief.md).

    $PY -I render_grade_sheets.py --selects SEL.csv --inventory INV.csv --out BEST/review_sheets
        [--scan BEST/scan.csv] [--rows 16] [--jobs N] [--width 320] [--min-rating 1]
    $PY -I render_grade_sheets.py selftest

One row per select = 3 frames: start (t_in + 0.3 s), best moment (scan.csv `peak_t` if given, else the middle), end
(t_out - 0.3 s), under a yellow label "NNN SELECT_ID CATEGORY CAMERA LENGTH". Rows go two columns per sheet, --rows per
sheet (16 = the 2026-11-05 layout, 1920 px wide). Log footage (inventory `gamma` contains "Log") gets the rough display curve
the grade brief describes; never judge exposure from it (Rule B). Writes strips/NNN.jpg (resumable: existing strips are
kept), sheets/sheet_XX_AAA-BBB.jpg, index.csv (n, select_id, category, camera, clip, t_in, t_out) and sheets.txt.
--jobs: parallel ffmpeg decodes; take `decode_jobs` from hardware_profile.json (default 4). Read-only on media.
"""
import argparse, csv, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common
from PIL import Image, ImageDraw, ImageFont

LOG_LOOK = "curves=all='0/0 0.18/0.06 0.5/0.48 0.82/0.94 1/1',eq=saturation=1.55"   # same as _vision.LOG_LOOK
BAR = 24


def font(size=16):
    for f in (os.environ.get("FONT", ""), "/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
        if f and os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def grab(src, t, w, log):
    """One frame at t seconds, scaled to width w (16:9 box). Black frame if the decode fails, so a bad file shows up."""
    h = w * 9 // 16
    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2" + ("," + LOG_LOOK if log else "")
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
        out = tf.name
    subprocess.run([_common.ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", src,
                    "-frames:v", "1", "-vf", vf, "-q:v", "3", out], check=False)
    try:
        im = Image.open(out).convert("RGB"); im.load()
    except Exception:
        im = Image.new("RGB", (w, h))
    os.remove(out)
    return im


def strip(job):
    n, r, path, log, best, w, out = job
    if os.path.exists(out):
        return out
    t0, t1 = float(r["t_in"]), float(r["t_out"])
    times = [min(t0 + 0.3, t1), best if best is not None and t0 <= best <= t1 else (t0 + t1) / 2, max(t1 - 0.3, t0)]
    h = w * 9 // 16
    im = Image.new("RGB", (3 * w, BAR + h))
    for i, t in enumerate(times):
        im.paste(grab(path, t, w, log), (i * w, BAR))
    label = f'{n:03d}  {r["select_id"]}  {r.get("category", "")}  {r.get("camera", "")}  {t1 - t0:.0f}s'
    ImageDraw.Draw(im).text((6, 3), label, fill=(255, 230, 0), font=font())
    im.save(out, quality=88)
    return out


def render(a):
    inv = {r["clip"]: r for r in csv.DictReader(open(a.inventory, newline=""))}
    peak = {r["select_id"]: float(r["peak_t"]) for r in csv.DictReader(open(a.scan, newline="")) if r.get("peak_t")} if a.scan else {}
    rows = [r for r in csv.DictReader(open(a.selects, newline="")) if int(r.get("rating") or 1) >= a.min_rating]
    sd, shd = os.path.join(a.out, "strips"), os.path.join(a.out, "sheets")
    os.makedirs(sd, exist_ok=True); os.makedirs(shd, exist_ok=True)
    jobs, missing = [], []
    with open(os.path.join(a.out, "index.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["n", "select_id", "category", "camera", "clip", "t_in", "t_out"])
        for n, r in enumerate(rows, 1):
            iv = inv.get(r["clip"])
            if iv is None:
                missing.append(r["select_id"]); continue
            w.writerow([n, r["select_id"], r.get("category", ""), r.get("camera", ""), r["clip"], r["t_in"], r["t_out"]])
            jobs.append((n, r, iv["path"], "log" in (iv.get("gamma") or "").lower(), peak.get(r["select_id"]), a.width,
                         os.path.join(sd, f"{n:03d}.jpg")))
    with ThreadPoolExecutor(a.jobs) as ex:
        strips = list(ex.map(strip, jobs))
    names = []
    for s in range(0, len(strips), a.rows):
        part = strips[s:s + a.rows]; half = (len(part) + 1) // 2
        tiles = [Image.open(p) for p in part]; tw, th = tiles[0].size
        sheet = Image.new("RGB", (tw * (2 if len(part) > 1 else 1), th * half))
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i // half) * tw, (i % half) * th))
        first, last = jobs[s][0], jobs[s + len(part) - 1][0]
        nm = f"sheet_{s // a.rows:02d}_{first:03d}-{last:03d}.jpg"; sheet.save(os.path.join(shd, nm), quality=85); names.append(nm)
    open(os.path.join(a.out, "sheets.txt"), "w").write("\n".join(names) + "\n")
    print(f"{len(jobs)} strips, {len(names)} sheets -> {shd}" + (f"; {len(missing)} selects not in inventory: {missing[:10]}" if missing else ""))
    return jobs, names


def selftest():
    """Synthetic clip with a frame counter: checks frame times, layout, resumability and the missing-row path."""
    d = tempfile.mkdtemp(); src = os.path.join(d, "clip.mp4")
    subprocess.run([_common.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=12",
                    "-pix_fmt", "yuv420p", src], check=True)
    with open(os.path.join(d, "inv.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["clip", "path", "gamma"]); w.writerow(["clip.mp4", src, "Canon Log 2"])
    with open(os.path.join(d, "sel.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["select_id", "clip", "t_in", "t_out", "category", "camera", "rating"])
        for i in range(5):
            w.writerow([f"T-{i}", "clip.mp4", i, i + 6, "PEOPLE", "C50", 2])
        w.writerow(["T-X", "missing.mp4", 0, 3, "PEOPLE", "C50", 2])
    with open(os.path.join(d, "scan.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["select_id", "peak_t"]); w.writerow(["T-0", 5.0])
    a = argparse.Namespace(selects=os.path.join(d, "sel.csv"), inventory=os.path.join(d, "inv.csv"), scan=os.path.join(d, "scan.csv"),
                           out=os.path.join(d, "out"), rows=4, jobs=2, width=160, min_rating=1)
    jobs, names = render(a)
    ok = len(jobs) == 5 and names == ["sheet_00_001-004.jpg", "sheet_01_005-005.jpg"]
    s0 = Image.open(os.path.join(d, "out", "sheets", names[0])); ok &= s0.size == (2 * 3 * 160, 2 * (BAR + 90))
    m0 = os.path.getmtime(os.path.join(d, "out", "strips", "001.jpg")); render(a)
    ok &= os.path.getmtime(os.path.join(d, "out", "strips", "001.jpg")) == m0
    ok &= sum(1 for _ in open(os.path.join(d, "out", "index.csv"))) == 6
    print("SELFTEST", "OK" if ok else "FAILED", d); return ok


def main():
    if sys.argv[1:] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selects", required=True); ap.add_argument("--inventory", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--scan"); ap.add_argument("--rows", type=int, default=16); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--width", type=int, default=320); ap.add_argument("--min-rating", type=int, default=1)
    render(ap.parse_args())


if __name__ == "__main__":
    main()
