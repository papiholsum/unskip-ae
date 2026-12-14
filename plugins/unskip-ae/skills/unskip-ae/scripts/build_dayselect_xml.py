#!/usr/bin/env python3
"""Assemble a DAY SELECT timeline (FCP7 xmeml) for one-call import_fcp_xml into the open project.
Layout from dayselect.csv (build_dayselect.py): sections in order, a --gap of black between sections,
C50/Drone on V1, C80 on V2 (column `track`), clip label from column `label`, a point marker per section.
--export is a Premiere export_as_fcp_xml of the day stringout (gives exact <file> refs / audio layout).
Sequence is written at --tb (24 ntsc = 23.976) 4K; source time is carried exactly by pproTicksIn/Out."""
import argparse, copy, csv, os, re, uuid
import xml.etree.ElementTree as ET
TPS = 254016000000
PPRO_WHITE = 4294967295
def stem(n): return os.path.splitext(n)[0] if re.search(r"\.(mxf|mp4|mov)$", n, re.I) else n
def sub(p, t, x=None):
    e = ET.SubElement(p, t)
    if x is not None: e.text = str(x)
    return e
def set_rate(el, tb):
    for r in el.iter("rate"):
        r.find("timebase").text = str(tb); r.find("ntsc").text = "TRUE"
