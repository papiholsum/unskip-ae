# Visual selects brief (one agent per day or per card group)

Fill every `{{placeholder}}` before handing this to an agent.

## Why this exists

The editor wants selects organized by the playbook's seven footage categories, with emotional moments flagged, so the rough
cut can be built act by act (playbook Sections 3 and 7). You log the usable moments in the contact sheets of {{PROJECT}},
{{DAY}}.

## Hard rules

- Media is read-only. Write only `{{OUT}}/selects_{{DAY}}.csv`, and keep scratch frames **and any helper scripts** in your own
  `{{OUT}}/tmp_{{DAY}}/`. Never run or edit another agent's files.
- Never call Premiere, DaVinci or Adobe tools.
- **Look at every sheet.** Don't sample.
- **Write as you go.** Create the CSV with its header first, then append the rows for each sheet as soon as you finish it.
  Long runs get cut off (usage limits), and rows held only in memory are lost.
- Sheets show N frames per clip at roughly equal slices, snapped to keyframes, so the times are approximate (±1–2 s). Log moments
  with handles, and pull exact frames when a decision depends on detail:
  `{{PY}} -I {{SKILL}}/scripts/frames.py --src "<clip path>" --times 12.5 30 --out {{OUT}}/tmp_{{DAY}}/x.jpg`
  (or `--strip START DUR` for motion).
- Log footage (Canon Log 2, drone D-Log) looks flat and grey. Judge moments, framing and focus, not color.

## Read first

1. `{{SKILL}}/references/playbook.md` Section 3: the seven categories and the act each one serves.
2. `{{SKILL}}/references/house-style.md` §3: the shot mixes, category-by-act table and signature shots.
3. `{{SKILL}}/references/ae-prep.md` step 6: the house shot priorities and the two extra bins.
4. `{{SKILL}}/assets/vocab.json`: `selects_columns`, `category` (use the seven; GRAPHIC and BLACK are edit-side only), `size`,
   `subject`, `camera` (for `camera_move`), `motion`, `technique`, `selects_rating`, `act`, `selects_flags`, `orientation`.
5. Event context: {{EVENT_CONTEXT}}

## Input

- `{{SHEETS}}/{{DAY}}/*.jpg`, plus `{{SHEETS}}/index.tsv`, which maps each sheet row to its clip, path, duration and frame times.
- `{{INVENTORY}}`: per-clip fps (59.94 or 120 means a slow-motion candidate), orientation and duration.

## Output: `{{OUT}}/selects_{{DAY}}.csv`

The header is exactly `selects_columns`. Write one row per usable **moment**, not per clip: a clip can hold several moments or
none. Fields:

- `select_id`: `{{DAY_CODE}}-V0001` and up.
- `t_in`/`t_out`: clip seconds, with at least 2 s of handle.
- `src_tc_in`: TC when the clip has one.
- `category`: the job the shot would do in the film; `category_2` is optional.
- `size`, `subject`, `camera_move`, `motion`, `technique`: best judgement from the frames. `technique` is a semicolon list (add
  `slowmo?` for HFR clips whose moment would sing slowed down).
- `rating`:
  - **3** = hero (one of the best 30 shots of the event);
  - **2** = good;
  - **1** = coverage.

  Explain every 3 in `notes`. 3/2/1 = hero/strong/backup; heroes are rare (at most ~5 % of rows, one per scene) and the lead
  views every one before handoff. Start `notes` with `basis=agents;`.
- **Rule B:** never downgrade or reject for a flat, grey or dark log look; only measured clipping or crushing is an exposure fault.
- `act_fit`: the acts it could serve, as a semicolon list.
- `flags`: from `selects_flags`. Flag every emotional peak, hug, tear, ovation, ritual, spectacle, group photo and host moment.
- `orientation`:
  - **landscape**;
  - **vertical-rotated**: the camera on its side, picture rotated in a 16:9 frame;
  - **vertical-native**: a 9:16 file.
- `notes`: what happens, why it's good, any problems (soft focus, someone walks through, flare), and possible pairs with other
  shots.

Also note candidates for:
- **graphic plates:** clean-sky dusk aerials and dark stage wides with a clear centre;
- **spot selects:** the strongest 2–5 s moments with full handles.

Put these in `flags` (`graphic-plate`, `spot-select`).

## Then

1. Validate and fix until clean:
   `python3 -I {{SKILL}}/scripts/validate_ae.py selects {{OUT}}/selects_{{DAY}}.csv --inventory {{INVENTORY}}`
2. Final message:
   - counts by category and rating;
   - the 15 best shots (id, clip, time, what, why);
   - flagged emotional moments;
   - graphic-plate and vertical candidates;
   - **gaps** against the house shot priorities: the shots the editor will probably want that this day doesn't have;
   - clips skipped as unusable, with a count and reasons.
