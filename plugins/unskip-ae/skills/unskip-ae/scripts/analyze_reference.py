"""Analyze a prepped edit (see prep_reference.sh + transcribe.sh).

    python analyze_reference.py <workdir> [<workdir> ...]        # run with the unskip-ae venv python

Writes into each workdir: shots.csv (automatic cut list), thumbs/ + sheets/sheet_XX.jpg (one mid-shot frame per shot,
labelled), loudness.csv (per-second EBU R128 momentary max / short-term mean), transcript.txt (whisper segments with
shot ranges), energy_chart.png, summary.txt.  Cut detection is adaptive (s>=0.42, or s>=0.14 and >=3x the local
baseline+0.02): good on hard cuts, can MERGE dissolves and SPLIT flashes/whips, so agents must check the sheets.
The cut-to-hit test compares against a lag-swept chance baseline; ~1.0x means no measurable beat-locking.
Ported unchanged in method from the 2026-11-04 reference study.
"""
import sys, os, re, json, math, subprocess, statistics, random, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = _common.FONT
FFMPEG = _common.ffmpeg()
def font(sz): return ImageFont.truetype(FONT, sz)
def tc(t):
    m = int(t // 60); s = t - 60*m
    return f"{m:02d}:{s:05.2f}"

def load_info(d):
    info = {}
    for line in open(os.path.join(d, "info.txt")):
        if "=" in line:
            k, v = line.strip().split("=", 1); info[k] = v
    num, den = info["r_frame_rate"].split("/")
    info["fps"] = float(num) / float(den)
    info["duration"] = float(info["duration"])
    info["width"], info["height"] = int(info["width"]), int(info["height"])
    return info

def load_scores(d):
    frames = []; cur = None
    for line in open(os.path.join(d, "scores.txt")):
        m = re.match(r"frame:(\d+)\s+pts:\S+\s+pts_time:([\d.]+)", line)
        if m: cur = [int(m.group(1)), float(m.group(2)), 0.0]; frames.append(cur); continue
        m = re.match(r"lavfi\.scene_score=([\d.]+)", line)
        if m and cur is not None: cur[2] = float(m.group(1))
    return frames

def detect_cuts(frames, fps):
    s = np.array([f[2] for f in frames]); n = len(s); cuts = []
    W = 12
    for i in range(1, n):
        lo, hi = max(1, i - W), min(n, i + W + 1)
        neigh = np.concatenate([s[lo:max(lo, i-1)], s[min(hi, i+2):hi]])
        base = float(np.mean(neigh)) if len(neigh) else 0.0
        if s[i] >= 0.42 or (s[i] >= 0.14 and s[i] >= 3.0 * base + 0.02):
            if cuts and i - cuts[-1] < 2:   # collapse adjacent-frame double triggers
                if s[i] > s[cuts[-1]]: cuts[-1] = i
                continue
            cuts.append(i)
    return cuts

def build_shots(frames, cuts, duration):
    starts = [0] + cuts; shots = []
    for k, st in enumerate(starts):
        t0 = frames[st][1]
        t1 = frames[starts[k+1]][1] if k + 1 < len(starts) else duration
        shots.append({"idx": k+1, "start": t0, "end": t1, "dur": t1 - t0, "start_frame": frames[st][0]})
    return shots

def extract_thumb(args):
    proxy, t, out, bar = args
    if os.path.exists(out): return
    subprocess.run([FFMPEG, "-nostdin", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", proxy, "-frames:v", "1",
                    "-vf", f"crop=iw:ih-{bar}:0:0,scale=384:-2", "-q:v", "3", out], check=False)

def make_sheets(d, slug, shots):
    tdir = os.path.join(d, "thumbs"); os.makedirs(tdir, exist_ok=True)
    proxy = os.path.join(d, "proxy.mp4")
    jobs = [(proxy, sh["start"] + sh["dur"]/2, os.path.join(tdir, f"s{sh['idx']:04d}.jpg"), 28) for sh in shots]
    with ThreadPoolExecutor(8) as ex: list(ex.map(extract_thumb, jobs))
    sample = Image.open(jobs[0][2]); tw, th = sample.size
    lab, pad, cols, head = 22, 6, 4, 34
    rows = max(3, int((1500 - head) // (th + lab + pad)))
    per = rows * cols; sdir = os.path.join(d, "sheets"); os.makedirs(sdir, exist_ok=True)
    for f in os.listdir(sdir): os.remove(os.path.join(sdir, f))
    nsheets = math.ceil(len(shots) / per); f13, f15 = font(13), font(15)
    for si in range(nsheets):
        chunk = shots[si*per:(si+1)*per]
        W = cols*tw + (cols+1)*pad; H = head + rows*(th+lab+pad) + pad
        img = Image.new("RGB", (W, H), (28, 28, 28)); dr = ImageDraw.Draw(img)
        dr.text((pad, 8), f"{slug}  ·  sheet {si+1}/{nsheets}  ·  shots {chunk[0]['idx']}–{chunk[-1]['idx']} of {len(shots)}  ·  label = #shot  start  duration", font=f15, fill=(230,230,230))
        for k, sh in enumerate(chunk):
            r, c = divmod(k, cols); x = pad + c*(tw+pad); y = head + r*(th+lab+pad)
            try: img.paste(Image.open(os.path.join(tdir, f"s{sh['idx']:04d}.jpg")).resize((tw, th)), (x, y))
            except Exception: dr.rectangle([x, y, x+tw, y+th], outline=(200,0,0))
            col = (255, 210, 90) if sh["dur"] < 0.5 else (230, 230, 230)
            dr.text((x+2, y+th+3), f"#{sh['idx']:03d}  {tc(sh['start'])}  {sh['dur']:.2f}s", font=f13, fill=col)
        img.save(os.path.join(sdir, f"sheet_{si+1:02d}.jpg"), quality=86)
    return nsheets

def load_loudness(d, duration):
    M = {}; Sx = {}
    for line in open(os.path.join(d, "ebur128.log"), errors="ignore"):
        m = re.search(r"t:\s*([\d.]+)\s+TARGET.*?M:\s*(-?[\d.inf]+)\s+S:\s*(-?[\d.inf]+)", line)
        if m:
            t = float(m.group(1)); sec = int(t)
            try: M.setdefault(sec, []).append(float(m.group(2))); Sx.setdefault(sec, []).append(float(m.group(3)))
            except ValueError: pass
    secs = list(range(int(math.ceil(duration))))
    mom = [max(-60.0, max(M.get(k, [-60.0]))) for k in secs]
    st = [max(-60.0, statistics.mean(Sx.get(k, [-60.0]))) for k in secs]
    il = re.findall(r"I:\s*(-?[\d.]+) LUFS", open(os.path.join(d, "ebur128.log"), errors="ignore").read())
    lra = re.findall(r"LRA:\s*([\d.]+) LU", open(os.path.join(d, "ebur128.log"), errors="ignore").read())
    return secs, mom, st, (float(il[-1]) if il else None), (float(lra[-1]) if lra else None)

def onset_analysis(d, shots, fps):
    w = wave.open(os.path.join(d, "audio16k.wav")); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    hop, nfft = 160, 1024; nfr = 1 + (len(x) - nfft) // hop; win = np.hanning(nfft).astype(np.float32)
    lo_b, hi_b = int(35*nfft/sr), int(190*nfft/sr) + 1
    full = np.zeros(nfr, np.float32); low = np.zeros(nfr, np.float32); prev = None
    for i0 in range(0, nfr, 4096):
        idx = np.arange(i0, min(nfr, i0+4096))[:, None]*hop + np.arange(nfft)[None, :]
        mag = np.log1p(20*np.abs(np.fft.rfft(x[idx]*win, axis=1)))
        mf = np.vstack([(prev if prev is not None else mag[0])[None, :], mag]); dif = np.maximum(mf[1:] - mf[:-1], 0)
        full[i0:i0+len(mag)] = dif.sum(axis=1); low[i0:i0+len(mag)] = dif[:, lo_b:hi_b].sum(axis=1); prev = mag[-1]
    def peaks(e, k_std, min_gap_s):
        e = np.maximum(e - np.convolve(e, np.ones(50)/50, mode="same"), 0)
        thr = np.convolve(e, np.ones(200)/200, mode="same") + k_std*np.std(e)
        cand = [i for i in range(3, len(e)-3) if e[i] >= thr[i] and e[i] == e[i-3:i+4].max()]
        out = []; gap = int(min_gap_s*sr/hop)
        for i in cand:
            if out and i - out[-1] < gap:
                if e[i] > e[out[-1]]: out[-1] = i
            else: out.append(i)
        return (np.array(out)*hop + nfft/2)/sr, e
    pk_low, env_low = peaks(low, 1.5, 0.12)
    pk_full, _ = peaks(full, 2.0, 0.12)
    def tempo(e):
        e = e[: int(240*sr/hop)]; e = e - e.mean(); ac = np.correlate(e, e, mode="full")[len(e)-1:]
        lags = np.arange(len(ac))*hop/sr; ok = (lags >= 60/180) & (lags <= 60/70)
        return round(60.0/lags[ok][np.argmax(ac[ok])], 1) if ok.any() else None
    bpm = tempo(env_low)
    cut_t = np.array([sh["start"] for sh in shots[1:]]); dur = len(x)/sr; rng = np.random.default_rng(7)
    segs = []
    tp = os.path.join(d, "transcript.json")
    if os.path.exists(tp):
        for sg in json.load(open(tp, errors="ignore")).get("transcription", []):
            if sg["text"].strip(): segs.append((sg["offsets"]["from"]/1000.0 - 0.25, sg["offsets"]["to"]/1000.0 + 0.25))
    in_speech = np.array([any(a0 <= t <= b0 for a0, b0 in segs) for t in cut_t]) if len(cut_t) else np.array([])
    def frac(times, pt, tol):
        if len(times) == 0 or len(pt) == 0: return 0.0
        j = np.searchsorted(pt, times); dist = np.full(len(times), 9.9)
        for k in (j-1, j):
            k2 = np.clip(k, 0, len(pt)-1); dist = np.minimum(dist, np.abs(pt[k2]-times))
        return float((dist <= tol).mean())
    out = {}; tol = 0.5/fps + 0.002
    for name, pt in (("low-freq", pk_low), ("strong", pk_full)):
        for subset, mask in (("all cuts", np.ones(len(cut_t), bool)), ("music-only cuts", ~in_speech if len(in_speech) else np.ones(len(cut_t), bool))):
            ct = cut_t[mask]
            if len(ct) < 12: out[f"{name}/{subset}"] = f"n={len(ct)} too few"; continue
            best = None
            for lag in np.arange(-0.15, 0.1501, 0.01):
                real = frac(ct + lag, pt, tol)
                if best is None or real > best[1]: best = (lag, real)
            lags = np.arange(-0.15, 0.1501, 0.01)
            chance = float(np.mean([max(frac(r + lg, pt, tol) for lg in lags) for r in (np.sort(rng.uniform(0, dur, len(ct))) for _ in range(150))]))
            out[f"{name}/{subset}"] = f"n={len(ct)} best lag {best[0]*1000:+.0f}ms: {best[1]*100:.0f}% on-hit (±½ frame) vs chance {chance*100:.0f}% → {best[1]/max(chance,1e-6):.1f}×"
    return bpm, out, (len(pk_low), len(pk_full))

def load_transcript(d, shots):
    p = os.path.join(d, "transcript.json")
    if not os.path.exists(p): return []
    j = json.load(open(p, errors="ignore")); segs = []
    for s in j.get("transcription", []):
        a, b = s["offsets"]["from"]/1000.0, s["offsets"]["to"]/1000.0; txt = s["text"].strip()
        if not txt: continue
        sh = [x["idx"] for x in shots if x["end"] > a and x["start"] < b]
        segs.append((a, b, txt, (sh[0], sh[-1]) if sh else (None, None)))
    with open(os.path.join(d, "transcript.txt"), "w") as f:
        for a, b, txt, (s0, s1) in segs: f.write(f"[{tc(a)} – {tc(b)}] (shots {s0}–{s1}) {txt}\n")
    return segs

def chart(d, slug, shots, secs, mom, st, segs, duration):
    W, H, L, R = 1560, 560, 60, 20; pw = W - L - R; img = Image.new("RGB", (W, H), (22, 22, 22)); dr = ImageDraw.Draw(img)
    X = lambda t: L + pw * t / duration; f12 = font(12)
    dr.text((L, 6), f"{slug}  ·  loudness (white=short-term LUFS, grey=momentary)  ·  speech (blue band)  ·  cuts (ticks)  ·  shots per 5s (bars)", font=f12, fill=(220,220,220))
    top, bot = 30, 300
    Y = lambda v: bot - (bot - top) * (max(-50, min(-5, v)) + 50) / 45
    for db in (-10, -20, -30, -40):
        dr.line([L, Y(db), W-R, Y(db)], fill=(55,55,55)); dr.text((6, Y(db)-7), f"{db}", font=f12, fill=(140,140,140))
    dr.line([(X(t+0.5), Y(v)) for t, v in zip(secs, mom)], fill=(110,110,110), width=1)
    dr.line([(X(t+0.5), Y(v)) for t, v in zip(secs, st)], fill=(245,245,245), width=2)
    sy0, sy1 = 315, 345
    dr.text((6, sy0+8), "speech", font=f12, fill=(140,140,140))
    for a, b, txt, _ in segs: dr.rectangle([X(a), sy0, max(X(a)+1, X(b)), sy1], fill=(70,140,230))
    cy0, cy1 = 360, 385
    dr.text((6, cy0+6), "cuts", font=f12, fill=(140,140,140))
    for sh in shots[1:]: dr.line([X(sh["start"]), cy0, X(sh["start"]), cy1], fill=(240,190,70))
    by0, by1 = 400, 520; dr.text((6, by0), "shots/5s", font=f12, fill=(140,140,140))
    bins = [0]*int(math.ceil(duration/5))
    for sh in shots: bins[min(len(bins)-1, int(sh["start"]//5))] += 1
    mx = max(8, max(bins))
    for k, c in enumerate(bins):
        dr.rectangle([X(k*5)+1, by1 - (by1-by0)*c/mx, X(min(duration, (k+1)*5))-1, by1], fill=(90,180,120))
    dr.text((W-R-90, by0), f"max {mx}", font=f12, fill=(140,140,140))
    step = 10 if duration <= 130 else (20 if duration <= 260 else 30)
    for t in range(0, int(duration)+1, step):
        dr.line([X(t), bot, X(t), by1+4], fill=(48,48,48)); dr.text((X(t)-14, by1+10), tc(t)[:5], font=f12, fill=(170,170,170))
    img.save(os.path.join(d, "energy_chart.png"))

def main(d):
    d = os.path.abspath(d.rstrip("/")); slug = os.path.basename(d); info = load_info(d); fps, duration = info["fps"], info["duration"]
    frames = load_scores(d); cuts = detect_cuts(frames, fps); shots = build_shots(frames, cuts, duration)
    with open(os.path.join(d, "shots.csv"), "w") as f:
        f.write("shot,start_tc,start_s,end_s,dur_s\n")
        for sh in shots: f.write(f"{sh['idx']},{tc(sh['start'])},{sh['start']:.3f},{sh['end']:.3f},{sh['dur']:.3f}\n")
    nsheets = make_sheets(d, slug, shots)
    secs, mom, st, I, LRA = load_loudness(d, duration)
    with open(os.path.join(d, "loudness.csv"), "w") as f:
        f.write(f"# integrated_lufs={I} lra_lu={LRA}\nsec,momentary_max,short_term_mean\n")
        for s_, m_, t_ in zip(secs, mom, st): f.write(f"{s_},{m_:.2f},{t_:.2f}\n")
    segs = load_transcript(d, shots)
    bpm, align, npk = onset_analysis(d, shots, fps)
    chart(d, slug, shots, secs, mom, st, segs, duration)
    durs = [sh["dur"] for sh in shots]; q = np.percentile(durs, [10, 25, 50, 75, 90])
    fifths = []
    for k in range(5):
        a, b = duration*k/5, duration*(k+1)/5; ss = [sh for sh in shots if a <= sh["start"] < b]
        fifths.append(f"{tc(a)}–{tc(b)}: {len(ss)} shots, ASL {((b-a)/max(1,len(ss))):.2f}s")
    speech = sum(b - a for a, b, _, _ in segs)
    bins = [0]*int(math.ceil(duration/10))
    for sh in shots: bins[min(len(bins)-1, int(sh["start"]//10))] += 1
    with open(os.path.join(d, "summary.txt"), "w") as f:
        f.write(f"slug: {slug}\nresolution: {info['width']}x{info['height']} ({info['width']/info['height']:.2f}:1)  fps: {fps:.3f}  runtime: {tc(duration)} ({duration:.1f}s)\n")
        f.write(f"shots detected: {len(shots)}  ASL: {duration/len(shots):.2f}s  median: {q[2]:.2f}s  p10/p25/p75/p90: {q[0]:.2f}/{q[1]:.2f}/{q[3]:.2f}/{q[4]:.2f}s\n")
        f.write(f"shot length buckets: <0.5s {sum(x<0.5 for x in durs)} | 0.5–1s {sum(0.5<=x<1 for x in durs)} | 1–2s {sum(1<=x<2 for x in durs)} | 2–4s {sum(2<=x<4 for x in durs)} | 4–8s {sum(4<=x<8 for x in durs)} | ≥8s {sum(x>=8 for x in durs)}\n")
        f.write("pace by fifths of runtime: " + " || ".join(fifths) + "\n")
        f.write("shots per 10s window: " + " ".join(str(b) for b in bins) + "\n")
        f.write(f"loudness: integrated {I} LUFS, LRA {LRA} LU; short-term max {max(st):.1f}, min (non-silent) {min(v for v in st if v > -59):.1f}\n")
        f.write(f"speech coverage (whisper segments): {speech:.0f}s = {100*speech/duration:.0f}% of runtime, {len(segs)} segments\n")
        f.write(f"estimated tempo from low-freq hits (first 4 min; may read half/double): {bpm} BPM; low-freq hits: {npk[0]}, strong full-band hits: {npk[1]}\n")
        f.write("cut-to-hit alignment (lag sweep; ≥2× chance suggests deliberate beat cutting): " + " | ".join(f"{k}: {v}" for k, v in align.items()) + "\n")
        f.write(f"contact sheets: {nsheets}  (sheets/sheet_XX.jpg), proxy: proxy.mp4 (timecode bar burned at bottom)\n")
    print(open(os.path.join(d, "summary.txt")).read())

if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    for d in sys.argv[1:]: main(d)
