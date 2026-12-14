"""Transcribe source clips for the AE pass: picks the usable audio track, runs whisper, flags likely hallucinations.

    python batch_transcribe.py <inventory.csv> --out DIR [--filter REGEX] [--limit N] [--lang en] [--job transcribe]
                               [--include-backup-wav] [--redo]          (run with the unskip-ae venv python: needs numpy)

Per clip with audio: one ffmpeg pass pulls every audio track (Canon MXF = 4 mono tracks) to 16 kHz; the track with the
strongest signal becomes the transcription source and is recorded (that is the 'one usable track' the editor needs
to know about).  Insta360 *_backup.wav files are skipped when their MP4 exists (same moment, duplicate transcript).
Outputs in DIR:  json/<clip>.json (whisper), clips.tsv (one row per clip: chosen track, per-track dBFS, speech s, words),
segments.tsv (one row per segment: day camera card clip t0 t1 src_tc_in text suspect audio_track path),
by_day/<day>.md (readable transcripts).  Resumable: clips with a json are skipped unless --redo.
Suspect = likely whisper hallucination (lone "you"/"thank you", music notes, or near-silent track); keep but never quote
without checking.  Long jobs report to the dashboard (progress job 'transcribe').
"""
import argparse, collections, csv, json, os, re, subprocess, sys, tempfile, time, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common, progress
import numpy as np

HALLU = re.compile(r"^\W*(you|thank you\.?|thanks for watching!?|bye\.?|\[music\]|\(music\)|♪+|\.+)\W*$", re.I)
SEG_COLS = ["day", "camera", "card", "clip", "seg", "t0", "t1", "src_tc_in", "text", "suspect", "audio_track", "path"]
CLIP_COLS = ["day", "camera", "card", "clip", "duration_s", "tracks", "chosen_track", "track_dbfs", "segments", "speech_s", "words", "status", "path"]


def whisper_bin():
    return os.environ.get("WHISPER") or "/opt/homebrew/bin/whisper-cli"


def model_path():
    return os.environ.get("WHISPER_MODEL") or os.path.join(_common.HOME, "models", "ggml-large-v3-turbo-q5_0.bin")


