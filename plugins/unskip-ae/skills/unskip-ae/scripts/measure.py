#!/usr/bin/env python3
"""Measurement tools for the AE rules (tools.md §7-8). Run with the SEPARATE measure venv:

    MP=~/.cache/unskip-ae/measure-venv/bin/python
    $MP -I measure.py words    AUDIO_OR_VIDEO --out words.json [--model large-v3-turbo] [--lang en]   # WhisperX word times
                                                 # (if WhisperX's transcriber fails here: whisper-cli text + WhisperX alignment)
    $MP -I measure.py edges    words.json AUDIO_OR_VIDEO --out edges.csv                            # TOOL-16 soundbite edges + flags
    $MP -I measure.py loudness AUDIO_OR_VIDEO --out loud.csv                                         # RMS dB curve 0.4 s / 0.1 s + LUFS
    $MP -I measure.py events   AUDIO_OR_VIDEO --out events.csv [--hop 0.5]                          # PANNs applause/cheer/laugh/speech
    $MP -I measure.py scenes   VIDEO --out scenes.csv                                                # PySceneDetect cuts
    $MP -I measure.py motion   VIDEO --out motion.csv [--start S --dur D]                           # sharpness/travel/sway/flash/exposure + flags
    $MP -I measure.py lipsync  VIDEO --out lipsync.json [--start S --dur D]                         # SyncNet lag (positive = sound late)
    $MP -I measure.py selftest                                                                        # TOOL-6 known-answer tests

Read-only on media: inputs are only read (ffmpeg decodes to the work dir). All thresholds come from THRESH below, which is
the tools.md §7 list; change one only after testing it on a known clip (TOOL-6), and write it down.
Flags nominate, viewing decides (MOT-6).
"""
import argparse, csv, json, os, subprocess, sys, tempfile

import numpy as np

HOME = os.path.expanduser("~/.cache/unskip-ae")
SYNCNET = os.path.join(HOME, "tools", "syncnet_python")
os.environ.setdefault("HF_HOME", os.path.join(HOME, "models", "hf"))           # TOOL-4: caches under the skill's home
os.environ.setdefault("TORCH_HOME", os.path.join(HOME, "models", "torch"))

# tools.md §7 (STUDY-A values, reused on STUDY-B), frames measured at 1,920 px wide
THRESH = dict(soft=0.72, soft_min_s=0.25, jolt_px_s=700, jolt_win_s=0.05, unstable_px=14, unstable_min_s=0.5,
              fast_px=12, fast_median_px=6, edge_s=0.33, flash_levels=2.5, flash_x_median=8,
              clip_hi=250, clip_frac=0.05, crush_lo=4, crush_frac=0.30,
              react_score=0.25, react_min_s=0.6, react_gap_s=0.8)
REACT = ["Applause", "Cheering", "Laughter", "Crowd", "Clapping"]


def wav(src, sr=16000, start=None, dur=None):
    """Decode audio to a mono float array at sr (read-only on src)."""
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(start)] if start else []) + ["-i", src] + \
          (["-t", str(dur)] if dur else []) + ["-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)


def rms_curve(y, sr, win=0.4, hop=0.1):
    """Loudness curve: RMS dB, 0.4 s window every 0.1 s (tools.md §8). Returns (times, dB)."""
    w, h = int(win * sr), int(hop * sr)
    if len(y) < w:
        y = np.pad(y, (0, w - len(y)))
    n = 1 + (len(y) - w) // h
    fr = np.lib.stride_tricks.as_strided(y, (n, w), (y.strides[0] * h, y.strides[0]))
    db = 20 * np.log10(np.sqrt((fr.astype(np.float64) ** 2).mean(1)) + 1e-10)
    return np.arange(n) * hop + win / 2, db


def write_csv(path, rows, cols):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} rows -> {path}")


# ---------------------------------------------------------------- words / edges
def cmd__wx(a):
    """WhisperX's own transcriber, run by `words` in a child process: on Intel Macs torch + CTranslate2 in one process can
    segfault, which no try/except survives."""
    import whisperx
    model = whisperx.load_model(a.model, "cpu", compute_type="int8", language=a.lang,
                                download_root=os.path.join(HOME, "models", "whisper"))
    res = model.transcribe(wav(a.src), batch_size=8)
    json.dump({"language": res["language"], "segments": res["segments"]}, open(a.out, "w"))