ap = argparse.ArgumentParser()
ap.add_argument("--export", required=True); ap.add_argument("--plan", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--name", required=True)
ap.add_argument("--tb", type=int, default=24); ap.add_argument("--slowmo", type=float, default=0, help="speed %% for 59.94 sources, e.g. 40 (=23.976/59.94); 0 = real time"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--gap", type=float, default=5.0)
a = ap.parse_args()
fps = a.tb * 1000 / 1001; fr = lambda s: int(round(s * fps))
tree = ET.parse(a.export); seq = tree.getroot().find("sequence")
vt = seq.findall("media/video/track"); at = seq.findall("media/audio/track")
byid, files, groups = {}, {}, {}
for kind, tracks in (("video", vt), ("audio", at)):
    for ti, tr in enumerate(tracks):
        for ci in tr.findall("clipitem"):
            byid[ci.get("id")] = (kind, ti, ci)
            f = ci.find("file")
            if f is not None and len(f): files[f.get("id")] = copy.deepcopy(f)
for ci in vt[0].findall("clipitem"):
    mem = [byid[l.findtext("linkclipref")] for l in ci.findall("link") if l.findtext("linkclipref") in byid]
    if not any(m[2] is ci for m in mem): mem.insert(0, ("video", 0, ci))
    groups[stem(ci.findtext("name"))] = mem
for tr in vt + at:
    for e in tr.findall("clipitem") + tr.findall("transitionitem") + tr.findall("generatoritem"): tr.remove(e)
for m in seq.findall("marker"): seq.remove(m)
while len(vt) < 2:   # need V2
    nt = copy.deepcopy(vt[0]); seq.find("media/video").insert(list(seq.find("media/video")).index(vt[-1]) + 1, nt)
    vt = seq.findall("media/video/track")
seq.find("rate/timebase").text = str(a.tb); seq.find("rate/ntsc").text = "TRUE"
fmt = seq.find("media/video/format")
if fmt is not None: set_rate(fmt, a.tb)
tcr = seq.find("timecode/rate")
if tcr is not None: tcr.find("timebase").text = str(a.tb)
rows = list(csv.DictReader(open(a.plan)))
if a.limit: rows = rows[:a.limit]
missing = [r["n"] for r in rows if stem(r["clip"]) not in groups]
pos, sec, nid, seen, markers, cnt = 0, None, [0], set(), [], {}
for r in rows:
    if stem(r["clip"]) not in groups: continue
    if sec is not None and r["section"] != sec: pos += fr(a.gap)
    if r["section"] != sec:
        sec = r["section"]; rs = [x for x in rows if x["section"] == sec]
        markers.append((pos, f'▶ Section {int(sec)+1} · {rs[0]["clock"][:5] or "drone"} · {len(rs)} clips',
                        "cameras: " + ", ".join(sorted(set(x["camera"] for x in rs)))))
    # snap the in-point to the SOURCE frame grid so video and audio in-points agree (no +/- sync badges)
    # 23.976 seq frame = 10594584000 ticks; 59.94 source frame = 4237833600. They share a boundary every 2 seq frames,
    # so for 60p sources snap the in-point to an even sequence frame; then <in>, pproTicksIn and the source grid all agree.
    step = 2 if str(r.get("fps", "")).startswith("59") else 1
    fin = int(round(float(r["t_in"]) * fps / step)) * step
    tin_ticks = fin * 10594584000; tin, tout = tin_ticks / TPS, float(r["t_out"])
    ln = fr(tout) - fin; fout = fin + ln
    slow = a.slowmo and step == 2
    tl_len = int(round(ln * 100.0 / a.slowmo)) if slow else ln
    if ln <= 0: continue
    vtrack = int(r["track"]) - 1
    newids = []
    for kind, ti, ci in groups[stem(r["clip"])]:
        if slow and kind == "audio": continue          # slowed camera audio is unusable; picture only
        nid[0] += 1; newids.append((kind, vtrack if kind == "video" else ti, ci, f"clipitem-{nid[0]}"))
    for kind, ti, ci, newid in newids:
        c = copy.deepcopy(ci); c.set("id", newid)
        c.find("name").text = f'D1S_{int(r["n"]):03d} {stem(r["clip"])}'
        cr = c.find("rate"); cr.find("timebase").text = str(a.tb); cr.find("ntsc").text = "TRUE"
        for tag, v in (("start", pos), ("end", pos + tl_len), ("in", fin), ("out", fout)): c.find(tag).text = str(v)
        if slow and kind == "video":
            for f0 in c.findall("filter"):
                if f0.findtext("effect/effectid") == "timeremap": c.remove(f0)
            flt = sub(c, "filter"); ef = sub(flt, "effect")
            sub(ef, "name", "Time Remap"); sub(ef, "effectid", "timeremap"); sub(ef, "effectcategory", "motion")
            sub(ef, "effecttype", "motion"); sub(ef, "mediatype", "video")
            for pid, val in (("variablespeed", 0), ("speed", a.slowmo), ("reverse", "FALSE"), ("frameblending", "FALSE")):
                pr = sub(ef, "parameter", None); pr.set("authoringApp", "PremierePro"); sub(pr, "parameterid", pid); sub(pr, "name", pid)
                if pid == "speed": sub(pr, "valuemin", -100000); sub(pr, "valuemax", 100000)
                sub(pr, "value", val)
        if c.find("pproTicksIn") is not None:
            c.find("pproTicksIn").text = str(tin_ticks); c.find("pproTicksOut").text = str(tin_ticks + ln * 10594584000)
        f = c.find("file")
        if f is not None:
            fid = f.get("id"); i = list(c).index(f); c.remove(f)
            nf = copy.deepcopy(files[fid]) if fid not in seen and fid in files else ET.Element("file", {"id": fid})
            seen.add(fid); c.insert(i, nf)
        for e in c.findall("link") + c.findall("marker"): c.remove(e)
        lb = c.find("labels")
        if lb is None: lb = sub(c, "labels")
        for e in list(lb): lb.remove(e)
        sub(lb, "label2", r["label"])
        (vt if kind == "video" else at)[ti].append(c)
        cnt[(kind, ti)] = cnt.get((kind, ti), 0) + 1
    for kind, ti, ci, newid in newids:
        tr = (vt if kind == "video" else at)[ti]; c = [x for x in tr.findall("clipitem") if x.get("id") == newid][0]
        anc = c.find("logginginfo"); k = list(c).index(anc) if anc is not None else len(c)
        for k2, t2, _, id2 in newids:
            l = ET.Element("link"); sub(l, "linkclipref", id2); sub(l, "mediatype", k2); sub(l, "trackindex", t2 + 1)
            sub(l, "clipindex", cnt[(k2, t2)]); c.insert(k, l); k += 1
    pos += tl_len
tc = seq.find("timecode"); k = list(seq).index(tc) + 1 if tc is not None else len(seq)
for p, nm, cm in markers:
    m = ET.Element("marker"); sub(m, "comment", cm); sub(m, "name", nm); sub(m, "in", p); sub(m, "out", -1)
    sub(m, "pproColor", PPRO_WHITE); seq.insert(k, m); k += 1
seq.find("name").text = a.name; seq.find("duration").text = str(pos)
if seq.find("uuid") is not None: seq.find("uuid").text = str(uuid.uuid4())
tree.write(a.out, encoding="UTF-8", xml_declaration=True)
s = open(a.out, encoding="utf-8").read().replace("?>", "?>\n<!DOCTYPE xmeml>", 1); open(a.out, "w", encoding="utf-8").write(s)
print(f"{len(rows)-len(missing)} cuts, {len(markers)} sections, {pos/fps/60:.1f} min -> {a.out}")
if missing: print("missing from export:", missing)
