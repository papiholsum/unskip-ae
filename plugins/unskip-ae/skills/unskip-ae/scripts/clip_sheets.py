"""Contact sheets of source clips for visual selects: one row of N frames per clip, ~10 clips per sheet, per card.

    python clip_sheets.py <inventory.csv> --out DIR [--filter REGEX] [--per-clip 6] [--width 240] [--rows 10] [--job sheets]
                                                  (run with the unskip-ae venv python: needs Pillow)
Writes DIR/<day>/<card>_sheet_XX.jpg and DIR/index.tsv (sheet, row, clip, path, duration, frame times).  Read-only on media.
Frames sit at the middle of N equal slices of each clip (snapped to the keyframe at or before that time unless
--accurate; Canon long-GOP keyframes are 1-2 s apart, so times in index.tsv are approximate).  Rotated (on-its-side) shots show up rotated: flag them
vertical-rotated in selects (they are native 9:16 material).  Label colors: yellow = clip under 2 s.
"""
import argparse, collections, csv, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common, progress
from PIL import Image, ImageDraw, ImageFont


def grab(path, t, out, width, accurate=False):
    """Keyframe-only grab first (fast on long-GOP Canon MXF); fall back to an exact seek when the fast path yields nothing
    (happens near the end of short clips, where the seek lands after the last keyframe)."""
    tries = ([] if accurate else [["-skip_frame", "nokey", "-noaccurate_seek"]]) + [[]]
    for extra in tries:
        subprocess.run([_common.ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "error", "-y", *extra, "-ss", f"{t:.3f}", "-i", path,
                        "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "4", out], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            return out
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inventory"); ap.add_argument("--out", required=True); ap.add_argument("--filter")
    ap.add_argument("--per-clip", type=int, default=6); ap.add_argument("--width", type=int, default=240)
    ap.add_argument("--rows", type=int, default=10); ap.add_argument("--job", default="sheets"); ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--accurate", action="store_true", help="exact frame times (slower); default grabs the keyframe at or before each time")
    a = ap.parse_args()
    with open(a.inventory, newline="") as fh:
        inv = [r for r in csv.DictReader(fh) if r["vcodec"] and (not a.filter or re.search(a.filter, r["path"]))]
    cards = collections.OrderedDict()
    for r in inv:
        cards.setdefault((r["day"], r["card"]), []).append(r)
    progress.init(a.job, "Contact sheets for selects", f"{len(inv)} clips · {len(cards)} cards · {a.per_clip} frames per clip", "clips")
    for (day, card), rs in cards.items():
        progress.group(a.job, card, detail=f"{day} · {rs[0]['camera']}", total=len(rs), done=0)
    f13 = ImageFont.truetype(_common.FONT, 13); f15 = ImageFont.truetype(_common.FONT, 15)
    idx = open(os.path.join(a.out, "index.tsv") if os.path.isdir(a.out) else (os.makedirs(a.out, exist_ok=True) or os.path.join(a.out, "index.tsv")), "w")
    idx.write("sheet\trow\tclip\tduration_s\ttimes\tpath\n")
    for (day, card), rs in cards.items():
        os.makedirs(os.path.join(a.out, day), exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="aesheet_") as td:
            jobs = []
            for ci, r in enumerate(rs):
                d = float(r["duration_s"] or 0)
                for k in range(a.per_clip):
                    jobs.append((r["path"], d * (k + 0.5) / a.per_clip, os.path.join(td, f"{ci:04d}_{k}.jpg"), a.width, a.accurate))
            with ThreadPoolExecutor(a.jobs) as ex:
                list(ex.map(lambda j: grab(*j), jobs))
            sample = next((Image.open(j[2]) for j in jobs if os.path.exists(j[2])), None)
            tw, th = (sample.size if sample else (a.width, a.width * 9 // 16))
            lab, pad, head = 20, 5, 30
            nsh = (len(rs) + a.rows - 1) // a.rows
            for si in range(nsh):
                chunk = list(enumerate(rs))[si * a.rows:(si + 1) * a.rows]
                W = a.per_clip * tw + (a.per_clip + 1) * pad; H = head + len(chunk) * (th + lab + pad) + pad
                img = Image.new("RGB", (W, H), (26, 26, 26)); dr = ImageDraw.Draw(img)
                name = f"{card}_sheet_{si+1:02d}.jpg"
                dr.text((pad, 8), f"{day} · {card} · sheet {si+1}/{nsh} · {a.per_clip} frames per clip at equal slices{'' if a.accurate else ' (nearest keyframe)'}", font=f15, fill=(230, 230, 230))
                for row, (ci, r) in enumerate(chunk):
                    y = head + row * (th + lab + pad); d = float(r["duration_s"] or 0)
                    col = (255, 210, 90) if d < 2 else (225, 225, 225)
                    dr.text((pad, y + 2), f"{r['clip']}  {d:.1f}s  {r['fps']}fps  {r['width']}x{r['height']}  " + (f"TC {r['timecode']}" if r["timecode"] else "no TC"), font=f13, fill=col)
                    times = []
                    for k in range(a.per_clip):
                        p = os.path.join(td, f"{ci:04d}_{k}.jpg"); x = pad + k * (tw + pad); times.append(f"{d * (k + 0.5) / a.per_clip:.1f}")
                        if os.path.exists(p):
                            im = Image.open(p).convert("RGB"); im.thumbnail((tw, th)); img.paste(im, (x, y + lab))
                        else:
                            dr.rectangle([x, y + lab, x + tw, y + lab + th], outline=(200, 0, 0))
                    idx.write(f"{day}/{name}\t{row+1}\t{r['clip']}\t{d:.2f}\t{' '.join(times)}\t{r['path']}\n")
                    progress.tick(a.job, card, add=1)
                img.save(os.path.join(a.out, day, name), quality=84)
    idx.close()
    progress.finish(a.job, "done", note=f"sheets → {a.out}")
    print(f"{len(inv)} clips → {a.out}")


if __name__ == "__main__":
    main()
