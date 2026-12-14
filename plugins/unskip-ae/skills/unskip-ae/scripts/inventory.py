"""Technical inventory of every importable clip (ffprobe + Canon CPF + file-name clock).  Read-only, ~minutes.

    python3 inventory.py <manifest.tsv> [--out inventory.csv] [--filter REGEX] [--jobs 6] [--job inventory] [--no-progress]

Columns: day, camera, card, clip, ext, duration_s, size_mb, vcodec, profile, width, height, fps, pix_fmt, audio_streams,
audio_layout (e.g. 1+1+1+1 = four mono tracks), timecode, name_time (camera clock from the file name),
meta_time (creation_time / modification_date tag), camera_model, gamma (Canon .CPF picture setting, e.g. Canon Log 2; Sony M01.XML curve, e.g. s-log3-cine),
rotation (display-matrix rotation side data, e.g. Sony FX3 -90/+90), orientation (vertical-native when the frame is taller
than wide OR the rotation flag is +-90; Canon sideways clips carry no flag: judge them from the picture, motion-focus-sync.md §11),
backup_wav (Insta360 pair), path.
Then prints the editor-facing summary: hours per day x camera, HFR share, log vs not, audio, vertical sources,
and a clock audit (camera clock vs the day folder), because device clocks disagree across cameras.
"""
import argparse, collections, csv, os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common, progress

COLS = ["day", "camera", "card", "clip", "ext", "duration_s", "size_mb", "vcodec", "profile", "width", "height", "fps", "pix_fmt",
        "audio_streams", "audio_layout", "timecode", "name_time", "meta_time", "camera_model", "gamma", "rotation", "orientation", "backup_wav", "path"]


