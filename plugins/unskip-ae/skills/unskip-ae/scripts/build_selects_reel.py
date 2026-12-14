#!/usr/bin/env python3
"""Build a category-organized SELECTS REEL timeline (FCP7 xmeml) from a Premiere stringout export + a selects table.

    python3 -I build_selects_reel.py --export day_AE_export.xml --selects selects.csv --out reel.xml --name "<SEQ>"
        [--min-rating 1] [--gap 0] [--clip-gap 0] [--bin "_UNSKIP AE/02_SELECTS"] [--markers] [--speed-col COL]
        [--include-vertical] [--skip-nonfilling]

--export  : the day stringout exported from Premiere with export_as_fcp_xml (every clip whole on V1, linked audio below).
            Its clipitems give exact file refs, rates and audio channel layout, so the reel relinks to the SAME project media.
Each select becomes one CUT CLIP (video + its linked audio) trimmed to t_in..t_out: the editor's rule is selects as cut clips
on timelines, labelled by grade (Green hero, Yellow strong, Rose backup), NO markers and no subclips (premiere-output.md §1).
Order: category sections EMOTIONAL, PEOPLE, PARTICIPATION, MOVEMENT, CINEMATIC, ATMOSPHERE, FILLER; inside a section 3-star
first, then 2, then 1, chronological within a rating. Back to back: no gaps between clips or sections (house rule 2026-12-11).
Clip name "<id> ★★☆ CATEGORY · <source>". Category lives in names and section order, never in colour.

Build fixes carried in (PROJECT-E 2026-12-11, premiere-recipes.md §2):
- Premiere names a NEW master clip after the clipitem that first defines a <file>. The defining clipitem therefore keeps the
  source clip name, and <out>.renames.json lists the select names to apply after import (assets/extendscript/apply_renames.jsx).
- Each sequence gets a unique id (Premiere reads a repeated id as a reference) and loses the source's playhead/work area.
- --bin wraps the sequence in that bin path, so the import lands in _UNSKIP AE/<sub-bin> (it merges into existing bins).
- Vertical-shot selects (orientation vertical-*, or shot_vertical=yes) are left out: they go only in the vertical timeline
  (build_theme_timelines.py --vertical). --include-vertical keeps them.
- Clips that do not fill the frame (2K in a 4K timeline, UHD in DCI) are listed; --skip-nonfilling leaves them out (the editor
  deleted most of them by hand on PROJECT-E).
- --speed-col: a column with a speed in percent (e.g. every_frame_speed_pct from capture_rate.py) writes a constant Time Remap
  with frame sampling, as Premiere itself exports it: <in> = media frames / speed (clip time), <out> = <in> + timeline length,
  pproTicks = media time. Cuts are snapped to the speed's frame grid. Picture only. Ask the editor before slowing anything, and
  run frame_match.py on the result: an XML round-trip cannot catch a wrong in point.
--markers restores the old span/section markers (only if the editor asks for markers).
Import with execute_extendscript app.project.importFiles([...]) or import_fcp_xml (filePath). Read-only on media.
"""
import argparse, copy, csv, json, os, re, uuid
import xml.etree.ElementTree as ET

ORDER = ["EMOTIONAL", "PEOPLE", "PARTICIPATION", "MOVEMENT", "CINEMATIC", "ATMOSPHERE", "FILLER"]
# Premiere marker colors as written in xmeml <pproColor> (measured 2026-11-04 on Premiere 2026); used only with --markers
PPRO = {"Green": 4281828977, "Red": 4281740498, "Purple": 4289825711, "Orange": 4280578025,
        "Yellow": 4281049552, "White": 4294967295, "Blue": 4294741314, "Cyan": 4292277273}
# ORG-4: label colour = grade only (vocab.json grade_clip_labels)
LABEL = {"3": "Green", "2": "Yellow", "1": "Rose"}
STARS = {"3": "★★★", "2": "★★☆", "1": "★☆☆"}
TPS = 254016000000  # Premiere ticks per second


def marker_color(r):
    if "tech-issue" in (r.get("flags") or ""):
        return "Red"
    return "Blue" if r["rating"] == "3" else "White"


