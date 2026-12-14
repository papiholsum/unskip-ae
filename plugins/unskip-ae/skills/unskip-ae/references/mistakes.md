# Common mistakes

From the combined AE brief §16 (`sources/`, private in this edition). M-1 to M-34 are mistakes the studied human AEs made;
M-35 to M-50 are the studies' and agents' own mistakes, which an AI AE is likely to repeat. Format: **mistake → fix**. No mark =
seen on both projects (or STUDY-B made it too); `(provisional: STUDY-A/STUDY-B)` = seen on one only.

**Common thread:** completeness unchecked; coarse evidence trusted; nothing written down.

## 1. Organization and coverage

- **M-1** Folder never checked against the project (never imported: STUDY-A 356 files, STUDY-B 248) → index every file on day one;
  import or explain each (Rule A).
- **M-2** Separate sound never placed → sync it or log why not.
- **M-3** Duplicates or copies unlabelled → compare name, size, duration at ingest; write `_DUPLICATES.txt`.
- **M-4** Cards imported twice → import once; sort bins to check. (provisional: STUDY-A) (House: an MCP import whose result overflowed
  to a file still happened; read it instead of retrying: `premiere-mcp.md`.)
- **M-5** Files identified by folder or name → identify by content, codec and cuts.
- **M-6** Where clips were shot rotated: dropping them → rotate first, then judge. (provisional: STUDY-A)
- **M-7** Whole days, cards or blocks never reviewed → every day and card gets a pass.
- **M-8** No trace of what was rejected → leave a review trace, with a reason if nothing is selected (SEL-37).
- **M-9** Where nightly recaps are delivered: selecting only for them → plan a pass per day. (provisional: STUDY-A)
- **M-10** No legend; colour codes camera, not quality → legend first; colour = grade only, states in markers (ORG-4); label every
  hero.
- **M-11** Spelling drift, typos, stale names and title cards → one naming pattern; read every name and card before handoff.
- **M-12** Whole sections routed, so pieces misfiled or missing from themes → route per shot; check each piece landed.
- **M-13** Two stringouts per day and camera; unmarked late additions; rates varying → one per camera per day; `_ADD<YYMMDD>`; one
  rate and size.
- **M-14** No note of movement, rate or speed; one slow-motion source treated two ways → note each camera's rate and playback
  speed.

## 2. Selection and trimming

- **M-15** A story line's payoff unselected → list story lines; check each payoff.
- **M-16** On a stage job: a ceremony only in a stack skipped → stacks go in the stringout; take the five to eight best reactions.
  (provisional: STUDY-A)
- **M-17** Moments beside the selected piece or later in a long take missed (STUDY-B: 65 of 104 misses sat in used clips) → view every
  hero's neighbours; sample whole long clips.
- **M-18** Clips rejected wholesale by type → second pass over rejected types: sound value (film job), picture value (library
  job).
- **M-19** Quiet listening faces and full-room views skipped → select them.
- **M-20** Short clips rarely picked → short is not waste (SEL-21).
- **M-21** Near-black selects, fragments under 2 s kept → dark only if the subject reads; fix or drop fragments.
- **M-22** Near-identical repeats kept → SEL-25 (film: best two; library: repeats adding light or angle).
- **M-23** Interviews handed over whole, no lines marked → mark the best 2–15 s lines; library job: transcribe on arrival; grade
  lines yourself, or name the grader the brief assigns (P-6).
- **M-24** Good clip, loose points; long pieces with no beat marker (STUDY-B: 84 of 127 heroes re-trimmed) → find the peak; trim to it
  (film) or beat-mark every hero and strong piece (library, TRIM-3).
- **M-25** Outs before the payoff or reaction, or into whips → view +1.5, +3, +4.5 s past every out; out before the camera leaves.
- **M-26** Ins on dead frames, or after the settle, losing a move's head or the moment before → scrub the head; in on the first
  clean frame.
- **M-27** One move split in two, best part in the gap → keep it whole.
- **M-28** Points on unsettled frames → view every frame of each edge second (MOT-1).

## 3. Sync and sound

- **M-29** On a stage job: iso synced one day of three; no re-check after breaks; multicam on a weak angle; stacks never selected
  → sync every iso daily; re-check after breaks; base on the locked frontal angle; grade every stage line. (provisional: STUDY-A)
- **M-30** Sync pairings never measured (STUDY-B: one interview 2.27 s off) → measure each once per file.
- **M-31** Sampled sets (award winners) kept without a note → note the sampling. (provisional: STUDY-A)
- **M-32** With a board mix: camera sound dropped; applause sought on the dry mix → keep one camera's room sound (SB-15).
- **M-33** Call-outs missed; two sync errors merged; angle judged near the line → log call-outs as a type; name what is compared;
  judge the line's own seconds. (provisional: STUDY-A)
- **M-34** Sync offset stated backwards → write which starts first, by how much.

## 4. The studies' and agents' own mistakes

- **M-35** Drop-frame TC computed as non-drop, up to 68 s off (caught by a spot-check) → read each file's start TC, rate,
  drop-frame flag (TOOL-15).
- **M-36** One TC source trusted: ffprobe's differs from Premiere's on some files → take Premiere's stored start TC. (provisional:
  STUDY-B)
