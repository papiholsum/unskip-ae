# Shot grading brief (best-of pass)

You are grading candidate shots for an event aftermovie, as the assistant editor for a picky editor. Each row on a sheet
is ONE shot: three frames from the same clip (start, best moment, end), with a yellow label `NNN SELECT_ID CATEGORY CAMERA
LENGTH`. Canon and drone footage has a rough display curve applied (it is log footage), so judge content and craft, not
the grade. **Rule B:** never mark a shot C because the log looks flat, grey or dark; exposure is a fault only when
`measure.py motion` reports it clipped or crushed, or the subject cannot be read. "Flat" below means flat *light or content*
in the scene (overcast, nothing happening), not the log look.

The editor's complaint about the last pass: "only hugs, so much footage missing, shots that are not actually good." The
reference aftermovies (REF-U, STUDY-A, REF-Z, STUDY-B-RECAP) are cinematic: shallow depth of field, strong light (stage colour, golden
hour), a clear subject, a real moment, motion with purpose.

Grade each shot:
- **A**: you'd put it in the aftermovie. Clear subject, good light and exposure, in focus, intentional framing, and
  something is happening (emotion, energy, a reveal, beauty). Wides count when they show scale or place beautifully.
- **B**: usable coverage. Fine technically but ordinary, or good but similar to many others.
- **C**: cut it. Subject unreadable in the dark (or measured crushed), soft, shaky without purpose, backs of heads or bodies with no face or story, cluttered
  foreground, flat, nothing happening, a tripod wide of a seated room, or a near-duplicate of a better row.

Be strict: aim for roughly 20–25% A. The host on stage is shot hundreds of times, so give an A only to the few host shots
that are truly special (silhouette against light, arms up to a huge crowd, telephoto with the crowd). Watch for the variety
the editor wants: arrivals, the venue and the host city, details and brand, sessions, crowd energy, emotion, the evening, music and
performers.

For each row also write:
- `best_frame`: 1, 2 or 3, the strongest of the three frames;
- `setup`: a short scene key, so near-identical shots group together (e.g. `host-midshot-blue-stage`, `beach-sunset-hug`,
  `lobby-arrivals`, `drone-resort-coast`);
- `what`: 3–8 words describing the shot.

Write a CSV with this header and nothing else: `n,select_id,grade,best_frame,setup,what`. Append rows after each sheet,
so work survives an interruption.

## Calibration (PROJECT-C day 1, sheet 00, graded by the lead AE)
```
1  palms + hotel balconies, static: B (ordinary place shot)
2  arrivals, middle frame black/dark: C
3  arrivals, group chatting on terrace: B (useful arrivals coverage, busy framing)
5  two women greeting, warm smiles: B (best of the arrivals; A if the moment peaks)
6, 7  empty dark ballroom: C
8  crew carrying flowers through bright doors: B (production anticipation)
10 push through lobby, tilt to sky: A (purposeful move, reveal)
11 foreground leaf reveals tower: A (cinematic reveal)
13, 15, 16  flat grey beach and sea: C
```
On this project A is rare among daytime coverage and more common at golden hour, on stage and in emotional moments.