def cli_segments(j):
    """whisper-cli -oj JSON -> the {language, segments} shape WhisperX's aligner takes. Drops empty and [BLANK_AUDIO]-style lines."""
    segs = [{"start": t["offsets"]["from"] / 1000, "end": t["offsets"]["to"] / 1000, "text": t["text"].strip()} for t in j["transcription"]]
    return {"language": j["result"]["language"], "segments": [x for x in segs if x["text"] and not (x["text"][0] in "[(" and x["text"][-1] in "])")]}


def cli_transcribe(src, model, lang, td):
    """Fallback transcriber: whisper.cpp, same flags as batch_transcribe.py (-mc 0 = no carried context)."""
    import glob, shutil
    exe = os.environ.get("WHISPER") or shutil.which("whisper-cli")
    mp = (glob.glob(os.path.join(HOME, "models", f"ggml-{model}*.bin")) or
          [os.environ.get("WHISPER_MODEL") or os.path.join(HOME, "models", "ggml-large-v3-turbo-q5_0.bin")])[0]
    if not exe or not os.path.exists(mp):
        sys.exit(f"no fallback either: whisper-cli ({exe}) or its model ({mp}) is missing; run setup.sh")
    w16 = os.path.join(td, "a.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", w16], check=True)
    subprocess.run([exe, "-m", mp, "-f", w16, "-l", lang or "auto", "-mc", "0", "-np", "-oj", "-of", os.path.join(td, "w")],
                   check=True, capture_output=True)
    return cli_segments(json.load(open(os.path.join(td, "w.json"))))


def cmd_words(a):
    import whisperx
    audio = wav(a.src); how = None
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "wx.json")
        r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "_wx", a.src, "--out", tmp, "--model", a.model] +
                           (["--lang", a.lang] if a.lang else []), capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(tmp):
            res = json.load(open(tmp))
        else:       # crash or unsupported here: transcribe with whisper.cpp, keep WhisperX for alignment only
            why = (r.stderr.strip().splitlines() or ["no error text"])[-1][:200]
            print(f"WhisperX transcription failed (exit {r.returncode}: {why}); using whisper-cli, WhisperX for alignment only")
            res = cli_transcribe(a.src, a.model, a.lang, td); how = "whisper-cli"
    am, meta = whisperx.load_align_model(language_code=res["language"], device="cpu")
    out = whisperx.align(res["segments"], am, meta, audio, "cpu", return_char_alignments=False)
    segs = [{"start": s["start"], "end": s["end"], "text": s["text"].strip(),
             "words": [{"w": w["word"], "s": w.get("start"), "e": w.get("end"), "score": w.get("score")} for w in s.get("words", [])]}
            for s in out["segments"]]
    json.dump({"src": a.src, "language": res["language"], **({"transcriber": how} if how else {}), "segments": segs}, open(a.out, "w"), indent=1)
    print(f"{len(segs)} segments, {sum(len(s['words']) for s in segs)} words -> {a.out}")


def quietest_fn(t, db):
    """Quietest point of the loudness curve inside [lo, hi] (STUDY-A edge method, TOOL-16, provisional: STUDY-A)."""
    def quietest(lo, hi):
        m = (t >= lo) & (t <= hi)
        return (float(t[m][np.argmin(db[m])]), float(db[m].min())) if m.any() else ((lo + hi) / 2, float("nan"))
    return quietest


