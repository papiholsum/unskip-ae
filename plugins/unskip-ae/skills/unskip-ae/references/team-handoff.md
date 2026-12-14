# Team handoff (the production team, VSL workflow): what applies to aftermovie AE

Source: a teammate's `CLAUDE_EDITING_HANDOFF.md` (proven on the "a sales-video project" VSL, Nov 2026); the full copy is
the original team handoff (private in this edition). Read this summary before AE work. **The editor's direct instructions in a session win over
this file.** Where the team rules and this project's choices differ, the open questions are listed at the bottom.

## Adopt as-is (team-wide)
- **Role and gates.** The AE organises, syncs, transcribes, selects, structures and builds timelines. The editor signs off at
  four gates: selections → structure → edit direction → which ads to finish. Assess every instruction, and propose a faster
  automated route if one exists. Ask before expensive jobs. On overnight runs, keep going and report your assumptions.
- **Never modify the editor's own edits.** Clone first or build beside the original. Never delete media or files from disk.
  Ask before downloads, screen takeover, and anything public.
- **Multicam.** Keep clips inside the multicam nest so angles can be switched. Never pull raw camera clips out.
- **B-roll in edits.** Place video only, never its audio. Prefer audience reactions that fit the words (nodding, notes,
  phones). Use B-roll over talking heads to hide jump cuts. Use one layer of best picks, and park unsure picks after the end.
- **Spare options** go after the end of the timeline, under a marker.
- **Graphics:** blue/green gradients, never black backgrounds.
- **Social formats:** 9:16 1080×1920 and 4:5 1080×1350, **never square**.
- **Captions:** an editable caption track, done last, only on the pieces the editor picks.
- **Exports:** named `YYYY-MM-DD_WHAT IT IS`.
- **Reporting:**
  - numbered lists by priority;
  - click-by-click steps for anything the editor must do;
  - show reviews in chat (artifacts, file cards), not drive paths;
  - phone-size review MP4s (540p, CRF 28).
- **Overnight runs:** `caffeinate -dims -t 50400 &`. The editor sets the screen saver to Never.
- **Premiere traps:**
  - any open dialog blocks scripts;
  - never launch or kill After Effects (it froze a save);
  - the editor stays out of Premiere during build and export runs, so say when a run starts and ends;
  - `createNewSequence()` opens a dialog, so use `createNewSequenceFromClips`;
  - `trackItem.move()` trims clips;
  - a placed clip inherits its label from the source item;
  - volume `Level = 10^((dB-15)/20)`;
  - scale 4K B-roll by its source width.

## Adopt for later stages (not needed for visual AE)
- **Transcription:**
  - mlx-whisper with `large-v3-turbo`, run as `--word-timestamps True --condition-on-previous-text False
    --hallucination-silence-threshold 2`;
  - **one file per call**;
  - PGM for stage sessions; the interview mic channel otherwise (`pan=mono|c0=c0`);
  - write a `[mmm:ss] text` readable copy;
  - expect misheard names.

  (unskip-ae uses whisper.cpp with the same model. Either is fine; keep one file per call.)
- **Sync (stronger than `sync_offset.py`):**
  1. Build a 100 Hz envelope (4 kHz mono, then the mean absolute value of every 40 samples).
  2. Run an FFT cross-correlation. Accept a match only if z ≥ 25 and the overlap is ≥ 20 s.
  3. Place clips with a spanning tree from one anchor.
  4. Refine with GCC-PHAT at 16 kHz.
  5. Split drifting clips where the frame offset changes.
  6. Keep a `place.json` and map with `nest_t = seg.t + (clip_t - seg.in)`.

  The editor may prefer Syncaila via XML.
- **Soundbite cut points:** phrase search on the word timestamps (`cutlib.find`), matching normalised concatenated words.
  Pad 0.08–0.14 s before and 0.18 s after, never into a neighbouring word. An earlier `cutlib.py` is on the drive at
  `/Volumes/<DRIVE>/LUIS PERSONAL/<DRIVE>/2026-07-24_25_MYLES_FHL_ADS/04_VIDEO-USE/edit/_tools/`.