def stem(n):
    return os.path.splitext(n)[0] if re.search(r"\.(mxf|mp4|mov|wav)$", n, re.I) else n


def short(notes, n=70):
    s = re.split(r"(?<=[.;])\s|\s[-–—]\s", (notes or "").strip())[0].rstrip(".;")
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def sub(parent, tag, text=None):
    e = ET.SubElement(parent, tag)
    if text is not None:
        e.text = str(text)
    return e


def is_vertical(r):
    return (r.get("orientation") or "").startswith("vertical") or (r.get("shot_vertical") or "").lower() in ("yes", "1", "true")


def time_remap(speed_pct):
    """Premiere's FCP7 Time Remap filter: constant speed, no reverse, frameblending FALSE (= frame sampling)."""
    f = ET.Element("filter"); e = sub(f, "effect")
    for k, v in (("name", "Time Remap"), ("effectid", "timeremap"), ("effectcategory", "motion"), ("effecttype", "motion"), ("mediatype", "video")):
        sub(e, k, v)
    for pid, val, lo, hi in (("variablespeed", 0, 0, 1), ("speed", round(speed_pct, 4), -100000, 100000), ("reverse", "FALSE", None, None),
                             ("frameblending", "FALSE", None, None)):
        p = sub(e, "parameter"); p.set("authoringApp", "PremierePro"); sub(p, "parameterid", pid); sub(p, "name", pid)
        if lo is not None:
            sub(p, "valuemin", lo); sub(p, "valuemax", hi)
        sub(p, "value", val)
    return f


def speed_grid(speed):
    """Smallest media-frame step whose clip time (step / speed) is a whole frame: 40 % -> 2 (r7 used 10, also exact)."""
    for k in range(1, 101):
        if abs(k / speed - round(k / speed)) < 1e-9:
            return k
    return 1


def file_size(f):
    w = f.findtext("media/video/samplecharacteristics/width"); h = f.findtext("media/video/samplecharacteristics/height")
    return (int(w), int(h)) if w and h else None


def load_export(path):
    """Parse a day stringout export -> dict with tree, seq, fps, tracks, groups (stem -> linked clipitems), files, order_start."""
    tree = ET.parse(path); seq = tree.getroot().find(".//sequence")
    tb = int(seq.findtext("rate/timebase")); ntsc = seq.findtext("rate/ntsc").upper() == "TRUE"
    fps = tb * 1000 / 1001 if ntsc else float(tb)
    vtracks = seq.findall("media/video/track"); atracks = seq.findall("media/audio/track")
    byid, files, order_start = {}, {}, {}
    for kind, tracks in (("video", vtracks), ("audio", atracks)):
        for ti, tr in enumerate(tracks):
            for ci in tr.findall("clipitem"):
                byid[ci.get("id")] = (kind, ti, ci)
                f = ci.find("file")
                if f is not None and len(f):
                    files[f.get("id")] = copy.deepcopy(f)
    groups = {}
    for ci in vtracks[0].findall("clipitem"):
        s = stem(ci.findtext("name"))
        if s in groups:
            continue  # a clip split on the stringout: the first piece is the template
        members = [byid[ln.findtext("linkclipref")] for ln in ci.findall("link") if ln.findtext("linkclipref") in byid]
        if not any(m[2] is ci for m in members):
            members.insert(0, ("video", 0, ci))
        groups[s] = members
        order_start[s] = int(ci.findtext("start"))
    w = seq.findtext("media/video/format/samplecharacteristics/width"); h = seq.findtext("media/video/format/samplecharacteristics/height")
    return dict(tree=tree, seq=seq, fps=fps, vtracks=vtracks, atracks=atracks, groups=groups, files=files, order_start=order_start,
                size=(int(w), int(h)) if w and h else None)


def fills_frame(ex, r):
    """False when the clip's picture is smaller than the sequence frame at 100 % (2K in 4K, UHD 3840 in DCI 4096)."""
    seq_wh = ex.get("size"); f = next((m[2].find("file") for m in r["_members"] if m[0] == "video"), None)
    wh = file_size(ex["files"].get(f.get("id"))) if f is not None and ex["files"].get(f.get("id")) is not None else None
    if not seq_wh or not wh:
        return True
    return wh[0] >= seq_wh[0] - 1 and wh[1] >= seq_wh[1] - 1


