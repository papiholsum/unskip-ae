# AE prep: from card dump to an editor-ready project

The job, in the editor's words (playbook Section 4 NOTE): **multicam synced · audio cleaned to one usable track · selects organized
by the seven footage categories · emotional moments flagged · transcript tagged by structural role.** The editor builds anchors
first and reads the transcript first (playbook 4.1), so the tagged transcript and the anchor shortlist matter most. Everything
else supports them.

This is **AE mode** (SKILL.md): you build bins, stringouts, selects and timelines in the project the editor names; media stays
read-only. Outputs go to the project work folder, never next to camera files. Show the step-9 bin and timeline plan once per
project, then build. (Auditing someone else's project is different: `audit-mode.md`.) What must be true at each step:
`checklists.md`; the rules each step applies are named inline by ID.

**Order in practice:** 0 → 1 → 2 → 3 (transcription runs in the background) → 8 sync and the step-9 day stringouts → 4–5 words
→ 6–7 selects → best-of → themes → 10. Sync and day stringouts come before selects (sync first shows a line's only picture, and
`build_selects_reel.py` needs the day stringout export); the step numbers below are reference numbers, not the run order.

Contents: Setup · 0 Settle first · 1 Inventory · 2 Ingest · 3 Transcribe · 4 Soundbites · 5 Anchors · 6 Visual selects ·
7 Flags · 8 Sync and audio · 9 Into Premiere · 10 Handoff · Time budget · Hunt lists by act

## Setup (once per shell)

```bash
source "$UNSKIP_AE_SKILL/scripts/env.sh"; S="$UNSKIP_AE_SKILL/scripts"
P="/Volumes/<DRIVE>/PROJECT-C"                       # project root on the drive
W="$UNSKIP_AE_HOME/projects/$(basename "$P")"; mkdir -p "$W"/{ingest,transcripts,sheets,ae}
"$PY" -I "$S/dashboard.py" start                           # live page for every long step below
```

`$W` (default `~/.cache/unskip-ae/projects/<PROJECT>/`) holds `ingest/`, `transcripts/`, `sheets/` and `ae/`
(soundbites.csv, anchors.md, selects.csv, sync.tsv, handoff.md). Offer to copy the finished set to `<PROJECT>/04_AE/` on
the drive, and copy only after the editor says yes.

## 0. Settle these first (ask once, in one message; record answers in project memory)

1. **Deliverables:** aftermovie only, or also :60/:30 spots (the house builds them separately, not as cutdowns), a story piece,
   a sales/VSL version, verticals?
2. **Delivery frame:** 2.35/2.39 native (house default), a wider matte (2.75–2.85), or full 16:9? This decides the matte guide on
   review proxies and whether verticals must come from camera originals.
3. **Timeline:** 23.976 UHD (every reference) unless told otherwise. That makes 59.94 sources 2.5× slow-motion candidates.
4. **Runtime target:** the playbook says under about 4 min; house aftermovies run 2:46–4:13.
5. **The event:** brand, host and speaker names, the theme word. Tagging stakes and identity lines depends on it.
6. **Project and drive:** which Premiere project do AE builds go in (bins, stringouts, selects, markers are the AE's job there)?
   May AE output files go on the drive?
7. **Music:** is a track chosen? If so, its build, peak and resolution points can go on the beat sheet.
8. **Conversions:** e.g. DJI DNG stills to TIFF/JPEG for graphic plates (`sips -s format tiff in.DNG --out out.tif`).
9. **Job type (P-1):** one film (default) or also a B-roll library for later edits? This decides select length, day timelines,
   repeats and handles (`selection.md` §1).
10. **Story lines and lists:** the story lines to follow to their payoff (P-8); the theme list (the seven categories plus any event
    themes) and a 15–20 soundbite topic list (SB-9), approved and frozen before agents tag.

11. **Job mode (RB, 2026-12-11):**
    - **B-roll only** (RB): no transcription, no soundbites, no `03_SOUNDBITES`. Steps 3–5 are skipped.
    - **With soundbites:** the full workflow.
12. **Slow motion:** default 100 %. Ask whether any clips should be slowed; never slow whole reels unasked (`motion-focus-sync.md`
    §10).
13. **Rec.709 pass:** do they want the makers' log→709 LUTs on Claude's timelines (one Lumetri Input LUT per clip, `rec709-pass.md`)?
    Adjustment layers can't be made by script.
14. **Verticals:** is a vertical timeline wanted (2160×3840, vertical clips only, `motion-focus-sync.md` §11)?
15. **Naming:** the house names, or the editor's own pattern (e.g. `PROJECT-D_<NAME>_2026`)? Are there bins Claude must never touch,
    such as the editor's backups (e.g. `02_SELECTS_BU`)?
16. **Exports:** if they want files rendered, which preset and folder? (`export-ame.md`; never overwrite.)

Run steps 1 and 3 while waiting. They are read-only and needed whatever the answers are (skip 3 in B-roll-only mode).

## 1. Inventory and clock audit (read-only, minutes)

```bash
python3 -I "$S/ingest_manifest.py" "$P" --out "$W/ingest"        # cards.tsv, manifest.tsv, importable.txt
python3 -I "$S/inventory.py" "$W/ingest/manifest.tsv" [--filter '2026-10-05']   # inventory.csv + summary; --filter = one day
```

Read the summary like an editor and report it as a short table plus surprises:
- **Hours per day × camera:** where the coverage is, and the gaps.
- **Frame rates:** 59.94/50/120 are slow-motion candidates in a 23.976 timeline. Mixed rates on one card are normal. Run
  `capture_rate.py` for the real capture rate of each clip (`motion-focus-sync.md` §10); the default is still 100 %.
- **Log gammas** (Canon Log 2): sheets and proxies look flat, so judge moments and framing, not color.
- **Vertical sources:** the `orientation` and `rotation` columns. Sony FX3 carries a rotation flag, Insta360 is 9:16 native, and Canon
  shots are rotated 90° in the frame with no flag. They go only in the vertical timeline (`motion-focus-sync.md` §11).
- **Audio layout:** Canon has 4 mono tracks and which one is live varies per clip. The drone has no audio.
- **Clock audit:** file-name clocks vs day folders, grouped by camera + card (ORG-15). After-midnight sessions and wrong clocks both
  show up here. **The day folder wins**: sync by audio, never by clock alone (`camera-notes.md`). **Exception: one folder holding
  more than one clock date → ask the editor how to split the days** (ORG-16).
- **Timecode (WF-2, TOOL-15):** each camera's TC type (drop-frame `;`, record-run, time of day, none) and start TC; where
  Premiere's stored start TC differs, Premiere's wins (provisional: STUDY-B).
- **Duplicates and copies (WF-3):** in-camera proxies, consolidated copies, finished exports: list them in `_DUPLICATES.txt`.

**Coverage (Rule A, COV-1) before anything is selected:** compare every unique file with the Premiere project and write
`$W/ingest/coverage.md`: each file's class (never imported → duplicate / waste / gap; in no timeline; selected …), minutes by day ×
camera, a reason for every gap, 0 % or 100 % camera-days as questions. Procedure: `organization.md` §4. Re-run it at QC.
Fingerprint the media folders and touch a start marker now (TOOL-2).

## 2. Ingest into Premiere (AE mode, in the project the editor named)

Mirror the drive: bins `01_SOURCE › day › camera › card`, `import_media` per card with explicit file lists from
`importable.txt` (no sidecars, no DNG, no LRV/LRF proxies), one card at a time, counts verified against `cards.tsv`. Call shapes,
recovery after a partial failure and the verification query are in `premiere-mcp.md`. PROJECT-C is already imported
(2026-11-04, 2,553 files, 38 cards, verified): never re-import.

## 3. Transcribe everything with speech (background job, dashboard on)

```bash
"$PY" -I "$S/batch_transcribe.py" "$W/ingest/inventory.csv" --out "$W/transcripts" [--filter '2026-10-04']   # resumable
```

- One ffmpeg pass per clip reads every audio track, keeps the strongest, and records per-track dBFS in `clips.tsv`. That record is
  the "one usable track" map for step 8.
- Skips Insta360 `_backup.wav` when its MP4 exists (same moment) and clips without audio (drone).
- Outputs: `segments.tsv` (every line with clip time and camera TC), `by_day/<day>.md` (readable, for tagging), `clips.tsv`.
- Suspect lines (lone "you", "thank you", music notes, near-silent tracks) are struck through, not deleted.
- **Whisper mishears room and PA audio.** Treat every line as a draft. Mark quotes [?] until the editor or a second pass confirms
  them, and never present a quote as verbatim fact.
- Run it per day so tagging can start on day 1 while the rest transcribes.
- Transcribe **every** speech recording, second crew and files on no timeline included (WF-5, SB-4). Segment times are not word
  times: scripting soundbite edges (TOOL-16) needs a word-timed pass.

## 4. Tag soundbites by structural role

Fan out one agent per day (or per large card) with `assets/briefs/soundbite_brief.md`. Each reads `transcripts/by_day/<day>.md`
and writes `ae/soundbites_<day>.csv` using the soundbite columns in `assets/vocab.json`. Then merge and validate:

```bash
python3 -I "$S/validate_ae.py" soundbites "$W/ae/soundbites.csv" --inventory "$W/ingest/inventory.csv"
```

Grade A/B/C. Set `anchor=yes` only with a three-question reason (playbook 4.2). Use the hunt lists at the end of this file.
Read whole transcripts, not keyword search (SB-3); tag the theme phrase (SB-5), clearance (SB-10), call-outs as their own type
(SB-13), crowd reactions paired with their lines (SB-14); listen to every A line or mark it unheard (SB-17). Fields the vocab lacks
go in `notes` as `key=value;` (`audio-soundbites.md` §5).

## 5. Anchor shortlist

From A-grade bites, fill `assets/templates/anchor_shortlist.md` with 8–12 candidates. The editor locks 3–5 (playbook 4.3), so
hand over choices, not a decision. Required:
- at least one opener that sets stakes within 5 s (the house's most common miss is stakes landing at 10–30 s);
- one closer that lands identity on camera;
- matched pairs: question → answer, metaphor → payoff, first face → last face, the same person pre-event → post-event.

For each anchor, check the audio grade and whether there is picture of the speaker saying it (`on_camera`).

## 6. Visual selects by the seven categories

```bash
"$PY" -I "$S/clip_sheets.py" "$W/ingest/inventory.csv" --out "$W/sheets" [--filter '2026-10-04']
```

Fan out agents with `assets/briefs/selects_brief.md`. Each views every sheet for its cards and writes `ae/selects_<day>.csv`;
validate with `validate_ae.py selects`. Pull exact frames with `frames.py` (accurate seek, optional crop) for anything a decision
depends on: faces, text, signage, focus.

Sheets are a first sort (P-12). After the agents: **view every rating-3 (hero) row yourself** (G-1) with range and edge bursts and
fix its points (`trimming.md`, Tree D); one hero per scene (G-2); a second pass over unused footage (WF-8); story-line payoffs
checked (SEL-16); a review trace per card (SEL-37). Every row records its basis (`basis=viewed|measured|agents` in `notes`).
Rule B goes into every agent brief: log is never judged by its look.

House shot priorities (house-style §3), roughly in order of how often the references lean on them:
- listening and reaction CUs in stage light;
- handwriting and note-taking macros with legible words;
- hugs, tears, ovations, families;
- dusk drone aerials as title plates;
- back-portraits and silhouettes;
- the speaker from behind, facing the crowd;
- arrivals and doors;
- night spectacle;
- the group photo with a drone pull-out;
- brand objects in the world;
- production anticipation (countdowns, run-sheets).

Keep two extra bins beyond the seven categories:
- **graphic plates:** clean-sky dusk aerials and dark stage wides with a clear centre;
- **spot selects:** the strongest 2–5 s moments with full handles.

## 7. Flag emotional moments

Flags live in the selects `flags` column (emotional-peak, hug, tears, ovation, ritual, spectacle, group-photo, host-moment,
spontaneous) and in the soundbite tags. **Colour carries the grade only (ORG-4):** clip labels follow `vocab.json
grade_clip_labels` (Green hero, Yellow strong, Rose backup); states go in named markers (`state_markers`). The older category
colour schemes (`marker_colors_proposed`, `selects_marker_colors`, `selects_clip_labels`) are superseded as the default; the
editor's own scheme wins if they state one. (Grade colours are the AE studies' recommendation, chosen by the editor on
2026-12-11; neither studied AE actually used them.) Write the legend into the read-me before the first label.

## 8. Sync and audio

- **Multicam groups:** the same session seen by several cameras. Find candidate overlaps from TC and content, then place each
  pair with `sync_offset.py` (confidence ≥3 is solid, under 1.5 means no match). Record them in `ae/sync.tsv`: group,
  reference clip, other clip, offset_s, confidence.
- **Verify every pairing** (MC-2): three windows agreeing within 100 ms, residual ≤ 1 frame; measure each camera's own sound against
  its picture (MC-4); re-check after recorder breaks (MC-3); mark `sync checked, +N ms` or `placed, not verified` (MC-8). Routine:
  `motion-focus-sync.md` §4. Stage jobs: sync every iso camera every day in `D<N>_STAGE_SYNC_v<NN>` (MC-13, provisional: STUDY-A).
- **Insta360:** sync the MP4 to its `_backup.wav`. On the one clip measured, the WAV started 0.48 s earlier; always measure,
  never assume.
- **One usable track:** the chosen track per clip comes from `clips.tsv`. A Canon track at about −90 dBFS is a dead input.
  In Premiere this becomes channel mapping or a merged clip (step 9).
- Keep crowd and chant audio as natural sound for peaks. Note room-tone candidates for dips to black.

## 9. Into Premiere (after approval)

**Follow `premiere-output.md`** (the editor's rule): back up the project, show the plan, wait for a yes; everything goes in
```
_UNSKIP AE/
  01_STRINGOUTS         STRINGOUT_<day folder>: one per day, all cameras, whole clips, each select razored and coloured
  02_SELECTS            one per approved theme, all days, one home per select (build_theme_timelines.py) + VERTICAL_9x16
  03_SOUNDBITES         SB_<day folder>: one per day, A then B (soundbites mode only)
  04_BEST_OF            BEST_OF: one hero reel, all days
  05_PEOPLE             <PREFIX>_<NAME>_<YEAR>: one per person the editor named (people pass, people-pass.md)
```
Selects are cut clips with grade labels, back to back. No markers and no subclips. Nothing else in the project is touched;
multicams, synced stacks and source bins are not built unless the editor asks and names a place. How: `premiere-recipes.md`.

One copy of each sequence (ORG-11); late additions named
`_ADD<YYMMDD>` (ORG-10); one frame size and rate, one slow-motion method, written down (ORG-8, ORG-9).

Write with the narrowest tool, apply to one item first, verify by reading it back, then batch, verify again, and save. The
tested methods are in `premiere-recipes.md`. Untested candidate tools are listed in `premiere-mcp.md`: read each schema first.

## 10. Handoff

Fill `assets/templates/ae_handoff.md`, keeping it to one screen with links to the tables:
- what is ready and where, with counts;
- the anchor shortlist;
- open issues (bad audio, missing coverage, unverified quotes, clock problems);
- 2–3 opening and closing options mapped to the house patterns (house-style §4);
- what was not done or not checked, and what was left out and why (P-14); sync slips per speech camera (MC-7); the clearance list
  (SEL-38, SB-10); the human-check list (`checklists.md` §9). Run the final QC (`checklists.md` §8) first.

Use `assets/templates/beat_sheet.md` if the editor wants a proposed structure.

## Time budget for a PROJECT-C-sized shoot (2.3 TB, 2,553 files, 8 day folders)

| Step | Measured 2026-11-04 | Full shoot (estimate) |
|---|---|---|
| Manifest | 0.5 s for the whole drive | seconds |
| Inventory | 74 clips in 2.6 s | about 2 min |
| Transcription | 8 clips (191 s of audio) in 18.5 s | 2–4 h: reading the MXF files dominates; run it per day |
| Contact sheets | 14 clips in 16 s (keyframe grabs) | about 45 min |
| Tagging and selects | agent work, parallel per day | hours |

## Hunt lists by act (from the house patterns; swap in the event's theme word)

- **Disruption:** the host's thesis; "why are you here" answers; a metaphor tied to the theme word; a stakes line short enough for
  the first 5 s; one question asked of everyone (REF-U's booth cards, REF-Z's "WHAT IS YOUR REF-Z?").
- **Struggle:** confessions and before-states; "people think I've made it, but…"; isolation lines; one personal story with a
  concrete detail. The house runs this act thin (11% vs a 15–25% target) and carries it with people talking: find more than
  seems necessary.
- **Shift:** decision lines ("I don't want that to be my story"); reframes ("people get so caught up in the achievement that they
  miss the joy"); Q&A exchanges; a host walk-out.
- **Proof:** named exercises and frameworks (the references show results without the mechanism; naming it is where a new edit
  can beat them); concrete results with numbers or time; stage claims; chants and call-and-response.
- **Identity:** answers to one fixed prompt (for a happiness event, "My happiness is ___"); belonging and family lines; legacy
  lines; the host's gratitude and sign-off.
- **Pairs and callbacks:** the same person pre-event vs post-event; one recurring protagonist logged across all days; a
  back-portrait that can later reveal the face.
- **Day and location on every row** (pre-event, event days, post-event), so day-stamp montages and pre/post pairs are one
  filter away.