- **Selections timelines:** **bites 1 s apart, 3 s between categories** (team rule; this editor's AE timelines are back to back
  since v2.3.0, so use the spacing only when they ask), each named `Act — Speaker - Gist` and labelled with
  its category colour. (For AE selects the label is now the grade, ORG-4; the team's category colours stay for the edit-side
  bite labels in the table below.)
- **Edit stages:**
  1. structure (soundbites only, beginning/middle/end);
  2. pacing with music (a 2 s breathing gap after each complete thought, with the music swelling);
  3. B-roll and graphics;
  4. the hook last.
- **Music:** "Music Dip For Vocals" EQ under speech. In the gaps, cut the music, remove the dip, and add 15-frame Constant
  Power transitions. Backtime so the last loud section ends ~0.5 s before the end card. The editor approves the track.
- **Levels:** dialogue at −19.5 dB (80th-percentile 50 ms RMS), clip gain capped at +12 dB.
- **Review exports:** `exportAsMediaDirect` with the "Match Source - Low bitrate" preset. Check with:
  - a re-transcription diff against the plan;
  - `blackdetect`;
  - per-clip loudness;
  - a frame grid.
- **Ads (Lego system):**
  - bite IDs: H##, CON/ST/CR/PR/PF/CL##, C##, QA##;
  - 9:16 nests framed by YuNet face detection (`pos.x = 0.5 + (0.5 - faceX) * 3413/1080`);
  - ads named `AD## - H## + B## + C## (Ns)`;
  - stop at soundbites until the editor picks which ads to finish.

## Not needed here
- **The ExtendScript Debugger bridge (`esrun.js`) and Desktop Commander:** the Premiere MCP already runs scripts in Premiere.
- **The team's bin tree** (`FOOTAGE` / `SEQUENCES › 1. VSL, 2. ADS …`) and stage numbering (`1. RAW … 7. FINAL CUT`): these are
  VSL-specific. On PROJECT-C the editor asked for `01_SOURCE` mirroring the drive, plus `AE Timelines` with `_AE` copies.

## Team colour labels (Premiere label index)
| Label | Use |
|---|---|
| Hook | Mango 7 |
| Contrast | Iris 1 |
| Credibility | Forest 5 |
| Product | Violet 0 |
| Proof | Cerulean 4 |
| Close / objection handlers | Rose 6 |
| Story | Caribbean 2 |
| CTA | Yellow 15 |
| Q&A | Teal 10 |
| Body | Blue 9 |
| Ads | Green 13 |

Unused labels: Lavender 3, Purple 8, Magenta 11, Tan 12, Brown 14.

## Open questions for the editor (2026-11-04)
1. **Labels.** The day-1 selects reel labels by aftermovie category. EMOTIONAL Mango, MOVEMENT Yellow, PARTICIPATION Forest,
   ATMOSPHERE Caribbean and PEOPLE Blue reuse team colours that mean something else (Hook, CTA, Credibility, Story, Body).
   Should aftermovies keep their own scheme, or should it be remapped?
   *Answered 2026-12-11:* the editor chose grade colours (ORG-4: Green hero, Yellow strong, Rose backup; the AE studies'
   recommendation) as the AE default for selects. The team colours above stay for edit-side bite labels.
2. **Selects audio.** Team B-roll rule: video only. The selects reel keeps natural sound (cheers, hugs, laughs), which
   aftermovies lean on. Keep it on the reel and strip it only when placing B-roll in edits?
3. **Spacing.** Team selections use 1 s between clips and 3 s between categories. **Answered 2026-12-11 (RB): no gaps on AE
   timelines.**
4. **Review delivery.** The team prefers chat artifacts and phone-size MP4s. This editor also asked for the localhost
   dashboard. Use both?
