"""List what a project's 01_SOURCE holds and what Premiere can import, per card.  Read-only.

    python3 ingest_manifest.py "/Volumes/<DRIVE>/PROJECT-C" [--source 01_SOURCE] [--out DIR]

Writes to --out (default ~/.cache/unskip-ae/projects/<PROJECT>/ingest):
  manifest.tsv   kind, day, camera, card, ext, size_bytes, path      (kind: importable | dng | proxy | sidecar)
  cards.tsv      day, camera, card, importable, dng, proxy, sidecar  (the per-card plan; 'importable' = expected bin count)
  importable.txt one importable path per line, sorted (feed per-card lists to the Premiere import_media tool)
Layout assumed: 01_SOURCE/<day>/<camera>/<card>/... (PROJECT-C).  Hidden files and anything under *_Reports* are skipped.
DNG stills are listed but not importable (Premiere rejects them).  LRV/LRF are camera proxies; XML/CPF/MIF/SRT/PDF are sidecars.
"""
import argparse, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

PROXY_EXT = {"lrv", "lrf"}


def kind_of(ext):
    if ext in _common.MEDIA_EXT: return "importable"
    if ext in _common.UNSUPPORTED_STILLS: return "dng"
    if ext in PROXY_EXT: return "proxy"
    return "sidecar"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("--source", default="01_SOURCE"); ap.add_argument("--out")
    a = ap.parse_args()
    root = os.path.abspath(a.project); src = os.path.join(root, a.source)
    if not os.path.isdir(src):
        raise SystemExit(f"no {src}")
    out = a.out or os.path.join(_common.HOME, "projects", os.path.basename(root), "ingest"); os.makedirs(out, exist_ok=True)
    rows = []
    for dp, dns, fns in os.walk(src):
        dns[:] = sorted(d for d in dns if not d.startswith("."))
        if "_Reports" in dp:
            continue
        for fn in sorted(fns):
            if fn.startswith("."):
                continue
            p = os.path.join(dp, fn); ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
            day, cam, card = _common.source_parts(p, src)
            try:
                size = os.path.getsize(p)
            except OSError:
                size = -1
            rows.append((kind_of(ext), day, cam, card, ext, size, p))
    rows.sort(key=lambda r: r[6])
    with open(os.path.join(out, "manifest.tsv"), "w") as fh:
        fh.write("kind\tday\tcamera\tcard\text\tsize_bytes\tpath\n")
        for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    with open(os.path.join(out, "importable.txt"), "w") as fh:
        for r in rows:
            if r[0] == "importable": fh.write(r[6] + "\n")
    cards = collections.OrderedDict()
    for k, day, cam, card, ext, size, p in rows:
        c = cards.setdefault((day, cam, card), collections.Counter()); c[k] += 1; c["bytes_" + k] += max(0, size)
    with open(os.path.join(out, "cards.tsv"), "w") as fh:
        fh.write("day\tcamera\tcard\timportable\tdng\tproxy\tsidecar\timportable_gb\n")
        for (day, cam, card), c in sorted(cards.items()):
            fh.write(f"{day}\t{cam}\t{card}\t{c['importable']}\t{c['dng']}\t{c['proxy']}\t{c['sidecar']}\t{c['bytes_importable']/1e9:.1f}\n")
    kinds = collections.Counter(r[0] for r in rows); exts = collections.Counter((r[0], r[4]) for r in rows)
    days = collections.OrderedDict()
    for (day, cam, card), c in sorted(cards.items()):
        days.setdefault(day, collections.Counter())[cam] += c["importable"]
    gb = sum(max(0, r[5]) for r in rows if r[0] == "importable") / 1e9
    print(f"{root}\n  cards: {len(cards)} · shoot-day folders: {len(days)} · importable: {kinds['importable']} files ({gb:,.0f} GB)"
          f" · dng (not importable): {kinds['dng']} · proxies skipped: {kinds['proxy']} · sidecars skipped: {kinds['sidecar']}")
    print("  by extension: " + ", ".join(f"{e} {n}" + ("" if k == "importable" else f" ({k})") for (k, e), n in sorted(exts.items(), key=lambda x: (-x[1]))))
    for day, cams in days.items():
        print(f"  {day}: " + ", ".join(f"{cam} {n}" for cam, n in cams.items()))
    print(f"  -> {out}/cards.tsv, manifest.tsv, importable.txt")


if __name__ == "__main__":
    main()
