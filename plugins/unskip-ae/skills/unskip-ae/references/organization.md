# Organization, naming and coverage

Rules for the disk, the bins, names, colours, day timelines and coverage checks. Source: the combined AE brief (STUDY-A +
STUDY-B, `sources/`, private in this edition §5 and §7). Marks follow SKILL.md: no mark = held on both projects;
`(provisional: STUDY-A)` / `(provisional: STUDY-B)` = tested on one project only. **Two versions** = the rule differs for a film job and a
library job (see `selection.md` §1 for how to tell which).

Contents: 1 Organization rules · 2 Templates and the colour legend · 3 Coverage: why first · 4 Coverage procedure ·
5 Coverage rules · 6 Tree A: import a folder? · 7 Limits

---

## 1. Organization rules

Both studied AEs mirrored the disk in bins and kept cards whole; both failed alike: no legend, no read-me, colours with two
meanings, typos, undated late additions.

- **ORG-1. The disk is the master: bins mirror it day → camera → card; card and version numbers run on across days, never
  restarting at 001; never flatten a card.** Never rename source files (P-13). *Why:* any clip is then found from its path or
  name, and a number names one thing. (Matches this skill's `01_SOURCE › day › camera › card` import.)
- **ORG-2. Nothing lives outside a day folder.** *Why:* sources outside the structure get skipped. *E.g.* STUDY-A's second-crew
  interviews and a STUDY-B Day 4 card in a stray folder were never imported.
- **ORG-3. One spelling per camera and name; read every delivered name before handoff.** *Why:* editors search by name.
  *E.g.* `REGRISTRATION`, `INTEVIEWS` (STUDY-B).
- **ORG-4. Colour carries one job, the grade, one meaning per colour, in a legend written before the first label.** Never colour
  by camera (the file name gives it); put state (needs sync, needs a listen) in a marker, or for this editor (no markers) in the
  read-me list. Legend: §2. *Why:* an unwritten or
  double colour misleads.
  *What the evidence actually shows:* **neither studied AE coloured by grade.** STUDY-A's AE used colours as a shifting sorting aid
  (Yellow carried two meanings); STUDY-B's AE coloured by camera (Rose carried two meanings) and marked no hero. Both projects show
  the *problem* (colours with no fixed, written meaning). Grade colours are **the studies' recommended fix**, not a practice
  either AE followed, so they are untested in real use; the specific colours (Green / Yellow / Rose) are the brief's own choice.
  > **Default (editor's choice, 2026-12-11):** grade colours, as the studies recommend. The v1 skill labelled clips and markers
  > by footage category (a proposal, never confirmed); that is replaced. The footage category goes in the bin, the clip name and
  > the clip name instead. The builders follow this since v2.1.0, and since v2.3.0 they make cut clips with no markers
  > (`premiere-output.md`). If the editor states another scheme for a project, theirs wins; write it in the legend.
- **ORG-5. Mark each problem at the clip (marker or title card); the read-me holds the overview.** *Why:* problems kept in a
  separate file get missed. *E.g.* `CAMERA DIED` and `NEED TO SYNC` title cards worked on STUDY-B. **This editor: no markers or
  title cards on AE timelines** (`premiere-output.md`). The read-me lists each problem by timeline, clip name and time.
- **ORG-6. Write down what is not there (not imported, duplicates, not reviewed), each with a reason.** *Why:* rejected must
  differ from unseen. *E.g.* nobody can say whether STUDY-B's M-CAM Days 3–5 were skipped on purpose.
- **ORG-7. A theme piece is an exact copy of a day-timeline piece.** *Why:* it traces back in one step.
- **ORG-8. One frame size and rate for every timeline; one slow-motion method for the whole job, written down.** *Why:* nobody
  can tell slow from real time without opening clip properties. *E.g.* STUDY-B: R1 59.94 at 40 % on Day 1, real time on Days 2–5.
- **ORG-9. Where slow motion is conformed: two versions.**
  - *Film job:* native speed in stringouts and themes, so ins and outs stay in source seconds; conform in the edit. *Why:* the
    select list stays exact.
  - *Library job:* conform once in source settings (Interpret Footage). *Why:* later editors take pieces without the source.
  - *When:* one film → film version; reuse by many edits → library version. Cause: project. Either way, ask before
    `set_footage_interpretation` (premiere-mcp.md) and write the method in the read-me.
  - **This editor (RB, 2026-12-11): never Interpret Footage.** Speed goes on the timeline clip only, and the default is 100 %:
    ask before slowing anything (`motion-focus-sync.md` §10).
- **ORG-10. Date every post-handoff change in its name (`_ADD<YYMMDD>`).** *Why:* new is told from old.
- **ORG-11. One copy of each sequence; when duplicating, rename the item, not only the tab.** *Why:* copies drift (STUDY-A had two
  stringouts for one camera-day; STUDY-B had one clip on different recorder files in two copies).
- **ORG-12. Day timelines: two versions.**
  - *Film job:* one stringout per camera per day, whole clips, nothing deleted; selects are through-edits, so the clip is the
    handle.
  - *Library job:* one reel per day (`DAY N`), all cameras, shooting order, sectioned by title cards named as the themes;
    keepers bladed. *Why:* one timeline per day instead of 400 clips.
  - *When:* by deliverable. Cause: project.
- **ORG-13. Theme projects get grade bins (`01_HERO`, `02_STRONG`, `03_BACKUP`).** *Why:* loose clips hide grade and origin.
  (provisional: STUDY-B)
- **ORG-14. The name says the timeline type; a prefix sorts it.** *Why:* the editor reads the list. (provisional: STUDY-A)
  Once the editor renames Claude's timelines, follow their pattern for every new one (RB: `PROJECT-D_<NAME>_2026`).
- **ORG-15. A card is camera + card, never the card name alone** (RB, 2026-12-11). Two cameras had a "CARD 1": the merged key
  hid the FX3's wrong clock and made a dashboard group vanish. Key groups, audits and sheet files by camera · card · day.
- **ORG-16. One day folder holding more than one clock date: ask the editor how to split it** (RB: DAY_7 held 03-30 HQ and
  03-31 the host city, and the editor split it by date). Then map the selects `day` to the inventory day yourself; nothing does it
  automatically.

## 2. Templates and the colour legend

Film column (provisional: STUDY-A); library column (provisional: STUDY-B). The house bins this editor already approved (PROJECT-C
HAPPINESS: `01_SOURCE` mirroring the drive, `AE Timelines` with `_AE` copies) stay as they are; since 2026-12-11 Claude adds
nothing beside them and builds only inside `_UNSKIP AE` (`premiere-output.md`). The table below is for reading other projects.

| | Film job | Library job |
|---|---|---|
| Disk | `01_SOURCE/<YYYY-MM-DD>_DAY_<NN>/<CAM>/<CAM>_<NNN>/`, plus `STAGE/`, `AUDIO/`, `2ND_UNIT_<NAME>/`; `_DUPLICATES.txt`; `FOOTAGE_INDEX.csv` (one row per file: `duplicate_of`, `in_project`, `not_imported_reason`, `reviewed`) | `01_FOOTAGE/<NN_DAY-N_MM-DD-YYYY>/<X-CAM_NAME>/<card>/`; `00_README.md` (not imported and why, legend, slow-motion method, interview sync status) |
| Project | `00_READ ME`, `01_FOOTAGE`, `02_AUDIO`, `03_SYNC`, `04_STRINGOUTS`, `05_SELECTS`, `06_GFX_MUSIC`, `99_EDITOR` | one per day, one per theme |
| Names | `D2_C50_STRINGOUT`, `D1_STAGE_SYNC_v02`, `SEL_CROWD`, `SB_D2` | `DAY N`; title cards = theme names |

**This editor's projects (AE mode):** the studied layouts above are evidence, not the target. What Claude builds follows
`premiere-output.md`: one `_UNSKIP AE` bin, four sub-bins, one stringout per day (all cameras, not ORG-12's per-camera form),
nothing touched outside it.
| Tracks | stage stack: V1 programme, V2 iso, V3–V5 roaming; A1 programme, A2–A3 room sound, never deleted | V1 pieces; V2 Lumetri adjustment layer for the look, **switched off when judging** (Rule B); V3 letterbox matte (STUDY-B used 2.66:1); beat markers (TRIM-3) |

The disk columns describe what the AE *asks for or documents*; the AE never moves or renames camera files to make the disk
match (P-13). `FOOTAGE_INDEX.csv` lives in the work folder (`$W/ingest/`), built from `inventory.py` output.

**Colour legend, both jobs (ORG-4; the studies' recommendation, chosen by the editor as default).** Label colour = grade only:

| Label | Grade | Skill rating (`vocab.json`) |
|---|---|---|
| Green | hero | 3 |
| Yellow | strong (STUDY-A "select") | 2 |
| Rose | backup (STUDY-A "alternate") | 1 |
| default | not selected | n/a |

No other label colour. Neither studied AE used this legend; the colours are the brief's choice. **States** go in a
marker named for the state: `keep whole`, `audio only`, `needs sync`, `placed, not verified`, `needs a listen`, `misfiled`.
Marker colours are a separate set: Red = problem, Green = sound, Blue = hero note (provisional: STUDY-A).
- **This editor (v2.3.0): no markers.** Category and grade go in the clip name and bins, and states go in the read-me list.
- Write the legend before the first label. In this editor's projects it goes in `ae/README.md` only: no head marker and no
  `00_READ ME` bin (`premiere-output.md`). Elsewhere it goes in `00_READ ME`.

## 3. Coverage: why it comes first

A project lists what was imported, not what was shot. Compare folder and project in numbers, before selecting and again before
handoff (Rule A). *E.g.* STUDY-A: the 16 % never imported held the film's interviews; STUDY-B: 248 files never imported, including
three days of a roaming camera, with no note.

Levels to count (unique files only): imported; in no timeline; in a stack only; on a stringout or day reel; selected; in a
theme. STUDY-A: 84 % imported, 9.0 % of imported selected. STUDY-B: 92.4 % of minutes imported, 43.1 % on day reels, 33.3 % in a theme.

## 4. Coverage procedure

1. Probe every file (`inventory.py`). Remove copies, in-camera proxies and finished exports (WF-3).
2. Read the project's sequences from a gunzipped copy of the `.prproj` (TOOL-3) or, in AE mode, from the live project.
3. Classify timelines (stringout, day reel, stack, theme, content).
4. Give each unique file one class: never imported (**duplicate**, **waste**, or **gap** = should have been imported; Rule A),
   imported in no timeline, in a stack only, in a content timeline only, on a stringout or day reel but unselected, selected,
   in a theme.
5. Total by class, day and camera, in minutes.
6. Judge deliberate or missed (below); view what was left out.
7. Report (below).

Check: unique = imported + never imported; hand-check five files.

**Deliberate or missed.**
- STUDY-A tests (provisional: STUDY-A): zero labels on a block → missed; labels with visible logic → deliberate; outside the folder
  structure → missed until proved otherwise; vertical or 360 → probably deliberate; words unread → not judged; the film used
  it → missed.
- STUDY-B tests (provisional: STUDY-B): 0 % or 100 % → a question (COV-2); reviewers find heroes in it → missed.

**Reporting** (provisional: STUDY-A): a paragraph of totals per level; a day × camera table; one line per unused block with its
reason and best moments.

**Against the deliverable:** film → count the shots seen in the final film and where each came from; library → view the
missed moments reviewers flagged. Method: TOOL-20 (`tools.md`).

## 5. Coverage rules

- **COV-1. Check the whole folder against the project before selecting, per day and camera, in minutes, at every level; give a
  reason for anything left out.** *Why:* totals hide empty camera-days. *E.g.* STUDY-B: Day 4 Osmo 94 % kept, Day 5 Osmo 0 %.
- **COV-2. Read a 0 % or 100 % camera-day as a question.** *Why:* either can be choice or accident (a STUDY-B 100 % day was an
  unsorted dump). (provisional: STUDY-B)
- **COV-3.** Find the peak before you trim: TRIM-1.
- **COV-4.** Keep the head of a designed camera move: TRIM-10.
- **COV-5.** Look past every out: TRIM-12.
- **COV-6.** Never split one continuous move into two selects with a hole: TRIM-4.
- **COV-7. A clip used once still needs a full look.** *Why:* the AE's range is not the clip's best. *E.g.* STUDY-B: 65 of 104
  missed moments sat in clips the AE used.
- **COV-8. Quiet listening faces are selects.** *Why:* editors use them.
- **COV-9.** Every day and every card gets a selects pass: SEL-19.
- **COV-10.** A directed session is always selected: SEL-18.
- **COV-11. Scale shots are always selected.** *Why:* they show the event's size.
- **COV-12. Separate sound is married to picture or logged unusable.** *Why:* unplaced sound is invisible (STUDY-A: 499 min
  unplaced).
- **COV-13.** Fix or bin sideways and vertical clips on purpose: SEL-34.
- **COV-14.** Leave a trace of what was rejected: SEL-37.
- **COV-15.** Never judge log footage by its ungraded look: Rule B.
- **COV-16. Count rejects reviewers agree with, by reason.** *Why:* shows whether misses are concentrated. (provisional: STUDY-B,
  agent-only)
- **COV-17. Interviews are selected by reading.** *Why:* lines do not show on a contact sheet. (provisional: STUDY-A)
- **COV-18.** Short clips still get a look: SEL-21.
- **COV-19.** On a stage job, make selects in the synced stack: MC-14.
- **COV-20.** Stack clips go in the day stringout (film) or interviews stay off the reels (library): MC-10.
- **COV-21.** In a ceremony line, pick the five to eight best reactions: SEL-17.

## 6. Tree A: import a folder?

1. Count files, minutes, camera, day; compare with the project; name never-imported cards first.
2. Duplicate → one copy, listed. In-camera proxy or export → not footage; say why.
3. Speech, any crew → import and transcribe. Separate sound → import and place.
4. Phone, 360, vertical → contact sheet; worth keeping → own bin; else out, with a reason.
5. Camera card → import whole; stringout or day reel; then Tree B (`selection.md`). Identify by content, not name.
6. Log every gap with a reason.

Import mechanics (explicit per-card lists, no sidecars, DNG excluded, recovery after a partial failure): `premiere-mcp.md`.

## 7. Limits

Contact sheets (a frame every ~4 s) miss short moments and focus. "Deliberate" was each study's reading; neither AE was asked.
One 160 s film tests B-roll taste only (STUDY-A); STUDY-B's sheets, built around the AE's pieces, lean toward agreement.
