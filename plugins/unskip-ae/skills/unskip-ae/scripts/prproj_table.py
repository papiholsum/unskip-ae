#!/usr/bin/env python3
"""Read a Premiere .prproj into a clip table (audit-mode.md step 4; TOOL-20). Stdlib only. Never opens Premiere.

    python3 -I prproj_table.py PROJECT.prproj --out DIR [--sequence NAME_SUBSTRING ...]

The project is COPIED into DIR, the copy's md5 checked against the original, then gunzipped and parsed (TOOL-3); the
original is only read. Writes:
  DIR/clips.csv    one row per clip on a timeline: bin path, sequence, track (V1, A2...), index, clip name on the timeline,
                   source media path, sequence start/end s, source in/out s, label, marker count, disabled
  DIR/markers.csv  sequence and clip markers: owner, name, comment, start s, duration s, colour
  DIR/bins.csv     every project item: bin path, kind (bin / clip / sequence), name, label, media path
and prints a summary per sequence. Times are seconds (Premiere ticks / 254016000000).
Labels: Premiere stores an index (BE.Prefs.LabelColors.N); the name comes from the default label set below, which the
user can rename in Premiere's preferences, so the index is kept too.
"""
import argparse, csv, gzip, hashlib, json, os, shutil, sys
import xml.etree.ElementTree as ET
from collections import Counter

TPS = 254016000000
# Premiere default label names by index (Preferences > Labels); verified against a project, see tools.md §1
LABELS = ["Violet", "Iris", "Caribbean", "Lavender", "Cerulean", "Forest", "Rose", "Mango",
          "Purple", "Blue", "Teal", "Magenta", "Tan", "Green", "Brown", "Yellow"]
PPRO = {4281828977: "Green", 4281740498: "Red", 4289825711: "Purple", 4280578025: "Orange",
        4281049552: "Yellow", 4294967295: "White", 4294741314: "Blue", 4292277273: "Cyan"}


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class Project:
    def __init__(self, xml_bytes):
        self.root = ET.fromstring(xml_bytes)
        self.ids = {}
        for e in self.root:
            for k in ("ObjectID", "ObjectUID"):
                if e.get(k):
                    self.ids[e.get(k)] = e

    def deref(self, e):
        return None if e is None else self.ids.get(e.get("ObjectRef") or e.get("ObjectURef"))

    def label(self, e):
        v = e.findtext(".//asl.clip.label.name") or e.findtext(".//Column.PropertyText.Label") or ""
        if not v.startswith("BE.Prefs.LabelColors."):
            return ""
        i = int(v.rsplit(".", 1)[1])
        return f"{LABELS[i] if i < len(LABELS) else '?'} ({i})"

    def markers(self, owner_el):
        ms = self.deref(owner_el.find(".//MarkerOwner/Markers")) if owner_el is not None else None
        out = []
        for m in (ms.findall("Markers/Marker") if ms is not None else []):
            mk = self.deref(m.find("Second"))
            raw = mk.findtext("DVAMarker") if mk is not None else None
            if not raw:
                continue
            d = json.loads(raw)["DVAMarker"]
            col = next((json.loads(c["mValue"]).get("color") for c in d.get("mCuePointList", []) if c["mKey"].startswith("keywordExtDVA")), None)
            out.append(dict(name=d.get("mName", ""), comment=d.get("mComment", ""),
                            start_s=round(d.get("mStartTime", {}).get("ticks", 0) / TPS, 3),
                            dur_s=round(d.get("mDuration", {}).get("ticks", 0) / TPS, 3), colour=PPRO.get(col, col or "")))
        return out

    def media_path(self, clip):
        src = self.deref(clip.find("Clip/Source")) if clip is not None else None
        med = self.deref(src.find(".//Media")) if src is not None else None
        if med is None:
            seq = self.deref(src.find(".//Sequence")) if src is not None else None
            return ("sequence: " + seq.findtext("Name")) if seq is not None else ""
        return med.findtext("ActualMediaFilePath") or med.findtext("FilePath") or med.findtext("Title") or ""

    def tree(self):
        """Walk bins from the root: yield (bin_path, kind, name, element)."""
        root = next(e for e in self.root if e.tag == "RootProjectItem")
        def walk(item, path):
            for it in item.findall("ProjectItemContainer/Items/Item"):
                ch = self.deref(it)
                if ch is None:
                    continue
                name = ch.findtext("ProjectItem/Name") or ""
                if ch.tag == "BinProjectItem":
                    yield path, "bin", name, ch
                    yield from walk(ch, path + "/" + name)
                elif ch.tag == "ClipProjectItem":
                    yield path, "item", name, ch
        yield from walk(root, "")

    def sequence_of_item(self, cpi):
        mc = self.deref(cpi.find("MasterClip"))
        for c in (mc.findall("Clips/Clip") if mc is not None else []):
            clip = self.deref(c)
            src = self.deref(clip.find("Clip/Source")) if clip is not None else None
            if src is not None and src.tag.endswith("SequenceSource"):
                return self.deref(src.find("SequenceSource/Sequence"))
        return None


