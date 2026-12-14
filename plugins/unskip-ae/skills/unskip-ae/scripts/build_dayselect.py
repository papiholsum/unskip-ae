"""Day select (pass 1): whole-day coverage with junk removed, one take per moment,
trimmed usable runs. Learned from the editor's DAY 1 select (principles, not their picks).
Inputs: selects csv, inventory csv, grades_*.csv. Output: dayselect csv in timeline order."""
import csv, glob, re, argparse, datetime as dt, collections
ap = argparse.ArgumentParser()
ap.add_argument('--selects'); ap.add_argument('--inventory'); ap.add_argument('--grades-glob')
ap.add_argument('--out'); ap.add_argument('--late-cutoff', default='01:30')
ap.add_argument('--max-per-moment', type=int, default=2); ap.add_argument('--moment-min', type=float, default=3.0)
ap.add_argument('--head', type=float, default=2.0); ap.add_argument('--tail', type=float, default=1.0)
ap.add_argument('--min-len', type=float, default=2.5); ap.add_argument('--max-len', type=float, default=30.0)
ap.add_argument('--section-gap-min', type=float, default=12.0)
ap.add_argument('--min-section', type=int, default=5)
a = ap.parse_args()

inv = {r['clip']: r for r in csv.DictReader(open(a.inventory))}
grades = {}
for f in glob.glob(a.grades_glob):
    for r in csv.DictReader(open(f)): grades[r['select_id']] = r
JUNK = re.compile(r'\b(blur|blurry|soft|out of focus|defocus|focus hunt|sideways|rotated|nothing clear|murky|muddy|muddled|'
                  r'feet|shoes|shadow|bird|plane|sky only|floor|carpet|grass only|accidental|whip|obstruct|blocked)\b', re.I)
HEAD = re.compile(r'(?:first|opens?)\D{0,12}~?(\d+(?:\.\d+)?)\s*-?\s*(\d+(?:\.\d+)?)?\s*s\b', re.I)
TAIL = re.compile(r'last\s*~?(\d+(?:\.\d+)?)\s*s', re.I)
def clock(c):
    t = inv[c]['name_time']; return dt.datetime.strptime(t, '%Y-%m-%d %H:%M:%S') if t else None

rows, dropped = [], collections.Counter()
for s in csv.DictReader(open(a.selects)):
    cam, clip = s['camera'], s['clip']
    if cam not in ('C50', 'C80', 'Drone'): dropped['insta360'] += 1; continue
    iv = inv.get(clip)
    if not iv: dropped['no-inventory'] += 1; continue
    dur = float(iv['duration_s']); g = grades.get(s['select_id'], {})
    grade = g.get('grade', 'B'); what = g.get('what', '')
    if cam == 'C50' and dur < 5: dropped['c50-under-5s'] += 1; continue
    if grade == 'C' and JUNK.search(what): dropped['junk(C+defect)'] += 1; continue
    tin, tout = float(s['t_in']), float(s['t_out'])
    m = HEAD.search(s['notes']);
    if m and tin < 1.0: tin = max(tin, float(m.group(2) or m.group(1)))
    m = TAIL.search(s['notes']);
    if m: tout = min(tout, dur - float(m.group(1)))
    if re.search(r'last second', s['notes'], re.I): tout = min(tout, dur - 1.0)
    if tin < a.head: tin = min(a.head, max(tin, dur * 0.15))          # camera settling
    tout = min(tout, dur - a.tail)                                    # tail
    if tout - tin < a.min_len: dropped['too-short-after-trim'] += 1; continue
    if tout - tin > a.max_len: tout = tin + a.max_len
    rows.append(dict(select_id=s['select_id'], camera=cam, clip=clip, fps=iv['fps'], t_in=round(tin, 3), t_out=round(tout, 3),
                     grade=grade, rating=int(s['rating']), setup=g.get('setup', s['subject']), what=what or s['notes'][:60],
                     category=s['category'], clock=clock(clip), subject=s['subject']))

# merge overlapping ranges in the same clip
rows.sort(key=lambda r: (r['clip'], r['t_in'])); merged = []
for r in rows:
    p = merged[-1] if merged else None
    if p and p['clip'] == r['clip'] and r['t_in'] <= p['t_out'] + 1.0:
        p['t_out'] = max(p['t_out'], r['t_out']); p['grade'] = min(p['grade'], r['grade']); p['rating'] = max(p['rating'], r['rating'])
        p['select_id'] += '+' + r['select_id']; continue
    merged.append(dict(r))
rows = merged

