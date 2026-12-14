# Reference-edit analysis brief (one agent per edit, or per pair of related edits)

Fill every `{{placeholder}}` before handing this to an agent. This is the brief that produced the 2026-11-04 reference library.
Keep its structure, because `scorecard.py` and `aggregate_house.py` read the report's section 9 and the shot log columns.

## Why this exists

The editor is preparing {{PROJECT_CONTEXT}}. We learn the house style from their reference edits and their Aftermovie Playbook
before touching that footage. You analyze {{SLUGS}}. Your report feeds a cross-reference synthesis, so precision (timestamps,
verbatim quotes, counts) matters more than prose.

## Hard rules

- Media is read-only. Write only into `{{REPORTS}}/` (your report and shot log) and `{{WORK}}/tmp_<slug>/` (scratch frames).
- Never call Premiere, DaVinci or Adobe tools.
- You cannot hear. Everything about music and sound is inferred from the transcript, the loudness chart and the stats, and must
  be labelled "inferred".
- Look at **every** contact sheet. Don't sample. Then pull extra frames where it matters.

## Read first

- `{{SKILL}}/references/playbook.md`: the editor's playbook. Learn the arc and its runtime targets, the seven categories and
  their act mapping, anchors, music, and the Section 11 scorecard. Your analysis is judged against it.
- `{{SKILL}}/references/house-style.md`: what is already known. Note where this edit confirms it and where it breaks it.

## Your data pack: `{{WORK}}/<slug>/`

- `summary.txt`: runtime, resolution, shot count, ASL, shot-length buckets, pace by fifths, shots per 10 s, loudness, speech
  coverage, a tempo guess, and the cut-to-hit test (lag sweep against chance: about 1.0× means no beat-locking, ≥2× is evidence,
  small n is noisy).
- `shots.csv`: the automatic cut list (shot, start_tc, start_s, end_s, dur_s). It can merge dissolves and split flashes or whips;
  note any errors in your shot log notes and in the report.
- `sheets/sheet_XX.jpg`: one mid-shot frame per detected shot, labelled "#shot start duration" (a yellow label means under 0.5 s).
- `energy_chart.png`: short-term loudness (white), momentary (grey), speech (blue), cuts (ticks), shots per 5 s (green bars).
- `transcript.txt`: whisper large-v3-turbo segments with shot ranges. Expect errors and lyric hallucinations; flag doubtful lines
  [?].
- `proxy.mp4`: 640 px, with a timecode bar burned in at the bottom.

Pull extra frames from the proxy for motion, text, transitions and anything ambiguous:

- a single frame:
  `{{FFMPEG}} -nostdin -loglevel error -ss 41.20 -i {{WORK}}/<slug>/proxy.mp4 -frames:v 1 {{WORK}}/tmp_<slug>/f_41_20.jpg`
- a strip across a shot: `{{PY}} -I {{SKILL}}/scripts/frames.py --src <proxy> --strip <start> <dur> --n 6 --out <jpg>`
- small text (signage, watermarks, typos): use `--crop` on the **source** video `{{SOURCE_DIR}}/<file>`, not the proxy.

Always check the first 15 s, the last 20 s, every anchor, every text card and every act handoff.

## Deliverable 1: `{{REPORTS}}/<slug>_shotlog.csv`

One row per detected shot. Keep the detected numbering; add rows like "57b" only if you split a merged dissolve. The columns are
exactly `shotlog_columns` in `{{SKILL}}/assets/vocab.json`:
`shot,start_tc,dur_s,act,category,size,subject,camera,motion,technique,text_on_screen,notes`

- Every value comes from the vocab lists (`act`, `category`, `size`, `subject`, `camera`, `motion`; `technique` is a semicolon
  list).
- For `category`, pick the job the shot does in the edit; a secondary category goes in `notes`.
- Validate with
  `python3 -I {{SKILL}}/scripts/validate_shotlog.py {{REPORTS}}/<slug>_shotlog.csv --shots {{WORK}}/<slug>/shots.csv`.

Then compute, with python, and include in the report: act counts and runtime share; category mix per act (by duration); size,
subject and camera mixes.

## Deliverable 2: `{{REPORTS}}/<slug>.md` (also return it as your final message)

Use exactly these sections, with mm:ss timestamps everywhere:

0. **Identity:** type (aftermovie, promo, VSL, spot, recognition, story, other), brand or event as visible, runtime, aspect ratio,
   shot count, ASL, speech coverage, and who speaks.
1. **Structure map:** a table of time range | act | % runtime | what we see | key lines | pace | loudness behaviour (inferred).
   If the edit doesn't follow the 5-part arc, map it to the closest structure and say how it differs.
2. **Anchors:** the 3–5 load-bearing moments: time, speaker, verbatim line, act served, why it carries weight, and how it is cut
   (music drop, a held shot, on camera vs VO). Name the opening and closing anchors.
3. **Opening (0:00–0:15) and closing (last 20 s):** shot by shot, with shot #, time, what, size, and why it is there.
4. **Shot vocabulary:** the computed mixes; 8–15 signature shots (description, count, example times, act); the handoff devices
   between acts.
5. **Cutting and rhythm:** pace per act; where it speeds up or slows down and why; cuts against dialogue vs music; where it lets a
   moment breathe; shots under 0.5 s and holds over 4 s.
6. **Sound and music (inferred):** build, peak, drops and silence; the peak against the acts; dialogue density; lyrics or not;
   natural-sound moments.
7. **Graphics, titles and text:** every text element, with its exact words, timing, placement, type style and animation; the logo
   and end card; lower thirds or name cards, if any.
8. **Color and look:** the grade, whether it shifts by act (playbook 9.1), aspect ratio and letterboxing, lens and depth-of-field
   character. Note it if the file is marked "non graded".
9. **Playbook scorecard:** a table with columns `| Item | Verdict | Reason |`. Cover every Section 11 item, with a verdict of YES,
   NO, PARTIAL or N/A and a one-line reason. Keep this exact shape: `scorecard.py` parses it.
10. **What to steal and what to avoid:** concrete, and specific to this edit.
11. **AE implications for {{PROJECT}}:** what the AE must find, flag or prep in the raw footage so the editor can build this style
    (soundbite types to hunt, shots per category, audio, multicam). Our material: {{SOURCE_SUMMARY}}

If you analyze two or more edits, write one report and one shot log per edit, then `{{REPORTS}}/<a>+<b>_comparison.md`: what they
share and how they differ.

Length: thorough but tight, with tables over paragraphs, about 1,500–3,000 words per edit, and no filler.
