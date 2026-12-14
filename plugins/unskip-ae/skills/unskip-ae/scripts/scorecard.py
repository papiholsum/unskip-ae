"""Tally the playbook Section 11 scorecard from analysis reports (section '## 9. Playbook scorecard').

    python3 scorecard.py <report.md> [<report.md> ...]

A report's section 9 is a markdown table whose first column is the scorecard item and second column starts with
YES / PARTIAL / NO / N/A.  Fit % = (YES + 0.5 * PARTIAL) / (YES + PARTIAL + NO).
"""
import re, sys, os, collections


def tally(path):
    txt = open(path, encoding="utf-8", errors="ignore").read()
    m = re.search(r"\n## 9\..*?\n(.*?)\n## 10", txt, re.S)
    if not m:
        return None
    c = collections.Counter(); items = []
    for line in m.group(1).splitlines():
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(cells) < 3 or cells[0] in ("Item", "---") or set(cells[0]) <= set("-: "):
            continue
        v = cells[1].upper().replace("*", "")
        k = "YES" if v.startswith("YES") else "PARTIAL" if v.startswith("PARTIAL") else "NO" if v.startswith("NO") \
            else "N/A" if v.startswith("N/A") else "?"
        c[k] += 1; items.append((cells[0], k, cells[2] if len(cells) > 2 else ""))
    scored = c["YES"] + c["PARTIAL"] + c["NO"]
    fit = (c["YES"] + 0.5 * c["PARTIAL"]) / scored * 100 if scored else 0.0
    return {"counts": c, "fit": fit, "items": items}


def main(paths):
    print(f"{'report':40s} YES PART  NO N/A  ?  fit%")
    for p in paths:
        t = tally(p)
        name = os.path.basename(p)[:-3]
        if t is None:
            print(f"{name:40s} (no '## 9.' scorecard section)"); continue
        c = t["counts"]
        print(f"{name:40s} {c['YES']:3d} {c['PARTIAL']:4d} {c['NO']:3d} {c['N/A']:3d} {c['?']:2d}  {t['fit']:4.0f}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
