# Audit mode: studying or checking someone else's finished project

Use this file when the task is to **study, audit, review or learn from a delivered or live Premiere project you do not own**
(another AE's work, a finished job's project, a teammate's timelines). It is the opposite of normal AE work. Source: combined AE
brief §1.6, §7, §13 (`sources/`, private in this edition); the STUDY-A and STUDY-B studies were run this way.

**Not this file:** reviewing a finished *video* against the house style (`reference-study.md`), and normal AE prep in the
editor's own project (AE mode: SKILL.md, `ae-prep.md`).

## 1. The two modes side by side

| | AE mode (normal work) | Audit mode (this file) |
|---|---|---|
| Purpose | prepare footage for the editor | study or check a project someone else built |
| Premiere project | build bins, stringouts, selects, multicam, markers, labels **in the project the editor names**; never touch the editor's own edits (clone first) | **write nothing**; never open it in Premiere; parse a gunzipped copy |
| Media | read-only: never rename, move, overwrite or delete (P-13) | read-only |
| Fingerprint | media folders | project files **and** media folders |
| Outputs | `$W` work folder, then the project (and the drive with a yes) | an analysis folder only (`$UNSKIP_AE_HOME/audit/<name>/` or the scratchpad) |
| Soundbites | timelines with markers (SB-18) + CSV | CSV with source TCs, and say why there are no timelines (SB-19) |

When the task is ambiguous ("look at this project"), ask which mode before the first call. If in doubt, audit mode: it changes
nothing.

## 2. Hard rules (audit mode)

1. **No writes** to the project file, its folder, the media, or the drive: no Premiere calls at all (opening can relink, upgrade
   or autosave), no renames, no sidecars, no caches on the drive (TOOL-4).
2. **Fingerprint first and last** (TOOL-2): size, modified time and md5 of every `.prproj` and its folder; size and mtime of every
   media file (md5 a sample, and say so). `touch "$A/start.marker"` before the first read; at the end
   `find <project and media folders> -newer "$A/start.marker" -print` must print nothing. Report the result.
3. **Read a copy** (TOOL-3): `cp X.prproj "$A/"; gunzip -c "$A/X.prproj" > "$A/X.xml"`; confirm the copy's md5 matches. Parse the
   XML for bins, sequences, clip instances, rate overrides (interpret footage), stored start TCs, markers and labels.
4. **Report what ran, not what was planned** (TOOL-1). Mark anything you could not hear "unheard, needs a human listen" and
   anything you could not play "not played, needs a human view".

## 3. Audit procedure

0. **Set up:** `A="$UNSKIP_AE_HOME/audit/<name>"; mkdir -p "$A"`. Everything below writes only there.
1. **Inventory the footage folder** (`ingest_manifest.py PROJECT --source <footage folder, e.g. 01_FOOTAGE> --out "$A"`, then
   `inventory.py "$A/manifest.tsv" --out "$A/inventory.csv"`): every file, rate, codec, channels, start TC, drop-frame flag;
   duplicates, in-camera proxies, exports. `ingest_manifest.py` expects `<source>/<day>/<camera>/<card>`; for another layout,
   list files with `find` and adapt (`_common.source_parts()`).
2. **Coverage** (`organization.md` §3–5): classify every unique file (never imported → duplicate / waste / gap; imported in no
   timeline; stack only; content timeline only; on a stringout or day reel unselected; selected; in a theme). Totals by class,
   day and camera, in minutes. Read every 0 % or 100 % camera-day as a question.
3. **Know the deliverable before judging the AE.** Film or library (`selection.md` §1). Many "rules" are deliverable-dependent:
   judge a library AE by library rules.
4. **Parse the AE's work into one piece table** (TOOL-20; **no script does this yet**: write one in `$A` against the gunzipped
   XML, test it on one sequence you count by hand, TOOL-6): film → flatten the final sequence through nests and classify each shot
   seen against the selects; library → every AE timeline into pieces, joined to disk by file and seconds (TOOL-7).
5. **Grade samples yourself:** contact sheets for every clip (agents may grade; you view every hero), range bursts, edge bursts
   (`trimming.md` §1). Look for the misses the studies found: payoffs cut short, moments beside the used piece, unreviewed cards,
   beats unmarked.
6. **Sync audit** (`motion-focus-sync.md` §4): measure every pairing the AE marked "synced"; flag colour-only sync marks (MC-8) and
   clips placed on different recorder files in different copies (MC-9).
7. **Timecodes** (TOOL-15): derive TCs from Premiere's stored start TC where it differs from the embedded one; spot-check one per
   camera per day.
8. **Organization audit:** legend present? colours with one meaning? typos? undated late additions? duplicate sequences? read-me?
   (`organization.md` §1, `mistakes.md` §1.)
9. **Write the report** in the analysis folder: coverage paragraph + day × camera table; one line per unused block with its reason
   and best moments; the AE's strengths and mistakes mapped to rule IDs; deliverables as CSVs with source TCs; what was not
   checked; the fingerprint result.

## 4. Turning an audit into skill knowledge

When an audit teaches something new, log it in `learnings.md` with the project name and the evidence. Mark a rule `(provisional:
<PROJECT>)` until a second project confirms it, then promote it (SKILL.md "Keep this skill improving"). The STUDY-A and STUDY-B studies
behind this version are summarised in `evidence.md`.