def cmd_edges(a):
    d = json.load(open(a.words)); y = wav(a.src); t, db = rms_curve(y, 16000)
    words = [(w["s"], w["e"], w.get("score")) for s in d["segments"] for w in s["words"] if w.get("s") is not None]
    quietest = quietest_fn(t, db)
    rows, k = [], 0
    for i, s in enumerate(d["segments"]):
        ws = [w for w in s["words"] if w.get("s") is not None]
        if not ws:
            continue
        F, E = ws[0]["s"], ws[-1]["e"]
        P = words[k - 1][1] if k > 0 else max(0.0, F - 1.0)
        k += len(ws)
        N = words[k][0] if k < len(words) else E + 1.0
        tin, dbin = quietest(max(P + 0.04, F - 0.6), F - 0.05)
        tout, dbout = quietest(E + 0.12, max(E + 0.12, min(N - 0.04, E + 0.85)))
        line = db[(t >= F) & (t <= E)]; p80 = float(np.percentile(line, 80)) if line.size else float("nan")
        flags = [f for f, bad in [("in_gap<0.15", F - P < 0.15), ("out_gap<0.2", N - E < 0.2),
                                  ("in_not_6dB_under", p80 - dbin < 6), ("out_not_6dB_under", p80 - dbout < 6),
                                  ("align<0.3", min((w.get("score") or 0) for w in ws) < 0.3)] if bad]
        rows.append(dict(line=i + 1, text=s["text"], first_word=F, last_word=E, t_in=round(tin, 3), t_out=round(tout, 3),
                         flags=";".join(flags), heard="unheard, needs a human listen"))
    write_csv(a.out, rows, ["line", "t_in", "t_out", "first_word", "last_word", "flags", "heard", "text"])


# ---------------------------------------------------------------- loudness / events
def cmd_loudness(a):
    import pyloudnorm
    y48 = wav(a.src, 48000); lufs = pyloudnorm.Meter(48000).integrated_loudness(y48.astype(np.float64))
    t, db = rms_curve(wav(a.src), 16000)
    write_csv(a.out, [dict(t=round(x, 2), rms_db=round(v, 2)) for x, v in zip(t, db)], ["t", "rms_db"])
    print(f"integrated loudness {lufs:.1f} LUFS")


def cmd_events(a):
    import torch
    from panns_inference import AudioTagging, labels
    y = wav(a.src, 32000); sr = 32000; win, hop = int(1.0 * sr), int(a.hop * sr)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    at = AudioTagging(checkpoint_path=os.path.join(HOME, "models", "panns", "Cnn14_mAP=0.431.pth"), device=dev)
    idx = {n: labels.index(n) for n in REACT + ["Speech", "Music"] if n in labels}
    starts = list(range(0, max(1, len(y) - win + 1), hop)); rows = []
    for b in range(0, len(starts), 64):
        batch = np.stack([np.pad(y[s:s + win], (0, max(0, win - len(y[s:s + win])))) for s in starts[b:b + 64]])
        clip, _ = at.inference(batch)
        for s, p in zip(starts[b:b + 64], clip):
            r = {"t": round(s / sr + 0.5, 2)}; r.update({n.lower(): round(float(p[i]), 3) for n, i in idx.items()})
            r["reaction"] = round(max(r.get(n.lower(), 0) for n in REACT), 3); rows.append(r)
    write_csv(a.out, rows, ["t", "reaction"] + [n.lower() for n in idx])
    # reaction events: score > 0.25 for >= 0.6 s, gaps <= 0.8 s merged (STUDY-A, tools.md §7)
    ev, cur = [], None
    for r in rows:
        if r["reaction"] > THRESH["react_score"]:
            if cur and r["t"] - cur[1] <= THRESH["react_gap_s"] + a.hop:  # gap between window edges, not centres
                cur[1] = r["t"]; cur[2] = max(cur[2], r["reaction"])
            else:
                cur and ev.append(cur); cur = [r["t"], r["t"], r["reaction"]]
    cur and ev.append(cur)
    ev = [e for e in ev if e[1] - e[0] + a.hop >= THRESH["react_min_s"]]
    with open(os.path.splitext(a.out)[0] + "_reactions.csv", "w") as fh:
        fh.write("start,end,peak,strength\n")
        for s, e, p in ev:
            fh.write(f"{s - 0.5:.2f},{e + 0.5:.2f},{p:.2f},{'strong' if p >= .6 else 'medium' if p >= .4 else 'light'}\n")
    print(f"{len(ev)} crowd-reaction events (board mixes miss most: log 'likely', never 'none' - SB-15)")


