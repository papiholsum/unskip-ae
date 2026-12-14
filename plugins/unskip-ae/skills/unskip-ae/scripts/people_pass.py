#!/usr/bin/env python3
"""People pass (references/people-pass.md): match the footage's faces against the editor's reference photos, group the
other frequent faces for the editor to name in chat, build one timeline per named person.  ON by default; skipped when
the editor says "no people pass".

Runs in the people env ($PP, made by `setup.sh --people`): dlib 20 (Boost licence) with three dlib-models files that
their author released into the public domain (commercial use allowed): the 29-layer ResNet face recogniser, the
5-point landmark model and the MMOD CNN detector.  The 68-point landmark model is NOT used: its training set (iBUG
300-W) forbids commercial use.  The `face_recognition` package is not used either (its "large" mode loads that model).

Everything runs on this machine.  Faces are compared ONLY with the editor's reference photos (PEOPLE_DIR/references/
<Name>/) and with groups the editor named in chat.  No face, crop, print or reference leaves PEOPLE_DIR
(= <PROJECT>/04_AE/people/).  Never search online, never use another source, never suggest a name.

    $PP -I people_pass.py ref-add  --out PEOPLE_DIR --name "Typed Name" PHOTO [PHOTO ...]   # photos the editor attached
    $PP -I people_pass.py ref-pick --out PEOPLE_DIR --name "Typed Name" --photo FILE --face N  # N from the pick sheet; 0 = none
    $PP -I people_pass.py refs     --out PEOPLE_DIR                       # reference check: show before matching
    $PP -I people_pass.py scan     --inventory INV.csv --selects SELECTS.csv --out PEOPLE_DIR [--proxy-dir DIR]
                                   [--rotation MOTION.tsv] [--clips LIST.txt] [--jobs 6]
    $PP -I people_pass.py group    --selects SELECTS.csv --out PEOPLE_DIR
    $PP -I people_pass.py sheets   --out PEOPLE_DIR [--top 5] [--start 1]  # PERSON_n sheets + the chat table
    $PP -I people_pass.py apply    --out PEOPLE_DIR [--names names.json] --selects SELECTS.csv --build BUILD_DIR
                                   --prefix PROJECT-D_ --suffix _2026 --day DAY EXPORT.xml [--day ...]
    $PP -I people_pass.py purge    --out PEOPLE_DIR [--all]                # project finished: delete face prints
    $PP -I people_pass.py selftest

refs    every photo in references/<Name>/ (the folder name is the name as the editor typed it): one face -> used if big,
        sharp and front-facing enough; no face / too small / too blurry / turned away -> unusable; several faces ->
        refcheck/pick_<Name>_<photo>.jpg with numbered faces until the editor picks one (ref-pick, faces.json).  Writes
        refs/ref_prints.npy + refs/ref_faces.tsv and refcheck/reference_check.jpg (one crop per person + unusable photos).
scan    every video clip, 1 frame per second, 2 per second inside select ranges, from the local review proxies when given.
        Sideways clips are turned upright first.  Per clip: shards/<key>.tsv, <key>.npy (face prints), crops/<key>.npz.
        Resumable.  Read-only on media; no frame is written to disk.
group   1) each face against the reference people: confident (distance <= 0.45, clear face, not close to two references)
        or review (<= 0.55, or a weaker face); 2) faces near no reference are grouped (within clip, then across clips)
        into PERSON_1, PERSON_2 ... ranked by screen time.  Writes persons.csv, face_person.tsv, select_people.csv.
sheets  sheets/PERSON_n.jpg (6-9 clear crops from different clips) and the chat table; reference people listed first.
apply   names.json holds only what the editor answered for PERSON_n: {"PERSON_1": "typed name", "PERSON_2": "skip",
        "PERSON_4": "same:PERSON_1"}; reference people are named by their folder.  Writes the `people` column (backup
        first), BUILD_DIR/people/<NAME>/ (day tables, own renames) + build_people.sh, people.csv, review.csv and one frame
        per review match in review/<NAME>/ (+ sheets/review_<NAME>.jpg).  Review matches are never added.
purge   deletes the face prints (shards and references); --all also deletes crops, sheets, review frames and the
        reference photos.  Names in the selects table and the timelines stay.
"""
import argparse, csv, glob, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

MODELS = os.path.join(os.environ.get("UNSKIP_AE_HOME", os.path.expanduser("~/.cache/unskip-ae")), "models", "dlib")
FONT = os.environ.get("FONT", "/System/Library/Fonts/Menlo.ttc")
FFMPEG = os.environ.get("FFMPEG", "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
AN = 1280            # analysis frame: long side in px
REF_LONG = 1600      # reference photos are read at this long side
IMG_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".bmp"}

# thresholds (people-pass.md §7, tools.md §7).  dlib face-print distances (same person < 0.6 on LFW).
REF_SURE = 0.45      # reference match: confident up to here (strict) ...
REF_MAYBE = 0.55     # ... review up to here; beyond: not this reference person
REF_MARGIN = 0.04    # the nearest reference person must beat the second by this, else "close to two references"
LINK_CLIP = 0.45     # unmatched faces: same person within one clip
LINK_ALL = 0.50      # unmatched faces: same person across clips
SURE = 0.50          # PERSON_n: confident up to here ...
MAYBE = 0.60         # ... review up to here
MIN_FACE = 40        # px on the 1280 frame (about 120 px in UHD) for a confident match; smaller = "far away"
CLEAR_FACE = 56      # px for faces that build groups and fill the contact sheets
MAX_YAW = 0.32       # nose offset / eye distance; above = "side profile"
MIN_SHARP = 8.0      # Laplacian variance of the 150 px chip; below = "soft" (C80 stage proxies median 11, R1 55)
REF_MIN_FACE = 80    # px on the 1600 photo; smaller = "face too small"
REF_MIN_SHARP = 15.0 # below = "too blurry"
FIELDS = ["face_id", "day", "clip", "t", "in_select", "x", "y", "w", "h", "size", "score", "yaw", "sharp", "chip", "rot",
          "src", "path"]


def die(msg):
    sys.exit(f"people_pass: {msg}")


def key_of(day, clip):
    return re.sub(r"[^\w.-]", "_", f"{day}__{os.path.splitext(clip)[0]}")


def read_csv(p, delim=","):
    with open(p, newline="") as f:
        return list(csv.DictReader(f, delimiter=delim))


def write_csv(p, fields, rows, delim=","):
    with open(p + ".part", "w", newline="") as f:
        wr = csv.DictWriter(f, fields, delimiter=delim, extrasaction="ignore"); wr.writeheader(); wr.writerows(rows)
    os.replace(p + ".part", p)


