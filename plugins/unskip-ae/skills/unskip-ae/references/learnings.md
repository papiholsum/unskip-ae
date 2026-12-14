# Learnings log

Read this at session start. Add to it the same day something is learned.

**How this file works**
- Log every correction, preference or surprise when it happens, one bullet each: the date, what happened, and what to do
  differently.
- When an entry has held on two projects, or the editor confirms it as a rule, promote it:
  - move it into the right reference (house-style, ae-prep, camera-notes, premiere-mcp) or into SKILL.md;
  - mark the bullet "→ promoted to X";
  - bump `CHANGELOG.md`.
- Project facts (this event's cast, clocks, decisions) go in project memory, not here.

## 2026-12-11: the editor's Premiere output rule
- Everything Claude builds goes in one `_UNSKIP AE` bin with four sub-bins; markers on source clips, not subclips; nothing
  outside touched; backup and plan first; "update" = in place. → promoted to `premiere-output.md` (v2.2.0).

## 2026-12-11: the Intel Mac Pro crashed under heavy parallel load
- The editor's 2019 Mac Pro (`MacPro7,1`, 28 cores / 56 threads) had a WindowServer watchdog panic during an earlier heavily
  parallel run, and the profile was sizing jobs by hyperthreads (54). Now: physical cores on Intel, at most 20 jobs on that
  model, everything at nice 10, at most 4 network reads. Stay conservative there. → promoted to `hardware_profile.py`
  (`MODEL_LIMITS`), `env.sh` and `tools.md` §0 (v2.2.1).

## Open questions for the editor (about the method)

- **Open (raised by the output rule, 2026-12-11):** where synced stacks and multicams go, if the editor ever wants them built (no
  bin for them under `_UNSKIP AE`); whether `BEST_OF` should be A grades only or A + B; whether the per-day "(all selects)" reel
  is missed.

- ~~**Marker colors:** is the proposed scheme OK?~~ Answered 2026-12-11: grade colours for labels, ORG-4 state set for markers.
- ~~**Form of selects:** subclips, markers or stringouts?~~ Answered 2026-12-11: markers on source clips + sequences in `_UNSKIP AE` (`premiere-output.md`).
- **Location:** AE outputs on the drive under `04_AE/`, or somewhere else?
- **Anchors:** are A/B/C grades on soundbites useful, and are 8–12 anchor candidates the right number to hand over?
- **Review LUT:** is there a preferred Canon Log 2 → Rec.709 LUT for review proxies?

## Log

### 2026-11-04: v1, built during the PROJECT-C session

- **Live progress, unasked:** the editor asked twice for a live progress bar during a long import. → promoted to SKILL.md
  (dashboard).
- **"Don't do anything in Premiere" means no Premiere calls at all**, reads included. → promoted to SKILL.md (rules).
- **Imports:** `import_folder` drags in sidecars and fails; per-card `import_media` with explicit lists works; DNG is rejected; a
  partial failure locks the server until a recovery acknowledgement. → promoted to premiere-mcp.md.
- **The house breaks the playbook in measurable, consistent ways:** Struggle-light, Identity-heavy, dialogue-dense, no lower thirds,
  not beat-locked. → promoted to house-style.md.
- **The playbook's GOOD examples come from edits that are not in 03_REF.** Don't search the references for them.
- **Script and shell gotchas:**
  - `ebur128` needs `-v verbose`;
  - in zsh, never name a variable `path`;
  - scripts run under `python -I` must add their own folder to `sys.path`.

  → promoted to reference-study.md.
- **Whisper mishears room and PA audio**, and hallucinates on music. Transcript lines are drafts until checked. → promoted to
  ae-prep.md step 3.
- **Canon long-GOP MXF:** keyframe-only frame grabs make contact sheets about 4× faster (52 s → 16 s for 14 clips). They fail near the
  end of short clips, where the seek lands after the last keyframe, so the grab falls back to an exact seek. → built into
  clip_sheets.py.
- **Insta360 `_backup.wav`** starts 0.48 s before its MP4 (one clip, confidence 8.2). → camera-notes.md; verify on more clips.
- **Clocks disagree across cameras by 3–9 h**, and after-midnight sessions carry the next date. The day folder wins. →
  camera-notes.md.

### 2026-11-04: day-1 AE pass (PROJECT-C)

- **Browser:** the editor wants every localhost page opened in **Orca** (`/Applications/Orca.app`). → `dashboard.py open_page()`
  (env `UNSKIP_AE_BROWSER`), SKILL.md dashboard section.
- **`env.sh` sourced from zsh** resolved the skill to the wrong folder (`BASH_SOURCE` is empty in zsh). → fixed with a zsh
  fallback; both shells verified.
- **`clip_sheets.py` needs Pillow:** run it with `$PY`, not `python3`.
- **Selects agents lost work to a usage-limit cut-off:** six agents had viewed 29 of 47 sheets but written no rows. They were
  resumed with SendMessage (their context survived). → selects_brief.md now says write rows after every sheet.
- **New script `selects_to_markers.py`:** selects tables + a V1 clip map (from `get_sequence_structure` pages) → marker batches
  of 200 for `add_markers_batch`, category colors with Red for 3-star hero picks (proposal).
- **The editor allows full editing of `_AE` timelines** ("cut remove move clips anything"); originals stay untouched. The day-1
  `_AE` became a **selects reel**: 513 cuts in 7 category sections (3★→2★→1★), clip labels by category, a colored marker per
  cut, section markers. Built by XML round-trip (premiere-mcp.md). Awaiting editor feedback on order, length (150 min with
  1★ coverage included) and colors. → candidate default for every day.

## 2026-11-04: editor feedback on the day-1 reel → best-of pass
- **Feedback:** "the clips are too long… I need the best of the best from the day… right now it's all of it, just some
  clips trimmed." A 513-cut, 150-minute selects reel is an inventory, not an AE timeline.
- **Rule from now on:** the AE timeline is a best-of, about 90 moments per day trimmed to their peak (2–6 s), picked
  with the house category mix. The full selects reel is kept beside it as "(all selects)". See `best-of.md`.
- **Installed** CLIP ViT-L/14, the LAION aesthetic head, YuNet and OpenCV into the venv. Built `ref_bank.npz` from the
  12 reference edits (1,605 shots).
- **Team handoff applied:** 1 s between clips, 3 s between sections, and a 540p phone review MP4.
- **No face scoring** (editor): every event has different people, so match the *quality* of the reference shots, not who is in them. `score_moments.py` has faces off by default (`--faces` turns them on).
- **Face detection: ask first.** Keep it installed but off; use it only when the editor asks, or after asking them each time (2026-11-04).

## 2026-11-05: v1 auto best-of rejected ("only hugs, footage missing, shots not good") → visual grading
- **Why v1 failed:**
  - CLIP aesthetic and prompt scores are photo metrics. They let dark, flat and back-of-head frames through.
  - The logger's priors (3★, host-moment, spot-select flags) outweighed the visual score.
  - The 0.93 near-duplicate filter missed same-setup repeats, so there were 13 host midshots.
  - Picks weren't spread across the day: two stretches of the day got 1 and 4 picks.
  - The review played in score order, so the hugs were front-loaded.
- **Fix (now the default):**
  - Render 3-frame strips for every logged select.
  - Grade them A/B/C with `assets/briefs/grade_brief.md` (3 graders × 11 sheets, about 2 min each; calibrate on sheet 00 first).
  - Pick with `select_graded.py`: no C, A first, one per setup, host cap 6, round-robin over 10 day slices.
  - Review in day order.
- **Day 1 result:** A 83 / B 216 / C 214, giving 73 picks, 6.1 min (61 A). The model scores (`score_moments.py`) are now used only
  to place the window when the best frame is the middle one.

## 2026-12-11: v2.0.0, merged the combined AE brief (STUDY-A + STUDY-B audits)
- **Source:** `sources/`, private in this edition, two read-only studies of human AEs' finished projects. Firm rules → SKILL.md
  core rules and the new references; provisional rules kept with their `(provisional: STUDY-A|STUDY-B)` mark. → promoted to references.
- **AE mode vs audit mode** written into SKILL.md: AE work builds in the editor's named project (media untouched); audit mode
  writes nothing (user instruction, 2026-12-11).
- **Colour = grade only (ORG-4)** replaces the category colour proposal as default. → done in v2.1.0 (both scripts).
- **Measurement tools** (WhisperX, PANNs, librosa/pyloudnorm, PySceneDetect, OpenCV motion, SyncNet) installed 2026-12-11 in a
  separate venv and wrapped in `measure.py`. → promoted to tools.md §1a. Found while testing: **SyncNet's offset sign is
  opposite to the brief's** (delayed sound reads negative), and `panns_inference` only reads `~/panns_data`.
- **Open:** new selects fields (basis, playback rate, TC basis, beat, status) and soundbite fields (topic, clearance, heard, edge
  flags) live in `notes` as `key=value;` until `vocab.json` and `validate_ae.py` gain columns.
- **Open, ask the editor:** do they use soundbite timelines and beat marks? How many heroes per day do they want (5 % cap)?

- **2026-12-11 (PROJECT-E, editor's hand review):** the editor wants **one theme timeline per select** (best fit only; BEST_OF may
  repeat; day reels and the vertical reel are exempt). This overrides SEL-39's "every theme it fits" for this editor: route to one
  home. They also deleted person-named and object themes, split office by people and no people, cut long real-time pieces to 10–35 s
  with heads at the reveal, and slowed people-free detail to 50 % by hand after a 100 % rebuild. Details: project notes 65–73.
- **2026-12-11 (PROJECT-E, vertical pass):** check a clip's source resolution before proposing a reposition on a 9×16 timeline. R1 DCI 4K rotated has 128 px of spare height; UHD has none, so a move needs a scale-up. I proposed a 128 px move on a C80 UHD clip, the editor approved it, and it had to be held back. Reordering in place: `move()` does not carry linked audio. Use two passes: all items past the end, then each item to its target.
- **2026-12-11 (PROJECT-E, AME exports):** the premiere-pro connector's `add_to_render_queue` starts the AME queue even with `startImmediately:false`. To queue only, call `app.encoder.encodeSequence` directly. Scale to Fill is not stored in an .epr. For DCI 4096 → UHD, use the preset crop `<CropRect>128,0,256,0</CropRect>` (x, y, width reduction, height reduction). Test a preset on a still PNG through AME's `addFileToBatch` before a long encode, and check the first finished file for bars against a Premiere frame. Details: project 04_AE/skill_notes.md note 76.

## 2026-12-12: v2.3.0, everything learned on the PROJECT-E test run (rounds 1–7, reviews, vertical pass, AME)
Source: the project's `04_AE/skill_notes.md` (notes 1–76) and project memory. Each item below has been moved into the reference named.
- **Cut clips, not markers; no gaps; no head legend marker** → `premiere-output.md` §1, both builders.
- **One home per select** (BEST_OF exempt; person reels only on request, `--allow-repeats`); **categories learned from the
  project's own timelines**, proposed, then approved; people/no-people split; exteriors → city; removal patterns → `selection.md` §8.
- **Vertical clips only in the vertical timeline**, rotation judged per clip, FX3 flag honoured, scale table → `motion-focus-sync.md` §11,
  `build_theme_timelines.py --vertical`, `set_motion.jsx`.
- **Capture rate and slow motion**: detection script, 100 % default, ask first; the in-point fix (`<in>` = media ÷ speed) and the
  frame-match check → `motion-focus-sync.md` §10, `premiere-recipes.md` §6–7, `capture_rate.py`, `frame_match.py`.
- **Rec.709 pass**: one Lumetri Input LUT per clip. An adjustment layer can't be made by script → `rec709-pass.md`.
- **Job mode**: B-roll only (no transcription, no `03_SOUNDBITES`) or with soundbites → `ae-prep.md` step 0.
- **The editor's trims and removals** → `trimming.md` §9, `selection.md` §8.2, `checklists.md` §8.
- **Build fixes**:
  - duplicate master clips: the defining clip keeps its source name;
  - unique sequence ids;
  - a `_UNSKIP AE` wrapper bin that merges;
  - check that export files exist.

  → `premiere-recipes.md` §1.
- **Media Encoder**: queue without starting, the fill-crop preset, verification → `export-ame.md`, `assets/ame/`.
- **Inventory**: card key = camera + card, Canon CPF and Sony M01.XML gamma, the rotation flag, ask when one folder holds two dates
  → `organization.md` ORG-15/16, `camera-notes.md`.
- **Still open:**
  - The dashboard keeps stale jobs from other projects and has no per-project view (`tools.md` §2).
  - `measure.py`'s soft threshold over-flags log footage.
  - Seeks after `--start` are unreliable (`motion-focus-sync.md` §12).
  - `ingest_manifest.py` has no `--from-sequence` input.
  - `prproj_table.py` mis-names sequences.

## 2026-12-13: v2.5.0, people pass with reference photos (PROJECT-D; editor's request)

- **Reference photos first** (editor): the editor attaches photos in chat and says who is in them. They are saved to
  `04_AE/people/references/<Name>/`, and the editor can also fill that folder by hand. Faces are compared only against these
  references, with a strict threshold, plus people the editor names in chat. → promoted to `people-pass.md` and SKILL.md.
- **Show the reference check before matching:** one crop per person and every unusable photo (no face, too small, too
  blurry, several faces). For a photo with several faces, the editor picks the face.
- **Borderline matches are a list with frames, never added.** The editor decides.
- **One reference photo is not enough:** with a single photo, 52 of 58 faces landed in review (median distance 0.51–0.54).
  Two photos matched their person confidently in other clips. Ask for 3 or more.
- **A reference person's soft faces can form their own `PERSON_n`:** the merge hint now also points at reference people, and
  `same:<Reference Name>` joins them.
- **Inventory paths can end in `\r`** (CRLF CSV): strip it before passing a path from `grep`/`awk` to ffmpeg. Python's
  `csv` module handles it.

## 2026-12-13: v2.4.0, people pass (PROJECT-D; editor's request)

- **People pass ON by default** (editor): on every job, find the recurring people with local face detection, show the top 5 as
  contact sheets in chat, let the editor name, skip or merge them, then build one `<PREFIX>_<NAME>_<YEAR>` timeline per named
  person in `_UNSKIP AE/05_PEOPLE`. Skip it on "no people pass". → promoted to `people-pass.md` and SKILL.md.
- **Names only from the editor**: never guess or suggest one, never search online, never compare faces with outside photos.
  Crops and prints only in `04_AE/people/`, purged when the editor says the project is finished.
- **Licences checked before installing:** dlib (Boost) plus three public-domain dlib-models files. The 68-point landmark model
  (iBUG 300-W, no commercial use) and the `face_recognition` package that bundles it are excluded.
- **Sideways clips:** HOG finds upright faces only. The first scan missed the stage speaker in vertical-rotated clips
  until the vertical timeline's rotation was applied before detection.
- **Read the review proxies, not the sources:** Canon C80 10-bit 4:2:2 H.264 decoded below real time on the CPU (28 s for 20 s).
  The 1920 px pass-1 proxies decode at more than 25× real time.
- **Sharpness floor calibrated, not guessed:** a floor of 25 dropped every stage face (C80 proxies median 11). A floor of 8
  grouped the speaker across 4 clips and left the to-camera people unchanged.
- **Choppy slow motion (same day):** a 59.94 file can carry 29.97 pictures (every other frame repeated). At 40 % it plays at
  about 12 new pictures per second. `capture_rate.py` reads only the file rate, so check for repeated frames before slowing
  (PROJECT-D G-V0073, the only one of 562). Open: add the check to `capture_rate.py`.

