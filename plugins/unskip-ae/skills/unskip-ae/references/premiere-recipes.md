# Premiere recipes that worked (PROJECT-E, Premiere 26.5.4, 2026-12-11/12)

These were tested on a real project through the premiere-pro connector, `execute_extendscript` and FCP7 XML (xmeml). Where they go
and the backup/plan rules: `premiere-output.md`. Connector facts and the method order: `premiere-mcp.md`. Templates:
`assets/extendscript/`. On a new Premiere version, run each one on a single sequence before batching.

## 1. Build timelines as XML, import, rename

1. **Export the source sequence:** `set_active_sequence`, then `export_as_fcp_xml` to `$W`. The export reports success even when
   the output folder doesn't exist, so check that the file is there (RB, twice).
2. **Build:** `build_theme_timelines.py` (every theme timeline, the best-of and the vertical, in one command) or `build_selects_reel.py`.
   The builders already do this:
   - **Cut clips, not markers:** each select is the source clip trimmed to its in/out, with its label colour set by grade.
   - **The defining clipitem keeps the source file name.** Premiere makes a new master clip named after the first clipitem
     that defines a `<file>`, so renaming it before import made 304 duplicate master clips named like selects. The select names go in
     `<out>.renames.tsv` and are applied after import (step 4).
   - **Every sequence gets a unique `id`** (`sequence-<uuid12>`). With several sequences sharing `sequence-1`, Premiere builds
     only the first one and reads the rest as references. `MZ.EditLine`, `MZ.WorkInPoint` and `MZ.WorkOutPoint`, copied from the source, are stripped.
   - **One top bin `_UNSKIP AE` wraps the output.** The xmeml `<project><name>` is ignored and its child bins land at the project
     root. A top bin named like an existing one **merges into it** (RB 12-12: 2 sequences merged, no new master clips), so no
     `move_items_to_bin` is needed. Exception: a one-sequence XML sometimes made a second root bin of that name. If so, move the
     sequence with `moveBin` and delete the empty bin.
3. **Import:** this build's connector `import_fcp_xml` takes only `filePath`, with no mode or target bin. The import links to the
   existing master clips.
4. **Rename:** run `assets/extendscript/apply_renames.jsx` with `renames.tsv`. It renames by V1 index, guarded by the source stem,
   and matches linked audio by identical start ticks, because Premiere can shift audio track numbers on import.
5. **Check for duplicates:** list the project items. Master clips must not have grown, and any new item must be inside `_UNSKIP AE`.

## 2. Verify by round trip

The connector has no tool that reads clip labels or markers in bulk, so export each built sequence with `export_as_fcp_xml` and compare
names, in/out, labels, markers (expect 0) and cut count against the XML you imported: 0 mismatches on 15 sequences.

- Premiere renumbers clipitem, file and masterclip IDs on every export, so a raw text diff is useless. Compare clip by clip.
- For an effects-only pass, export, strip the Lumetri filters and the zoom attributes (`TL.SQTimePerPixel`, `MZ.EditLine`), then
  diff against the last verified export. It must be byte-identical.
- For a speed-changed clip, compare **source media time from pproTicks**, never the timeline in/out.
- The round trip cannot catch a wrong in point: Premiere exports back exactly what it was given. Speed builds also need the frame
  match (§6).

## 3. Update in place

"Update" keeps each sequence's identity where possible. Two methods were tested:

- **Rebuild:** import the new XML, which merges into `_UNSKIP AE` so the old and new versions sit side by side. Then delete the old
  sequences **by ID** (`app.project.deleteSequence`, in one guarded ExtendScript), rename, and check against the step-1 item list:
  only the sequences inside `_UNSKIP AE` may differ. Ask before rebuilding any timeline the editor may have touched.
