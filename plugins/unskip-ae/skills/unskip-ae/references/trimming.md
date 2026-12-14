# Trimming: in points, out points, beats and handles

Source: combined AE brief §9 and Trees C and D (`sources/`, private in this edition). Marks as in SKILL.md. Threshold
values live in one place only: `tools.md` §7. Fault checks at the edges (motion, focus, flash) are in `motion-focus-sync.md`.

**The core finding:** both studied AEs chose clips well and edit points badly. STUDY-A: the every-frame check moved 48 ins later and
55 outs earlier. STUDY-B: viewing re-trimmed 84 of 127 heroes; edge bursts moved 17 more that had already been viewed.

Contents: 1 What each kind of evidence catches · 2 TRIM rules · 3 "Sharp" and "settled" · 4 Lengths · 5 Keeping a flagged
point · 6 Tree C · 7 Tree D · 8 Beat markers (library) · 9 The editor's trims · 10 Slow-motion re-select

---

## 1. What each kind of evidence catches

| Evidence | Finds | Misses |
|---|---|---|
| Contact sheet | which clip; black, subject gone | where the moment starts, peaks, ends |
| Range burst (STUDY-A 12–14 stills from −2 s to +4.5 s; STUDY-B 8 frames) | empty in, out on a back, a better beat past the out | bumps, focus breaths, flashes, reframe tails |
| Edge burst (11 frames, ±0.33 s) | whips, turn-aways, blocking, flare | a better moment elsewhere |
| Every frame plus measurement | settling, focus arriving, flash, whip starting (STUDY-A median move 0.43 s) | a better moment elsewhere |

Fix content on bursts first, then edges. Measurement nominates, the eye decides (MOT-6). `frames.py --strip START DUR` and
`--times` produce the bursts.

## 2. TRIM rules

### Finding the range
- **TRIM-1. Find the peak first, then set in and out around it; scrub to the last frame before the out, and sample the whole
  length of a long clip.** *Why:* editors cut for the peak; attention fades, footage does not.
- **TRIM-2. One event in a long range: the select is the event.** Film: cut to it. Library: keep the piece as the handle and mark
  the beat (TRIM-3); a piece over 30 s is kept only as a handle with its beat marked.
- **TRIM-3. Several peaks in one long take: two versions.**
  - *Film job:* one select per peak (3–6 s, STUDY-A figure); a second beat is its own piece unless under about 5 s away with nothing
    blocking. *Why:* editors use 1–4 s per shot.
  - *Library job:* one piece; split only around a defect or dead stretch. Every hero and strong piece gets a beat marker at its
    peak (one per beat), whatever its length; a piece over 30 s must have one. Format: §8.
  - *When:* by deliverable. Cause: project.
- **TRIM-4. Keep one continuous move whole: one move with a destination = one select; a person who peaks several times =
  several.** *Why:* two fragments of a push-in do not cut together.
- **TRIM-5. Never bridge two beats across a blocked frame, a whip or a soft stretch.** *Why:* it reads as unchecked.

### The in point
- **TRIM-6. Start on the first frame where the subject is clear and the camera settled (§3); if the moment starts before the
  settle, start at the moment, on the first sharp frame.** *Why:* the first frame is read most consciously; a settled empty
  frame loses the moment.
- **TRIM-7. Wait for the reframe to finish (0.3–0.8 s of travel, STUDY-A figure).** *Why:* the most common full-rate fault.
- **TRIM-8. Wait for focus to land on the detail that matters (0.2–0.7 s after a reframe, STUDY-A figure).** *Why:* softness cannot
  be graded away.
- **TRIM-9. Look at the 2 s before the in (STUDY-A figure); if the action is under way, move the in earlier.**
- **TRIM-10. Keep the head of a camera move that is itself the shot, if clean.**

### The out point
- **TRIM-11. End after the action lands and the reaction ends, not at the next camera move.** *E.g.* ten of the STUDY-A AE's best
  ranges stopped just before the strongest frame.
- **TRIM-12. Look at frames +1.5, +3 and +4.5 s past the out and listen to them (STUDY-A figures); extend only if the action
  continues.**
