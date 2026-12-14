"""Shared helpers for unskip-ae scripts (stdlib only, so system python3 can import it).

Scripts add their own folder to sys.path before importing this, which keeps them working under `python -I`.
"""
import os, re, shutil, subprocess, json

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.environ.get("UNSKIP_AE_HOME", os.path.expanduser("~/.cache/unskip-ae"))
LIBRARY = os.environ.get("UNSKIP_AE_LIBRARY") or os.path.join(SKILL, "references", "reference-library")  # env override = testing
ASSETS = os.path.join(SKILL, "assets")
FONT = os.environ.get("FONT", "/System/Library/Fonts/Menlo.ttc")
MEDIA_EXT = {"mxf", "mp4", "mov", "wav", "mts", "m2ts", "mp3", "m4a", "aif", "aiff", "crm", "braw", "r3d", "avi", "mkv"}
UNSUPPORTED_STILLS = {"dng"}          # Premiere rejects DNG (verified 2026-11-04); convert with sips if wanted


def ffmpeg():
    p = os.environ.get("FFMPEG")
    if p and os.path.exists(p):
        return p
    for c in ("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", shutil.which("ffmpeg")):
        if c and os.path.exists(c):
            return c
    raise SystemExit("ffmpeg not found; run scripts/setup.sh --check")


def ffprobe():
    p = os.environ.get("FFPROBE")
    if p and os.path.exists(p):
        return p
    c = os.path.join(os.path.dirname(ffmpeg()), "ffprobe")
    return c if os.path.exists(c) else (shutil.which("ffprobe") or "ffprobe")


def probe(path):
    """ffprobe as JSON (streams + format)."""
    r = subprocess.run([ffprobe(), "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        return {}


def fps_of(rate):
    try:
        n, d = rate.split("/")
        return float(n) / float(d) if float(d) else 0.0
    except Exception:
        return 0.0


def mmss(t):
    m = int(t // 60)
    return f"{m:02d}:{t - 60 * m:05.2f}"


def hms(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t - 3600 * h - 60 * m
    return f"{h:02d}:{m:02d}:{s:06.3f}"


# ---------- SMPTE timecode (NDF and drop-frame at 29.97 / 59.94) ----------
def _nominal(fps):
    return int(round(fps))


def tc_to_frames(tc, fps):
    """'HH:MM:SS:FF' (NDF) or 'HH:MM:SS;FF' (DF) -> frame count since 00:00:00:00."""
    m = re.match(r"^(\d+):(\d+):(\d+)([:;.,])(\d+)$", (tc or "").strip())
    if not m:
        return None
    h, mi, s, sep, f = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), int(m.group(5))
    nom = _nominal(fps)
    frames = ((h * 60 + mi) * 60 + s) * nom + f
    if sep in ";," and nom in (30, 60):
        drop = 2 if nom == 30 else 4
        total_min = h * 60 + mi
        frames -= drop * (total_min - total_min // 10)
    return frames


def frames_to_tc(frames, fps, drop=None):
    nom = _nominal(fps)
    if drop is None:
        drop = abs(fps - nom) > 0.01 and nom in (30, 60)
    if drop:
        d = 2 if nom == 30 else 4
        per10 = nom * 60 * 10 - d * 9
        per1 = nom * 60 - d
        tens, rem = divmod(frames, per10)
        frames += d * 9 * tens + (d * ((rem - d) // per1) if rem > d else 0)
    f = frames % nom; s = (frames // nom) % 60; m = (frames // (nom * 60)) % 60; h = frames // (nom * 3600)
    return f"{h:02d}:{m:02d}:{s:02d}{';' if drop else ':'}{f:02d}"


def tc_add_seconds(tc, seconds, fps):
    base = tc_to_frames(tc, fps)
    if base is None:
        return ""
    drop = ";" in tc or "," in tc
    return frames_to_tc(base + int(round(seconds * fps)), fps, drop)


def canon_gamma(media_path):
    """Read the custom-picture name (e.g. 'Canon Log 2') from a Canon .CPF sidecar next to the clip (MXF or MP4).
    The CPF is (tag, value) byte pairs; the value bytes (odd offsets) spell the picture-profile name."""
    stem, _ = os.path.splitext(media_path)
    for ext in (".CPF", ".cpf"):
        p = stem + ext
        if os.path.exists(p):
            try:
                b = open(p, "rb").read()
            except OSError:
                return ""
            # tags 0x60-0x6F hold the picture-setting name, one character per (tag, value) pair (PROJECT-E, R1 + C80 MP4)
            pairs = [(b[i], b[i + 1]) for i in range(0, min(len(b), 0x200) - 1, 2)]
            name = "".join(chr(v) for t, v in pairs if 0x60 <= t <= 0x6F and 32 <= v < 127).strip()
            if name:
                return name
            s = bytes(b[1::2]).decode("latin-1")
            hits = re.findall(r"[ -~]{5,}", s)
            for h in hits:
                if any(k in h for k in ("Log", "709", "2020", "PQ", "HLG", "Canon", "BT", "Wide")):
                    return h.strip()
            return ""
    return ""


def sony_xml(media_path):
    """Sony non-real-time metadata sidecar (<stem>M01.XML beside the clip): capture/format rates and the log curve.
    Returns {} when there is none. S&Q / slow motion shows captureFps != formatFps (PROJECT-E FX3: 59.94p/59.94p = real time)."""
    stem, _ = os.path.splitext(media_path)
    for p in (stem + "M01.XML", stem + "M01.xml"):
        if os.path.exists(p):
            try:
                t = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                return {}
            g = lambda rx: (re.search(rx, t) or [None, ""])[1]
            return {"capture_fps": g(r'captureFps="([^"]+)"'), "format_fps": g(r'formatFps="([^"]+)"'),
                    "gamma": g(r'name="CaptureGammaEquation" value="([^"]+)"'),
                    "primaries": g(r'name="CaptureColorPrimaries" value="([^"]+)"')}
    return {}


def clip_time_from_name(name):
    """Best-effort record time from common camera file names (camera clock, NOT necessarily local time).
    Canon  C_0001C001A261003_1859184Q_CANON -> 2026-10-03 18:59:18
    DJI    DJI_20261005130202_0145_D        -> 2026-10-05 13:02:02
    Insta  VID_20261003_203736_001          -> 2026-10-03 20:37:36"""
    m = re.search(r"\d{4}C\d{3}[A-Z](\d{2})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})", name)
    if m:
        y, mo, d, h, mi, s = m.groups(); return f"20{y}-{mo}-{d} {h}:{mi}:{s}"
    m = re.search(r"DJI_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})", name)
    if m:
        y, mo, d, h, mi, s = m.groups(); return f"{y}-{mo}-{d} {h}:{mi}:{s}"
    m = re.search(r"(?:VID|IMG|LRV)_(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})", name)
    if m:
        y, mo, d, h, mi, s = m.groups(); return f"{y}-{mo}-{d} {h}:{mi}:{s}"
    return ""


def source_parts(path, source_root):
    """01_SOURCE/<day>/<camera>/<card>/... -> (day, camera, card). Falls back gracefully."""
    rel = os.path.relpath(path, source_root).split(os.sep)
    day = rel[0] if len(rel) > 1 else ""
    cam = rel[1] if len(rel) > 2 else ""
    card = rel[2] if len(rel) > 3 else (os.path.basename(os.path.dirname(path)))
    return day, cam, card