def themes_of(r):
    t = r.get("themes") or (re.search(r"themes=([\w;,\- ]+)", r.get("notes") or "") or [None, ""])[1]
    return [x.strip().upper() for x in re.split(r"[;,]", t) if x.strip()]


def select_ranges(selects):
    out = defaultdict(list)
    for r in selects:
        out[(r["day"], r["clip"])].append((float(r["t_in"]), float(r["t_out"]), r["select_id"]))
    return out


def clean_name(s):
    """Timeline-safe name: ASCII letters and digits, upper case, `_` between words."""
    s2 = re.sub(r"[^A-Za-z0-9]+", "_", s.strip()).strip("_").upper()
    if not s2:
        die(f"empty name after cleaning: {s!r}")
    return s2


def folder_name(s):
    s2 = re.sub(r"[/\\:\0]", " ", s).strip()
    if not s2 or s2.startswith("."):
        die(f"not a usable folder name: {s!r}")
    return s2


# ---------------------------------------------------------------- faces
_M = {}


def models():
    if not _M:
        import dlib
        _M["dlib"] = dlib
        _M["det"] = dlib.get_frontal_face_detector()
        _M["sp"] = dlib.shape_predictor(os.path.join(MODELS, "shape_predictor_5_face_landmarks.dat"))
        _M["rec"] = dlib.face_recognition_model_v1(os.path.join(MODELS, "dlib_face_recognition_resnet_model_v1.dat"))
    return _M


def levels(arr):
    """Auto levels so flat log pictures read like video (detection and prints only; nothing is saved graded)."""
    import numpy as np
    from PIL import Image, ImageOps
    return np.asarray(ImageOps.autocontrast(Image.fromarray(arr), cutoff=0.5, preserve_tone=True))


def detect(img, cnn=False):
    """[(rect, score)] with HOG (upsample 1); with cnn=True the MMOD detector is tried when HOG finds nothing."""
    M = models()
    d, sc, _ = M["det"].run(img, 1, 0.0)
    out = list(zip(d, sc))
    if not out and cnn:
        if "cnn" not in M:
            M["cnn"] = M["dlib"].cnn_face_detection_model_v1(os.path.join(MODELS, "mmod_human_face_detector.dat"))
        out = [(m.rect, m.confidence) for m in M["cnn"](img, 1)]
    return sorted(out, key=lambda x: x[0].left())


def yaw_of(shape):
    """Head turn from the 5-point model: points 0-1 one eye, 2-3 the other, 4 the base of the nose."""
    import numpy as np
    p = np.array([[shape.part(i).x, shape.part(i).y] for i in range(5)], float)
    e1, e2 = p[0:2].mean(0), p[2:4].mean(0)
    axis = e2 - e1; d = float(np.hypot(*axis)) or 1.0
    return float(np.dot(p[4] - (e1 + e2) / 2, axis / d) / d)


def sharpness(chip):
    import numpy as np
    g = chip.astype(np.float32).mean(2)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def describe(img, rect):
    import numpy as np
    M = models(); sh = M["sp"](img, rect)
    chip = np.asarray(M["dlib"].get_face_chip(img, sh, size=150, padding=0.25))
    return {"desc": np.asarray(M["rec"].compute_face_descriptor(img, sh), np.float32), "chip": chip,
            "size": rect.width(), "yaw": yaw_of(sh), "sharp": sharpness(chip)}


def quality_reasons(size, yaw, sharp, min_face=MIN_FACE, min_sharp=MIN_SHARP):
    why = []
    if size < min_face: why.append("far away")
    if abs(yaw) > MAX_YAW: why.append("side profile")
    if sharp < min_sharp: why.append("soft")
    return why


def classify(dist, r):
    """PERSON_n match: confident / review(reason) / None."""
    if dist > MAYBE:
        return None, ""
    why = (["weak match"] if dist > SURE else []) + quality_reasons(int(r["size"]), float(r["yaw"]), float(r["sharp"]))
    return ("review", ", ".join(why)) if why else ("confident", "")


def ref_status(d1, d2, r, n2=""):
    """Reference match for the nearest reference person (d1) with the second nearest at d2: confident / review / None."""
    if d1 > REF_MAYBE:
        return None, ""
    why = (["weak match"] if d1 > REF_SURE else [])
    if d2 - d1 < REF_MARGIN:
        why.append(f"close to two references ({n2})" if n2 else "close to two references")
    why += quality_reasons(int(r["size"]), float(r["yaw"]), float(r["sharp"]))
    return ("review", ", ".join(why)) if why else ("confident", "")


def cluster(vecs, thr):
    import dlib
    if len(vecs) == 0:
        return []
    if len(vecs) == 1:
        return [0]
    return dlib.chinese_whispers_clustering([dlib.vector(v.astype(float).tolist()) for v in vecs], thr)


# ---------------------------------------------------------------- drawing
def font(n):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(FONT, n)
    except OSError:
        return ImageFont.load_default()


