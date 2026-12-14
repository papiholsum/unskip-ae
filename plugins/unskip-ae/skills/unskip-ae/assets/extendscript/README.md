# ExtendScript templates for `execute_extendscript` (premiere-pro connector)

Tested on Premiere 26.5 (PROJECT-E, 2026-12-11/12). See `references/premiere-recipes.md` for when to use each one.

How to use: read the file, replace the `__UPPERCASE__` placeholders, and pass the text as `code`. The connector wraps it in a
function, so the script must end with `return <string>`. `eval`/`evalFile` are rejected; File reads are allowed, so pass
data as a TSV file and keep the logic inline. A call over 45 s times out the bridge but Premiere keeps running: wait for
Premiere's CPU to fall idle (or for the files it writes), then verify with a read-only call. Never run two at once.

Templates that take sequence **names** (`apply_renames`, `set_motion`) resolve them only inside the `_UNSKIP AE` bin (by walking
it), so a same-named sequence in an editor's backup bin is never touched. Templates that take sequence **IDs** use them as given:
read those IDs from the `_UNSKIP AE` walk (`_unskip_seqs.jsx`), never from a name search over the whole project.

| File | Does | Placeholders |
|---|---|---|
| `apply_renames.jsx` | gives imported clips their select names (the defining clip keeps the source name on import) | `__TSV__` = renames.tsv from the builders |
| `set_motion.jsx` | Motion scale + rotation per V1 clip, read back | `__TSV__` = <name>.motion.tsv |
| `lumetri_lut.jsx` | adds one Lumetri per V1 clip with only the Input LUT set, read back | `__SEQ_IDS__`, `__RULES__` |
| `export_frames.jsx` | full-size PNG of the timeline at given frames (QE), for frame_match.py and viewing | `__SEQ_ID__`, `__TSV__`, `__DIR__` |
| `ame_queue.jsx` | queues whole sequences in Media Encoder WITHOUT starting it | `__SEQ_IDS__`, `__EPR__`, `__OUT_DIR__`, `__START__` |
| `ame_control.jsx` | stop or clear Media Encoder's queue through BridgeTalk | `__AME_TARGET__`, `__ACTION__` |

Status: `apply_renames`, `set_motion`, `lumetri_lut` and `export_frames` are the scripts that ran on PROJECT-E with the
project values replaced by placeholders (apply_renames now matches audio by start ticks, after a track-index mismatch on
2026-12-12). `ame_queue` and `ame_control` put together the exact calls that ran there (encodeSequence + startBatch;
stopBatch / removeAllBatchItems through BridgeTalk). All pass a JavaScript syntax check; run any of them on one sequence
first on a new Premiere version.