- **M-37** Seconds labelled as TC; ranges from frames 1 s apart taken as exact → separate columns; state each range's precision.
  (House: contact-sheet times are ±1–2 s.)
- **M-38** TC helper knew only imported clips; outs past end of file → probe every file; check outs against duration.
- **M-39** Descriptions unsupported by frames, or lost in a re-trim → check them on frames; name what re-trims drop.
- **M-40** Small frames or bursts trusted; batches judged differently (agent heroes downgraded on viewing: STUDY-A 35 %, STUDY-B 3 %) → no
  hero without viewing; one judge; say how many frames were viewed.
- **M-41** Out-extensions ran into something → view every frame you add. (provisional: STUDY-A)
- **M-42** Two heroes of one scene, or one moment listed twice → one hero per scene; check overlaps after merges.
- **M-43** Softness threshold too loose → calibrate on viewed shots (72 % for 0.25 s; STUDY-B reused it unchecked). (provisional: STUDY-A)
- **M-44** Smoothing shortened soft stretches (caught by a synthetic test) → test tools on known answers.
- **M-45** Flags trusted blind: auto close-ups off-subject, movement read as shake, LEDs as flashes, sharpness compared across
  shots, a flag on half the rows → view before trusting a flag; centre by hand; compare sharpness within a shot. (provisional:
  STUDY-A)
- **M-46** Runs unchecked: skipped rows, a malformed agent row, a wrong status filter, a lost section → N in = N out, 0 errors;
  validate tables; check headings.
- **M-47** Speech tool crashed; GPU assumed faster; a tie duplicated rows; scripts order-dependent → transcribe and align
  separately; time back ends; match by overlap ÷ union; idempotent steps. (provisional: STUDY-A) (House: VideoToolbox was slower than
  CPU for Canon H.264; `best-of.md`.)
- **M-48** Stale stats, unread reports, layers counted as shots → regenerate numbers by script; read every report; count only
  what is seen.
- **M-49** Agents paused mid-run → restart them from scratch (unless their context survived; `tools.md` §3).
- **M-50** Lines graded unplayed → mark each row "unheard, needs a human listen".

## 5. House mistakes already logged (from `learnings.md`)

- **A 513-cut, 150-minute selects reel handed over as the AE timeline** → it is an inventory; the AE timeline is a best-of
  (`best-of.md`).
- **An automatic best-of from model scores alone** (dark, flat and back-of-head frames; 13 near-identical host shots; picks
  bunched in two stretches of the day; review in score order) → visual A/B/C grading, one per setup, picks spread across the day,
  review in day order.
- **Agents that held rows in memory lost them at a usage-limit cut-off** → write rows after every sheet.
- **`import_folder` dragged in sidecars and failed** → per-card `import_media` with explicit lists.

### From the PROJECT-E test run (2026-12-11/12, v2.3.0)

- **Selects as markers on source clips** → selects are cut clips on timelines, label = grade, no markers anywhere (`premiere-output.md`).
- **1 s / 3 s gaps between clips** → back to back.
- **A select copied into every theme it fits (76 duplicates)** → one home per select; only BEST_OF repeats.
- **Person and object themes proposed unasked** (85 % repeats) → themes are places and activities; person timelines come only from
  the people pass, for people the editor named (`people-pass.md`).
- **Guessing who someone is** (from a badge, slide, caption or looks) → never. Every name comes from the editor: a reference
  folder or a typed name (`people-pass.md` §2).
- **Matching faces against anything but the editor's references** (online, other projects, the photo folder) → never
  (`people-pass.md` §2).
- **Renamed clipitems in the import XML made 304 duplicate master clips** → the defining clip keeps the source name; rename after
  import (`apply_renames.jsx`).
- **Several sequences sharing `id="sequence-1"`: Premiere built only the first** → unique ids per sequence.
- **Slowed clips placed at 0.4× their source time** (`<in>` written as media frames) → `<in>` is clip time = media ÷ speed, and
  frame-match every speed build. The round trip alone cannot catch it.
- **A whole-shoot slow-motion pass when the editor needed to deliver** → 100 % by default; ask before slowing.
- **Vertical clips rotated into 16:9 themes** → vertical clips go only in the vertical timeline. Rotation is judged per clip on 640-px frames
  and checked on an exported frame (a steep Dutch angle came out upside down).
- **Frame checks failing on correct clips** → crop the source the way Premiere fills the frame; swap width and height for
  rotation-flagged files.
- **Card grouping by card name alone** (two cameras with "CARD 1") → key by camera + card + day.
- **"Queue only" through `add_to_render_queue` started encoding** → `ame_queue.jsx` with `encodeSequence` (`export-ame.md`).
- **An AME preset that letterboxed a 4096-wide timeline** → fill with CropRect `128,0,256,0`; test on a still.
- **`addDLToBatch` on the whole project hung AME for 17 min** → never; queue from Premiere.
- **Trusting `export_as_fcp_xml`'s success message** → check that the file exists.
- **Agents sharing one scratch folder for helper scripts** → each agent gets its own scratch folder.
- **Person checks on 6-frame source strips** → check on timeline frames.