def draw_sheet(cells, title, lines, path, cols=3, cw=220):
    """Grid of (PIL image, caption); images are fitted, not stretched."""
    from PIL import Image, ImageDraw, ImageOps
    n = len(cells); cols = min(cols, max(n, 1)); rws = max(1, -(-n // cols)); head = 34 + 22 * len(lines)
    im = Image.new("RGB", (cols * cw + 20, head + rws * (cw + 40) + 10), (24, 24, 24)); d = ImageDraw.Draw(im)
    d.text((10, 6), title, fill=(255, 255, 255), font=font(22))
    for i, l in enumerate(lines):
        d.text((10, 36 + 22 * i), l, fill=(200, 200, 200), font=font(15))
    for i, (img, cap) in enumerate(cells):
        x, y = 10 + (i % cols) * cw, head + (i // cols) * (cw + 40)
        im.paste(ImageOps.pad(img.convert("RGB"), (cw - 8, cw - 8), color=(40, 40, 40)), (x, y))
        for j, part in enumerate([cap[k:k + 26] for k in range(0, min(len(cap), 52), 26)]):
            d.text((x, y + cw - 6 + 16 * j), part, fill=(180, 180, 180), font=font(13))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, quality=90)


def boxed(img, boxes):
    """Draw numbered boxes [(x0, y0, x1, y1, label)] on a PIL image."""
    from PIL import ImageDraw
    img = img.copy(); d = ImageDraw.Draw(img); lw = max(2, img.width // 300)
    for x0, y0, x1, y1, lab in boxes:
        d.rectangle((x0, y0, x1, y1), outline=(255, 210, 0), width=lw)
        if lab:
            d.text((x0 + 4, max(y0 - 30, 0)), lab, fill=(255, 210, 0), font=font(max(18, img.width // 40)))
    return img


# ---------------------------------------------------------------- references
def refs_root(out):
    return os.path.join(out, "references")


def load_photo(path, tmpdir):
    """RGB numpy at most REF_LONG on the long side, EXIF orientation applied (HEIC via macOS sips)."""
    import numpy as np
    from PIL import Image, ImageOps
    src = path
    if os.path.splitext(path)[1].lower() in (".heic", ".heif"):
        src = os.path.join(tmpdir, os.path.basename(path) + ".jpg")
        if subprocess.run(["sips", "-s", "format", "jpeg", path, "--out", src], capture_output=True).returncode:
            return None
    try:
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    except Exception:
        return None
    s = REF_LONG / max(im.size)
    if s < 1:
        im = im.resize((round(im.width * s), round(im.height * s)))
    return np.asarray(im)


def cmd_ref_add(a):
    d = os.path.join(refs_root(a.out), folder_name(a.name)); os.makedirs(d, exist_ok=True)
    have = {hashlib.sha1(open(p, "rb").read()).hexdigest() for p in glob.glob(os.path.join(d, "*")) if os.path.isfile(p)}
    added = 0
    for p in a.photos:
        if os.path.splitext(p)[1].lower() not in IMG_EXT:
            print(f"  skipped (not a photo): {p}"); continue
        h = hashlib.sha1(open(p, "rb").read()).hexdigest()
        if h in have:
            print(f"  already there: {os.path.basename(p)}"); continue
        dst = os.path.join(d, os.path.basename(p)); k = 1
        while os.path.exists(dst):
            b, e = os.path.splitext(os.path.basename(p)); dst = os.path.join(d, f"{b}_{k}{e}"); k += 1
        shutil.copy2(p, dst); have.add(h); added += 1
    print(f"ref-add: {added} photo(s) -> {d}")


def cmd_ref_pick(a):
    d = os.path.join(refs_root(a.out), folder_name(a.name)); f = os.path.join(d, "faces.json")
    if not os.path.exists(os.path.join(d, a.photo)):
        die(f"no photo {a.photo} in {d}")
    ch = json.load(open(f)) if os.path.exists(f) else {}
    ch[a.photo] = a.face; json.dump(ch, open(f, "w"), indent=1)
    print(f"ref-pick: {a.name} / {a.photo} -> face {a.face}" + (" (none of these: photo not used)" if a.face == 0 else ""))


def cmd_refs(a):
    import numpy as np
    from PIL import Image
    root = refs_root(a.out); chk = os.path.join(a.out, "refcheck"); os.makedirs(chk, exist_ok=True)
    for p in glob.glob(os.path.join(chk, "*.jpg")):
        os.remove(p)
    people = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)) and not d[0] in "._") \
        if os.path.isdir(root) else []
    rows, prints, best, bad, picks = [], [], {}, [], []
    tmp = tempfile.mkdtemp(prefix="refs_", dir=chk)
    for name in people:
        d = os.path.join(root, name)
        ch = json.load(open(os.path.join(d, "faces.json"))) if os.path.exists(os.path.join(d, "faces.json")) else {}
        photos = sorted(f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in IMG_EXT)
        for ph in photos:
            arr = load_photo(os.path.join(d, ph), tmp)
            row = {"name": name, "photo": ph, "faces": 0, "face": "", "size": "", "sharp": "", "yaw": "", "status": "unusable",
                   "reason": "", "print": ""}
            if arr is None:
                row["reason"] = "can't open the file"; rows.append(row); bad.append((None, name, ph, row["reason"])); continue
            img = levels(arr); fs = detect(img, cnn=True); row["faces"] = len(fs); k = None
            if not fs:
                row["reason"] = "no face found"
            elif len(fs) == 1:
                k = 1
            else:
                c = ch.get(ph)
                if c is None:
                    row["status"], row["reason"] = "pick", f"{len(fs)} faces: which one is {name}?"
                    pil = Image.fromarray(arr)
                    cells = [(boxed(pil, [(r.left(), r.top(), r.right(), r.bottom(), str(i + 1)) for i, (r, _) in enumerate(fs)]),
                              "the photo")]
                    cells += [(Image.fromarray(describe(img, r)["chip"]), f"face {i + 1}") for i, (r, _) in enumerate(fs)]
                    sp = os.path.join(chk, f"pick_{clean_name(name)}_{os.path.splitext(ph)[0]}.jpg")
                    draw_sheet(cells, f"{name}: which face?", [ph, "answer: face number, or none of these"], sp, cols=4)
                    picks.append((name, ph, len(fs), sp))
                elif int(c) == 0:
                    row["reason"] = "editor: none of these faces"
                elif 1 <= int(c) <= len(fs):
                    k = int(c)
                else:
                    row["status"], row["reason"] = "pick", f"face {c} does not exist ({len(fs)} faces)"
            if k:
                f = describe(img, fs[k - 1][0]); row.update(face=k, size=f["size"], sharp=f"{f['sharp']:.1f}", yaw=f"{f['yaw']:.3f}")
                why = quality_reasons(f["size"], f["yaw"], f["sharp"], REF_MIN_FACE, REF_MIN_SHARP)
                why = [{"far away": "face too small", "soft": "too blurry", "side profile": "face turned away"}[w] for w in why]
                if why:
                    row["reason"] = ", ".join(why)
                else:
                    row["status"], row["print"] = "ok", len(prints); prints.append(f["desc"])
                    q = f["size"] * min(f["sharp"] / 100, 1)
                    if q > best.get(name, (0, None))[0]:
                        best[name] = (q, Image.fromarray(f["chip"]))
            if row["status"] == "unusable":
                bad.append((Image.fromarray(arr), name, ph, row["reason"]))
            rows.append(row)
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(os.path.join(a.out, "refs"), exist_ok=True)
    np.save(os.path.join(a.out, "refs", "ref_prints.npy"), np.array(prints, np.float32).reshape(-1, 128))
    write_csv(os.path.join(a.out, "refs", "ref_faces.tsv"), list(rows[0]) if rows else ["name"], rows, "\t")
    # the sheet: one crop per person, then every unusable photo
    from PIL import Image as I
    blank = I.new("RGB", (150, 150), (60, 20, 20))
    cells = []
    for n in people:
        ok = sum(r["status"] == "ok" for r in rows if r["name"] == n); tot = sum(r["name"] == n for r in rows)
        waiting = any(pk[0] == n for pk in picks)
        cells.append((best[n][1] if n in best else blank, f"{n}: {ok} of {tot} usable" if ok else
                      f"{n}: pick a face first" if waiting else f"{n}: NO USABLE PHOTO"))
    cells += [(im if im is not None else blank, f"UNUSABLE {n}/{ph}: {why}") for im, n, ph, why in bad]
    sheet = os.path.join(chk, "reference_check.jpg")
    if cells:
        draw_sheet(cells, "Reference check", [f"{len(people)} people, {len(prints)} usable photos, "
                                              f"{len(bad)} unusable, {len(picks)} to pick"], sheet, cols=4)
    print("| Person | Usable photos | Not used |\n|---|---|---|")
    for n in people:
        rs = [r for r in rows if r["name"] == n]
        nu = "; ".join(f"{r['photo']} ({r['reason']})" for r in rs if r["status"] != "ok") or "-"
        print(f"| {n} | {sum(r['status'] == 'ok' for r in rs)} of {len(rs)} | {nu} |")
    if cells:
        print(f"\nreference check sheet: {sheet}")
    for n, ph, k, sp in picks:
        print(f"pick needed: {n} / {ph} has {k} faces -> {sp}")
    if not people:
        print("no reference folders yet (references/<Name>/): everyone goes to the chat naming step")
    print("ready to match" if not picks and all(best.get(n) for n in people) else
          "fix the references above (or say to go on without them) before matching")


def load_refs(out):
    import numpy as np
    p = os.path.join(out, "refs", "ref_prints.npy"); t = os.path.join(out, "refs", "ref_faces.tsv")
    if not os.path.exists(t):
        return [], np.zeros((0, 128), np.float32), []
    rows = [r for r in read_csv(t, "\t") if r.get("status") == "ok"]
    if rows and not os.path.exists(p):
        die("reference prints were purged: run refs again")
    R = np.load(p) if rows else np.zeros((0, 128), np.float32)
    names = sorted({r["name"] for r in rows})
    owner = [names.index(r["name"]) for r in sorted(rows, key=lambda r: int(r["print"]))]
    return names, R, owner


# ---------------------------------------------------------------- scan
def ppm_frames(stream):
    import numpy as np
    while True:
        magic = stream.readline()
        if not magic:
            return
        dims = stream.readline()
        while dims.startswith(b"#"):
            dims = stream.readline()
        w, h = map(int, dims.split()); stream.readline()
        buf = stream.read(w * h * 3)
        if len(buf) < w * h * 3:
            return
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)


SCALE = f"scale='if(gt(iw,ih),{AN},-2)':'if(gt(iw,ih),-2,{AN})'"


def scan_clip(job):
    """One clip -> shards/<key>.tsv + <key>.npy + crops/<key>.npz.  Returns (key, frames, faces, seconds)."""
    import numpy as np
    from PIL import Image
    path, proxy, day, clip, ranges, rots, out, ffmpeg = job
    key = key_of(day, clip); shard = os.path.join(out, "shards", key)
    if os.path.exists(shard + ".tsv"):
        return key, -1, -1, 0.0
    t0 = time.time()
    hw = [] if proxy else ["-hwaccel", "videotoolbox"]          # local H.264 proxies decode faster in software
    cmd = [ffmpeg, "-v", "error", *hw, "-i", path, "-an", "-vf", f"fps=2,{SCALE}",
           "-pix_fmt", "rgb24", "-f", "image2pipe", "-vcodec", "ppm", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    rows, prints, chips = [], [], []
    n = 0
    for i, fr in enumerate(ppm_frames(p.stdout)):
        t = i * 0.5
        inside = any(a - 0.25 <= t <= b + 0.25 for a, b, _ in ranges)
        if not inside and i % 2:
            continue                                     # 1 fps outside selects, 2 fps inside
        n += 1
        base = levels(fr); best = None
        for k in rots:                                   # sideways clips: upright first (HOG finds upright faces only)
            im = np.ascontiguousarray(np.rot90(base, k)); fs = detect(im)
            if best is None or len(fs) > len(best[1]):
                best = (k, fs, im)
        k, fs, img = best
        if len(rots) > 1 and fs:
            rots = [k]                                   # unknown rotation: keep the side that found faces
        h, w = img.shape[:2]
        for r, s in fs:
            f = describe(img, r)
            clear = f["size"] >= CLEAR_FACE and abs(f["yaw"]) <= MAX_YAW and f["sharp"] >= MIN_SHARP
            keep = inside or clear
            rows.append({"face_id": f"{key}#{len(rows)}", "day": day, "clip": clip, "t": f"{t:.2f}", "in_select": int(inside),
                         "x": f"{max(r.left(), 0) / w:.4f}", "y": f"{max(r.top(), 0) / h:.4f}", "w": f"{r.width() / w:.4f}",
                         "h": f"{r.height() / h:.4f}", "size": f["size"], "score": f"{s:.3f}", "yaw": f"{f['yaw']:.3f}",
                         "sharp": f"{f['sharp']:.1f}", "chip": len(chips) if keep else -1, "rot": k,
                         "src": "proxy" if proxy else "source", "path": path})
            prints.append(f["desc"])
            if keep:
                b = io.BytesIO(); Image.fromarray(f["chip"]).save(b, "JPEG", quality=85); chips.append(b.getvalue())
    p.wait()
    os.makedirs(os.path.join(out, "crops"), exist_ok=True)
    blob = np.frombuffer(b"".join(chips), np.uint8) if chips else np.zeros(0, np.uint8)
    off = np.cumsum([0] + [len(c) for c in chips]).astype(np.int64)
    np.savez(os.path.join(out, "crops", key + ".npz"), jpg=blob, off=off)
    np.save(shard + ".npy", np.array(prints, np.float32).reshape(-1, 128))
    write_csv(shard + ".tsv", FIELDS, rows, "\t")                  # .tsv written last = clip finished
    return key, n, len(rows), time.time() - t0


def cmd_scan(a):
    inv = read_csv(a.inventory)
    srows = read_csv(a.selects) if a.selects else []
    sel = select_ranges(srows)
    # rotation (Premiere Motion degrees, clockwise) that makes a sideways clip upright: the vertical timeline's motion.tsv
    # (seq, index, clip stem, degrees, scale) or a `rotation` column in the selects table
    rot = {}
    for f in a.rotation or []:
        for l in open(f):
            c = l.rstrip("\n").split("\t")
            if len(c) >= 4 and re.fullmatch(r"-?\d+(\.\d+)?", c[3]):
                rot[c[2]] = float(c[3])
    sideways = set()
    for r in srows:
        st = os.path.splitext(r["clip"])[0]
        if (r.get("rotation") or "").strip() and st not in rot:
            rot[st] = float(r["rotation"])
        if r.get("orientation") == "vertical-rotated":
            sideways.add(st)
    want = {l.strip() for l in open(a.clips) if l.strip() and not l.startswith("#")} if a.clips else None
    jobs = []
    for r in inv:
        if not r.get("vcodec") or r.get("orientation") == "audio-only":
            continue
        if want is not None and r["clip"] not in want:
            continue
        st = os.path.splitext(r["clip"])[0]
        px = os.path.join(a.proxy_dir, st + ".mp4") if a.proxy_dir else ""
        use_px = bool(px and os.path.exists(px))
        ks = [int(round(-rot[st] / 90)) % 4] if st in rot else ([1, 3] if st in sideways else [0])
        jobs.append((px if use_px else r["path"], use_px, r["day"], r["clip"], sel.get((r["day"], r["clip"]), []), ks,
                     a.out, a.ffmpeg))
    if want is not None and len(jobs) != len(want):
        print(f"warning: {len(want - {j[3] for j in jobs})} listed clips not in the inventory")
    os.makedirs(os.path.join(a.out, "shards"), exist_ok=True)
    print(f"scan: {len(jobs)} clips ({sum(j[1] for j in jobs)} from local proxies, "
          f"{sum(j[5] != [0] for j in jobs)} sideways) -> {a.out} ({a.jobs} jobs)")
    tot_f = tot_faces = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for k, (key, nf, nfa, secs) in enumerate(ex.map(scan_clip, jobs), 1):
            if nf < 0:
                print(f"  [{k}/{len(jobs)}] {key}: done before, skipped"); continue
            tot_f += nf; tot_faces += nfa
            print(f"  [{k}/{len(jobs)}] {key}: {nf} frames, {nfa} faces, {secs:.0f} s", flush=True)
    print(f"scan finished: {tot_f} frames, {tot_faces} faces")


# ---------------------------------------------------------------- group
def load_faces(out):
    import numpy as np
    rows, prints = [], []
    for tsv in sorted(glob.glob(os.path.join(out, "shards", "*.tsv"))):
        rs = read_csv(tsv, "\t")
        if rs and not os.path.exists(tsv[:-4] + ".npy"):
            die(f"face prints were purged ({os.path.basename(tsv)[:-4]}.npy): delete {out}/shards and scan again to regroup")
        pr = np.load(tsv[:-4] + ".npy") if rs else np.zeros((0, 128), np.float32)
        if len(pr) != len(rs):
            die(f"{tsv}: {len(rs)} rows but {len(pr)} prints")
        rows += rs; prints.append(pr)
    return rows, (np.concatenate(prints) if prints else np.zeros((0, 128), np.float32))


def is_clear(r):
    return int(r["size"]) >= CLEAR_FACE and abs(float(r["yaw"])) <= MAX_YAW and float(r["sharp"]) >= MIN_SHARP


def cmd_group(a):
    import numpy as np
    rows, P = load_faces(a.out)
    if not rows:
        die("no faces scanned yet (run scan)")
    selects = read_csv(a.selects); srow = {r["select_id"]: r for r in selects}
    names, R, owner = load_refs(a.out)
    own = np.array(owner, int)
    fp = [None] * len(rows)                      # face -> (person, kind, dist, status, reason)
    # 1) reference people first (only the editor's photos)
    pool = list(range(len(rows)))
    if names:
        D = np.linalg.norm(P[:, None, :] - R[None, :, :], axis=2)
        Dp = np.stack([D[:, own == k].min(1) for k in range(len(names))], 1)
        order = np.argsort(Dp, 1)
        pool = []
        for i, r in enumerate(rows):
            j1 = order[i, 0]; d1 = float(Dp[i, j1])
            j2 = order[i, 1] if len(names) > 1 else None; d2 = float(Dp[i, j2]) if j2 is not None else 9.0
            st, why = ref_status(d1, d2, r, names[j2] if j2 is not None else "")
            if st:
                fp[i] = (names[j1], "reference", d1, st, why)
            else:
                pool.append(i)
    # 2) the other faces: grouped within each clip, then across clips
    by_clip = defaultdict(list)
    for i in pool:
        if is_clear(rows[i]):
            by_clip[(rows[i]["day"], rows[i]["clip"])].append(i)
    tracks = []
    for idx in by_clip.values():
        g = defaultdict(list)
        for i, l in zip(idx, cluster(P[idx], LINK_CLIP)):
            g[l].append(i)
        tracks += list(g.values())
    cents = {}
    if tracks:
        groups = defaultdict(list)
        for t, l in zip(tracks, cluster(np.array([P[t].mean(0) for t in tracks]), LINK_ALL)):
            groups[l] += t
        cents = {l: P[ix].mean(0) for l, ix in groups.items()}
    L = list(cents)
    if L:
        C = np.array([cents[l] for l in L])
        Dc = np.linalg.norm(P[pool][:, None, :] - C[None, :, :], axis=2)
        for n_, i in enumerate(pool):
            j = int(Dc[n_].argmin()); st, why = classify(float(Dc[n_, j]), rows[i])
            if st:
                fp[i] = (L[j], "chat", float(Dc[n_, j]), st, why)
    secs, clips = defaultdict(set), defaultdict(set)
    for i, r in enumerate(rows):
        if fp[i] and fp[i][3] == "confident":
            secs[fp[i][0]].add((r["day"], r["clip"], int(float(r["t"])))); clips[fp[i][0]].add((r["day"], r["clip"]))
    ranked = sorted([l for l in L if secs[l]], key=lambda l: (-len(secs[l]), -len(clips[l])))
    label = {l: f"PERSON_{k}" for k, l in enumerate(ranked, 1)}
    label.update({n: n for n in names})
    # 3) selects: per person the best face inside the range (confident beats review, then the closer one)
    faces_in = defaultdict(list)
    for i, r in enumerate(rows):
        if fp[i] and fp[i][0] in label:
            faces_in[(r["day"], r["clip"])].append((float(r["t"]), label[fp[i][0]], fp[i], r["face_id"]))
    sp = []
    for k, lst in select_ranges(selects).items():
        for a_, b_, sid in lst:
            best = {}
            for t, pn, (_, kind, d, st, why), fid in faces_in.get(k, []):
                if a_ - 0.25 <= t <= b_ + 0.25:
                    rank = (st == "confident", -d)
                    if pn not in best or rank > best[pn][0]:
                        best[pn] = (rank, kind, st, why, t, d, fid)
            for pn, (_, kind, st, why, t, d, fid) in best.items():
                sp.append({"select_id": sid, "person": pn, "kind": kind, "status": st, "reason": why, "t": f"{t:.2f}",
                           "dist": f"{d:.3f}", "face_id": fid})
    write_csv(os.path.join(a.out, "select_people.csv"), ["select_id", "person", "kind", "status", "reason", "t", "dist", "face_id"],
              sorted(sp, key=lambda x: (x["person"], x["select_id"])))
    # 4) persons table: reference people, then PERSON_n by screen time (closest other PERSON = merge hint, never a name)
    per = []
    for key, pn, kind in [(n, n, "reference") for n in names] + [(l, label[l], "chat") for l in ranked]:
        conf = sorted({x["select_id"] for x in sp if x["person"] == pn and x["status"] == "confident"})
        cats = defaultdict(int)
        for sid in conf:
            for th in (themes_of(srow[sid])[:1] or [srow[sid].get("category", "") or "?"]):
                cats[th] += 1
        d2, o2 = 9.0, ""
        if kind == "chat":
            others = [(float(np.linalg.norm(cents[key] - cents[o])), label[o]) for o in ranked if o != key]
            others += [(float(np.linalg.norm(R[own == k] - cents[key], axis=1).min()), n) for k, n in enumerate(names)]
            d2, o2 = min(others) if others else (9.0, "")
        per.append({"person": pn, "kind": kind, "screen_s": len(secs[key]), "clips": len(clips[key]), "selects": len(conf),
                    "review": len({x["select_id"] for x in sp if x["person"] == pn and x["status"] == "review"}),
                    "categories": ";".join(f"{c}:{n}" for c, n in sorted(cats.items(), key=lambda x: -x[1])),
                    "closest": o2, "closest_dist": f"{d2:.3f}" if o2 else ""})
    write_csv(os.path.join(a.out, "persons.csv"), ["person", "kind", "screen_s", "clips", "selects", "review", "categories",
                                                    "closest", "closest_dist"], per)
    write_csv(os.path.join(a.out, "face_person.tsv"), ["face_id", "person", "kind", "dist", "status", "reason"],
              [{"face_id": r["face_id"], "person": label.get(fp[i][0], "") if fp[i] else "", "kind": fp[i][1] if fp[i] else "",
                "dist": f"{fp[i][2]:.3f}" if fp[i] else "", "status": fp[i][3] if fp[i] else "",
                "reason": fp[i][4] if fp[i] else ""} for i, r in enumerate(rows)], "\t")
    print(f"group: {len(rows)} faces; {len(names)} reference people; {len(ranked)} other people "
          f"({sum(1 for l in ranked if len(clips[l]) > 1)} in more than one clip); {len(sp)} select-person links")
    for x in per[:len(names) + 10]:
        print(f"  {x['person'][:24]:24s} {x['kind']:9s} {x['screen_s']:5d} s {x['clips']:3d} clips {x['selects']:3d} selects "
              f"(+{x['review']} to review)  {x['categories']}")


# ---------------------------------------------------------------- sheets
def chip_img(out, fid, rows_by_id):
    import numpy as np
    from PIL import Image
    k = int(rows_by_id[fid]["chip"])
    if k < 0:
        return None
    z = np.load(os.path.join(out, "crops", fid.split("#")[0] + ".npz")); off = z["off"]
    return Image.open(io.BytesIO(z["jpg"][off[k]:off[k + 1]].tobytes())).convert("RGB")


def fmt_s(s):
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def pick_cells(faces, out, rows_by_id, k=9):
    """Best k clear crops, from different clips first, then >= 3 s apart."""
    faces = sorted(faces, key=lambda r: -(int(r["size"]) * min(float(r["sharp"]) / 100, 1) * (1 - abs(float(r["yaw"])))))
    picked, used = [], set()
    for rule in (0, 1):
        for r in faces:
            if len(picked) >= k:
                break
            if r in picked or (rule == 0 and (r["day"], r["clip"]) in used):
                continue
            if rule == 1 and any(p["clip"] == r["clip"] and abs(float(p["t"]) - float(r["t"])) < 3 for p in picked):
                continue
            img = chip_img(out, r["face_id"], rows_by_id)
            if img is not None:
                r["_img"] = img; picked.append(r); used.add((r["day"], r["clip"]))
    return [(r["_img"], f"{r['clip'][:20]} {float(r['t']):.0f}s") for r in picked]


def cats_text(x):
    return ", ".join(f"{c.split(':')[0]} ({c.split(':')[1]})" for c in x["categories"].split(";") if c) or "no selects"


def all_faces(out):
    return {r["face_id"]: r for t in glob.glob(os.path.join(out, "shards", "*.tsv")) for r in read_csv(t, "\t")}


def cmd_sheets(a):
    rows = all_faces(a.out)
    fp = read_csv(os.path.join(a.out, "face_person.tsv"), "\t")
    per = read_csv(os.path.join(a.out, "persons.csv"))
    refs = [x for x in per if x["kind"] == "reference"]; chat = [x for x in per if x["kind"] == "chat"]
    if refs:
        print("**Matched to your reference photos** (confident matches only; the rest is in the review list):\n")
        print("| Person | Screen time | Selects | To review | Categories |\n|---|---|---|---|---|")
        for x in refs:
            print(f"| {x['person']} | {fmt_s(int(x['screen_s']))} | {x['selects']} | {x['review']} | {cats_text(x)} |")
        print()
    by = defaultdict(list)
    for x in fp:
        if x["kind"] == "chat" and x["status"] == "confident" and is_clear(rows[x["face_id"]]):
            by[x["person"]].append(rows[x["face_id"]])
    sel = chat[a.start - 1:a.start - 1 + a.top]
    if sel:
        print("**Frequent faces with no reference** (name, skip, or same as another):\n")
        print("| Person | Sheet | Screen time | Selects | To review | Clips | Categories | Closest face |")
        print("|---|---|---|---|---|---|---|---|")
    for x in sel:
        cells = pick_cells(by[x["person"]], a.out, rows)
        path = os.path.join(a.out, "sheets", f"{x['person']}.jpg")
        draw_sheet(cells, x["person"], [f"{fmt_s(int(x['screen_s']))} on screen · {x['selects']} selects · {x['clips']} clips",
                                        cats_text(x)[:90]], path)
        note = "" if len(cells) >= 6 else f" (only {len(cells)} clear crops)"
        close = f"{x['closest']} ({x['closest_dist']})" if x["closest"] else "-"
        print(f"| {x['person']} | `{path}`{note} | {fmt_s(int(x['screen_s']))} | {x['selects']} | {x['review']} | "
              f"{x['clips']} | {cats_text(x)} | {close} |")
    rest = len(chat) - (a.start - 1 + len(sel))
    print(f"\n{max(rest, 0)} more people ranked below these" + (f" (sheets --start {a.start + len(sel)})." if rest > 0 else "."))


# ---------------------------------------------------------------- apply
def resolve(names):
    """{"PERSON_1": "Ana Diaz", "PERSON_3": "same:PERSON_1", "PERSON_5": "same:Test Ref B", "PERSON_2": "skip"}
    -> {person: NAME}.  "same:" points at another PERSON_n or at a reference person (by folder name)."""
    def value(p, seen=()):
        v = names.get(p, "")
        if not v.lower().startswith("same:"):
            return v
        t = v.split(":", 1)[1].strip()
        if not re.fullmatch(r"(?i)person_\d+", t):
            return t                                     # a reference person
        if t.upper() in seen or t.upper() == p:
            die(f"merge loop at {p}")
        return value(t.upper(), seen + (p,))
    out = {}
    for p in names:
        v = value(p)
        if v and v.lower() != "skip":
            out[p] = clean_name(v)
    return out


def review_frame(r):
    """The analysed frame of one face (proxy or source, upright), with its box drawn."""
    import numpy as np
    from PIL import Image
    p = subprocess.run([FFMPEG, "-v", "error", "-ss", r["t"], "-i", r["path"], "-frames:v", "1", "-an", "-vf", SCALE,
                        "-pix_fmt", "rgb24", "-f", "image2pipe", "-vcodec", "ppm", "-"], capture_output=True)
    fr = next(ppm_frames(io.BytesIO(p.stdout)), None)
    if fr is None:
        return None
    img = Image.fromarray(np.ascontiguousarray(np.rot90(levels(fr), int(r["rot"]))))
    W, H = img.size; x, y, w, h = (float(r[k]) for k in ("x", "y", "w", "h"))
    return boxed(img, [(x * W, y * H, (x + w) * W, (y + h) * H, "")])


def cmd_apply(a):
    raw = json.load(open(a.names)) if a.names else {}
    who = resolve({k.upper(): v for k, v in raw.items()})
    per = read_csv(os.path.join(a.out, "persons.csv"))
    for x in per:
        if x["kind"] == "reference":
            who[x["person"]] = clean_name(x["person"])       # the folder name the editor typed
    source = defaultdict(set)
    for p, n in who.items():
        source[n].add("reference photos" if not p.startswith("PERSON_") else p)
    sp = read_csv(os.path.join(a.out, "select_people.csv"))
    selects = read_csv(a.selects); fields = list(selects[0])
    sure, review = defaultdict(set), []
    for x in sp:
        n = who.get(x["person"])
        if not n:
            continue
        if x["status"] == "confident":
            sure[x["select_id"]].add(n)
        else:
            review.append(dict(x, name=n))
    review = [u for u in review if u["name"] not in sure.get(u["select_id"], set())]
    seen, rv = set(), []
    for u in sorted(review, key=lambda u: (u["name"], u["select_id"], float(u["dist"]))):
        if (u["name"], u["select_id"]) not in seen:
            seen.add((u["name"], u["select_id"])); rv.append(u)
    review = rv
    # 1) the people column (backup first)
    bak = f"{os.path.splitext(a.selects)[0]}.pre-people.{time.strftime('%Y%m%d-%H%M%S')}.csv"
    shutil.copy2(a.selects, bak)
    if "people" not in fields:
        fields.append("people")
    for r in selects:
        r["people"] = ";".join(sorted(sure.get(r["select_id"], ())))
    write_csv(a.selects, fields, selects)
    # 2) per-person day tables + build script (each person in its own folder: own renames.tsv / routing.csv)
    days = [d for d, _ in a.day]; export = dict(a.day)
    lines = ["#!/bin/bash", "# person timelines (people-pass.md): one --all-as call per named person", "set -e",
             'S="${UNSKIP_AE_SKILL:-$HOME/.claude/skills/unskip-ae}/scripts"']
    summary = []
    for n in sorted(set(who.values())):
        rows = [r for r in selects if n in r["people"].split(";")]
        d = os.path.join(a.build, "people", n); os.makedirs(d, exist_ok=True)
        args = []
        for day in days:
            sub = [r for r in rows if r["day"] == day]
            if sub:
                p = os.path.join(d, f"{day}.csv"); write_csv(p, fields, sub); args.append(f'--day "{export[day]}" "{p}"')
        missing = sorted({r["day"] for r in rows} - set(days))
        if missing:
            print(f"warning: {n}: selects on days without an export: {missing} (give --day for them)")
        seq = f"{a.prefix}{n}{a.suffix}"
        if args:
            lines.append(f'python3 -I "$S/build_theme_timelines.py" --all-as {seq} --bin "_UNSKIP AE/05_PEOPLE" '
                         f'--speed-col speed --out "{d}" ' + " ".join(args))
        summary.append({"name": n, "timeline": seq if args else "(no confident selects: not built)", "selects": len(rows),
                        "hero": sum(r["rating"] == "3" for r in rows), "strong": sum(r["rating"] == "2" for r in rows),
                        "backup": sum(r["rating"] == "1" for r in rows), "review": sum(u["name"] == n for u in review),
                        "from": " + ".join(sorted(source[n]))})
    sh = os.path.join(a.build, "people", "build_people.sh"); os.makedirs(os.path.dirname(sh), exist_ok=True)
    open(sh, "w").write("\n".join(lines) + "\n"); os.chmod(sh, 0o755)
    write_csv(os.path.join(a.out, "people.csv"), ["name", "timeline", "selects", "hero", "strong", "backup", "review", "from"],
              summary)
    # 3) the review list, with one frame per match (kept in PEOPLE_DIR/review/)
    faces = all_faces(a.out); srow = {r["select_id"]: r for r in selects}
    shutil.rmtree(os.path.join(a.out, "review"), ignore_errors=True)
    out_rows, cells = [], defaultdict(list)
    for u in review:
        r = srow[u["select_id"]]; f = faces[u["face_id"]]
        fpath = os.path.join(a.out, "review", u["name"], f"{u['select_id']}_{float(u['t']):.1f}s.jpg")
        img = review_frame(f)
        if img is not None:
            os.makedirs(os.path.dirname(fpath), exist_ok=True); img.save(fpath, quality=85)
            cells[u["name"]].append((img, f"{u['select_id']} {u['reason']}"))
        out_rows.append({"name": u["name"], "kind": u["kind"], "select_id": u["select_id"], "clip": r["clip"],
                         "t_in": r["t_in"], "t_out": r["t_out"], "face_at_s": u["t"], "reason": u["reason"],
                         "dist": u["dist"], "frame": fpath if img is not None else ""})
    write_csv(os.path.join(a.out, "review.csv"), ["name", "kind", "select_id", "clip", "t_in", "t_out", "face_at_s", "reason",
                                                  "dist", "frame"], out_rows)
    for n, cs in cells.items():
        draw_sheet(cs[:12], f"{n}: check these (not added)", [f"{len(cs)} matches to review"],
                   os.path.join(a.out, "sheets", f"review_{n}.jpg"), cols=3, cw=320)
    print(f"apply: {len(summary)} named, people column written ({sum(1 for r in selects if r['people'])} selects), backup {bak}")
    for s in summary:
        print(f"  {s['timeline']}: {s['selects']} selects ({s['hero']} hero, {s['strong']} strong, {s['backup']} backup), "
              f"{s['review']} to review  [{s['from']}]")
    print(f"review list: {os.path.join(a.out, 'review.csv')} ({len(out_rows)} rows)\nbuild: bash {sh}")


# ---------------------------------------------------------------- purge
def cmd_purge(a):
    gone = glob.glob(os.path.join(a.out, "shards", "*.npy")) + glob.glob(os.path.join(a.out, "refs", "*.npy"))
    if a.all:
        for pat in ("crops/*.npz", "sheets/*.jpg", "refcheck/*.jpg", "review/*/*.jpg", "references/*/*"):
            gone += [p for p in glob.glob(os.path.join(a.out, pat)) if os.path.isfile(p)]
    for p in gone:
        os.remove(p)
    print(f"purge: deleted {len(gone)} files "
          f"({'prints, crops, sheets, review frames and reference photos' if a.all else 'face prints'}) in {a.out}")


# ---------------------------------------------------------------- selftest
def cmd_selftest(a):
    import numpy as np
    assert clean_name(" Ana  María-Díaz ") == "ANA_MAR_A_D_AZ"
    assert folder_name("the main speaker") == "the main speaker"
    w = resolve({"PERSON_1": "Ana", "PERSON_2": "skip", "PERSON_3": "same:PERSON_1", "PERSON_4": "same:person_2"})
    assert w == {"PERSON_1": "ANA", "PERSON_3": "ANA"}, w
    assert resolve({"PERSON_5": "same:Test Ref B", "PERSON_6": "same:PERSON_5"}) == {"PERSON_5": "TEST_REF_B",
                                                                                     "PERSON_6": "TEST_REF_B"}
    r = {"size": "80", "yaw": "0.1", "sharp": "60"}
    assert classify(0.40, r) == ("confident", "")
    assert classify(0.55, r) == ("review", "weak match")
    assert classify(0.40, dict(r, size="20", yaw="0.5")) == ("review", "far away, side profile")
    assert classify(0.70, r) == (None, "")
    assert ref_status(0.40, 0.70, r) == ("confident", "")
    assert ref_status(0.50, 0.70, r) == ("review", "weak match")
    assert ref_status(0.40, 0.42, r, "B")[1] == "close to two references (B)"
    assert ref_status(0.60, 0.90, r) == (None, "")
    rng = np.random.default_rng(1)
    c1, c2 = rng.normal(0, 0.09, 128), rng.normal(0, 0.09, 128)
    v = [c1 + rng.normal(0, 0.01, 128) for _ in range(5)] + [c2 + rng.normal(0, 0.01, 128) for _ in range(4)]
    labs = cluster(np.array(v), LINK_ALL)
    assert len(set(labs[:5])) == 1 and len(set(labs[5:])) == 1 and labs[0] != labs[5], labs
    for m in ("shape_predictor_5_face_landmarks.dat", "dlib_face_recognition_resnet_model_v1.dat",
              "mmod_human_face_detector.dat"):
        assert os.path.exists(os.path.join(MODELS, m)), f"missing model {m} (setup.sh --people)"
    models()
    print("selftest ok (names, merges, match classes, reference matches, clustering, models load)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("ref-add"); s.add_argument("--out", required=True); s.add_argument("--name", required=True)
    s.add_argument("photos", nargs="+")
    s = sub.add_parser("ref-pick"); s.add_argument("--out", required=True); s.add_argument("--name", required=True)
    s.add_argument("--photo", required=True); s.add_argument("--face", type=int, required=True)
    s = sub.add_parser("refs"); s.add_argument("--out", required=True)
    s = sub.add_parser("scan"); s.add_argument("--inventory", required=True); s.add_argument("--selects")
    s.add_argument("--out", required=True); s.add_argument("--clips"); s.add_argument("--jobs", type=int, default=6)
    s.add_argument("--proxy-dir", help="local review proxies <clip stem>.mp4 (pass1/proxy): read instead of the source")
    s.add_argument("--rotation", action="append", help="motion.tsv of the vertical timeline (per-clip rotation)")
    s.add_argument("--ffmpeg", default=FFMPEG)
    s = sub.add_parser("group"); s.add_argument("--selects", required=True); s.add_argument("--out", required=True)
    s = sub.add_parser("sheets"); s.add_argument("--out", required=True); s.add_argument("--top", type=int, default=5)
    s.add_argument("--start", type=int, default=1)
    s = sub.add_parser("apply"); s.add_argument("--out", required=True); s.add_argument("--names")
    s.add_argument("--selects", required=True); s.add_argument("--build", required=True)
    s.add_argument("--prefix", default=""); s.add_argument("--suffix", default="")
    s.add_argument("--day", nargs=2, action="append", required=True, metavar=("DAY", "EXPORT"))
    s = sub.add_parser("purge"); s.add_argument("--out", required=True); s.add_argument("--all", action="store_true")
    sub.add_parser("selftest")
    a = ap.parse_args()
    {"ref-add": cmd_ref_add, "ref-pick": cmd_ref_pick, "refs": cmd_refs, "scan": cmd_scan, "group": cmd_group,
     "sheets": cmd_sheets, "apply": cmd_apply, "purge": cmd_purge, "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    main()