- **TRIM-13. End before the camera leaves (whip, tilt, zoom-out) and before the subject leaves, turns or is covered.**
- **TRIM-14. On stage or ceremony clips, listen for applause or laughter before locking the out; if the picture fails first, cut
  clean and note the reaction time.** *Why:* a reaction ends a stage moment, usually 1–3 s after the action (STUDY-A figure).

### Both ends
- **TRIM-15. Both points sit on a sharp, settled frame, off bumps, blur, focus pulls, reframes, flashes, covered subjects, the
  file end and the operator's tells (whip, hand over the lens, tip to the floor).** *Why:* a cut on a bump reads as an error.
- **TRIM-16. View the edges of every chosen range, 0.33 s either side, not just its middle.** *E.g.* STUDY-B edge bursts changed 13 %
  of heroes; STUDY-A's 14-frame bursts moved 30 % of rows. A measured flag here forces a move; the edge check views every frame of
  the outer 1 s (MOT-1).
- **TRIM-17. A point inside a steady move is fine: even speed, no jolt within about 0.33 s (STUDY-A figure), subject sharp.** *Why:*
  the rule bans faults, not movement.
- **TRIM-18. Keep motion blur that belongs to the action.**
- **TRIM-19. Never cut in a focus pull, breath (0.2–0.5 s dip) or hunt; keep a breath about 0.5 s away (STUDY-A figures).**
  (provisional: STUDY-A)
- **TRIM-20. Move a point until a photographer's flash is at least three frames away; ignore LED walls and light shows.**
  *Why:* a flash at the cut is a white pop. (provisional: STUDY-A)
- **TRIM-21. Do the slow-motion arithmetic: 59.94 fps on a 23.976 timeline plays at 40 %, 2.5× longer (120 fps → 20 %, 5×).**
  *Why:* faults last 2.5× too; real-time reactions need 3–6 real seconds (STUDY-A figure).
- **TRIM-22. Write the playback rate in each select (real time / 40 % / 20 %).** *Why:* the same camera can be slowed one day and
  real time the next. (provisional: STUDY-B)
- **TRIM-23. Directed shots: start after "action", stop before direction resumes.**

### Handles and file limits
- **TRIM-24. Handles: two versions.**
  - *Film job:* keep selects as through-edits in a stringout of whole clips; never export trimmed files; for trimmed
    deliverables add at least 1 s each side (STUDY-A figure).
  - *Library job:* pieces are bladed and exported for reuse without the source; the long piece is the handle, beat marked.
  - *When:* by deliverable. Cause: project.
- **TRIM-25. Never set an out past the file's last frame; never let a trim silently drop a described beat.**
- **TRIM-26. No clean frame: keep with a note ("needs stabilising or slow motion") or downgrade.** *Why:* a forced trim cuts the
  moment.
- **TRIM-27. Log every moved point: old range, new range, what was seen.**

## 3. "Sharp" and "settled" in numbers

Frames 1,920 px wide. Observed clean values (STUDY-A): sharpness 85–105 % of the shot's 90th percentile; travel 0–8 px/frame.
Working test for an in (STUDY-A): sharpness at or above the soft floor (72 %); travel under 12 px/frame and no longer falling over
the next 0.33 s. Never decide on a number alone. All thresholds: `tools.md` §7.

## 4. Lengths

| Job | Length |
|---|---|
| Film (STUDY-A) | target selects median 7.3 s, middle half 4.7–10.0 s; 3–6 s for a reaction or detail; over 10 s needs one continuous move (10–20 s) or a reason; over 30 s always a reason |
| Library (STUDY-B) | beat (marked): hero beats median 14.0 s, none over 25 s. Piece = the handle; over 30 s only as a handle with its beat marked |
| STUDY-B AE pieces (observed) | RED 17.6 s timeline (7.0 s real), R1 11.2 s, drone 15.8 s, M-CAM 14.0 s, Osmo 49.8 s |

**House note (not a conflict):** a *select* (the logged range, with handles) is longer than a *best-of pick*. The best-of AE
timeline trims each pick to its peak, 2–6 s by category (`best-of.md`; editor feedback 2026-11-04), and the house's finished
shots average 1.2–1.8 s. Log selects at the film lengths above; trim to the peak only in the best-of pass.

## 5. Keeping a flagged point

