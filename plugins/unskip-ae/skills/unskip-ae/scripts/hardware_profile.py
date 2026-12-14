#!/usr/bin/env python3
"""Hardware profile for unskip-ae (tools.md §0). Stdlib only. Shared with unskip-ae-pro (same code; keep them in step).

    python3 -I hardware_profile.py detect --work DIR [--footage PATH ...] [--out DIR/hardware_profile.json]
    python3 -I hardware_profile.py check  --profile DIR/hardware_profile.json   # re-check mid-run; exit 3 = stop writing
    python3 -I hardware_profile.py bench  --profile ... --audio FILE             # time whisper on 60 s, step the model down if slow
    python3 -I hardware_profile.py nice                                          # this machine's nice value (0 = none); env.sh uses it
    python3 -I hardware_profile.py selftest

detect: model, chip (M1-M5 base/Pro/Max/Ultra or Intel/AMD), performance/efficiency cores, GPU cores, RAM, laptop and power,
free disk, network vs local footage -> hardware_profile.json with the settings to use. Sizing rules (tools.md §0):
leave 2 cores and 25 % RAM free (physical cores on Intel, not hyperthreads); laptops must be on power and run ~30 % fewer jobs;
network footage <= 4 parallel reads; stop writing below 50 GB free; MODEL_LIMITS caps named machines (env.sh applies their nice). Other scripts import live_limits() to scale back during long runs instead of crashing.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, time

KEEP_CORES, KEEP_RAM, LAPTOP_FACTOR, NET_READS, MIN_FREE_GB = 2, 0.25, 0.7, 4, 50
GB_PER_JOB = {"probe": 0.3, "decode": 2.0, "measure": 3.0}        # rough per-process RAM for each kind of job
# Per-model limits, keyed by `sysctl hw.model`. MacPro7,1 (2019 Intel Mac Pro): a WindowServer watchdog panic under heavy
# parallel load (editor, 2026-12-11), so at most 20 parallel jobs, all at low priority.
MODEL_LIMITS = {"MacPro7,1": {"max_jobs": 20, "nice": 10}}
NET_FS = {"smbfs", "nfs", "afpfs", "webdav", "cifs", "fuse.sshfs", "sshfs", "nfs4", "9p", "davfs"}


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def sysctl(name):
    return sh("sysctl", "-n", name).strip()


def avail_ram_gb():
    if sys.platform == "darwin":
        out = sh("vm_stat"); page = int((re.search(r"page size of (\d+)", out) or [0, 16384])[1])
        pages = sum(int(m) for k, m in re.findall(r"Pages (free|inactive|speculative|purgeable):\s+(\d+)", out))
        return pages * page / 1e9
    try:
        mi = dict(l.split(":", 1) for l in open("/proc/meminfo"))
        return int(mi["MemAvailable"].split()[0]) / 1e6
    except (OSError, KeyError):
        return None


def power_state():
    """(laptop, on_power, battery_pct)."""
    if sys.platform == "darwin":
        out = sh("pmset", "-g", "batt")
        laptop = "InternalBattery" in out
        pct = re.search(r"(\d+)%", out)
        return laptop, ("AC Power" in out) or not laptop, int(pct[1]) if pct else None
    bats = [d for d in os.listdir("/sys/class/power_supply")] if os.path.isdir("/sys/class/power_supply") else []
    laptop = any(d.startswith("BAT") for d in bats)
    online = any(open(f"/sys/class/power_supply/{d}/online").read().strip() == "1"
                 for d in bats if os.path.exists(f"/sys/class/power_supply/{d}/online"))
    return laptop, online or not laptop, None


def fs_type(path):
    """Filesystem type of the mount holding path (macOS / Linux)."""
    p = os.path.realpath(path)
    mounts = []
    for line in sh("mount").splitlines():
        m = re.match(r"^(.*?) on (.*?) (?:\((\w[\w.]*)|type (\S+))", line)
        if m:
            mounts.append((m[2], m[3] or m[4]))
    best = max((mp for mp in mounts if p == mp[0] or p.startswith(mp[0].rstrip("/") + "/")), key=lambda x: len(x[0]), default=None)
    return best[1] if best else "unknown"


def detect(work, footage):
    s = {"detected_at": time.strftime("%Y-%m-%d %H:%M:%S"), "os": platform.platform(), "machine": platform.machine()}
    if sys.platform == "darwin":
        brand = sysctl("machdep.cpu.brand_string"); s["model"] = sysctl("hw.model")
        s["model_name"] = (re.search(r"Model Name: (.*)", sh("system_profiler", "SPHardwareDataType")) or [None, ""])[1].strip()
        s["cores_total"] = int(sysctl("hw.ncpu") or os.cpu_count())
        p, e = sysctl("hw.perflevel0.physicalcpu"), sysctl("hw.perflevel1.physicalcpu")
        s["cores_performance"], s["cores_efficiency"] = (int(p), int(e or 0)) if p else (int(sysctl("hw.physicalcpu") or 0), 0)
        s["ram_gb"] = round(int(sysctl("hw.memsize")) / 2**30)
        g = re.search(r"Total Number of Cores: (\d+)", sh("system_profiler", "SPDisplaysDataType"))
        s["gpu_cores"] = int(g[1]) if g else None
    else:
        brand = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor()) \
            if os.path.exists("/proc/cpuinfo") else platform.processor()
        s.update(model=platform.node(), model_name="", cores_total=os.cpu_count(), cores_performance=os.cpu_count(),
                 cores_efficiency=0, gpu_cores=None,
                 ram_gb=round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30))
    s["cpu"] = brand
    m = re.search(r"Apple (M\d+)(?: (Pro|Max|Ultra))?", brand)
    s["chip_family"] = m[1] if m else ("Intel" if "Intel" in brand else "AMD" if "AMD" in brand else brand or "unknown")
    s["chip_tier"] = (m[2] or "base") if m else None
    s["apple_silicon"] = bool(m)
    s["laptop"], s["on_power"], s["battery_pct"] = power_state()
    os.makedirs(work, exist_ok=True)
    s["work_dir"] = os.path.abspath(work); s["free_disk_gb"] = round(shutil.disk_usage(work).free / 1e9, 1)
    s["footage"] = [{"path": f, "fs": fs_type(f), "network": fs_type(f) in NET_FS,
                     "free_gb": round(shutil.disk_usage(f).free / 1e9, 1) if os.path.exists(f) else None} for f in footage]
    s["videotoolbox"] = "videotoolbox" in sh(shutil.which("ffmpeg") or "ffmpeg", "-hide_banner", "-hwaccels")
    s["settings"] = recommend(s)
    return s


def whisper_choice(s):
    """Largest Whisper model that runs at a reasonable speed (target: <= 0.5x real time); `bench` can step it down."""
    ram, cores = s["ram_gb"], s["cores_performance"] or s["cores_total"]
    if s["apple_silicon"]:      # whisper.cpp uses Metal on the GPU
        model = "large-v3-turbo" if ram >= 16 else "small"
        return {"backend": "whisper.cpp (Metal)", "model": model, "parallel": 2 if s["chip_tier"] in ("Max", "Ultra") else 1}
    if cores >= 8 and ram >= 16:
        model = "large-v3-turbo"
    elif cores >= 4 and ram >= 8:
        model = "small"
    else:
        model = "base"
    return {"backend": "whisper.cpp (CPU)", "model": model, "parallel": 1}


def usable_cores(s):
    """Cores to size jobs by. Intel/AMD: physical cores, because cores_total (hw.ncpu) counts hyperthreads there."""
    return s["cores_total"] if s["apple_silicon"] else (s["cores_performance"] or s["cores_total"])


def recommend(s):
    cores = usable_cores(s); warn = []; lim = MODEL_LIMITS.get(s.get("model"), {})
    def jobs(kind):
        n = min(max(1, cores - KEEP_CORES), max(1, int(s["ram_gb"] * (1 - KEEP_RAM) / GB_PER_JOB[kind])))
        if s["laptop"]:
            n = max(1, int(n * LAPTOP_FACTOR))
        return min(n, lim.get("max_jobs", n))
    st = {k + "_jobs": jobs(k) for k in GB_PER_JOB}
    st["nice"] = lim.get("nice", 0)
    if lim:
        warn.append(f"{s['model']}: at most {lim['max_jobs']} parallel jobs, at nice {st['nice']} (this model crashed under heavy parallel load)")
    if any(f["network"] for f in s["footage"]):
        st["read_jobs"] = min(st["probe_jobs"], NET_READS); warn.append(f"network footage: at most {NET_READS} parallel reads")
    else:
        st["read_jobs"] = st["probe_jobs"]
    if s["apple_silicon"]:
        st["accel"] = {"video_decode": "videotoolbox" if s["videotoolbox"] else "cpu (ffmpeg lacks videotoolbox)",
                       "torch": "mps, cpu fallback", "whisper": "metal"}
    else:
        st["accel"] = {"video_decode": "cpu", "torch": "cpu", "whisper": "cpu"}
        warn.append("Intel/AMD: CPU only, no hardware decoding")
    st["whisper"] = whisper_choice(s)
    st["heavy_jobs_allowed"] = not (s["laptop"] and not s["on_power"])
    if not st["heavy_jobs_allowed"]:
        warn.append("laptop on battery: plug in before transcription, measurement or bulk decoding")
    st["stop_writing"] = s["free_disk_gb"] < MIN_FREE_GB
    if st["stop_writing"]:
        warn.append(f"only {s['free_disk_gb']} GB free in the work folder: below {MIN_FREE_GB} GB, writing stops")
    st["warnings"] = warn
    return st


def live_limits(profile, kind="decode"):
    """Re-check during a long run. Returns (jobs, stop_writing, reasons). Scales back instead of crashing."""
    s = profile; st = s["settings"]; n = st.get(kind + "_jobs", st.get("decode_jobs", 1)); why = []
    laptop, on_power, _ = power_state()
    if laptop and not on_power:
        n = 1; why.append("on battery")
    ram = avail_ram_gb()
    if ram is not None and ram < s["ram_gb"] * KEEP_RAM:
        n = max(1, n // 2); why.append(f"free RAM {ram:.1f} GB < {KEEP_RAM:.0%}")
    load = os.getloadavg()[0]
    if load > usable_cores(s) - KEEP_CORES:
        n = max(1, n // 2); why.append(f"load {load:.1f}")
    free = shutil.disk_usage(s["work_dir"]).free / 1e9
    stop = free < MIN_FREE_GB
    if stop:
        why.append(f"free disk {free:.0f} GB < {MIN_FREE_GB} GB")
    return n, stop, why


def show(s):
    st = s["settings"]
    print(f"{s.get('model_name') or s['model']} ({s['model']}) · {s['cpu']} · {s['cores_performance']}P+{s['cores_efficiency']}E cores"
          f" · GPU {s['gpu_cores'] or '-'} cores · {s['ram_gb']} GB RAM")
    print(f"{'laptop' if s['laptop'] else 'desktop'}, {'on power' if s['on_power'] else 'ON BATTERY'}"
          f"{' (' + str(s['battery_pct']) + '%)' if s['battery_pct'] is not None else ''} · {s['free_disk_gb']} GB free in {s['work_dir']}")
    for f in s["footage"]:
        print(f"footage {f['path']}: {'NETWORK' if f['network'] else 'local'} ({f['fs']})")
    print(f"settings: probe {st['probe_jobs']} · read {st['read_jobs']} · decode {st['decode_jobs']} · measure {st['measure_jobs']} jobs"
          f"{' · nice ' + str(st['nice']) if st.get('nice') else ''}"
          f" · accel {st['accel']} · whisper {st['whisper']['model']} via {st['whisper']['backend']}")
    for w in st["warnings"]:
        print("WARNING", w)


def bench(a):
    s = json.load(open(a.profile)); w = shutil.which("whisper-cli")
    order = ["large-v3-turbo", "medium", "small", "base"]
    models = os.path.join(os.environ.get("UNSKIP_AE_HOME", os.path.expanduser("~/.cache/unskip-ae")), "models")
    if not w:
        print("whisper-cli missing: keeping the table choice"); return
    tmp = os.path.join(s["work_dir"], "bench60.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.audio, "-t", "60", "-ac", "1", "-ar", "16000", tmp], check=True)
    for m in order[order.index(s["settings"]["whisper"]["model"]):]:
        f = next((os.path.join(models, x) for x in os.listdir(models) if x.startswith(f"ggml-{m}")), None) if os.path.isdir(models) else None
        if not f:
            print(f"{m}: no model file, skipped"); continue
        t = time.time(); subprocess.run([w, "-m", f, "-f", tmp, "-np"], capture_output=True); rtf = (time.time() - t) / 60
        print(f"{m}: {rtf:.2f}x real time")
        if rtf <= 0.5:
            s["settings"]["whisper"].update(model=m, bench_rtf=round(rtf, 2)); break
    json.dump(s, open(a.profile, "w"), indent=1); os.remove(tmp)


def selftest():
    ok = True
    def check(name, cond, got=""):
        nonlocal ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name + f"  ({got})")
    base = dict(cores_total=10, cores_performance=8, cores_efficiency=2, ram_gb=64, laptop=False, on_power=True, apple_silicon=True,
                chip_tier="Max", free_disk_gb=500, footage=[], videotoolbox=True)
    r = recommend(base); check("desktop 10 cores: 8 decode jobs (2 cores kept)", r["decode_jobs"] == 8, r["decode_jobs"])
    r = recommend(dict(base, laptop=True)); check("laptop on power: ~30% fewer (8 -> 5)", r["decode_jobs"] == 5, r["decode_jobs"])
    r = recommend(dict(base, laptop=True, on_power=False)); check("laptop on battery: heavy jobs refused", not r["heavy_jobs_allowed"])
    r = recommend(dict(base, ram_gb=8)); check("8 GB RAM: decode jobs limited by RAM (6 GB usable / 2 GB)", r["decode_jobs"] == 3, r["decode_jobs"])
    r = recommend(dict(base, footage=[{"network": True}])); check("network footage: reads <= 4", r["read_jobs"] == 4, r["read_jobs"])
    r = recommend(dict(base, free_disk_gb=49)); check("49 GB free: stop writing", r["stop_writing"])
    r = recommend(dict(base, apple_silicon=False, chip_tier=None)); check("Intel: CPU only, no HW decode", r["accel"]["video_decode"] == "cpu")
    check("8 GB base M1: whisper small", recommend(dict(base, ram_gb=8, chip_tier="base"))["whisper"]["model"] == "small")
    check("4-core Intel 8 GB: whisper small", recommend(dict(base, apple_silicon=False, cores_performance=4, cores_total=4, ram_gb=8))["whisper"]["model"] == "small")
    intel = dict(base, apple_silicon=False, chip_tier=None, cores_total=56, cores_performance=28, cores_efficiency=0, ram_gb=192)
    r = recommend(intel); check("Intel 28 cores / 56 threads: 26 jobs (physical - 2), nice 0", (r["decode_jobs"], r["nice"]) == (26, 0), r["decode_jobs"])
    r = recommend(dict(intel, model="MacPro7,1", footage=[{"network": True}])); got = [r[k] for k in ("probe_jobs", "decode_jobs", "measure_jobs", "read_jobs", "nice")]
    check("MacPro7,1: 20 jobs, 4 network reads, nice 10", got == [20, 20, 20, 4, 10], got)
    r = recommend(dict(base, model="MacBookPro18,2")); check("Apple Silicon unchanged: 8 jobs, nice 0", (r["decode_jobs"], r["nice"]) == (8, 0), r["decode_jobs"])
    check("fs_type of / is known", fs_type("/") != "unknown", fs_type("/"))
    print("SELFTEST", "OK" if ok else "FAILED"); return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("detect"); p.add_argument("--work", required=True); p.add_argument("--footage", nargs="*", default=[]); p.add_argument("--out")
    p = sp.add_parser("check"); p.add_argument("--profile", required=True); p.add_argument("--kind", default="decode")
    p = sp.add_parser("bench"); p.add_argument("--profile", required=True); p.add_argument("--audio", required=True)
    sp.add_parser("selftest"); sp.add_parser("nice")
    a = ap.parse_args()
    if a.cmd == "nice":
        print(MODEL_LIMITS.get(sysctl("hw.model") if sys.platform == "darwin" else "", {}).get("nice", 0)); return
    if a.cmd == "selftest":
        sys.exit(0 if selftest() else 1)
    if a.cmd == "detect":
        s = detect(a.work, a.footage); out = a.out or os.path.join(a.work, "hardware_profile.json")
        json.dump(s, open(out, "w"), indent=1); show(s); print("->", out)
    elif a.cmd == "check":
        n, stop, why = live_limits(json.load(open(a.profile)), a.kind)
        print(json.dumps({"jobs": n, "stop_writing": stop, "reasons": why})); sys.exit(3 if stop else 0)
    else:
        bench(a)


if __name__ == "__main__":
    main()
