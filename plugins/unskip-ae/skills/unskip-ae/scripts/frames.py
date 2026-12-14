"""Pull frames from a video and tile them into one labelled image, to check claims before reporting them.

    python frames.py --src VIDEO --times 12.5 30 41.2 [--labels "title card" "hug" "logo"] --out sheet.jpg
    python frames.py --src VIDEO --strip 41.2 3.0 [--n 6] --out strip.jpg          # N frames across one shot
    options: --crop "iw*0.5:ih*0.75:iw*0.5:ih*0.15"  (ffmpeg crop w:h:x:y, for small text: use the SOURCE file,
             proxies are too small to read signage/watermarks)   --width 640   --cols 2

Run with the unskip-ae venv python (needs Pillow).  Read-only on the source.
"""
import argparse, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common
from PIL import Image, ImageDraw, ImageFont


def grab(src, t, out, width, crop):
    vf = (f"crop={crop}," if crop else "") + f"scale={width}:-2"
    subprocess.run([_common.ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", src,
                    "-frames:v", "1", "-vf", vf, "-q:v", "3", out], check=False)
    return os.path.exists(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--times", nargs="*", type=float, default=[]); ap.add_argument("--labels", nargs="*", default=[])
    ap.add_argument("--strip", nargs=2, type=float, metavar=("START", "DUR")); ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--crop"); ap.add_argument("--width", type=int, default=640); ap.add_argument("--cols", type=int, default=2)
    a = ap.parse_args()
    times = list(a.times)
    if a.strip:
        s, d = a.strip; times = [s + d * (k + 0.5) / a.n for k in range(a.n)]
        if a.cols == 2: a.cols = min(a.n, 6)
    if not times:
        ap.error("give --times or --strip")
    tmp = tempfile.mkdtemp(prefix="frames_")
    tiles = []
    for k, t in enumerate(times):
        p = os.path.join(tmp, f"{k:03d}.jpg")
        if grab(a.src, t, p, a.width, a.crop):
            lab = _common.mmss(t) + (f"  {a.labels[k]}" if k < len(a.labels) else "")
            tiles.append((lab, Image.open(p).convert("RGB")))
    if not tiles:
        raise SystemExit("no frames extracted")
    w = max(im.width for _, im in tiles); h = max(im.height for _, im in tiles); lab_h = 26; pad = 8
    cols = max(1, min(a.cols, len(tiles))); rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * (h + lab_h + pad) + pad), (24, 24, 24))
    dr = ImageDraw.Draw(sheet); f = ImageFont.truetype(_common.FONT, 16)
    for k, (lab, im) in enumerate(tiles):
        r, c = divmod(k, cols); x = pad + c * (w + pad); y = pad + r * (h + lab_h + pad)
        dr.text((x + 2, y + 3), lab, font=f, fill=(235, 235, 235)); sheet.paste(im, (x, y + lab_h))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out, quality=88)
    print(f"{a.out}  ({len(tiles)} frames)")


if __name__ == "__main__":
    main()