def fill(ex, rows, name, gap=0.0, clip_gap=0.0, section=lambda r: r["category"], heading=None, section_note=None,
         markers=False, speed_col=None):
    """Clear ex's sequence and lay rows (already sorted, each with "_members" = linked clipitems) into it, one section per
    change of section(r). Returns (length in frames, number of sections, renames to apply after import)."""
    seq, fps, vtracks, atracks, files = ex["seq"], ex["fps"], ex["vtracks"], ex["atracks"], ex["files"]
    fr = lambda s: int(round(s * fps))
    for tr in vtracks + atracks:
        for ci in tr.findall("clipitem"):
            tr.remove(ci)
        for e in tr.findall("transitionitem") + tr.findall("generatoritem"):
            tr.remove(e)
    for m in seq.findall("marker"):
        seq.remove(m)
    for k in ("MZ.EditLine", "MZ.WorkInPoint", "MZ.WorkOutPoint", "MZ.WorkOutPointZero"):
        seq.attrib.pop(k, None)  # the source sequence's playhead and work area
    seq.set("id", f"sequence-{uuid.uuid4().hex[:12]}")  # Premiere reads a repeated sequence id as a reference

    seen_files, nid, pos, cur_cat, mk, made, renames = set(), [0], 0, None, [], {}, []
    secs = [section(r) for r in rows]
    count = {c: secs.count(c) for c in set(secs)}
    dur = {c: sum(float(r["t_out"]) - float(r["t_in"]) for r in rows if section(r) == c) for c in count}
    trackcount = {("video", i): 0 for i in range(len(vtracks))}; trackcount.update({("audio", i): 0 for i in range(len(atracks))})
    v1_index = 0

    for r in rows:
        cat = r.get("category", ""); sec = section(r)
        if sec != cur_cat:
            if cur_cat is not None:
                pos += fr(gap)
            mk.append((pos, -1, f"▶ {(heading or str)(sec)} · {count[sec]} selects · {dur[sec] / 60:.1f} min",
                       section_note or "Section start (selects ordered 3★ → 2★ → 1★, chronological within a rating)", "White"))
            cur_cat = sec
        elif clip_gap:
            pos += fr(clip_gap)
        fin, fout = fr(float(r["t_in"])), fr(float(r["t_out"]))
        sp = float(r.get(speed_col) or 100) / 100 if speed_col else 1.0
        if sp != 1.0:
            g = speed_grid(sp); fin, fout = -(-fin // g) * g, fout // g * g
        if fout <= fin:
            continue
        length = int(round((fout - fin) / sp))
        members = [m for m in r["_members"] if sp == 1.0 or m[0] == "video"]  # slowed: picture only
        label = r.get("_name") or f'{r["select_id"]} {STARS.get(r["rating"], "")} {cat} · {stem(r["clip"])}'
        defines = any(m[2].find("file") is not None and m[2].find("file").get("id") not in seen_files for m in members)
        newids = []
        for kind, ti, ci in members:
            nid[0] += 1; newids.append((kind, ti, f"clipitem-{nid[0]}"))
        for (kind, ti, ci), (_, _, newid) in zip(members, newids):
            c = copy.deepcopy(ci); c.set("id", newid)
            if not defines:  # keep the source name where this cut defines a file (renamed after import)
                c.find("name").text = label
            cin = int(round(fin / sp))  # clip time for a speed clip, = media frames at 100 %
            for tag, val in (("start", pos), ("end", pos + length), ("in", cin), ("out", cin + length)):
                c.find(tag).text = str(val)
            if c.find("pproTicksIn") is not None:  # media (source) time, as Premiere exports it
                c.find("pproTicksIn").text = str(round(fin / fps * TPS)); c.find("pproTicksOut").text = str(round(fout / fps * TPS))
            f = c.find("file")
            if f is not None:
                fid = f.get("id"); idx = list(c).index(f); c.remove(f)
                nf = copy.deepcopy(files[fid]) if fid not in seen_files and fid in files else ET.Element("file", {"id": fid})
                seen_files.add(fid); c.insert(idx, nf)
            for e in c.findall("link") + c.findall("marker"):
                c.remove(e)
            for e in c.findall("filter"):
                if e.findtext("effect/effectid") == "timeremap":
                    c.remove(e)
            if sp != 1.0:
                at = next((k for k, e in enumerate(c) if e.tag in ("link", "logginginfo", "labels")), len(c))
                c.insert(at, time_remap(sp * 100))
            trackcount[(kind, ti)] += 1
            labels = c.find("labels")
            if labels is None:
                labels = sub(c, "labels")
            for e in list(labels):
                labels.remove(e)
            sub(labels, "label2", LABEL.get(r["rating"], "Rose"))
            (vtracks if kind == "video" else atracks)[ti].append(c)
            made[newid] = c
        for kind, ti, newid in newids:  # links (same set on every member), before logginginfo to keep FCP element order
            c = made[newid]
            anchor = c.find("logginginfo"); at = list(c).index(anchor) if anchor is not None else len(c)
            for k2, t2, id2 in newids:
                ln = ET.Element("link")
                sub(ln, "linkclipref", id2); sub(ln, "mediatype", k2); sub(ln, "trackindex", t2 + 1)
                sub(ln, "clipindex", trackcount[(k2, t2)])
                c.insert(at, ln); at += 1
        if defines:
            renames.append(dict(seq=name, v1_index=v1_index, start_frame=pos, source_name=members[0][2].findtext("name"), name=label))
        if markers:
            com = " | ".join(x for x in [
                r["select_id"], r.get("why", ""), "acts: " + r["act_fit"] if r.get("act_fit") else "", "flags: " + r["flags"] if r.get("flags") else "",
                " ".join(v for v in [r.get("size"), r.get("subject"), r.get("camera_move"), r.get("motion")] if v),
                "tech: " + r["technique"] if r.get("technique") else "", r.get("orientation", ""), r.get("notes", ""),
                " ".join(v for v in ["day " + r["day"] if r.get("day") else "", r.get("camera", ""), r.get("card", "")] if v),
                f'src {r["clip"]} {float(r["t_in"]):.1f}-{float(r["t_out"]):.1f}s' + (f' TC {r["src_tc_in"]}' if r.get("src_tc_in") else "")] if x)
            name_ = f'{STARS.get(r["rating"], "")} {cat}' + (f'/{r["category_2"]}' if r.get("category_2") else "") + f' · {short(r.get("notes"))}'
            mk.append((pos, pos + length - 1, name_[:255], com, marker_color(r)))
        pos += length; v1_index += 1

    if markers:  # sequence markers go right after <timecode> (where Premiere writes them)
        tc = seq.find("timecode"); at = list(seq).index(tc) + 1 if tc is not None else len(seq)
        for mi, mo, nm, cm, col in mk:
            m = ET.Element("marker"); sub(m, "comment", cm); sub(m, "name", nm); sub(m, "in", mi); sub(m, "out", mo)
            sub(m, "pproColor", PPRO[col]); seq.insert(at, m); at += 1
    seq.find("name").text = name
    seq.find("duration").text = str(pos)
    u = seq.find("uuid")
    if u is not None:
        u.text = str(uuid.uuid4())
    return pos, sum(1 for m in mk if m[1] == -1), renames


def write_renames_tsv(renames, path):
    """The same renames as TSV for assets/extendscript/apply_renames.jsx (ExtendScript has no JSON parser and eval is blocked)."""
    with open(path, "w", encoding="utf-8") as fh:
        for x in renames:
            fh.write("\t".join(str(x[k]).replace("\t", " ") for k in ("seq", "v1_index", "start_frame", "source_name", "name")) + "\n")


def write(tree_or_seq, out, bin_path=None):
    """Write one sequence (or a whole export tree) as xmeml. bin_path "A/B" wraps it as project > bin A > bin B, so an import
    lands inside _UNSKIP AE/<sub-bin> (Premiere merges into same-named existing bins; PROJECT-E 2026-12-12)."""
    seq = tree_or_seq.getroot().find(".//sequence") if isinstance(tree_or_seq, ET.ElementTree) else tree_or_seq
    if bin_path:
        parts = [p for p in bin_path.split("/") if p]
        root = ET.Element("xmeml", {"version": "4"}); proj = sub(root, "project"); sub(proj, "name", parts[0]); ch = sub(proj, "children")
        for p in parts:
            b = sub(ch, "bin"); sub(b, "name", p); ch = sub(b, "children")
        ch.append(copy.deepcopy(seq)); tree = ET.ElementTree(root)
    else:
        tree = tree_or_seq if isinstance(tree_or_seq, ET.ElementTree) else ET.ElementTree(seq)
    tree.write(out, encoding="UTF-8", xml_declaration=True)
    with open(out, "r+", encoding="utf-8") as fh:  # FCP7 importers expect the DOCTYPE
        s = fh.read(); s = s.replace("?>", "?>\n<!DOCTYPE xmeml>", 1); fh.seek(0); fh.write(s); fh.truncate()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export", required=True); ap.add_argument("--selects", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--name", required=True)
    ap.add_argument("--min-rating", type=int, default=1)
    ap.add_argument("--gap", type=float, default=0.0, help="black between sections (house default 0: back to back)")
    ap.add_argument("--clip-gap", type=float, default=0.0, help="black between clips (house default 0)")
    ap.add_argument("--rank-col", help="order inside a section by this numeric column, highest first (e.g. total from select_best)")
    ap.add_argument("--bin", default="_UNSKIP AE/02_SELECTS", help='bin path the import lands in ("" = no wrapper)')
    ap.add_argument("--markers", action="store_true", help="add span/section markers (only if the editor asks)")
    ap.add_argument("--speed-col", help="speed in percent per row (ask the editor first; then run frame_match.py)")
    ap.add_argument("--include-vertical", action="store_true"); ap.add_argument("--skip-nonfilling", action="store_true")
    a = ap.parse_args()

    ex = load_export(a.export); groups, order_start = ex["groups"], ex["order_start"]
    fr = lambda s: int(round(s * ex["fps"]))
    rows = [r for r in csv.DictReader(open(a.selects, newline="")) if int(r["rating"] or 1) >= a.min_rating]
    missing = [r["select_id"] for r in rows if stem(r["clip"]) not in groups]
    rows = [r for r in rows if stem(r["clip"]) in groups]
    vert = [r["select_id"] for r in rows if is_vertical(r)]
    if not a.include_vertical:
        rows = [r for r in rows if not is_vertical(r)]
    for r in rows:
        r["_members"] = groups[stem(r["clip"])]
    small = [r["select_id"] for r in rows if not fills_frame(ex, r)]
    if a.skip_nonfilling:
        rows = [r for r in rows if r["select_id"] not in small]
    if a.rank_col:
        rows.sort(key=lambda r: (ORDER.index(r["category"]) if r["category"] in ORDER else 99, -float(r.get(a.rank_col) or 0)))
    else:
        rows.sort(key=lambda r: (ORDER.index(r["category"]) if r["category"] in ORDER else 99, -int(r["rating"]),
                                 order_start[stem(r["clip"])] + fr(float(r["t_in"]))))
    note = ("Section start (best first, ranked by " + a.rank_col + ")") if a.rank_col else None
    pos, nsec, renames = fill(ex, rows, a.name, a.gap, a.clip_gap, section_note=note, markers=a.markers, speed_col=a.speed_col)
    write(ex["seq"], a.out, a.bin or None)
    rj = os.path.splitext(a.out)[0] + ".renames.json"
    json.dump(renames, open(rj, "w"), ensure_ascii=False, indent=0); write_renames_tsv(renames, os.path.splitext(a.out)[0] + ".renames.tsv")
    print(f"{len(rows)} cuts, {nsec} sections, {pos / ex['fps'] / 60:.1f} min -> {a.out}; {len(renames)} renames after import -> {rj}")
    if vert:
        print(f"{len(vert)} vertical selects {'kept' if a.include_vertical else 'left out (vertical timeline only)'}:", ", ".join(vert[:20]))
    if small:
        print(f"{len(small)} selects don't fill the frame at 100 % {'(left out)' if a.skip_nonfilling else '(kept: ask the editor; --skip-nonfilling drops them)'}:",
              ", ".join(small[:20]))
    if missing:
        print(f"{len(missing)} selects skipped (clip not in export):", ", ".join(missing[:20]))


if __name__ == "__main__":
    main()
