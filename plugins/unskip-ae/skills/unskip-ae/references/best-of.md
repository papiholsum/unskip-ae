# Best-of pass: from "every usable clip" to "the best of the day"

> **2026-11-05: the visual grading pass is now the decider.** Render 3-frame strips per select, grade them A/B/C with `assets/briefs/grade_brief.md`, then run `select_graded.py` (no C, one shot per setup, host cap 6, picks spread across the whole day, review in day order). The model scoring below only locates windows. v1, which used model scores alone, was rejected by the editor; see learnings 2026-11-05.

**Why it exists (editor feedback, 2026-11-04):** the day-1 selects reel (513 cuts, 150 min) felt like "all of it, just
some clips trimmed". The editor wants the AE timeline to hold only the best of the best, judged against the reference
edits. Logging selects is the inventory step; the best-of pass is the AE timeline the editor actually opens.

## Current pipeline (visual grading, the default since 2026-11-05)
```
$PY -I $S/score_moments.py scan --selects SEL.csv --inventory INV.csv --bank $M/ref_bank.npz --out BEST   # locates each select's best window
# grade sheets: one row per select = 3 frames (t_in, best window, t_out) with a label "NNN SELECT_ID CATEGORY CAMERA LENGTH".
$PY -I $S/render_grade_sheets.py --selects SEL.csv --inventory INV.csv --scan BEST/scan.csv --out BEST/review_sheets --jobs <decode_jobs>
# graders: 3 agents x ~11 sheets with assets/briefs/grade_brief.md (calibrate on sheet 00 first) -> BEST/review_sheets/grades_*.csv
$PY -I $S/select_graded.py --selects SEL.csv --scan BEST/scan.csv --grades 'BEST/review_sheets/grades_*.csv' \
     --out BEST/bestof.csv [--target 75] [--host-cap 6] [--per-setup 1] [--slices 10]
python3 -I $S/build_theme_timelines.py --all-as BEST_OF --out BEST --day D1_EXPORT.xml D1/bestof.csv --day D2_EXPORT.xml D2/bestof.csv ...
#   one hero reel across all days -> _UNSKIP AE/04_BEST_OF/BEST_OF (premiere-output.md); add --min-rating 3 for A grades only
$PY -I $S/render_review.py --selects BEST/bestof.csv --inventory INV.csv --out BEST/review_540p.mp4
```
In `bestof.csv`, `rating` holds the visual grade (3 = A, 2 = B; `orig_rating` keeps the logger's). Day 1 gave 73 picks at the
default `--target 75`; raise it toward 90 if the editor wants more.

## Retired pipeline: model scores alone (v1, rejected 2026-11-05; `score_moments.py` is still used to place windows)
```
PY=~/.cache/unskip-ae/venv/bin/python; S="$UNSKIP_AE_SKILL/scripts"; M=~/.cache/unskip-ae/models
$PY -I $S/ref_bank.py --out $M/ref_bank.npz                       # once: 1,605 reference shots (CLIP + aesthetic)
$PY -I $S/score_moments.py scan   --selects SEL.csv --inventory INV.csv --bank $M/ref_bank.npz --out BEST   # ~4 s/select
$PY -I $S/select_best.py shortlist --selects SEL.csv --dir BEST --bank $M/ref_bank.npz --target 90
$PY -I $S/score_moments.py refine --selects SEL.csv --inventory INV.csv --bank $M/ref_bank.npz --out BEST --ids BEST/shortlist.txt
$PY -I $S/select_best.py final    --selects SEL.csv --dir BEST --bank $M/ref_bank.npz --target 90 --hero 25
$PY -I $S/build_selects_reel.py --export DAY_EXPORT.xml --selects BEST/bestof.csv --out BEST/reel.xml --name NAME \
     --rank-col total                                              # back to back (house rule since v2.3.0: no gaps)
$PY -I $S/render_review.py --selects BEST/bestof.csv --inventory INV.csv --out BEST/review_540p.mp4   # phone review copy
```
Then import as in `premiere-recipes.md` §1. For the cross-day reel, use `build_theme_timelines.py --all-as BEST_OF --day … --day …`, which
goes into `_UNSKIP AE/04_BEST_OF`.

**House rules (RB, 2026-12-11):**
- Cut clips back to back, with no markers.
- **No vertical clips:** they live only in the vertical timeline. A best-of pick that is vertical is replaced by the next-best
  horizontal strong pick, so the reel keeps its size.
- BEST_OF is the one reel where a select also appears in its theme timeline (the one-home rule exempts it).

## How a moment is scored
- **Per frame:**
  - LAION aesthetic (on CLIP ViT-L/14). The reference shots average about 4.85.
  - House similarity: mean cosine to the 5 nearest of the 1,605 reference shots.
  - Signature-shot prompts from `_vision.PROMPTS` (hug, tears, arms up, listening CU, notes, speaker from behind, sunset
    aerial…), scored relative to a neutral prompt.
  - Sharpness relative to the camera's median, and camera shake (refine only).
  - **No face scoring by default.** Every event has different people, so the score is about shot quality and how much a
    shot looks like the house references, not about who is in it (editor, 2026-11-04). `--faces` adds a small framing
    bonus. **Ask the editor every time before using `--faces`** (YuNet stays installed). The people pass is a separate step,
    on by default, with its own privacy rules (`people-pass.md`).
- **Window:** a sliding window of the category's length (EMOTIONAL 3–6 s; PEOPLE and PARTICIPATION 2.5–4 s; FILLER 2–3 s;
  others 3–5 s). House shots average 1.2–1.8 s, so each window is the peak plus handles.
- **Total:** the window score plus a prior from the logger: 3★ +1.5, 2★ +0.5, flags such as tears, hug or emotional-peak
  up to about +1.2 each. The logger saw the moment in context; the model sees picture quality and house likeness.
  On day 1 the visual score tracked the logger's ratings: 3★ 1.88 > 2★ 1.73 > 1★ 1.10.
- **Picking:**
  - Quotas follow the category mix of the reference aftermovies: People 27%, Emotional 27%, Atmosphere 17%,
    Participation 14%, Cinematic 7%, Movement 6%, Filler 2%.
  - ★★★ selects are forced in unless soft.
  - Near-duplicates are dropped (peak-frame CLIP cosine > 0.93).
  - Unused slots go to the best leftovers.
  - The top 25 are re-tiered ★★★ (Green hero label; no markers since v2.3.0). The logger's rating is kept in `orig_rating`.

## Models (installed 2026-11-04 in the unskip-ae venv)
- `torch`, `open_clip_torch` (ViT-L-14-quickgelu, OpenAI weights, auto-downloaded to the HF cache), `opencv-python-headless`,
  `scipy`.
- In `~/.cache/unskip-ae/models/`:
  - `laion_aesthetic_l14_linearMSE.pth` (improved-aesthetic-predictor)
  - `face_detection_yunet_2023mar.onnx` (opencv_zoo)
  - `ref_bank.npz`
- Apple-silicon MPS is used automatically.

## Known limits
- Scoring looks at picture only, not sound or story. A great line of dialogue scores like any talking head, so anchors
  still come from transcripts.
- Canon Log 2 and DJI D-Log are viewed through a rough display curve (`_vision.LOG_LOOK`) only for judging. It is not a
  grade.
- 4K Canon H.264 decodes at about 1.3× real time on CPU; VideoToolbox was slower here. Scan uses keyframes only.
