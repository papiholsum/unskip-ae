# Glossary

Terms used across the AE rules. Source: combined AE brief §3 (`sources/`, private in this edition), plus house terms.
Method terms (optical flow, RANSAC, GCC-PHAT, forced alignment, loudness curve) and motion measures are in `tools.md` §8.

## Jobs, roles and timelines

- **AE mode / audit mode.** Preparing footage in the editor's project / studying someone else's project read-only (SKILL.md,
  `audit-mode.md`).
- **Film job / library job.** Selects feed one cut film (this editor's aftermovies) / a B-roll library reused by later edits
  (`selection.md` §1).
- **Stage job.** An event with a stage, a programme feed and iso cameras; the "on a stage job" rules follow the event, not the
  deliverable.
- **Lead / reviewer agents.** The agent running the job, which views frames itself / sub-agents judging contact sheets.
- **Story line.** A narrative thread (person, contest, arc) whose setup and payoff must both be selected.
- **Nest.** A sequence used as a clip; never flatten it. **Production:** Premiere projects sharing media.
- **Stringout.** Say which: *film* = every clip of one source, whole, in order, per camera per day; *house* also uses act and
  category stringouts of selects (`ae-prep.md` step 9).
- **Day reel** (library). `DAY N`: one selection pass per day, all cameras, sectioned by theme title cards.
- **Select; sub-select; piece.** A kept clip range; a select inside a long recording; one clip instance on a timeline.
- **Theme timeline.** Copies of selects on one subject. **Content timeline:** whole speech clips per subject.
- **Synced stack; multicam.** Continuous recording on V1, other cameras above where sound matches; a nested stack for switching
  angles.
- **Handles.** Film: extra source beyond the points. Library: the whole usable piece around the beat. **Beat:** the moment that
  makes a piece worth using.
- **Best-of / AE timeline** (house). About 90 moments per day trimmed to their peak; the timeline the editor opens. The full
  selects reel sits beside it as "(all selects)" (`best-of.md`).
- **Anchor** (house). A soundbite the film is built around; 8–12 candidates handed over, the editor locks 3–5 (playbook §4).
- **Seven footage categories** (house). The playbook's EMOTIONAL, MOVEMENT, PARTICIPATION, CINEMATIC, ATMOSPHERE, PEOPLE, FILLER
  (`playbook.md` §3).
- **Shots seen.** Film pieces not covered by a higher track.
- **Second crew; Day 0.** A separate camera team; the pre-event day.
- **Start marker.** A file touched when a session starts; `find … -newer` it lists anything written since. **Magazine:** a RED card.

## Grades and review

- **Hero / strong / backup** (= rating 3 / 2 / 1). Best of the day, works alone, could open a cut (film: at most about 5 % of
  selects; one per scene) / solid, likely used / usable cover.
- **Scene.** Same people, place and beat of the day.
- **Row; basis.** One graded moment in a selects list; how its grade was decided (agents only, measured, viewed).
- **Review trace.** `REVIEWED <YYMMDD>: <n> of <N> selected` or `… no selects: <reason>` per card (SEL-37).
- **Reject reason codes** (STUDY-B): DUP worse repeat, TECH slate or lens check, FRAME blocked or badly framed, SETTLE, DARK, DEAD,
  SOFT, TALK, SHAKE.
- **Soundbite.** One complete thought, 2–15 s. **A / B / C:** could open, turn or close a film / body or montage / fragment or
  bridge. **Call-out:** a 1–3 s shout. **Crowd reaction:** applause, cheering, laughter; pair it with its line.
- **[?]** A machine-transcript quote not yet heard.

## Picture and measurement

- **Edit point; settled frame.** An in or out; reframing stopped, focus landed, subject clear.
- **Contact sheet; burst.** A frame every ~4 s; frames of one range viewed together (range burst 8–14 frames; edge burst 11 frames
  over ±0.33 s).
- **Jolt; flash; whip pan.** A sudden knock in camera movement; one much brighter frame; a smearing fast pan.
- **Soft stretch; fast move; unstable; sway.** Low sharpness; high travel; wander off the smoothed path; that wander as % of
  width (1 % is clearly visible). Definitions and values: `tools.md` §7–8.
- **Log; LUT; clipped / crushed.** Flat recording for grading (house: Canon Log 2, D-Log); a preset that makes log look normal;
  pixels ≥ 250 / ≤ 4 on the 8-bit ungraded file.
- **Conform.** 59.94 played on a 23.976 timeline: 40 % speed (2.5× slow); 120 fps: 20 % (5×).

## Sound, sync and timecode

- **Programme feed (PGM); board mix.** The live switched cut; the near-dry desk mix (applause reads near zero).
- **Iso camera.** An isolated stage camera giving a clean single of the speaker.
- **Lav recorder** (e.g. DJI). Wireless recorder for interviews.
- **Lip sync; lag.** Mouth against voice; how late the sound is (positive = late). **SyncNet:** a lip-sync model.
- **Placed offset; residual.** Where a recorder file was put; the offset left after it.
- **Start TC; record-run; drop-frame.** First-frame timecode (where Premiere's stored value differs, it wins: provisional: STUDY-B);
  runs only while recording; skips frame numbers, written with `;`.
- **Times.** Seconds from the file's first frame; a TC (`10:58:11:09`) is source timecode as Premiere shows it. Never mix the two
  in one column (M-37).
