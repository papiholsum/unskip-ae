#!/usr/bin/env python3
"""Real capture rate of every clip, and the every-frame slow-motion speed for high-frame-rate real-time clips
(motion-focus-sync.md §10). Read-only.

    python3 -I capture_rate.py INVENTORY.csv [--timeline-fps 23.976] [--out ae/framerates.csv]
    python3 -I capture_rate.py selftest

Evidence, strongest first (PROJECT-E, 2026-12-11):
  1. Sony <stem>M01.XML `<VideoFrame captureFps formatFps>`: S&Q / in-camera slow motion shows captureFps != formatFps.
  2. Canon R1/C80 (.CPF and MP4 maker notes are binary, no readable rate): an audio stream with live sound means real time
     (Canon slow & fast / HFR modes record no audio), and the file's duration fits before the next clip's file-name clock.
  3. Neither: `unclear`, judge the motion cadence by eye (people walking, hands) and list it for the editor.
Decision per clip:
  real-time HFR (file fps > 30, real time) -> every-frame speed = timeline fps / capture fps (59.94 -> 40 %, 119.88 -> 20 %,
      50 -> 47.95 %): frame sampling on the TIMELINE CLIP only, never Interpret Footage, audio left out.
  in-camera slow motion, or 23.976/24/25 -> 100 %.
  29.97, 30, mixed or unclear -> 100 %, listed for the editor.
The editor's current default is to deliver at 100 % and slow per clip on request (learnings 2026-12-11): this table
says what COULD be slowed; ask before writing any speed to a timeline.
Columns: clip, camera, day, file_fps, capture_fps, evidence, decision, every_frame_speed_pct, note.
"""
import csv, os, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

COLS = ["clip", "camera", "day", "file_fps", "capture_fps", "evidence", "decision", "every_frame_speed_pct", "note"]


def _fps(s):
    try:
        return float(str(s).rstrip("pi").strip() or 0)
    except ValueError:
        return 0.0


def _clock(name_time):
    try:
        return datetime.strptime(name_time[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


def decide(r, nxt, tl_fps, sony=None):
    """One inventory row (+ the next clip of the same camera/card, + its Sony sidecar dict) -> output row."""
    f = _fps(r.get("fps")); out = dict(clip=r["clip"], camera=r.get("camera", ""), day=r.get("day", ""), file_fps=f"{f:.3f}" if f else "")
    sony = sony if sony is not None else {}
    cap, ev, note = f, [], ""
    if sony.get("capture_fps"):
        cap, fmt = _fps(sony["capture_fps"]), _fps(sony["format_fps"])
        ev.append(f"sony-xml capture {sony['capture_fps']} format {sony['format_fps']}")
        if cap and fmt and abs(cap - fmt) > 0.01:
            out.update(capture_fps=f"{cap:.3f}", evidence="; ".join(ev),
                       decision="in-camera-slow" if cap > fmt else "in-camera-fast", every_frame_speed_pct="100",
                       note="S&Q in camera: already plays slowed (or sped up)")
            return out
        real = True
    else:
        real = None
        if f > 30:
            if int(r.get("audio_streams") or 0) > 0:
                ev.append("audio present (Canon HFR/slow modes record none)"); real = True
            else:
                ev.append("no audio (possible in-camera HFR mode)")
            a, b, d = _clock(r.get("name_time")), _clock((nxt or {}).get("name_time")), float(r.get("duration_s") or 0)
            if a and b and d:
                gap = (b - a).total_seconds()
                fits = d <= gap + 2
                ev.append(f"duration {d:.0f}s {'fits' if fits else 'does NOT fit'} the {gap:.0f}s clock gap")
                if not fits:
                    real = False  # a slowed recording plays longer than the wall-clock time it took
    out.update(capture_fps=f"{cap:.3f}" if cap else "", evidence="; ".join(ev) or "file rate only")
    if not cap:
        out.update(decision="unclear", every_frame_speed_pct="100", note="no video rate")
    elif cap <= 25.5:
        out.update(decision="real-time", every_frame_speed_pct="100")
    elif cap < 31:
        out.update(decision="odd-rate", every_frame_speed_pct="100", note="29.97/30 fps: leave at 100 %, list for the editor")
    elif real:
        out.update(decision="real-time-hfr", every_frame_speed_pct=f"{100 * tl_fps / cap:.2f}".rstrip("0").rstrip("."))
    elif real is False:
        out.update(decision="in-camera-slow", every_frame_speed_pct="100", note="plays longer than its clock gap")
    else:
        out.update(decision="unclear", every_frame_speed_pct="100", note="judge motion cadence by eye, list for the editor")
    return out


def run(inv, tl_fps, out):
    rows = list(csv.DictReader(open(inv, newline="")))
    rows.sort(key=lambda r: (r.get("camera", ""), r.get("card", ""), r.get("day", ""), r.get("name_time", ""), r["clip"]))
    res = []
    for i, r in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) and (rows[i + 1].get("camera"), rows[i + 1].get("card")) == (r.get("camera"), r.get("card")) else None
        res.append(decide(r, nxt, tl_fps, _common.sony_xml(r.get("path", ""))))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS); w.writeheader(); w.writerows(res)
    from collections import Counter
    c = Counter((x["camera"], x["file_fps"], x["decision"], x["every_frame_speed_pct"]) for x in res)
    for (cam, fps, d, sp), n in sorted(c.items()):
        print(f"  {cam:6s} {fps:>7s} fps  {d:15s} speed {sp:>6s} %  x{n}")
    print(f"{len(res)} clips -> {out}. Speeds are what COULD be used: ask the editor before slowing anything.")


def selftest():
    T = 24000 / 1001
    base = dict(camera="R1", day="d", card="C1", duration_s="30", audio_streams="1", name_time="2026-03-30 09:00:00")
    nxt = dict(name_time="2026-03-30 09:01:00")
    cases = [
        (dict(base, clip="a", fps="59.940"), nxt, {}, ("real-time-hfr", "40")),
        (dict(base, clip="b", fps="119.880"), nxt, {}, ("real-time-hfr", "20")),
        (dict(base, clip="c", fps="23.976"), nxt, {}, ("real-time", "100")),
        (dict(base, clip="d", fps="29.970"), nxt, {}, ("odd-rate", "100")),
        (dict(base, clip="e", fps="59.940", audio_streams="0"), nxt, {}, ("unclear", "100")),
        (dict(base, clip="f", fps="59.940", audio_streams="0", duration_s="150"), nxt, {}, ("in-camera-slow", "100")),
        (dict(base, clip="g", fps="59.940", camera="FX3"), None, {"capture_fps": "59.94p", "format_fps": "59.94p"}, ("real-time-hfr", "40")),
        (dict(base, clip="h", fps="23.976", camera="FX3"), None, {"capture_fps": "119.88p", "format_fps": "23.98p"}, ("in-camera-slow", "100")),
    ]
    bad = 0
    for r, n, sx, (dec, sp) in cases:
        o = decide(r, n, T, sx)
        ok = (o["decision"], o["every_frame_speed_pct"]) == (dec, sp)
        bad += not ok
        print(("ok  " if ok else "FAIL"), r["clip"], o["decision"], o["every_frame_speed_pct"], "|", o["evidence"])
    print(f"selftest {len(cases) - bad}/{len(cases)}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        sys.exit(selftest())
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inventory"); ap.add_argument("--timeline-fps", type=float, default=24000 / 1001)
    ap.add_argument("--out", default="ae/framerates.csv")
    a = ap.parse_args()
    run(a.inventory, a.timeline_fps, a.out)