def extract(path, n_streams, tmpdir):
    """All audio tracks -> one 16 kHz multi-channel wav (one pass over the file); returns (wav path, channel count)."""
    out = os.path.join(tmpdir, "all.wav")
    if n_streams > 1:
        ins = "".join(f"[0:a:{k}]" for k in range(n_streams))
        fc = ["-filter_complex", f"{ins}amerge=inputs={n_streams}[a]", "-map", "[a]"]
    else:
        fc = ["-map", "0:a:0"]
    r = subprocess.run([_common.ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-i", path, *fc,
                        "-ar", "16000", "-c:a", "pcm_s16le", out], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        raise RuntimeError(r.stderr.strip()[:300])
    with wave.open(out) as w:
        return out, w.getnchannels()


def pick_track(wav_path, tmpdir):
    with wave.open(wav_path) as w:
        ch, n = w.getnchannels(), w.getnframes(); x = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, ch).astype(np.float32) / 32768.0
    db = []
    for c in range(ch):
        rms = float(np.sqrt(np.mean(x[:, c] ** 2))) if len(x) else 0.0
        db.append(20 * np.log10(max(rms, 1e-7)))
    best = int(np.argmax(db))
    mono = os.path.join(tmpdir, "mono.wav")
    with wave.open(mono, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes((np.clip(x[:, best], -1, 1) * 32767).astype(np.int16).tobytes())
    return mono, best, db


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inventory"); ap.add_argument("--out", required=True); ap.add_argument("--filter"); ap.add_argument("--limit", type=int)
    ap.add_argument("--lang", default="en"); ap.add_argument("--job", default="transcribe"); ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--include-backup-wav", action="store_true"); ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(model_path()):
        raise SystemExit("whisper model missing: run scripts/setup.sh")
    with open(a.inventory, newline="") as fh:
        inv = list(csv.DictReader(fh))
    paths = {r["path"] for r in inv}
    todo = []
    for r in inv:
        if not int(r["audio_streams"] or 0):
            continue
        if r["path"].lower().endswith("_backup.wav") and not a.include_backup_wav and \
                any(os.path.exists(r["path"][: -len("_backup.wav")] + e) or (r["path"][: -len("_backup.wav")] + e) in paths for e in (".mp4", ".MP4", ".mov")):
            continue
        if a.filter and not re.search(a.filter, r["path"]):
            continue
        todo.append(r)
    if a.limit:
        todo = todo[: a.limit]
    os.makedirs(os.path.join(a.out, "json"), exist_ok=True); os.makedirs(os.path.join(a.out, "by_day"), exist_ok=True)
    cards = collections.OrderedDict()
    for r in todo:
        cards.setdefault(r["card"], []).append(r)
    progress.init(a.job, "Transcribing source clips", f"{len(todo)} clips with audio · {len(cards)} cards · whisper large-v3-turbo", "clips")
    for c, rs in cards.items():
        progress.group(a.job, c, detail=f"{rs[0]['day']} · {rs[0]['camera']}", total=len(rs), done=0)
    seg_p, clip_p = os.path.join(a.out, "segments.tsv"), os.path.join(a.out, "clips.tsv")
    old_segs = [s for s in csv.DictReader(open(seg_p), delimiter="\t")] if os.path.exists(seg_p) else []
    old_clips = {c["path"]: c for c in csv.DictReader(open(clip_p), delimiter="\t")} if os.path.exists(clip_p) else {}
    done_ct = collections.Counter(); t_start = time.time()
    new_segs, clip_rows = [], dict(old_clips)
    for i, r in enumerate(todo):
        stem = os.path.splitext(r["clip"])[0]; jp = os.path.join(a.out, "json", stem + ".json")
        if os.path.exists(jp) and not a.redo and r["path"] in old_clips:
            done_ct[r["card"]] += 1; progress.tick(a.job, r["card"], done=done_ct[r["card"]]); continue
        status = "ok"; chosen = ""; dbs = []; segs = []
        with tempfile.TemporaryDirectory(prefix="aetx_") as td:
            try:
                allw, nch = extract(r["path"], int(r["audio_streams"]), td)
                mono, chosen, dbs = pick_track(allw, td)
                subprocess.run([whisper_bin(), "-m", model_path(), "-f", mono, "-l", a.lang, "-t", str(a.threads), "-mc", "0", "-oj",
                                "-of", os.path.join(td, "w")], capture_output=True, text=True)
                j = json.load(open(os.path.join(td, "w.json"), errors="ignore"))
                json.dump(j, open(jp, "w"))
                fps = float(r["fps"] or 0) or 29.97
                for k, s in enumerate(x for x in j.get("transcription", []) if x["text"].strip()):
                    t0, t1 = s["offsets"]["from"] / 1000.0, s["offsets"]["to"] / 1000.0; txt = s["text"].strip()
                    suspect = bool(HALLU.match(txt)) or max(dbs) < -55
                    segs.append({"day": r["day"], "camera": r["camera"], "card": r["card"], "clip": r["clip"], "seg": k + 1,
                                 "t0": f"{t0:.2f}", "t1": f"{t1:.2f}", "src_tc_in": _common.tc_add_seconds(r["timecode"], t0, fps) if r["timecode"] else "",
                                 "text": txt, "suspect": "yes" if suspect else "", "audio_track": chosen + 1, "path": r["path"]})
            except Exception as e:
                status = f"error: {e}"[:200]
        real = [s for s in segs if not s["suspect"]]
        clip_rows[r["path"]] = {"day": r["day"], "camera": r["camera"], "card": r["card"], "clip": r["clip"], "duration_s": r["duration_s"],
                                "tracks": len(dbs), "chosen_track": (chosen + 1) if dbs else "", "track_dbfs": " ".join(f"{d:.0f}" for d in dbs),
                                "segments": len(real), "speech_s": f"{sum(float(s['t1']) - float(s['t0']) for s in real):.1f}",
                                "words": sum(len(s["text"].split()) for s in real), "status": status, "path": r["path"]}
        new_segs = [s for s in new_segs if s["path"] != r["path"]] + segs
        done_ct[r["card"]] += 1
        progress.tick(a.job, r["card"], done=done_ct[r["card"]], note=f"{sum(1 for p in clip_rows.values() if p['card']==r['card'] and int(p['segments'] or 0))} with speech")
        if status != "ok":
            progress.log(a.job, f"{r['clip']}: {status}")
        if (i + 1) % 25 == 0 or i + 1 == len(todo):
            progress.log(a.job, f"{i+1}/{len(todo)} clips · {(time.time()-t_start)/60:.1f} min")
    redone = {s["path"] for s in new_segs} | {p for p in clip_rows if p not in old_clips}
    all_segs = [s for s in old_segs if s["path"] not in redone and s["path"] not in {r['path'] for r in todo if a.redo}] + new_segs
    all_segs.sort(key=lambda s: (s["path"], int(s["seg"])))
    with open(seg_p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=SEG_COLS, delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(all_segs)
    with open(clip_p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CLIP_COLS, delimiter="\t", lineterminator="\n"); w.writeheader()
        w.writerows(sorted(clip_rows.values(), key=lambda c: c["path"]))
    by_day = collections.OrderedDict()
    for s in all_segs:
        by_day.setdefault(s["day"], collections.OrderedDict()).setdefault((s["camera"], s["card"], s["clip"]), []).append(s)
    for day, clips in by_day.items():
        with open(os.path.join(a.out, "by_day", f"{day}.md"), "w") as fh:
            fh.write(f"# Transcripts · {day}\n\nSuspect lines (likely whisper hallucinations) are struck through. Times are clip-relative; src TC is the camera timecode.\n")
            for (cam, card, clip), ss in clips.items():
                cr = clip_rows.get(ss[0]["path"], {})
                fh.write(f"\n## {card} · {clip}\n{cam} · {float(cr.get('duration_s') or 0):.1f} s · track {cr.get('chosen_track','')} of {cr.get('tracks','')} (dBFS {cr.get('track_dbfs','')})\n\n")
                for s in ss:
                    line = f"[{_common.mmss(float(s['t0']))}] {s['text']}" + (f"  `{s['src_tc_in']}`" if s["src_tc_in"] else "")
                    fh.write(f"- ~~{line}~~\n" if s["suspect"] else f"- {line}\n")
    with_speech = sum(1 for c in clip_rows.values() if int(c["segments"] or 0))
    progress.finish(a.job, "done", note=f"{len(clip_rows)} clips · {with_speech} with speech → {a.out}")
    print(f"{len(clip_rows)} clips transcribed ({with_speech} with speech) in {(time.time()-t_start)/60:.1f} min → {a.out}")


if __name__ == "__main__":
    main()