# late night: after cutoff keep only A/B that aren't speaker/stage repeats
hh, mm = map(int, a.late_cutoff.split(':'))
def late(r):
    c = r['clock']
    return c and (c.hour < 6) and (c.hour * 60 + c.minute) >= hh * 60 + mm
keep = []
for r in rows:
    if r['camera'] != 'Drone' and late(r) and (r['grade'] == 'C' or re.search(r'speaker|stage|host', r['setup'])):
        dropped['late-night-repeat'] += 1; continue
    keep.append(r)
rows = keep

# one take per moment: same camera+setup within moment window -> keep best N
score = lambda r: ({'A': 3, 'B': 2, 'C': 1}[r['grade']], r['rating'], r['t_out'] - r['t_in'])
groups = collections.defaultdict(list)
for r in rows:
    if r['camera'] == 'Drone': groups[('drone', r['select_id'])].append(r); continue
    groups[(r['camera'], r['setup'])].append(r)
final = []
for k, rs in groups.items():
    rs.sort(key=lambda r: (r['clock'] or dt.datetime.min, r['t_in']))
    cluster = []
    def flush():
        cluster.sort(key=score, reverse=True)
        final.extend(cluster[:a.max_per_moment]); dropped['repeat-take'] += max(0, len(cluster) - a.max_per_moment)
    for r in rs:
        if cluster and r['clock'] and cluster[0]['clock'] and (r['clock'] - cluster[0]['clock']).total_seconds() > a.moment_min * 60:
            flush(); cluster = []
        cluster.append(r)
    if cluster: flush()

# sections by wall-clock gaps, then camera blocks inside each section
cams = [r for r in final if r['camera'] != 'Drone']; drone = [r for r in final if r['camera'] == 'Drone']
cams.sort(key=lambda r: (r['clock'], r['t_in'])); sec, last = 0, None
for r in cams:
    if last and (r['clock'] - last).total_seconds() > a.section_gap_min * 60: sec += 1
    r['section'] = sec; last = r['clock'] + dt.timedelta(seconds=float(inv[r['clip']]['duration_s']))
# fold tiny sections (< min ranges) into a neighbour so blocks stay meaningful
while True:
    cnt = collections.Counter(r['section'] for r in cams); ids = sorted(cnt)
    small = [x for x in ids if cnt[x] < a.min_section]
    if not small or len(ids) == 1: break
    x = small[0]; i = ids.index(x); tgt = ids[i - 1] if i > 0 else ids[i + 1]
    for r in cams:
        if r['section'] == x: r['section'] = tgt
ren = {x: i for i, x in enumerate(sorted(set(r['section'] for r in cams)))}
for r in cams: r['section'] = ren[r['section']]
sec = max(ren.values())
drone.sort(key=lambda r: (r['clip'], r['t_in']))
for r in drone: r['section'] = sec + 1
order = sorted(cams, key=lambda r: (r['section'], 0 if r['camera'] == 'C50' else 1, r['clock'], r['t_in'])) + drone
LABEL = {('C50', 'slow'): 'Caribbean', ('C80', 'slow'): 'Rose', ('Drone', 'rt'): 'Violet'}
with open(a.out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['n', 'section', 'camera', 'track', 'clip', 't_in', 't_out', 'dur', 'fps', 'label', 'grade', 'clock', 'setup', 'what', 'select_ids'])
    for i, r in enumerate(order, 1):
        slow = r['fps'].startswith('59')
        label = 'Violet' if r['camera'] == 'Drone' else ('Iris' if not slow else LABEL[(r['camera'], 'slow')])
        w.writerow([i, r['section'], r['camera'], 2 if r['camera'] == 'C80' else 1, r['clip'], r['t_in'], r['t_out'], round(r['t_out'] - r['t_in'], 2),
                    r['fps'], label, r['grade'], r['clock'].strftime('%H:%M:%S') if r['clock'] else '', r['setup'], r['what'], r['select_id']])
tot = sum(r['t_out'] - r['t_in'] for r in order)
print(f'kept {len(order)} ranges, {tot/60:.1f} real min, sections {sec+2}'); print('dropped', dict(dropped))
for s_ in sorted(set(r["section"] for r in order)):
    rs = [r for r in order if r['section'] == s_]
    print(s_, len(rs), f"{sum(r['t_out']-r['t_in'] for r in rs)/60:.1f}m", min(r['clock'] for r in rs if r['clock']).strftime('%H:%M') if rs[0]['clock'] else '', collections.Counter(r['camera'] for r in rs))
