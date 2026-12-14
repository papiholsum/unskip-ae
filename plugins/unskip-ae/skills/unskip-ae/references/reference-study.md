# Studying reference edits (and reviewing a cut the same way)

The pipeline that built `reference-library/`. Use it when the editor adds references ("learn from these"), and to measure a
cut against the house.

## Pipeline per video

```bash
source "$UNSKIP_AE_SKILL/scripts/env.sh"; S="$UNSKIP_AE_SKILL/scripts"
WORK="$UNSKIP_AE_HOME/study/$(date +%F)"; mkdir -p "$WORK/reports"     # or the session scratchpad
bash "$S/prep_reference.sh" "<video>" "$WORK/<slug>"        # slug = NN_SHORTNAME, unique in edits.tsv (e.g. 14_EVENT2026)
bash "$S/transcribe.sh" "$WORK/<slug>"                      # one pack at a time; whisper uses every core
"$PY" -I "$S/analyze_reference.py" "$WORK/<slug>"           # shots.csv, sheets/, transcript.txt, loudness.csv, chart, summary
```

1. **Dedupe first.** Reference folders hold several encodes of the same edit (03_REF had 21 files for 12 edits). Compare md5,
   or the cut lists after analysis, before spending agent time.
2. **Study:** one agent per edit, or per pair of related edits, at max effort, with `assets/briefs/reference_brief.md`. Fill its
   `{{placeholders}}` first. Each agent writes `<slug>_shotlog.csv` and a 12-section `<slug>.md` into `$WORK/reports/`. Watch them
   live:
   `python3 -I "$S/progress.py" watch --job study --preset reference-study --work "$WORK" --reports "$WORK/reports" --until-done`
   (run in the background), plus `dashboard.py start`.
3. **Validate:** `python3 -I "$S/validate_shotlog.py" "$WORK/reports/<slug>_shotlog.csv" --shots "$WORK/<slug>/shots.csv"`
4. **Add to the library:** `python3 -I "$S/library.py" add --slug <slug> --work "$WORK/<slug>" --reports "$WORK/reports"
   --title "..." --type aftermovie|recognition|sales|story|spot --short <Abbr> --frame "..." --status "..." --source "..."
   --notes "what it is good for" [--comparison "$WORK/reports/<a>+<b>_comparison.md"]`. This rebuilds `INDEX.md`.
5. **Re-aggregate:** `"$PY" -I "$S/aggregate_house.py"`. Update the `house-style.md` tables that moved and log it in `CHANGELOG.md`.
6. **Synthesis:** if the new edit changes a pattern (a new opening type, a new spine), add it to house-style §2–§4 with the slug
   and timestamps.

## What the measurements mean

- **Cut detection** is adaptive (score ≥0.42, or ≥0.14 and at least 3× the local baseline + 0.02). It is good on hard cuts, merges
  soft dissolves, and can split a shot on flash frames or whips. Agents fix this in the shot log notes.
- **ASL** is the mean shot length. "Corrected" ASL in the reports accounts for detection errors the agent found.
- **Loudness:** `loudness.csv` holds per-second momentary max and short-term mean. The decile curves are relative to each
  edit's own mean, so different masters compare fairly.
- **Beat test:** a lag sweep against a chance baseline. About 1.0× means no measurable beat-locking; ≥2× is evidence of beat cutting;
  small n is noisy.
- **Speech coverage:** whisper segments over runtime. Music-only stretches can produce hallucinated words; check them.

## Gotchas (all handled in the scripts; listed so nobody undoes them)

- ffmpeg's `ebur128` prints its per-frame log only at `-v verbose`.
- Whisper hallucinates on music beds ("you", "thank you", "phone rings"). `-mc 0` stops repetition loops; mark doubtful lines [?].
- Small text (signage, watermarks, typos like "Who's lives") needs full-resolution crops from the source file
  (`frames.py --crop`), not the 640 px proxy.
- Scripts run under `python -I` (isolated), so each one adds its own folder to `sys.path` before importing `_common`.
- In zsh, never name a shell variable `path`: it is tied to `PATH` and breaks every command after it.
- Agents cannot hear. Every sound or music claim must be labelled "inferred".

## Review a cut

When the editor wants a cut checked against the house:
1. Run prep, transcribe and analyze on the export, in a work folder outside the library.
2. Optional: a shot log, for act shares, from an agent with the reference brief (or from the editor's own markers).
3. `"$PY" -I "$S/aggregate_house.py" --compare "$WORK/<slug>" [--compare-shotlog <log.csv>]` prints the cut's ASL and
   loudness deciles under the house curve, and its act shares and act order next to the house and the playbook.
4. Score it against the playbook Section 11 items, with evidence, then tally with `scorecard.py`.
5. Report:
   - the three most important notes first;
   - matches and deviations, with timestamps;
   - whether each deviation looks deliberate (the house breaks the playbook on purpose in known ways: house-style §1, §8).

   Notes only: never "fix" the editor's cut.