def read(prproj, out, only=None):
    os.makedirs(out, exist_ok=True)
    cp = os.path.join(out, os.path.basename(prproj))
    shutil.copy2(prproj, cp)
    if md5(cp) != md5(prproj):
        sys.exit(f"copy of {prproj} does not match the original: stopping")
    raw = open(cp, "rb").read()
    p = Project(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)

    bins, seqs = [], []
    for path, kind, name, el in p.tree():
        seq = p.sequence_of_item(el) if kind == "item" else None
        mpath = ""
        if kind == "item" and seq is None:
            mc = p.deref(el.find("MasterClip")); c0 = p.deref(mc.find("Clips/Clip")) if mc is not None else None
            mpath = p.media_path(c0)
        bins.append(dict(bin=path or "/", kind="bin" if kind == "bin" else "sequence" if seq is not None else "clip",
                         name=name, label=p.label(el), media=mpath))
        if seq is not None:
            seqs.append((path or "/", name, seq))

    clips, markers = [], []
    for path, name, seq in seqs:
        if only and not any(o.lower() in name.lower() for o in only):
            continue
        for m in p.markers(seq):
            markers.append(dict(sequence=name, owner="sequence", **m))
        for tg in seq.findall("TrackGroups/TrackGroup"):
            grp = p.deref(tg.find("Second"))
            if grp is None:
                continue
            kind = "V" if grp.tag.startswith("Video") else "A" if grp.tag.startswith("Audio") else "D"
            for tr in grp.findall("TrackGroup/Tracks/Track"):
                track = p.deref(tr)
                if track is None:
                    continue
                tname = f"{kind}{int(tr.get('Index')) + 1}"
                for ti in track.findall(".//ClipItems/TrackItems/TrackItem"):
                    item = p.deref(ti)
                    if item is None or not item.tag.endswith("ClipTrackItem"):
                        continue
                    t = item.find("ClipTrackItem/TrackItem")
                    sub = p.deref(item.find("ClipTrackItem/SubClip"))
                    clip = p.deref(sub.find("Clip")) if sub is not None else None
                    cl = clip.find("Clip") if clip is not None else None
                    cname = sub.findtext("Name") if sub is not None else ""
                    cm = p.markers(cl) if cl is not None else []
                    for m in cm:
                        markers.append(dict(sequence=name, owner=f"{tname} {cname}", **m))
                    clips.append(dict(
                        bin=path, sequence=name, track=tname, index=int(ti.get("Index")), clip=cname,
                        media=p.media_path(clip),
                        seq_start_s=round(int(t.findtext("Start") or 0) / TPS, 3), seq_end_s=round(int(t.findtext("End") or 0) / TPS, 3),
                        src_in_s=round(int(cl.findtext("InPoint") or 0) / TPS, 3) if cl is not None else "",
                        src_out_s=round(int(cl.findtext("OutPoint") or 0) / TPS, 3) if cl is not None else "",
                        label=p.label(clip) if clip is not None else "", markers=len(cm),
                        disabled=item.findtext("ClipTrackItem/Disabled") == "true" or t.findtext("Disabled") == "true"))

    def dump(fn, rows, cols):
        with open(os.path.join(out, fn), "w", newline="") as fh:
            w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rows)
    dump("clips.csv", clips, ["bin", "sequence", "track", "index", "clip", "media", "seq_start_s", "seq_end_s",
                              "src_in_s", "src_out_s", "label", "markers", "disabled"])
    dump("markers.csv", markers, ["sequence", "owner", "name", "comment", "start_s", "dur_s", "colour"])
    dump("bins.csv", bins, ["bin", "kind", "name", "label", "media"])
    os.remove(cp)
    return bins, seqs, clips, markers


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prproj"); ap.add_argument("--out", required=True); ap.add_argument("--sequence", nargs="*")
    a = ap.parse_args()
    bins, seqs, clips, markers = read(a.prproj, a.out, a.sequence)
    k = Counter(b["kind"] for b in bins)
    print(f"{k['bin']} bins, {k['clip']} clips, {k['sequence']} sequences; {len(clips)} timeline clips, {len(markers)} markers -> {a.out}")
    per = Counter((c["bin"], c["sequence"], c["track"][0]) for c in clips)
    for path, name, _ in seqs:
        if per[(path, name, "V")] or per[(path, name, "A")]:
            print(f"  {path.rstrip('/')}/{name}: {per[(path, name, 'V')]} video, {per[(path, name, 'A')]} audio")


if __name__ == "__main__":
    main()