- **Edit in place** (ExtendScript `TrackItem`). Use this when the editor has hand-edited the timeline and must keep their edits:
  - **Remove:** `TrackItem.remove(false,false)` removes one item only. Remove linked audio track by track, matched by start and end ticks.
  - **Close a gap:** `move()` each later item by a negative Time offset, in ascending order, on every track.
  - **Trim:** set `end` together with `outPoint` (and `start` with `inPoint` for heads), keeping the delta a whole number of timeline
    frames. Setting `end` alone leaves `outPoint` stale, and the XML then shows a mismatched source span.
  - **Reorder:** `move()` moves one item, so move its audio items too. Use two passes so nothing overlaps: first move everything by
    +X past the end, then move each item by (target − current). 358 moves ran in one call.
  - **Verify:** export again and compare with the pre-edit export.

## 4. Motion (scale and rotation)

`set_motion.jsx` reads `<NAME>.motion.tsv` (seq, V1 index, stem, rotation, scale) and sets Motion Scale and Rotation with
`setValue(v,true)`, reading each value back. It is guarded by the project item name and handles one sequence per call: 692 clips,
0 bad. The values come from `build_theme_timelines.py --vertical` (`motion-focus-sync.md` §11).

## 5. Frame exports (for viewing and frame matching)

`export_frames.jsx` uses QE `exportFramePNG(CTI.timecode, path)` after `openSequence` and `setPlayerPosition`, and writes full-size PNGs.
- `.png` is appended to the path you give it.
- Each frame takes about 1.2–2.2 s and is about 12 MB, and Premiere is blocked while it runs. Keep each call to 16–25 frames. Past 45 s
  the bridge times out, but Premiere keeps writing: poll the folder for the files, then call `verify_premiere_connection` once.
- A long loop can be stopped early by creating the files it checks for, because it skips them. There is no other abort.

## 6. Frame match (every build with speed changes)

`frame_match.py JOBS.tsv --out match.tsv` compares each Premiere frame with an ffmpeg frame of the source at the intended time, with
the same LUT. It searches ±1.5 s, crops black bars, tries rotations 0/90/180/270, and crops the source the way Premiere fills the frame.
- **Why it matters:** the slow-motion in-point bug (§7) put every slowed clip at 0.4× its intended source time. Only this check caught it.
- **Verdicts:**
  - PASS: within ±0.25 s.
  - PASS_STATIC: near-static, so the time can't be read from the picture.
  - STATIC_AMBIGUOUS: report it separately.
  - FAIL: the frame is at the wrong time.
  - `_POORMATCH`: the picture differs. Look at it.
- **Cost:** about 2.2 s per frame in Premiere, so 1,452 frames is about 55 minutes with Premiere blocked. Check a sample (every hero
  plus one per clip type) unless the editor asks for everything, and **say how long it will take before starting.**
- **Two causes of false fails** (fixed in the script):
  - comparing against the uncropped source when DCI 4096 is rotated into a 2160×3840 frame (about 6 % is lost top and bottom);
  - ffmpeg auto-rotating rotation-flagged files (FX3), when the width and height were not swapped.

## 7. Speed by XML (Time Remap)

A clipitem with `<filter><effect>` effectid `timeremap` (speed N, variablespeed 0, reverse FALSE, frameblending FALSE) imports
as constant speed with frame sampling. `build_*.py --speed-col` writes it. This convention was verified against Premiere's own
40 % export:
- **`<in>` is clip time** (media frames ÷ speed); `<out>` = `<in>` + timeline length; `<start>`/`<end>` are timeline frames.
- **`pproTicksIn` and `pproTicksOut` are media time.**
- Premiere rounds a slowed in point up to a (1/speed)-frame grid (2.5 frames at 40 %), so keep slowed cuts on a 10-frame grid.
  ExtendScript `inPoint` reports the rounded value.
- Slowed clips get video only.

Untested connector tools that might also set speed: `speed_change`, `set_clip_speed_qe`, `get_clip_speed`, `set_time_interpolation`.
**Never use Interpret Footage.**

## 8. Sizes and timeouts

- `get_sequence_structure` (548 k characters) and `list_project_items` (913 k characters) exceed the tool result limit and spill to a file.
  Read the saved file with jq or Python; don't page by calling again.
- Any `execute_extendscript` call over 45 s times out the bridge while Premiere keeps working. Wait for Premiere's CPU to go idle, or
  for the files it writes, then verify with one read-only call. Never send a second script while one is still running.