def row_for(m):
    p = m["path"]; j = _common.probe(p); fmt = j.get("format", {}); tags = fmt.get("tags", {}) or {}
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video" and s.get("codec_name") not in ("mjpeg", "png")), None)
    au = [s for s in j.get("streams", []) if s.get("codec_type") == "audio"]
    vt = (v or {}).get("tags", {}) or {}
    w, h = int((v or {}).get("width", 0) or 0), int((v or {}).get("height", 0) or 0)
    fps = _common.fps_of((v or {}).get("r_frame_rate", "0/1"))
    stem = os.path.splitext(p)[0]
    rot = next((int(float(d.get("rotation", 0))) for d in (v or {}).get("side_data_list", []) if "rotation" in d), 0)
    tall = h > w if rot % 180 == 0 else w > h
    return {"day": m["day"], "camera": m["camera"], "card": m["card"], "clip": os.path.basename(p), "ext": m["ext"],
            "duration_s": f"{float(fmt.get('duration', 0) or 0):.3f}", "size_mb": f"{int(m['size_bytes'])/1e6:.0f}",
            "vcodec": (v or {}).get("codec_name", ""), "profile": (v or {}).get("profile", ""), "width": w or "", "height": h or "",
            "fps": f"{fps:.3f}" if fps else "", "pix_fmt": (v or {}).get("pix_fmt", ""), "audio_streams": len(au),
            "audio_layout": "+".join(str(s.get("channels", "?")) for s in au),
            "timecode": tags.get("timecode") or vt.get("timecode", ""),
            "name_time": _common.clip_time_from_name(os.path.basename(p)),
            "meta_time": tags.get("creation_time") or tags.get("modification_date") or vt.get("creation_time", ""),
            "camera_model": tags.get("product_name") or tags.get("encoder") or tags.get("com.apple.quicktime.model", ""),
            "gamma": _common.canon_gamma(p) or _common.sony_xml(p).get("gamma", ""),
            "rotation": rot or "",
            "orientation": ("vertical-native" if tall else "landscape") if v else "audio-only",
            "backup_wav": "yes" if os.path.exists(stem + "_backup.wav") else "", "path": p}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest"); ap.add_argument("--out"); ap.add_argument("--filter"); ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--job", default="inventory"); ap.add_argument("--no-progress", action="store_true")
    a = ap.parse_args()
    with open(a.manifest, newline="") as fh:
        man = [r for r in csv.DictReader(fh, delimiter="\t") if r["kind"] == "importable"]
    if a.filter:
        rx = re.compile(a.filter); man = [r for r in man if rx.search(r["path"])]
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.manifest)), "inventory.csv")
    use_prog = not a.no_progress
    cards = collections.OrderedDict()
    key = lambda r: f'{r["camera"]} · {r["card"]} · {r["day"]}'  # card names repeat across cameras (FX3 and C80 "CARD 1")
    for r in man:
        cards.setdefault(key(r), []).append(r)
    if use_prog:
        progress.init(a.job, "Footage inventory", f"{len(man)} clips · {len(cards)} cards · ffprobe + sidecars", "clips")
        for c, rs in cards.items():
            progress.group(a.job, c, detail=f"{rs[0]['day']} · {rs[0]['camera']}", total=len(rs), done=0)
    lock = threading.Lock(); done = collections.Counter(); rows = []

    def work(r):
        res = row_for(r)
        with lock:
            rows.append(res); done[key(r)] += 1; n = done[key(r)]
        if use_prog and (n == len(cards[key(r)]) or n % 10 == 0):
            progress.tick(a.job, key(r), done=n)
        return res
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(work, man))
    rows.sort(key=lambda x: x["path"])
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    if use_prog:
        progress.finish(a.job, "done", note=f"{len(rows)} clips → {out}")
    # ---- editor-facing summary ----
    hrs = collections.OrderedDict(); hfr = vert = log = noaudio = unknown = 0; total = 0.0
    for r in rows:
        d = float(r["duration_s"] or 0); total += d
        hrs.setdefault(r["day"], collections.Counter())[r["camera"]] += d / 3600
        if r["fps"] and float(r["fps"]) > 30: hfr += 1
        if r["orientation"] == "vertical-native": vert += 1
        if "log" in r["gamma"].lower(): log += 1
        if not r["gamma"] and r["vcodec"]: unknown += 1
        if r["vcodec"] and not int(r["audio_streams"]): noaudio += 1
    print(f"{len(rows)} clips · {total/3600:.1f} h total → {out}")
    for day, c in hrs.items():
        print(f"  {day}: " + ", ".join(f"{cam} {h:.1f} h" for cam, h in c.items()))
    print(f"  HFR (>30 fps): {hfr} · log (from sidecars): {log}, profile unknown: {unknown} ({collections.Counter(r['gamma'] for r in rows if r['gamma']).most_common()}) · "
          f"vertical-native: {vert} · video without audio: {noaudio}")
    print("  layouts: " + ", ".join(f"{k or 'none'} x{n}" for k, n in collections.Counter((r['camera_model'] or r['camera'], (f"{r['width']}x{r['height']}@{r['fps']}" if r['vcodec'] else 'audio-only'), r['audio_layout']) for r in rows).most_common(8)))
    # clock audit: camera clock date (from file name) vs the day folder date
    print("  clock audit (file-name clock vs day folder):")
    for (cam, card), rs in collections.OrderedDict(((r["camera"], r["card"]), [x for x in rows if (x["camera"], x["card"]) == (r["camera"], r["card"])]) for r in rows).items():
        nts = [x for x in rs if x["name_time"]]
        if not nts:
            continue
        folder = rs[0]["day"][:10]; dates = collections.Counter(x["name_time"][:10] for x in nts)
        first, last = min(x["name_time"] for x in nts), max(x["name_time"] for x in nts)
        flag = "" if set(dates) == {folder} else "  <- clock date differs from folder (after-midnight shooting, a clock offset, or two dates in one folder: ask the editor how to split days)"
        print(f"    {cam} {card:10s} folder {folder}  clock {first[5:16]} → {last[5:16]}{flag}")


if __name__ == "__main__":
    main()
