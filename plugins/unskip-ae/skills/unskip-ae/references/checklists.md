# Workflow rules and checklists

The phase-by-phase workflow rules (WF), the first-session routine, and every checklist from the combined AE brief §1.4, §6,
§12.6, §15 and §18.3 (`sources/`, private in this edition). The house step-by-step commands are in `ae-prep.md`; this file
says what must be true at each stage. Marks as in SKILL.md.

Contents: 1 First session on a new project · 2 Phases · 3 WF rules · 4 Before starting · 5 Working checklists · 6 Selects list
columns · 7 Per-select checklist · 8 Final QC before handoff · 9 What a human must always check

---

## 1. First session on a new project

1. Choose the mode (SKILL.md: AE or audit) and fingerprint (TOOL-2): audit → the project files and media folders; AE → the media
   folders.
2. Ask: one film, or a library for later edits (P-1)? (This editor's aftermovies default to film.)
3. List every media file: duration, frame rate, codec, audio channels, start TC, drop-frame flag (`inventory.py`). Where
   Premiere's stored start TC differs from the file's, use Premiere's (provisional: STUDY-B).
4. Find duplicates, consolidated copies, in-camera proxies.
5. Compare with the project (Rule A). Sort sources by kind.
6. If log, put Rule B in every brief.
7. Start transcription with word times; on a stage job, also sound-event detection (provisional: STUDY-A).
8. List the story lines. Write the label legend (ORG-4) and the read-me.
9. Send the editor one screen: what was shot, what is missing and why, open questions (with the ae-prep step 0 questions).

**With one hour:** 1, 2, 3 (list only), 5, 9.

## 2. Phases

Order and why: coverage before selection (you select only from what is in front of you); words first on a film job (P-6); sync
before selects, to know a line's only picture; QC once heroes exist.

| Phase | What | House step (`ae-prep.md`) |
|---|---|---|
| 0 Brief | which job (P-1); story lines; every source and owner; the theme list and the soundbite topic list (SB-9), both approved by the editor and frozen before agents tag | 0 |
| 1 Ingest | checksums (read-only: hash the originals, write the list to `$W`); index (rows = files on disk); WF-2, WF-3, WF-5; edit proxies of every source, second units and phones included, mirroring the source tree (provisional: STUDY-A; only if the editor asks, written to `$W` or, with a yes, the drive) | 1, 2, 3 |
| 2 Organize | `organization.md`; every unimported file has a reason | 2 |
| 3 Sync | stage stacks on stage jobs; interview picture plus recorder on every job (`motion-focus-sync.md`) | 8 |
| 4 Day timelines | house: one `STRINGOUT_<day>` per day, all cameras, in `_UNSKIP AE/01_STRINGOUTS` (`premiere-output.md`); studies: ORG-12 | 9 |
| 5 Selects | crowd-sound markers; first pass to each clip's end; story-line check; second pass (WF-8). Film: short beats; library: long handles, beat marked. *Done:* no card at zero selects unexplained | 6, 7, best-of |
| 6 Soundbites | graded lines, A first; library: interviews already transcribed, grade them or name the grader, pictures selected first | 4, 5 |
| 7 Themes | categories learned from the project's own timelines, proposed, approved first; `selection.md` §8; ORG-7, WF-6; **one home per select** (BEST_OF exempt); verticals only in the vertical timeline; every select in one theme, except talk with no visual beat (SEL-1) and library quality drops (SEL-40), each with a logged reason | 6, 9 |
| 8 QC | edge frames of every hero and strong; past every out; one select's TC per camera per day; re-run coverage | §8 below |
| 9 Handoff | `selection.md` §3. *Done:* the editor asks nothing; on a library, a stranger finds any shot by theme | 10 |

On a film job for this editor the house order puts transcription, soundbites and anchors (phases 6) right after ingest and in
parallel with sync and selects; that is P-6's film version, not a conflict.

## 3. WF rules

- **WF-1. Ask the deliverable first: P-1.**
- **WF-2. Inventory before import: cards, cameras, files; each camera's frame rate, timecode type (drop-frame; record-run, time
  of day, none), start TC (Premiere's stored value too) and where its sound lives.** *Why:* each, missed, breaks sync or
  timecode. *E.g.* drop-frame read as non-drop, 68 s off; RED 23.976 sound only in the proxy `.mov`.
- **WF-3. Flag duplicates and in-camera copies before importing; name a master; never import in-camera proxies or finished
  exports as footage; where a proxy holds the only sound, import its audio as separate sound and place it (COV-12).** *Why:*
  folder imports double or hide clips. (House: LRV/LRF are proxies; `ingest_manifest.py` excludes them.)
- **WF-4. Import everything in scope, or write why not: COV-1.**
- **WF-5. Transcribe every speech recording on arrival, word-timed, whoever shot it, even for a picture library.** *Why:* lines
  are found by reading. House: `batch_transcribe.py` (segment times) on arrival for everything; `measure.py words` adds word
  times on the clips holding A and B lines, before edges are scripted.
- **WF-6. Select per day across all cameras, then route each shot, one by one, to its best-fit theme** (one home: this editor's
  rule; the brief said "every theme it fits"). *Why:* section routing misfiles mixed shots, and copies in several themes cost
  the editor a deletion pass.
- **WF-7. Mark the beat while selecting, when you blade the piece: TRIM-3 (library).** This editor: in `selects.csv`, not as a marker.
- **WF-8. Second pass over unused footage: repetitive blocks, real-time clips, long clips, hero neighbours, short clips, empty
  cards.** *Why:* first passes miss blocks (STUDY-B: 4 heroes and 97 strongs outside the AE's ranges).
- **WF-9. On site each night: offload, ingest, transcripts, day timelines, recap selects, folders against bins.** *Why:* nights
  keep up with cards. (provisional: STUDY-A)
- **WF-10. Out of time? Cut from the end of this list: coverage, A lines, every camera-day once, sync, hero edges, themes,
  thinning, names.** *Why:* early items are what nobody else catches. (provisional: STUDY-A)

## 4. Before starting

- [ ] Mode set: AE or audit.
- [ ] Fingerprints and start marker (TOOL-2); caches pointed at `$UNSKIP_AE_HOME` (TOOL-4); tools tested (TOOL-6).
- [ ] Deliverable asked: film or library.
- [ ] Footage folder listed (rate, codec, channels, start TC, drop flag), compared with the project.
- [ ] Projects read (audit: from a copy): rate overrides, stored start TCs, sequences.
- [ ] Scope agreed; theme list and legend written; transcription started.

## 5. Working checklists, by stage

- [ ] **Ingest:** checksums of the originals (copies only if the editor asks); card inventory; duplicates listed; every file imported or reasoned.
- [ ] **Sync:** *stage (provisional: STUDY-A):* a stack per day, every camera; five or six clips per camera per day verified;
  re-checked after recorder breaks. *Interviews:* every take, three windows, marked. Both: each camera's own sound measured.
- [ ] **First pass:** sheets for every clip; crowd events first (provisional: STUDY-A); scrub to the end.
- [ ] **Second pass:** repetitive blocks, real-time clips, long clips, hero neighbours, short clips, empty cards.
- [ ] **Heroes:** viewed; playback rate written (provisional: STUDY-B); library: every hero and strong piece beat-marked.
- [ ] **Soundbites:** transcripts read whole; A lines paired with reaction and picture.
- [ ] **Handoff note:** legend, coverage, gaps, top heroes, clearance, what was left out.

## 6. Selects list columns

The brief's columns: Clip, Day, Camera, In and Out (s), TC in and out, TC basis, Playback rate, Grade, Basis, Beat, Themes,
Description, Status, Note.
- **In and Out (s):** file seconds; a conformed clip adds Premiere seconds, column named.
- **Basis:** viewed, measured, or agents only.
- **Beat (library):** beat in, out (s), beat grade, piece grade (G-12); one row per beat, repeating the piece's in, out and grade.
- **Status:** `selected → <timelines>` or `not selected (<where the clip sits>)`.

Soundbites add: the SB-8 tags, first words, grade, reaction, picture, edge flags, heard (`heard` / `unheard, needs a human
listen`).

**House mapping** (`vocab.json selects_columns`): clip/day/camera/card, `t_in`/`t_out`, `src_tc_in`, `rating` (= grade),
`category`/`category_2` (= themes), `notes` (= description). Missing columns (TC out, TC basis, playback rate, basis, beat,
status) go into `notes` as `key=value;` pairs until the vocab gains them, e.g. `basis=viewed; rate=40%; tc_basis=premiere`.
Optional columns after those (`vocab.json selects_optional_columns`): `speed`, `rotation`, `themes`, `hfr_action`, `edge_action`,
and `people` (names from the editor's reference folders or typed in chat, `;`-joined, confident matches only; written by `people_pass.py apply`).

## 7. Per-select checklist

- [ ] Range burst: moment there, subject sharp; edge bursts 0.33 s either side; first and last second at full rate; past the out.
- [ ] Every flag viewed; steady moves left alone; exposure only if measured.
- [ ] Movement, frame rate, reactions, timecode, speech sound and slip noted.
- [ ] Reason for any move written; dropped beats stated; nothing changed on a number alone.

## 8. Final QC before handoff

- [ ] Every file imported or reasoned; never-imported cards named.
- [ ] Sync verified to one frame and marked; own-sound slips written.
- [ ] TCs re-derived from start TCs (Premiere's stored value first: provisional: STUDY-B); spot-checked; no out past the last frame.
- [ ] Every hero viewed at its final edges; descriptions match frames.
- [ ] Points sharp and settled; past every out seen and heard.
- [ ] Lengths explained (film); hero and strong beats logged in `selects.csv` (library).
- [ ] Every row has a basis; lines graded, or grader named (library).
- [ ] Read-me, legend, clearance list; review traces on every card (SEL-37).
- [ ] Fingerprints unchanged (media in AE mode, everything in audit mode).
- [ ] Every name and title card read for typos (ORG-3); one copy of each sequence (ORG-11).
- [ ] `save_project` after the last Premiere write; nothing written to a project another person has open.
- [ ] **Round trip:** every built sequence exported and compared with its XML: names, in/out, labels, 0 markers, cut count
      (`premiere-recipes.md` §2). Item list diffed: nothing outside `_UNSKIP AE` changed; the editor's backup bins untouched.
- [ ] **Person and content checks on timeline frames**, not only on source strips. Take a frame at the middle of every piece, plus the start
      and end of long moves. (RB: a 6-frame strip missed staff visible for 4 s in C014.)
- [ ] **Speed changes:** a frame-match sample (`frame_match.py`, every hero plus one per clip type). Say how long it will take before
      starting.
- [ ] **Vertical:** every rotated clip checked on an exported frame; no vertical clip in a 16:9 timeline or BEST_OF.
- [ ] **No gaps, no markers, no subclips**; clips that don't fill 16:9 listed for the editor.
- [ ] **People pass** (unless "no people pass"):
      - The reference check was shown before matching.
      - Every name is a reference folder or typed by the editor, none guessed.
      - Faces were compared only with the editor's references.
      - Person timelines hold confident matches only.
      - `04_AE/people/review.csv` and its review sheets were handed over.
      - Face data lives only in `04_AE/people/`.
      - Purge was offered at the end of the project (`people-pass.md`).
- [ ] **Hand-trim QC:** no foreground hand or sleeve on an in frame, no page turn mid-motion, no tripod bump in the last second.

## 9. What a human must always check (all jobs)

Say which of these you could not do (P-14):
1. Every hero at full frame rate, with sound.
2. Every quote and soundbite by ear: words, speaker, edges.
3. Tight shots' focus at full size on the original.
4. Lip sync of every angle cut with sound, and after each recorder break.
5. Speaker names; feed against iso (stage jobs).
6. Clearance flags and sensitive moments, with the client.
7. Every slow-motion choice.
8. Shaky rows, stabilised, before promising them; posed "moments".
9. Agent-only rows before use.
10. Who each named person is, and the people-pass review matches (side profile, far away, soft, weak match, close to two references).
10. Each story line, in order.
11. The handoff note: does it say what was not done?
