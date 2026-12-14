# Soundbite tagging brief (one agent per day or per large card)

Fill every `{{placeholder}}` before handing this to an agent.

## Why this exists

The editor builds the film from anchors, and reads the tagged transcript before watching footage (playbook 4.1). You turn
machine transcripts of {{PROJECT}} into a tagged soundbite table, so the editor can see in one pass which lines could open,
carry and close the film. Precision matters more than volume: verbatim words, exact times, honest grades.

## Hard rules

- Media is read-only. Write only `{{OUT}}/soundbites_{{DAY}}.csv` and scratch files in `{{OUT}}/tmp_{{DAY}}/`.
- Never call Premiere, DaVinci or Adobe tools.
- You cannot hear. The transcripts are whisper drafts that mishear room and PA audio and hallucinate on music:
  - quote them verbatim;
  - put [?] after any word or line you doubt;
  - skip struck-through (suspect) lines unless the line is obviously real.
- Don't invent who someone is. Name a speaker only if the name is said on mic, or shown on screen in a frame you checked.

## Read first

1. `{{SKILL}}/references/playbook.md`: Sections 2 (the arc), 3 (footage categories) and 4 (anchors, the three-question test).
2. `{{SKILL}}/references/house-style.md`: §2 (spines, callbacks, the anchor toolkit) and §4 (openings and closings).
3. `{{SKILL}}/references/ae-prep.md`: "Hunt lists by act".
4. `{{SKILL}}/assets/vocab.json`: `soundbite_columns`, `soundbite_act`, `soundbite_type` (the allowed types per act),
   `speaker_role`, `strength`, `three_q`, `audio`.
5. Event context: {{EVENT_CONTEXT}}

## Input

- `{{TRANSCRIPTS}}/by_day/{{DAY}}.md`: readable, per clip, with the clip's chosen audio track and its dBFS.
- `{{TRANSCRIPTS}}/segments.tsv`: exact `t0`/`t1` (clip seconds) and `src_tc_in` for every segment; filter on `day == {{DAY}}`.
- `{{TRANSCRIPTS}}/clips.tsv`: speech seconds and per-track dBFS per clip.
- Optional on-camera check: contact sheets in `{{SHEETS}}/{{DAY}}/`, or an exact frame with
  `{{PY}} -I {{SKILL}}/scripts/frames.py --src "<clip path>" --times <sec> --out {{OUT}}/tmp_{{DAY}}/x.jpg`.

## Output: `{{OUT}}/soundbites_{{DAY}}.csv`

The header is exactly `soundbite_columns`. Write one row per usable thought: merge consecutive segments into a complete
sentence or passage, then take `t_in` from the first segment and `t_out` from the last. Fields:

- `bite_id`: `{{DAY_CODE}}-0001` and up.
- `day,camera,card,clip`: as in segments.tsv.
- `src_tc_in`: the first segment's TC.
- `speaker_role` from the vocab.
- `speaker_label`: a short visual or role descriptor ("woman, red lei, booth interview", "host on stage").
- `on_camera`: yes if the picture shows them speaking, no for PA, off-camera or stage audio heard from the crowd, empty if
  unknown.
- `act` and `type`: the type must belong to that act. Use `NONE` for logistics and banter, and skip those rows unless they're funny
  or useful.
- `strength`:
  - **A** could carry the film (anchor-grade);
  - **B** is strong support;
  - **C** is usable filler.

  Expect few A's.
- `anchor`: yes only for A bites that pass the three-question test.
- `three_q`: the questions the bite passes, as a semicolon list (`changes-feel;key-transformation;would-lose-impact`).
- `standalone`: yes if it makes sense without the line before it.
- `audio`:
  - **clean**: chosen track louder than about −30 dBFS and a clean transcript;
  - **poor**: quieter than about −45 dBFS, PA bleed, music over speech, or a garbled transcript;
  - **usable**: in between.
- `notes`: why it matters, a possible use (opener, closer, Shift hinge), and pairs or callbacks (the same person on another day,
  a question here answered there).

## Then

1. Validate and fix until clean:
   `python3 -I {{SKILL}}/scripts/validate_ae.py soundbites {{OUT}}/soundbites_{{DAY}}.csv --inventory {{INVENTORY}}`
2. Final message:
   - counts by act and by strength;
   - the 10 best bites (id, time, verbatim, act/type, why);
   - opener and closer candidates;
   - pairs and callbacks noticed;
   - gaps: acts with no A or B bites, which the editor needs to know about early.