# ---------------------------------------------------------------- scenes
def cmd_scenes(a):
    from scenedetect import detect, ContentDetector
    sc = detect(a.src, ContentDetector())
    write_csv(a.out, [dict(scene=i + 1, start=round(s.get_seconds(), 3), end=round(e.get_seconds(), 3)) for i, (s, e) in enumerate(sc)],
              ["scene", "start", "end"])


# ---------------------------------------------------------------- motion
def motion_rows(frames, fps):
    """frames: iterable of BGR uint8 frames already scaled to 1,920 wide. Returns per-frame dicts (tools.md §8)."""
    import cv2
    rows, prev, pts, path = [], None, None, [np.zeros(2)]
    for i, f in enumerate(frames):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); H, W = g.shape
        lap = cv2.Laplacian(g, cv2.CV_64F)
        tiles = sorted((lap[y * H // 9:(y + 1) * H // 9, x * W // 16:(x + 1) * W // 16].var() for y in range(9) for x in range(16)),
                       reverse=True)
        sharp = float(np.mean(tiles[:14])); travel = 0.0; shift = np.zeros(2)
        if prev is not None:
            if pts is None or len(pts) < 100:
                pts = cv2.goodFeaturesToTrack(prev, 400, 0.01, 10)
            if pts is not None and len(pts) >= 8:
                nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None)
                ok = st.ravel() == 1
                if ok.sum() >= 8:
                    M, _ = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC)
                    if M is not None:
                        shift = M[:, 2]; travel = float(np.hypot(*shift))
                    pts = nxt[ok].reshape(-1, 1, 2)
        path.append(path[-1] + shift)
        rows.append(dict(frame=i, t=round(i / fps, 4), sharp=sharp, travel=round(travel, 2), luma=float(g.mean()),
                         clip=float((g >= THRESH["clip_hi"]).mean()), crush=float((g <= THRESH["crush_lo"]).mean())))
        prev = g
    n = len(rows)
    if not n:
        return rows
    s = np.array([r["sharp"] for r in rows]); k = max(1, int(round(0.1 * fps)))
    s_med = np.array([np.median(s[max(0, i - k // 2):i + k // 2 + 1]) for i in range(n)]); ref = np.percentile(s_med, 90) or 1
    P = np.array(path[1:]); sm = max(1, int(round(0.2 * fps)))
    smooth = np.array([P[max(0, i - sm):i + sm + 1].mean(0) for i in range(n)])
    dev = np.hypot(*(P - smooth).T); w5 = max(1, int(round(0.5 * fps)))
    sway = np.array([np.sqrt((dev[max(0, i - w5 // 2):i + w5 // 2 + 1] ** 2).mean()) for i in range(n)])
    tr = np.array([r["travel"] for r in rows]); speed = tr * fps; jw = max(1, int(round(THRESH["jolt_win_s"] * fps)))
    lum = np.array([r["luma"] for r in rows]); dl = np.abs(np.diff(lum, prepend=lum[0])); mad = np.median(dl)
    for i, r in enumerate(rows):
        r["sharp_pct"] = round(float(s_med[i] / ref), 3); r["sway_px"] = round(float(sway[i]), 2)
        jolt = i >= jw and abs(speed[i] - speed[i - jw]) >= THRESH["jolt_px_s"]
        flash = dl[i] > max(THRESH["flash_levels"], THRESH["flash_x_median"] * mad) and i + 1 < n and lum[i] > lum[i - 1] and lum[i] > lum[i + 1]
        r["flags"] = ";".join(f for f, b in [("soft", r["sharp_pct"] < THRESH["soft"]), ("jolt", jolt), ("unstable", sway[i] >= THRESH["unstable_px"]),
                                             ("fast", tr[i] >= THRESH["fast_px"]), ("flash", flash)] if b)
        del r["sharp"]
    return rows


def summarize(rows, fps, width=1920):
    """Range verdicts: soft needs >= 0.25 s, unstable >= 0.5 s; edge faults in the 0.33 s inside each end (tools.md §7)."""
    n = len(rows); e = max(1, int(round(THRESH["edge_s"] * fps)))
    def run(flag, min_s):
        best = cur = 0
        for r in rows:
            cur = cur + 1 if flag in r["flags"] else 0; best = max(best, cur)
        return best / fps >= min_s
    med_tr = float(np.median([r["travel"] for r in rows]))
    def edge(sl):
        f = set(x for r in sl for x in r["flags"].split(";") if x)
        if med_tr >= THRESH["fast_median_px"]:
            f.discard("fast")                          # fast move only counts at an edge in a mostly-still shot
        return sorted(f)
    unst = np.mean([r["sway_px"] >= THRESH["unstable_px"] for r in rows])
    return dict(frames=n, median_travel_px=round(med_tr, 2), median_sway_pct=round(100 * np.median([r["sway_px"] for r in rows]) / width, 2),
                soft_stretch=run("soft", THRESH["soft_min_s"]), unstable_stretch=run("unstable", THRESH["unstable_min_s"]),
                unstable_frac=round(float(unst), 2), in_edge_faults=edge(rows[:e]), out_edge_faults=edge(rows[-e:]),
                clipped=float(np.mean([r["clip"] for r in rows])) > THRESH["clip_frac"],
                crushed=float(np.mean([r["crush"] for r in rows])) > THRESH["crush_frac"])


def read_frames(src, start, dur):
    import cv2
    cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 23.976
    if start:
        cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000)
    total = int(dur * fps) if dur else None
    def gen():
        i = 0
        while total is None or i < total:
            ok, f = cap.read()
            if not ok:
                break
            h, w = f.shape[:2]
            yield f if w == 1920 else cv2.resize(f, (1920, int(round(h * 1920 / w / 2)) * 2), interpolation=cv2.INTER_AREA)
            i += 1
    return gen(), fps


def cmd_motion(a):
    frames, fps = read_frames(a.src, a.start, a.dur)
    rows = motion_rows(frames, fps)
    write_csv(a.out, rows, ["frame", "t", "sharp_pct", "travel", "sway_px", "luma", "clip", "crush", "flags"])
    print(json.dumps(summarize(rows, fps)))


# ---------------------------------------------------------------- lip sync
def cmd_lipsync(a):
    work = tempfile.mkdtemp(prefix="syncnet_", dir=os.path.abspath(a.work)); clip = os.path.join(work, "in.avi")
    subprocess.run(["ffmpeg", "-v", "error"] + (["-ss", str(a.start)] if a.start else []) + ["-i", a.src] + (["-t", str(a.dur)] if a.dur else []) +
                   ["-c:v", "mjpeg", "-q:v", "3", "-c:a", "pcm_s16le", "-ar", "16000", "-ac", "1", "-y", clip], check=True)
    py = sys.executable; env = dict(os.environ, PYTHONPATH=SYNCNET)
    subprocess.run([py, "run_pipeline.py", "--videofile", clip, "--reference", "x", "--data_dir", work], cwd=SYNCNET, env=env,
                   capture_output=True, check=True)
    out = subprocess.run([py, "run_syncnet.py", "--videofile", clip, "--reference", "x", "--data_dir", work], cwd=SYNCNET, env=env,
                         capture_output=True, text=True, check=True)
    log = out.stdout + out.stderr; res = []
    for line in log.splitlines():
        if "AV offset" in line:
            res.append({"offset_frames_25fps": int(line.split()[-1])})
        elif "Confidence" in line and res:
            res[-1]["confidence"] = float(line.split()[-1])
    for r in res:  # SyncNet: delayed sound gives a NEGATIVE offset (tested 2026-12-11), so lag = -offset x 40 ms
        r["lag_ms"] = -40 * r["offset_frames_25fps"]
        r["reliable"] = r.get("confidence", 0) >= 3 and abs(r["lag_ms"]) <= 300
    json.dump({"src": a.src, "start": a.start, "dur": a.dur, "tracks": res,
               "note": "positive lag_ms = sound late; one reading per face track; count only reliable ones (TOOL-18)"}, open(a.out, "w"), indent=1)
    print(json.dumps(res))


# ---------------------------------------------------------------- self-test (TOOL-6)
def cmd_selftest(a):
    import cv2
    ok = True
    def check(name, cond, got):
        nonlocal ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name + f"  ({got})")
    rng = np.random.default_rng(0); tex = (rng.random((1300, 2400)) * 255).astype(np.uint8)
    tex = cv2.GaussianBlur(tex, (3, 3), 0); fps = 25.0
    # 1 steady pan of 5 px/frame, 2 a blurred stretch, 3 a flash frame, 4 a jolt (sudden 40 px jump)
    frames, x = [], 0
    for i in range(75):
        x += 40 if i == 60 else 5
        f = cv2.cvtColor(tex[100:1180, x:x + 1920].copy(), cv2.COLOR_GRAY2BGR)
        if 20 <= i < 30:
            f = cv2.GaussianBlur(f, (0, 0), 6)
        if i == 45:
            f = cv2.add(f, 60)
        frames.append(f)
    rows = motion_rows(frames, fps)
    tr = np.median([r["travel"] for r in rows[1:20]]); check("travel = 5 px/frame on a steady pan", abs(tr - 5) < 0.5, f"{tr:.2f}")
    check("blurred frames 20-29 flagged soft", all("soft" in rows[i]["flags"] for i in range(21, 29)), [rows[i]["flags"] for i in (22, 25)])
    check("sharp frames 5-15 not soft", not any("soft" in rows[i]["flags"] for i in range(5, 15)), "")
    check("flash on frame 45", "flash" in rows[45]["flags"], rows[45]["flags"])
    check("no flash elsewhere", sum("flash" in r["flags"] for r in rows) == 1, sum("flash" in r["flags"] for r in rows))
    check("jolt at frame 60-61", any("jolt" in rows[i]["flags"] for i in (60, 61)), [rows[i]["flags"] for i in (60, 61)])
    check("steady pan not unstable", not any("unstable" in r["flags"] for r in rows[1:19]), "")
    # loudness curve: 1 kHz tone with a 0.5 s silence at 2.0-2.5 s
    sr = 16000; y = 0.3 * np.sin(2 * np.pi * 1000 * np.arange(4 * sr) / sr).astype(np.float32); y[2 * sr:int(2.5 * sr)] = 0
    t, db = rms_curve(y, sr); dip = t[np.argmin(db)]
    check("loudness dip found in the 2.0-2.5 s gap", 2.0 <= dip <= 2.5, f"{dip:.2f}s, {db.min():.0f} dB")
    check("tone level ~ -13.5 dB RMS", abs(db[5] - 20 * np.log10(0.3 / np.sqrt(2))) < 0.5, f"{db[5]:.1f}")
    # whisper-cli fallback for `words`: its JSON becomes aligner segments in seconds; blank markers are dropped
    c = cli_segments({"result": {"language": "en"}, "transcription": [
        {"offsets": {"from": 0, "to": 1500}, "text": " Hello there."}, {"offsets": {"from": 1500, "to": 3000}, "text": " [BLANK_AUDIO]"}]})
    check("whisper-cli JSON -> 1 segment 0-1.5 s", c == {"language": "en", "segments": [{"start": 0.0, "end": 1.5, "text": "Hello there."}]}, c["segments"])
    print("SELFTEST", "OK" if ok else "FAILED"); sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("words"); p.add_argument("src"); p.add_argument("--out", required=True); p.add_argument("--model", default="large-v3-turbo"); p.add_argument("--lang")
    p = sp.add_parser("_wx"); p.add_argument("src"); p.add_argument("--out", required=True); p.add_argument("--model"); p.add_argument("--lang")
    p = sp.add_parser("edges"); p.add_argument("words"); p.add_argument("src"); p.add_argument("--out", required=True)
    for n in ("loudness", "scenes"):
        p = sp.add_parser(n); p.add_argument("src"); p.add_argument("--out", required=True)
    p = sp.add_parser("events"); p.add_argument("src"); p.add_argument("--out", required=True); p.add_argument("--hop", type=float, default=0.5)
    for n in ("motion", "lipsync"):
        p = sp.add_parser(n); p.add_argument("src"); p.add_argument("--out", required=True)
        p.add_argument("--start", type=float, default=0); p.add_argument("--dur", type=float)
        if n == "lipsync":
            p.add_argument("--work", default=tempfile.gettempdir())
    sp.add_parser("selftest")
    a = ap.parse_args(); globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
