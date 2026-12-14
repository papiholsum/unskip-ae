#!/usr/bin/env python3
"""Phone-size review MP4 of a selects/best-of CSV (team rule: 540p, CRF 28), labelled, natural sound kept.

    python -I render_review.py --selects bestof.csv --inventory inventory.csv --out review.mp4 [--order rank|csv] [--height 540]

Canon (Log 2) and DJI (D-Log M) get a rough display look so the editor judges content, not flatness (NOT a grade).
Drone clips have no audio; silence is added.  Media read-only; temp segments go next to --out and are removed."""
import argparse, csv, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _vision as V

FONT = next((f for f in ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/System/Library/Fonts/SFNS.ttf") if os.path.exists(f)), "")


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--selects", required=True); ap.add_argument("--inventory", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--height", type=int, default=540); ap.add_argument("--order", default="rank")
    a = ap.parse_args()
    inv = {r["clip"]: r for r in csv.DictReader(open(a.inventory, newline=""))}
    rows = list(csv.DictReader(open(a.selects, newline="")))
    if a.order == "rank" and rows and "rank" in rows[0]:
        rows.sort(key=lambda r: int(r["rank"]))
    tmp = tempfile.mkdtemp(prefix="review_", dir=os.path.dirname(os.path.abspath(a.out)))
    try:
        lst = []
        for i, r in enumerate(rows):
            path = inv[r["clip"]]["path"]; t0 = float(r["t_in"]); d = float(r["t_out"]) - t0
            look = V.LOG_LOOK + "," if r["camera"] in ("C50", "C80", "Drone") else ""
            stars = "★" * int(r["rating"] or 0)
            lab = esc(f"#{r.get('rank', i + 1)}  {r['category']}  {stars}  {r['select_id']}")
            vf = (f"{look}scale=-2:{a.height},setsar=1,fps=30000/1001,pad=ceil(iw/2)*2:ceil(ih/2)*2,"
                  f"scale='if(gt(iw,ih),{a.height * 16 // 9},-2)':'if(gt(iw,ih),{a.height},{a.height})':force_original_aspect_ratio=decrease,"
                  f"pad={a.height * 16 // 9}:{a.height}:(ow-iw)/2:(oh-ih)/2,"
                  f"drawtext=fontfile='{FONT}':text='{lab}':x=16:y=h-th-14:fontsize={a.height // 24}:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=6")
            seg = os.path.join(tmp, f"{i:04d}.mp4")
            has_audio = r["camera"] != "Drone"
            cmd = [V.FF, "-v", "error", "-nostdin", "-y", "-ss", f"{t0:.3f}", "-t", f"{d:.3f}", "-i", path]
            if not has_audio:
                cmd += ["-f", "lavfi", "-t", f"{d:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
            cmd += ["-map", "0:v:0", "-map", "0:a:0?" if has_audio else "1:a:0", "-vf", vf,
                    "-af", "aformat=sample_rates=48000:channel_layouts=stereo", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-shortest", seg]
            subprocess.run(cmd, check=True)
            lst.append(f"file '{seg}'")
            print(f"\r{i + 1}/{len(rows)}", end="", flush=True)
        open(os.path.join(tmp, "list.txt"), "w").write("\n".join(lst) + "\n")
        subprocess.run([V.FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"), "-c", "copy",
                        "-movflags", "+faststart", a.out], check=True)
        print(f"\n{len(rows)} moments -> {a.out}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
