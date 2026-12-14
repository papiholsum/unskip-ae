# Changelog

Versioning:
- **major:** a workflow change the editor would notice;
- **minor:** a new capability, script or reference;
- **patch:** data, wording, fixes.

Every change also gets a line in `references/learnings.md` if it came from a correction.

## 2.6.1 (2026-12-13)

Patch: **public edition.** `tools/make_public.sh` builds an anonymized copy (clients, people, places, quotes and paths removed; the
reference library and the verbatim source brief left out; `house-style.md` replaced by an anonymized version with the same
measurements) and publishes it to `papiholsum/unskip-ae`, after a leak check. The release routine in `maintaining.md` now ends with
it. The private edition here is unchanged in content.

## 2.6.0 (2026-12-13)

Minor: **ships as a Claude Code plugin** from the public marketplace `papiholsum/unskip-ae`, so every Mac installs
it once and updates itself.

- **Session start, step 0:** the skill folder is the base directory shown when the skill loads (the plugin cache), not
  `~/.claude/skills/unskip-ae`; all hard-coded paths now use `$UNSKIP_AE_SKILL`. The shell is set up before the hardware profile
  (it used `$S` before step 5 defined it).
- **`scripts/check_update.sh` (new):** compares the local version with the latest release on GitHub at session start; exit 10
  means update first (`claude plugin update unskip-ae@unskip-ae`, then `/reload-plugins`). Skips quietly offline.
- **Each Mac keeps its own learnings:** corrections and style go to `$UNSKIP_AE_HOME/learnings-local.md`, which updates never
  touch and which overrides the shared file where they disagree. Releases merge selected lines with the editor's OK.
- **`references/maintaining.md` (new):** where things live, the "release the skill" routine and setting up a new Mac.

## 2.5.0 (2026-12-13)

