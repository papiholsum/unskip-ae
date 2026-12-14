"""Find the time offset between two recordings of the same moment by audio cross-correlation.

    python sync_offset.py <reference_media> <other_media> [--seconds 120] [--max-offset 30] [--ref-track 0] [--other-track 0]
                                                  (run with the unskip-ae venv python: needs numpy)
Prints offset_s: the other file's content is DELAYED by offset_s relative to the reference (positive = the same sound
happens offset_s later in the other file; to line up, slide the other clip earlier by offset_s), plus a confidence
(peak vs runner-up; above ~3 is solid, below ~1.5 means no reliable match).  Uses onset envelopes, so different mics
of the same room still match.  Use it to verify multicam groups, Insta360 MP4 vs its _backup.wav, or lav vs camera.
"""
import argparse, os, subprocess, sys, tempfile, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common
import numpy as np

SR = 8000


def load(path, track, seconds, tmp):
    out = os.path.join(tmp, f"{abs(hash(path)) % 10**8}.wav")
    subprocess.run([_common.ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-i", path, "-map", f"0:a:{track}",
                    "-t", str(seconds), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", out], check=True)
    with wave.open(out) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def envelope(x, hop=80):
    n = len(x) // hop
    e = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-9)
    e = np.log(e); d = np.diff(e, prepend=e[0]); d[d < 0] = 0
    return (d - d.mean()) / (d.std() + 1e-9), SR / hop


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference"); ap.add_argument("other"); ap.add_argument("--seconds", type=float, default=120)
    ap.add_argument("--max-offset", type=float, default=30); ap.add_argument("--ref-track", type=int, default=0); ap.add_argument("--other-track", type=int, default=0)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="aesync_") as td:
        x = load(a.reference, a.ref_track, a.seconds, td); y = load(a.other, a.other_track, a.seconds, td)
    ex, rate = envelope(x); ey, _ = envelope(y)
    n = 1
    while n < len(ex) + len(ey):
        n *= 2
    cc = np.fft.irfft(np.fft.rfft(ey, n) * np.conj(np.fft.rfft(ex, n)), n)
    lags = np.concatenate([np.arange(0, len(ey)), np.arange(-len(ex) + 1, 0)])
    vals = np.concatenate([cc[: len(ey)], cc[n - len(ex) + 1:]])
    ok = np.abs(lags) <= a.max_offset * rate
    lags, vals = lags[ok], vals[ok]
    i = int(np.argmax(vals)); best = vals[i]
    mask = np.abs(lags - lags[i]) > 0.5 * rate
    runner = vals[mask].max() if mask.any() else 0.0
    conf = best / max(runner, 1e-9)
    # resolution: one envelope hop = 10 ms (80 samples at 8 kHz), finer than one frame at 59.94 (16.7 ms)
    off = lags[i] / rate
    print(f"offset_s={off:+.3f}  confidence={conf:.2f}  ({'solid' if conf >= 3 else 'weak' if conf >= 1.5 else 'no reliable match'})")
    print(f"meaning: the same sound happens {abs(off):.3f} s {'later' if off >= 0 else 'earlier'} in {os.path.basename(a.other)} than in {os.path.basename(a.reference)}")


if __name__ == "__main__":
    main()
