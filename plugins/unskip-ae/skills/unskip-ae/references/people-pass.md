# People pass: match the editor's reference photos, let them name the rest, build person timelines

**ON by default** (editor, 2026-12-13). Skip it only when the editor says "no people pass" for the job, and write that in
`ae/README.md`. Script: `scripts/people_pass.py`, run with `$PP` (the people env; `setup.sh --people`). v2.5.0 adds reference
photos; it replaces the v2.4.0 pass, which named faces only in chat.

## 1. What it does

1. **References** (any time; the editor can add people later): photos the editor attaches in chat and names ("these 3 are
   <Name>") are copied to `<PROJECT>/04_AE/people/references/<Name>/`. Photos the editor puts in that folder themselves count
   the same way.
2. **Reference check** (before matching): one face crop per reference person, plus every photo that can't be used and why.
   The editor fixes the folder or says to go on.
3. **Scan** (analysis phase, as a background job next to pass 1):
   - about 1 frame per second of every video clip, and 2 per second inside select ranges;
   - detects faces, takes a face print (128 numbers) of each, and keeps a 150 px crop of the clear ones and of every face
     inside a select;
   - everything runs on this machine.
4. **Match and group:**
   - Every face is compared with the reference photos only, with a strict threshold, and is either confident, for review, or
     not this person.
   - Faces that match no reference are grouped (inside each clip, then across clips), ranked by **screen time** and labelled
     `PERSON_1`, `PERSON_2` and so on.
5. **Name** (at the plan checkpoint, in chat): for the top unmatched people, the editor types a name, skips, or merges with
   another person or a reference person.
6. **Build:**
   - one `<PREFIX>_<NAME>_<YEAR>` timeline per named person (reference or chat), in `_UNSKIP AE/05_PEOPLE`;
   - the selects table gets a `people` column;
   - review matches go in a list with one frame each.

## 2. Privacy (firm)

- **Where face data lives:** only in **`<PROJECT>/04_AE/people/`**. That covers reference photos, crops, face prints, sheets
  and review frames. This is the editor's standing yes for writing that one folder on the project drive (2026-12-13); say so
  in the step-0 brief.
  - Never copy any of it into the skill, memory, the work cache (`$W`), dashboards, artifacts, or any outside service.
  - Test runs write to a scratch folder instead, which is deleted once the editor has seen the result.
- **What it is for:** organizing this project's footage. Nothing else.
- **Faces are compared only with:**
  - the editor's reference photos for this project;
  - people the editor named in chat.
- **Never:**
  - search online, or compare with any other photo, folder, catalogue or database (not even the project's own photo folder,
    unless the editor put those photos in `references/`);
  - guess, suggest or infer a name, including from captions, badges, slides or transcripts;
  - add a name that is not a reference folder or that the editor didn't type.
- **The "same as" hint** may point at another `PERSON_n` or at one of the editor's reference people (face-print distance),
  never at a new name.
- **Describe people** by role only (speaker, host, attendee), never by looks.
- **Looking at a sheet yourself:** allowed only to check that it shows one person, real faces, and the right face boxed.
- **When the project is finished:** when the editor says so, run `purge` to delete the face prints (footage and references).
  Then offer `purge --all`, which also deletes crops, sheets, review frames and the reference photos. The names in the selects
  table and the person timelines stay.

## 3. Licences (why dlib, and which files)

| Part | Licence | Used |
|---|---|---|
| dlib 20 (`dlib-bin` wheel) | Boost Software License | yes |
| `dlib_face_recognition_resnet_model_v1.dat` | public domain (dlib-models README, Davis King) | face prints |
| `shape_predictor_5_face_landmarks.dat` | public domain; trained on dlib's own 5-point set | alignment, head turn |
| `mmod_human_face_detector.dat` | public domain | reference photos, only when HOG finds no face |
| HOG frontal detector | part of dlib (Boost) | detection |
| `shape_predictor_68_face_landmarks.dat` | **iBUG 300-W: no commercial use** | **never** |
| `face_recognition` (pip) | MIT, but bundles the 68-point model and uses it in "large" mode | **not used** |

The recogniser's training data includes research datasets (VGG, FaceScrub), but its author released the model itself into the
public domain. Record any doubt about that in the job's read-me; don't hide it.

## 4. Reference photos from chat

- **Finding the attached files:**
  - Photos attached in chat land in the host's attachment folder (Orca: `~/Library/Application Support/orca/agent-session-attachments/`),
    or the editor gives a path.
  - Take the files the editor just attached, newest first, and match the count they named ("these 3").
  - If the files are not on disk (the image is only visible in chat), ask the editor to drop them into
    `references/<Name>/` or give a path. Never recreate a photo from what you see.
- **Saving:** `ref-add --name "<Name as typed>" FILE ...`. It copies the photos into `references/<Name>/` and skips non-photos
  and duplicates (same bytes). Folder name = the name exactly as typed; the timeline name is its upper-case form
  (`Ana Díaz` → `ANA_D_AZ`).
- **Formats:** JPEG, PNG, HEIC (converted with macOS `sips`), WebP, TIFF, BMP. EXIF orientation is applied.
- **Several faces in one photo:** `refs` writes `refcheck/pick_<NAME>_<photo>.jpg`, the photo with numbered boxes plus each face
  crop.
  - Show it and ask which face is the person (AskUserQuestion: "Face 1", "Face 2", …, "None of these").
  - Then run `ref-pick --name "<Name>" --photo <file> --face N` (0 = none of these), and run `refs` again.
- **Good references:** 3 or more photos, front-facing, sharp, face at least 80 px. Different days, light and glasses on/off
  help. With a single photo, most matches land in the review band (PROJECT-D test: 1 photo matched 4 s confidently, with 52
  faces to review).

## 5. The reference check (before matching)

Run `refs` and show the editor `refcheck/reference_check.jpg` and the table it prints:

- **One crop per person:** the best usable face, captioned "n of m usable".
- **Every unusable photo,** with its reason:
  - "can't open the file";
  - "no face found";
  - "face too small" (under 80 px at 1600 px long side);
  - "too blurry" (sharpness under 15);
  - "face turned away";
  - "N faces: which one is <Name>?" (pick needed);
  - "editor: none of these faces".
- **A person with no usable photo** is not matched at all. Say so, and offer to go on without them or wait for better photos.
- **Matching waits** until the editor has seen this, or the folder is unchanged since they last did.

## 6. Commands

```bash
source "$UNSKIP_AE_SKILL/scripts/env.sh"; S="$UNSKIP_AE_SKILL/scripts"; P="<PROJECT>/04_AE/people"
# references (any time)
"$PP" -I "$S/people_pass.py" ref-add  --out "$P" --name "<Name as typed>" <photo> [<photo> ...]
"$PP" -I "$S/people_pass.py" refs     --out "$P"                 # reference check: show it before matching
"$PP" -I "$S/people_pass.py" ref-pick --out "$P" --name "<Name>" --photo <file> --face <N>   # several faces; 0 = none
# scan: local review proxies when they exist (pass1/proxy), else the source; rotation from the vertical timeline
"$PP" -I "$S/people_pass.py" scan --inventory "$W/ingest/inventory.csv" --selects "$W/ae/selects.csv" --out "$P" \
    --proxy-dir "$W/pass1/proxy" --rotation "$W/build/vertical/<VERTICAL>.motion.tsv" --jobs <measure_jobs>
# match + group, then sheets for the chat checkpoint
"$PP" -I "$S/people_pass.py" group  --selects "$W/ae/selects.csv" --out "$P"
"$PP" -I "$S/people_pass.py" sheets --out "$P" --top 5               # "show me more": --start 6
# after the editor answers: people column, per-person tables, build script, review list with frames
"$PP" -I "$S/people_pass.py" apply --out "$P" --names "$W/ae/people_names.json" --selects "$W/ae/selects.csv" \
    --build "$W/build" --prefix PROJECT-D_ --suffix _2026 --day <DAY> "$W/build/export_DAY_1.xml" --day ...
bash "$W/build/people/build_people.sh"        # one build_theme_timelines.py --all-as call per person
# project finished (editor says so)
"$PP" -I "$S/people_pass.py" purge --out "$P"            # face prints; --all also crops, sheets, review frames, references
```

- **Order:** scan does not need the references, so start it early. Re-run `refs`, `group`, `sheets` and `apply` whenever the
  editor adds a reference person; they take seconds.
- **`people_names.json`** holds only what the editor answered for `PERSON_n`:
  - `{"PERSON_1": "<typed name>", "PERSON_2": "skip", "PERSON_4": "same:PERSON_1", "PERSON_5": "same:<Reference Name>"}`.
  - Reference people need no entry: their folder name is their name.
  - A typed name equal to a reference name joins that person.
- **Resumable:** `scan` skips clips that are already finished. A new select range on a scanned clip needs that clip's shard
  deleted and the clip rescanned.
- **Speed (PROJECT-D sample, M1 Ultra):** about 13–20 analysed frames per second at 8 jobs from the proxies, so about 1–1.5 h
  for 35 h of footage at the profile's job count.
  - `refs` takes about 10 s for 8 photos.
  - Reading the sources instead is several times slower: Canon 10-bit 4:2:2 H.264 decodes below real time on the CPU.
  - Run it in the background with the dashboard.

## 7. The chat checkpoint (at the plan checkpoint, before any Premiere write)

1. Run `sheets --top 5` and paste what it prints into chat:
   - **Reference people:** screen time, selects, matches to review, and categories.
   - **Unmatched frequent people:** each with screen time, selects, review count, clips, categories and the closest face, plus
     the sheet's absolute path. Add one markdown image line per sheet, so a host that renders local images shows them.
2. If the host can't show images, open the sheets locally for the editor (`open -a Preview <sheet>`). Never upload them.
3. Ask with **AskUserQuestion**, one question per `PERSON_n`, at most 4 per call:
   - header `PERSON_n`;
   - options: **"Skip: not a key person"** and **"Same as <closest>"**, where `<closest>` is the `closest` column (a
     `PERSON_k` or a reference person; a face-print hint, never a new name);
   - the tool's own free-text **Other** is where the editor types the name; say so in the question text.
   - Add a last question: **"Show me more people?"** (yes → `sheets --start 6`, then ask again).
   - If AskUserQuestion is unavailable, ask the same choices as a numbered list in chat.
4. Write `people_names.json` only from the answers. An unanswered person counts as skip.

## 8. The person timelines

- **One per named person** (reference folder or chat name):
  - named `<PREFIX>_<NAME>_<YEAR>` (the editor's pattern), in **`_UNSKIP AE/05_PEOPLE`**;
  - built with `build_theme_timelines.py --all-as`, so every house rule holds: cut clips, back to back,
    hero → strong → backup, grade colours, each select's own in/out and speed, rotation, and the LUT pass after import
    (`rec709-pass.md`), then renames (`apply_renames.jsx` with that person's `renames.tsv`).
- **Exception to one home per select:** like BEST_OF, a person timeline repeats selects. Each select also stays in its
  category timeline.
- **Confident matches only** go in. A select counts when its best face for that person is confident:
  - **Reference people:** distance ≤ 0.45 to their nearest usable reference photo, and at least 0.04 closer than to any other
    reference person.
  - **Chat people:** distance ≤ 0.50 to the group's centre.
  - **Both:** the face is at least 40 px on the 1280 frame, not turned past 0.32, and not soft.
- **Review matches are never added.** They go to `04_AE/people/review.csv` with one frame each:
  - frames in `review/<NAME>/<select>_<t>s.jpg`, upright, with the face boxed; contact sheet `sheets/review_<NAME>.jpg`;
  - reasons: weak match (references 0.45–0.55, chat 0.50–0.60), close to two references, far away, side profile, soft.
  - Show the editor the sheet. Add a select to a person only when the editor says so.
- **Not found at all:** a person seen only from behind, fully turned away or masked has no face and can't be matched. Say so
  in the handoff.
- **Vertical selects** stay out of the 16:9 person timeline (house rule); the builder lists them.

## 9. Thresholds (calibrated on the PROJECT-D sample, 2026-12-13)

| Name | Value | Meaning |
|---|---|---|
| `REF_SURE` / `REF_MAYBE` | 0.45 / 0.55 | reference match: confident / review distance (strict) |
| `REF_MARGIN` | 0.04 | the nearest reference person must beat the second by this |
| `REF_MIN_FACE` / `REF_MIN_SHARP` | 80 px / 15 | usable reference photo (at 1600 px long side) |
| `LINK_CLIP` | 0.45 | same person inside one clip |
| `LINK_ALL` | 0.50 | same person across clips |
| `SURE` / `MAYBE` | 0.50 / 0.60 | chat person: confident / review distance |
| `MIN_FACE` / `CLEAR_FACE` | 40 / 56 px | on the 1280 analysis frame (about 120 / 170 px in UHD) |
| `MAX_YAW` | 0.32 | head turn (nose offset ÷ eye distance) |
| `MIN_SHARP` | 8 | Laplacian variance of the 150 px chip |

- **`MIN_SHARP`:** C80 stage proxies measure a median of 11 and R1 to-camera proxies 55.
  - At 25, no stage face passed and the stage speaker was missed.
  - At 8, the speaker grouped across 4 clips, and the Day 2 people did not change.
- **Reference test (2026-12-13):** four test references, made from stills of 5 sample clips:
  - Two-photo references matched their person in other clips: 12 of 17 faces confident in a second studio clip. On another
    stage clip 14 of 19 were within the distance, but only 4 passed the face checks; the rest were side profiles, so they
    went to review. Median distance was 0.31–0.42 on the same clip and 0.36–0.49 on others.
  - The single-photo reference had a median distance of 0.51–0.54, so most of its faces landed in review.
  - No face was confidently matched to the wrong reference person.
- **Change a threshold** only after testing it on known clips, and write it down here.

## 10. Known limits

- **What HOG finds:** frontal and slightly turned faces only. Profiles, backs of heads and very small faces in wide shots are
  not found. Stage speakers often come out as "side profile" review matches.
- **Look-alikes** can be grouped together, and one person can split into two groups (glasses on/off, very different light).
  A reference person's soft or distant faces can also form their own `PERSON_n`. That is what "Same as …" and the editor's eye
  are for.
- **A reference photo taken from the footage itself** matches its own clip almost perfectly. Judge the references by other
  clips.
- **Screen time** is counted in 1-second steps from confident faces only.