Keep it after viewing when the softness is relative, the blur is the subject's motion, a steady move has no calmer frame, the
"jolt" is the subject, or the "flash" is a light show. A flag means look; never move a point unseen.

## 6. Tree C: one piece or several?
1. Speech that matters, or one continuous move to a destination → one piece.
2. A defect, block, whip or soft stretch between beats → split around it.
3. Several beats with dead time between: *film:* one select per peak (3–6 s); two beats under ~5 s apart, nothing blocking →
   one. *Library:* one piece, a beat marker per peak.
4. Continuous event → whole plus reaction selects. (provisional: STUDY-A)
5. Very long clip → sample all of it.

## 7. Tree D: trim
1. Find the peak; scrub to the end.
2. **In:** start of the moment; subject clear, focus landed (≥ 72 %), reframe done (< 12 px/frame); a moment starting in a move
   keeps it.
3. Fails → move later, minimally; log it.
4. **Out:** after the action or reaction lands, before camera or subject leaves.
5. View and hear +1.5, +3, +4.5 s past the out: better beat → extend; action continuing past a blocking frame → a second piece,
   not a bridge (TRIM-5).
6. View every frame of the first and last second (MOT-1); a fault in the 0.33 s inside an edge (whip, body over the lens, flare,
   turning away, measured flag) → move past it.
7. Flash within two frames → three frames away (provisional: STUDY-A). Point inside a steady move → keep.
8. Length: *film:* reaction 3–6 s; under 2 s needs a reason; over 10 s a move or a reason; over 30 s always a reason.
   *Library:* a beat marker at each peak of every hero and strong piece; a piece over 30 s must have at least one.
9. Out before the last frame; TC per TOOL-15; playback rate written (provisional: STUDY-B).
10. After a re-trim, re-read the description; say if a beat dropped.

## 8. Beat markers (library job)

**This editor (v2.3.0): no markers in Premiere.** Beats stay in `selects.csv` only: one row per beat, as below. The
piece on the timeline is the cut clip. Write beats as markers only if the editor asks (`selects_to_markers.py`).

Marker name `BEAT <grade>: <what happens>`, duration covering the beat, one per beat, on every hero and strong piece. In the
selects table, one row per beat, repeating the piece's in, out and grade on each (`checklists.md` §6).

## 9. The editor's own trims (PROJECT-E review, 2026-12-11)

Learned from comparing the editor's hand edits with Claude's build. Compare on source media time from pproTicks, then sharpness,
frame-difference and shift profiles ±1.2 s around each edge, then strips of the outliers only.
- **Long real-time pieces go to 10–35 s.** Heads start where the move reveals the subject, not at 0. A long take with a dead middle is
  split into two pieces.
- **Detail that will be slowed** (office detail at 50 %) uses 2–8 s of media (4–16 s on screen).
- **Their cuts are mostly clean** (61 of 64 edges). The three misses below are worth checking in every frame QC of hand trims:
  - a foreground hand or sleeve over the lens on the in frame;
  - a page turn mid-motion;
  - a tripod bump in the last second.
- **Edge trims proposed from the profiles: accept them only after viewing.** The measure flags a subject's own movement (a head turn,
  a laugh) as unsettled. On a reveal move it can pick a frame after the subject has turned away (RB V2088).

## 10. Re-select at slow speed (only when the editor asks for slow motion)

When a high-frame-rate clip is slowed (`motion-focus-sync.md` §10), choose the strongest moment again at the slowed speed:
- **Window:** inside the agents' beat, on a 10-frame grid. Target 60 source frames (6.26 s on screen at 40 %), so the piece is about
  3–10 s on the timeline and centred on the peak.
- **Shake shows more when slowed.** Tighten to 30 frames (3.13 s) on a jolt, or when more than 5 % of frames are soft or unstable.
  Downgrade one grade when no clean 30-frame window exists.
- **In and out are identical** across the stringouts, theme timelines and BEST_OF.
- Slowing changes timeline lengths a lot. Long library handles (median about 15 s real time) became 6.26 s windows, so theme timelines got
  shorter, while stringouts of 59.94 clips play 2.5× longer (RB HQ went from 104 to 209 min). Say so in the read-me.