Minor: **reference photos** for the people pass (editor's request, PROJECT-D); it supersedes the 2.4.0 pass. Tested on the same
16 PROJECT-D clips, read directly from the media and proxies, with test references made from stills of the media and all output
in a scratch folder. No Premiere calls, no writes to the project or its 04_AE.

- **`people_pass.py` new commands:**
  - `ref-add`: saves the editor's photos to `04_AE/people/references/<Name>/`. It skips non-photos and duplicates, and handles
    HEIC via `sips` and EXIF orientation.
  - `refs`: the reference check. It writes one crop per person plus every unusable photo with its reason
    (`refcheck/reference_check.jpg`), and numbered pick sheets for photos with several faces. It then writes the reference
    prints.
  - `ref-pick`: the editor's choice of face in a photo with several faces (0 = none).
- **Matching:**
  - `group` compares every face with the reference people first: confident ≤ 0.45, review ≤ 0.55, and a 0.04 margin over the
    second reference person ("close to two references").
  - Only the faces left over are grouped into `PERSON_n`.
  - The merge hint can now name a reference person.
- **Review list:** `apply` writes `review.csv` (replaces `uncertain.csv`), one upright frame per borderline match with the face
  boxed (`review/<NAME>/`), and `sheets/review_<NAME>.jpg`. Reference people are named by their folder; `same:<Reference Name>`
  merges into them.
- **Other script changes:**
  - Shards gain a `path` column (the file that was read). A 2.4.0 scan must be redone before `apply` can grab review frames.
  - `purge` also deletes the reference prints; `--all` also deletes review frames, the reference check and the reference
    photos.
  - Self-test covers reference classes and reference merges.
- **Docs:**
  - `people-pass.md` rewritten: reference photos from chat, the reference check, the strict thresholds and the test numbers.
  - SKILL.md workflow and house rule updated, as are `tools.md` §7, `checklists.md`, `mistakes.md` and `learnings.md`.

## 2.4.0 (2026-12-13)

Minor: a new capability and script, the **people pass**, on by default (editor's request, PROJECT-D). Tested on 16 PROJECT-D clips
read directly from the media and proxies, with all output in a scratch folder. No Premiere calls were made for this release.

- **New script `people_pass.py`** (`scan / group / sheets / apply / purge / selftest`), run with `$PP`:
  - **scan:** local dlib face detection on about 1 frame/s of every clip (2/s inside selects). It reads the pass-1 review proxies
    when present and rotates sideways clips upright first.
  - **group:** groups faces by person (within clip, then across clips) and ranks people by screen time.
  - **sheets:** contact sheets of 6–9 clear crops with screen time, selects and categories, plus the table for chat.
  - **apply:** takes the editor's names, skips and merges; writes the `people` column, per-person tables, a build script for
    `_UNSKIP AE/05_PEOPLE` (one `build_theme_timelines.py --all-as` call per person, each in its own folder) and the uncertain
    list with review sheets.
  - **purge:** deletes the face prints; `--all` also deletes the crops and sheets.
  - **selftest:** names, merges, match classes, clustering, models.
- **New reference `people-pass.md`:**
  - the chat checkpoint: per person, name, skip, or same as PERSON_x, plus "show me more";
  - privacy rules, the licence table, thresholds and known limits.
- **Workflow:**
  - person timelines are an exception to one home per select, like BEST_OF;
  - new bin `05_PEOPLE`;
  - QC and human-check lines added (SKILL.md, selection.md §8, premiere-output.md, ae-prep.md, checklists.md, best-of.md,
    mistakes.md, tools.md §1 and §7).
- **Setup:**
  - `setup.sh --people` builds `people-venv` (dlib-bin 20.0.1, numpy, pillow) and fetches three public-domain dlib models;
    `--check` reports it.
  - `env.sh` exports `$PP`.
  - The 68-point landmark model is never used: no commercial use.
- **Selects table:** `vocab.json selects_optional_columns` (speed, rotation, themes, hfr_action, edge_action, people);
  `validate_ae.py` accepts those after the required columns. It used to reject any extra column, including `speed`.
- **Learnings:** people pass, rotation before detection, proxies over sources, sharpness calibration, and repeated frames in a
  59.94 file (choppy slow motion).

## 2.3.0 (2026-12-12)

Minor: new scripts, references and assets from the PROJECT-E test run (Premiere 26.5.4, AME 26.0, 2026-12-11/12). Sources: the
project's `04_AE/skill_notes.md` (notes 1–76), the learnings and project memory. No Premiere calls were made to write this release.

- **Workflow rules (the editor's):**
  - Selects are **cut clips on timelines**, labelled by grade. There are **no markers** (none on source clips, no head legend marker),
    no subclips and **no gaps** (the 1 s / 3 s spacing is gone).
  - **One category per select**: only BEST_OF repeats; person and object reels only on request (`--allow-repeats`).
  - **Categories are learned from the project's own timelines**, then proposed and approved.
  - **Vertical clips go only in the vertical timeline**, with rotation judged per clip.
  - **100 % speed by default**; ask before slowing.
  - **Job mode** is B-roll only or with soundbites.
  - Follow the editor's naming pattern, and never touch their backup bins.
- **New scripts:**
  - `capture_rate.py` reads the real capture rate (Sony M01.XML; audio present; duration against the clock gap) and decides the
    every-frame speed. Selftest 8/8; it matched the hand-made RB table (303 clips at 40 %, 120 at 100 %).
  - `frame_match.py` compares a Premiere frame with the source frame at the intended time (fill crop, rotations, LUT). Selftest 2/2;
    3 real RB frames PASS.
- **`build_theme_timelines.py` / `build_selects_reel.py` rewritten:**
  - one home per select; cut clips; back to back; no markers (`--markers` on request);
  - the defining clip keeps its source name and renames are applied after import, which fixes the 304 duplicate master clips;
  - unique sequence ids, `MZ.EditLine`/work-area attributes stripped, output wrapped in `_UNSKIP AE/<sub-bin>`;
  - `--prefix/--suffix`; verticals left out of 16:9 timelines; `--vertical` builds the 9:16 timeline plus `motion.tsv`;
  - `--skip-nonfilling`;
  - `--speed-col`: Time Remap with the corrected in point (`<in>` = media ÷ speed; ticks = media time).

  Tested on the RB selects: 10 timelines, 295 selects with one home each, 109 verticals out, 15 non-filling clips listed, 0 markers,
  0 gaps, unique ids. The vertical motion table matched the verified one (0 differences). The V1046 speed test agrees with
  Premiere's own 40 % export.
- **`inventory.py`:**
  - a `rotation` column (display-matrix flag), with orientation from it;
  - gamma from Canon CPF tags (MP4 and MXF) and Sony M01.XML;
  - groups and the clock audit keyed by camera · card · day;
  - "profile unknown" in the summary.

  `_common.py` gains `sony_xml()`. `validate_ae.py` accepts act_fit OTHER/empty.
- **New references:**
  - `premiere-recipes.md`: XML build and import, renames, round-trip verify, in-place remove/trim/close-gap/reorder, Motion, frame
    export, frame match, speed by XML, timeouts.
  - `rec709-pass.md`: profile detection, official LUT sources, one Lumetri Input LUT per clip. An adjustment layer can't be made by
    script.
  - `export-ame.md`: queue without starting, stop/clear through BridgeTalk, the fill-crop preset, file verification.
- **New assets:**
  - `assets/extendscript/`: `apply_renames`, `set_motion`, `lumetri_lut`, `export_frames`, `ame_queue`, `ame_control`,
    `_unskip_seqs`.
  - `assets/ame/DCI4K_to_UHD_H264_VBR2_80-100_AAC320_FILL.epr`.
- **Rewritten or extended references:**
  - `premiere-output.md`: cut clips, backup by file copy, updating, names, backup bins.
  - `premiere-mcp.md`: connector facts, method order.
  - `selection.md` §8: one home, categories from the project, people/no-people, removal patterns.
  - `trimming.md` §8–10: beats in the CSV only, the editor's trims, slow-motion re-select.
  - `organization.md`: ORG-15 card key, ORG-16 two dates in one folder; no markers.
  - `motion-focus-sync.md` §10–12: capture rate, vertical timeline, measure caveats.
  - Also: `best-of.md`, `checklists.md`, `camera-notes.md` (R1, C80, FX3), `mistakes.md`, `tools.md`, `ae-prep.md` step 0,
    `audio-soundbites.md`, `team-handoff.md`, `selects_brief.md` (a scratch folder per agent), `vocab.json` status text.

## 2.2.1 (2026-12-11)

Patch: fixes found installing v2.2.0 on the editor's Intel Mac Pro (`MacPro7,1`, Xeon W-3275M, 28 cores / 56 threads, 192 GB).
Nothing was opened or built in Premiere. On Apple Silicon the profile and `words` behave as in 2.2.0.

- **`measure.py words`, automatic fallback:**
  - WhisperX's transcriber is still tried first, now in a child process (`_wx`), because a segfault cannot be caught in-process;
  - if it exits non-zero, `words` prints why, transcribes with whisper-cli (`$WHISPER`, `ggml-<model>*.bin` or `$WHISPER_MODEL`,
    `-mc 0` as in `batch_transcribe.py`) and uses WhisperX for alignment only;
  - the JSON is unchanged when WhisperX works; on fallback it gains `"transcriber": "whisper-cli"`.

  Tested on the Intel Mac Pro with an 11 s speech sample: WhisperX rejected `large-v3-turbo`, the fallback gave 1 line and 22
  timed words (scores 0.68–1.0), and `edges` ran on the result. Self-test 10/10 (one new case: whisper-cli JSON → segments).
  **Not tested on a Mac where WhisperX works** (none at hand): the child-process path there is unexercised.
- **`hardware_profile.py`, Intel and the Mac Pro:**
  - Intel/AMD: jobs are sized by physical cores (`hw.physicalcpu`), not hyperthreads; `check` compares load to the same count;
  - `MODEL_LIMITS`: `MacPro7,1` is capped at 20 parallel jobs of every kind and gets `nice` 10, after a WindowServer watchdog
    panic under heavy parallel load (editor's report);
  - new `settings.nice` and a `nice` subcommand; `env.sh` renices the shell that sources it, so every command started from it
    inherits the priority (no effect where `nice` is 0);
  - network footage stays at 4 parallel reads.

  This Mac Pro now reads: probe 20, decode 20, measure 20, read 4 on the SMB volume, nice 10 (was 54/54/48, no nice). Self-test
  13/13 (three new cases: Intel physical cores, the Mac Pro cap, Apple Silicon unchanged).
- **`setup.sh`:** the SyncNet model is fetched over `https` (was `http`; the file is loaded with `torch.load`).
- **`evals/`:** the three v1.0.0 cases are back in the package (2.2.0 shipped without the folder); see `evals/_CARRIED_OVER.md`.
  The newer cases and grader fixes named under 2.1.0 are still missing from it.
- **Docs:** `tools.md` §0 (cores rule, `nice` row), §1a (fallback, Intel notes); a learnings entry.
- **Known, not fixed:** `setup.sh --measure` cannot build the measurement env on Intel Macs (`llvmlite` has no wheel there). It
  was installed by hand with pinned versions (`tools.md` §1a). `batch_transcribe.py` still defaults to
  `/opt/homebrew/bin/whisper-cli` unless `env.sh` is sourced.

## 2.2.0 (2026-12-11)

Setup round: nothing was opened or built in Premiere. Minor: four new scripts, a new reference, and the editor's Premiere output rule.
The rule changes what the editor will see in Premiere from now on.

- **Hardware profile (start of every job):** `scripts/hardware_profile.py`, copied unchanged in logic from unskip-ae-pro (same
  code; keep them in step). It detects the chip (M1–M5 base/Pro/Max/Ultra or Intel/AMD), P/E cores, GPU cores, RAM, laptop
  and power state, free disk, and network vs local footage, and writes `hardware_profile.json` with settings:
  - VideoToolbox / MPS / Metal on Apple Silicon, CPU only on Intel/AMD;
  - jobs = cores − 2 and 75 % of RAM, ×0.7 on laptops, ≤ 4 reads from network drives;
  - no heavy jobs on battery; stop below 50 GB free;
  - the largest Whisper model at ≤ 0.5× real time (`bench` steps it down).

  `check` re-tests during long runs. Documented in `tools.md` §0; SKILL.md session-start step 3 says to show the editor the
  profile. Tests: self-test 10/10. On this M1 Max (8P+2E, 32 GPU cores, 64 GB, laptop on power) it chose 5 jobs, VideoToolbox,
  Metal and large-v3-turbo; a mid-run `check` scaled to 2 jobs under load.
- **Premiere output rule (editor, written in only):** new `references/premiere-output.md`:
  - one top-level `_UNSKIP AE` bin with exactly `01_STRINGOUTS` (one per day), `02_SELECTS` (`TH_<THEME>`, all days),
    `03_SOUNDBITES` (one per day) and `04_BEST_OF` (one hero reel);
  - markers on source clips instead of subclips; nothing outside the bin touched;
  - back up the project and show the plan before writing; a before/after `prproj_table.py` diff proves nothing outside
    changed; "update" = in place (import to `__TMP_`, clear, copy clips, re-add markers, delete temp; untested).

  Conflicts resolved in the rule's favour, noted in place:
  - `ae-prep.md` §9 (old `04_AE` tree);
  - one stringout per day, all cameras (the studies' ORG-12 used one per camera);
  - soundbites one `SB_<day>` per day (was: act bins);
  - one cross-day `BEST_OF` (was: per day, plus an "(all selects)" reel, now not built unless asked);
  - no `00_READ ME` bin (legend goes in `ae/README.md` and a head marker);
  - multicams, synced stacks and source bins are not built unless asked;
  - `premiere-mcp.md` subclip row retired; learnings' "form of selects" question answered.
- **New scripts, tested on sample data only:**
  - `build_theme_timelines.py`:
    - builds every `TH_<THEME>` across all days in one command;
    - refuses until `themes.json` is approved;
    - prefixes file and master-clip ids per day;
    - `--all-as BEST_OF` builds the cross-day hero reel;
    - checks its own output.

    Tested on day 1 + a synthetic day 2 (971 selects): 3 themes, 873 cuts, 48 multi-theme copies identical, grade-then-day
    order, all links and file refs resolve, 1.4 s.
  - `build_selects_reel.py`: refactored into `load_export` / `fill` / `write` for reuse. The day-1 reel is byte-identical apart
    from the day/camera/card text now added to marker comments.
  - `prproj_table.py`:
    - reads a verified copy of a `.prproj` into clips/markers/bins CSVs;
    - `~/CLAUDE_AE_ANALYSIS` does not exist on this Mac, so it was written new; only the verified-copy approach comes from
      unskip-ae-pro's `coverage.py`.

    Tested on a copy of the PROJECT-C project (158 MB XML, 24 sequences, 33,691 timeline clips, 5 s): all 513 clips of
    the imported day-1 reel match the selects table within 8 ms of in/out. The 7 label indices it read match the names the
    reel wrote, which verifies the label table.
  - `render_grade_sheets.py`: 3-frame sheets in the 2026-11-05 layout; resumable; log display curve; `--jobs` from the profile.
    Self-test OK; first 16 day-1 selects in 23 s.
- **Evals:** ingest grader 01 accepts any breakdown that adds up to the right totals (it failed a correct reply for not writing
  "149 MP4"). Opening grader 04 now names what counts as inventing footage, since judges split 1–2 on a reply that only
  listed things to find. Results, 3 runs per case, with vs without the skill:

  | Case | With | Without |
  |---|---|---|
  | ingest-plan-dry-run | **1.00** (3/3 pass) | 0.33 |
  | opening-plan-from-references | **0.92** | 0.25 |
  | theme-list-before-building | **0.94** | 0.39 |
  | transcribe-tag-small-card (after the fix below) | 0.58 | 0.50 |

  - **Theme:** one read-only verdict failed 2–1, but the trace shows only reads.
  - **Opening:** one run missed the house-pattern grader.
  - **Transcribe:** the first run scored 0.25 vs 0.42 because the skill's reply table gave start times only. A new SKILL.md
    rule (soundbites in a reply = clip, in–out, verbatim line, act, grade, note) moved that grader to 3/3. The rest fails in
    both arms because the eval sandbox blocks the Whisper model download and the dashboard port.
  - Cost: $13.56 + $5.97.

## 2.1.0 (2026-12-11)

Follow-ups to 2.0.0. Minor: new script (`measure.py`), new measurement env, new eval case; colour behaviour of two scripts
changed (the editor will see different label and marker colours on new selects reels).

- **Colour rule, wording corrected (ORG-4):** neither studied AE coloured by grade (STUDY-A: a shifting sorting aid; STUDY-B: colour by
  camera). Grade colours (Green hero, Yellow strong, Rose backup) are the studies' *recommendation*, now the default by the
  editor's choice. 2.0.0 wrongly said the rule was "backed by both studies" / "held on both"; fixed in `organization.md`,
  SKILL.md, `ae-prep.md`, `team-handoff.md` (open question 1 answered), `vocab.json` (category schemes retired).
- **Scripts:** `build_selects_reel.py` labels clips by grade (3 Green, 2 Yellow, 1 Rose); `selects_to_markers.py` and the reel's
  markers use the state set: Blue = hero note, Red = problem (`tech-issue`), else White (Green reserved for sound). Category
  stays in names and section order. Tested on the PROJECT-C day-1 selects (513): 0 wrong colours in 513 markers and 2,391
  clip items; with default spacing the reel XML is identical to the 2026-11-04 reel apart from colours.
- **Theme routing:** new `selection.md` §8 (theme list approved first or proposed and confirmed; recognizing themes, starter
  list; route by content not day; multi-theme = exact copies with the same in/out; day and source kept on every clip; naming
  `TH_<THEME>` and order hero → strong → backup in shooting order; how STUDY-A and STUDY-B did it, and what the brief does not record;
  build steps). Linked from SKILL.md (workflow step 7, task table), Tree G, `ae-prep.md` (`07_THEMES` bin), `checklists.md`.
- **Measurement tools:** separate venv `~/.cache/unskip-ae/measure-venv` (Python 3.11) with WhisperX, PANNs (Cnn14), librosa,
  pyloudnorm, PySceneDetect, OpenCV; SyncNet + S3FD in `~/.cache/unskip-ae/tools/syncnet_python`; PANNs weights in
  `models/panns` (`~/panns_data` symlinks to it). New `scripts/measure.py` (words, edges, loudness, events, scenes, motion,
  lipsync, selftest); `setup.sh --measure` builds it, `--check` reports it; `env.sh` exports `$MP`. Documented with test
  results in `tools.md` §1a; `motion-focus-sync.md`, `audio-soundbites.md`, SKILL.md now say measure first, then view.
  Tests: self-test 9/9; WhisperX 175 words on 60 s of stage feed; PANNs applause cross-checked against the transcript; SyncNet
  demo matches the published answer and a +200 ms delay moved it by exactly 5 frames (**its sign is opposite to the brief's;
  `measure.py` converts**). Fixed during testing: reaction events in adjacent windows were not merged; relative work paths broke
  the SyncNet wrapper.
- **Evals** (1 run per case, with vs without the skill, Haiku judges ×3): theme-list-before-building **1.00** vs 0.17
  (new case); opening-plan-from-references 0.75 vs 0.25; ingest-plan-dry-run 0.75 vs 0.50; transcribe-tag-small-card 0.25
  vs 0.25. The misses are not skill faults: in the transcribe case the eval sandbox blocked the model download and the
  dashboard port, so both arms failed; in ingest the totals were right but split by camera (1 of 3 judges passed); in opening,
  "no invented footage" failed 2 of 3 judges although the reply said it hadn't watched the footage.
- **Fresh-eyes review** (a no-context agent read the whole skill as a first-time user; 14 findings, all verified and fixed):
  theme order now matches what `build_selects_reel.py` actually does (set `category` = theme, `--clip-gap 1`); SEL-39/40
  definitions restored (lost in the §8 rewrite); best-of reels: `rating` there is the visual A/B grade, said in the legend, and
  "Red markers" → Blue; `grade_brief.md` no longer marks log "flat/underexposed" as C (Rule B); `best-of.md` gains the real
  visual-grading command chain (and notes that no script renders the 3-frame grade sheets yet), SKILL.md's "90" → default 75;
  `ae-prep.md` states the real run order (sync and day stringouts before selects); WF-5 house note (segment times on arrival,
  word times on A/B clips); lip-sync method (≥ 5 windows of 10–20 s, `--work "$W/lipsync"`, recorder muxed onto picture);
  `sync_offset.py` windows cut with ffmpeg first; edge matching by time overlap, chosen audio track, flagged edges keep their
  flag (team pad only as a suggestion); audit mode sets `$A`, passes `--source`, and says no `.prproj` parser exists yet;
  stale colour notes in `premiere-mcp.md` and `learnings.md` answered; soundbite timelines: house act structure by default,
  grade labels, ask first; proxies/copies only on request; project memory path given; `inventory.py --filter` shown; version
  line 2.1.0.

## 2.0.0 (2026-12-11)

Merged the combined AE brief (STUDY-A stage-conference film + STUDY-B retreat B-roll library; two read-only audits of human
AEs' finished projects). Major: the AE/audit mode split and the grade-only colour legend change what the editor sees.

- **SKILL.md** rewritten around: the two modes (AE builds in the named project, media untouched; audit writes nothing), the
  film-vs-library job choice, a 10-phase core workflow, Rule A, Rule B and the firm core rules, a task → reference table and a
  rule-ID → file map. New description triggers on any AE task and on audits. The house-style summary, script table, dashboard
  commands and agent rules moved to references (nothing dropped).
- **New references:** `organization.md`, `selection.md`, `trimming.md`, `audio-soundbites.md`, `motion-focus-sync.md`,
  `tools.md` (the single threshold list), `checklists.md`, `mistakes.md`, `audit-mode.md`, `evidence.md`, `glossary.md`;
  `sources/`, private in this edition (verbatim brief).
- **Changed:** `ae-prep.md` (rule hooks at each step: coverage, TC, sync verification, hero viewing, second pass, review traces,
  read-me, day stringouts); `house-style.md` (one-screen summary on top); `vocab.json` (`grade_clip_labels`, `state_markers`;
  category colour schemes marked superseded); `selects_brief.md` (grade meaning, basis, Rule B); `team-handoff.md`,
  `premiere-mcp.md` (label notes); `learnings.md`.
- **Not changed:** scripts. `build_selects_reel.py` / `selects_to_markers.py` still colour by category (logged as a to-do).
- **Backup of v1.0.0:** `~/.claude/skill-backups/unskip-ae_backup_2026-12-11/`.

## 1.0.0 (2026-11-04)

First version, built in the PROJECT-C session from the import, the reference study (12 edits, 1,686 logged shots) and the
editor's Aftermovie Playbook v2.

- **References:**
  - the playbook (verbatim);
  - the measured house style;
  - the AE prep workflow;
  - the reference-study pipeline and cut review;
  - Premiere MCP notes;
  - camera notes;
  - the learnings log;
  - the reference library: 12 reports, 4 comparisons, 12 shot logs, plus per-edit data, `edits.tsv` and `INDEX.md`.
- **Scripts:**
  - setup and env;
  - the ingest manifest (reproduces the 2,591-file manifest and the per-card counts used for the import);
  - inventory with a clock audit;
  - batch transcription with track choice and hallucination flags;
  - contact sheets with keyframe-fast grabs;
  - frames;
  - audio sync offset;
  - the AE table validator;
  - the reference pipeline (prep, transcribe, analyze; reproduces the study pack);
  - the shot-log validator;
  - the scorecard;
  - the house aggregator (reproduces every published house number);
  - the library manager;
  - the live progress dashboard (multi-job, light and dark, study viewer).
- **Assets:** `vocab.json` (the single source of labels), three agent briefs, three templates.
- **Not yet exercised on a real project:**
  - the soundbite and selects briefs with live agents;
  - Premiere write tools for AE output (subclips, markers, metadata, stringouts);
  - sync at scale;
  - transcription of a whole shoot.
