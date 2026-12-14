# What Claude builds in Premiere, and where (the editor's rule; v2.3.0, 2026-12-12)

This is the editor's own rule for AE mode. It overrides every older bin layout in the skill: `ae-prep.md` §9's old `04_AE` tree,
ORG-12's per-camera stringouts, the act-bin soundbite structure, subclips for anchors, and markers on source clips (v2.2). Audit mode
still writes nothing. How each step is done: `premiere-recipes.md`.

## 1. One bin, its sub-bins, nothing else

```
_UNSKIP AE/                      top level; the only bin Claude creates
  01_STRINGOUTS/   STRINGOUT_<day>            one per shooting day, all cameras, whole clips in shooting order; each select razored and coloured
  02_SELECTS/      <theme timelines>          one per approved category, all days (selection.md §8), plus the VERTICAL_9x16 timeline
  03_SOUNDBITES/   SB_<day>                   ONLY in "with soundbites" mode (ae-prep.md step 0): A lines first, then B
  04_BEST_OF/      BEST_OF                    one hero reel across all days (best-of.md)
  05_PEOPLE/       <PREFIX>_<NAME>_<YEAR>     one per person the editor named (people pass, on by default; people-pass.md)
```

- **Selects are cut clips on timelines, not markers.** A select is the source clip trimmed to its in/out, with its clip label set
  by grade: Green hero, Yellow strong, Rose backup. In a stringout, each select is razored in place and coloured, and unselected
  stretches stay uncoloured. This is how the STUDY-A and STUDY-B AEs built it, and it is the editor's rule.
- **No markers anywhere:** not on source clips, not on sequences, and no head legend marker. Use them only if the editor asks
  (`build_*.py --markers`, `selects_to_markers.py`). **No subclips.**
- **No gaps:** every AE timeline is cut back to back.
- **The legend and read-me go in `ae/README.md`.** Make no other sub-bins (no `00_READ ME`, act, grade, multicam or "temp" bins).
- One copy of each sequence (ORG-11): never `… copy`, `_v2` or a dated duplicate. A second run updates in place (§4).
- **B-roll-only mode** (the RB job): no transcription and no `03_SOUNDBITES`.

## 2. Names: follow the editor's pattern

- Use the house defaults (`STRINGOUT_<day>`, `TH_<THEME>`, `SB_<day>`, `BEST_OF`, `VERTICAL_9x16`) until the editor renames something.
  After that, **use their pattern for every new timeline.** On PROJECT-E they renamed to `PROJECT-D_<NAME>_2026`, so new timelines got
  `--prefix PROJECT-D_ --suffix _2026`.
- The defining clip keeps its source file name, and select names are applied after import (`premiere-recipes.md` §1). Clip names
  carry the select id, day, camera, card, source clip and TC (selection.md §8.4).

## 3. Never touch anything outside `_UNSKIP AE`

- Don't create, move, rename, relabel, change metadata on, delete or re-import any item, bin or sequence outside `_UNSKIP AE`.
- **Never touch the editor's backup bins** (e.g. `02_SELECTS_BU`) or anything inside them, not even to read and re-save. A sequence
  name may exist both there and in `_UNSKIP AE`, so find sequences by walking `_UNSKIP AE`, never by name over the whole project.
- Not built by default: source imports and bin trees, synced stacks, multicams, merged clips, channel maps. Sync results go into
  `ae/sync.tsv`. If the job needs one of these in Premiere, ask first.
- **Never change any of these:** project, sequence-preset or app settings; Interpret Footage; the editor's own timelines and edits.
- **After an import:** if it adds duplicate master clips or a wrapper bin, delete only what that import just created, after checking
  that no sequence uses it.

## 4. Before writing anything: back up, plan, wait

1. Check for a `.prlock` (the project is open on another machine). If there is one, say so and stop.
2. **Ask the editor to save**, then **back up** by making a byte-verified file copy of the saved `.prproj`, and give its path.
   - This connector build has no `create_project_backup`.
   - `save_project_as` would switch the open project, so don't use it.
   - A file copy can't include unsaved changes, so compare the live state with the copy before you trust it.
3. **Snapshot:** run `list_project_items` (it spills to a file; read it with jq) and keep the item list.
4. **Show the plan and wait for a yes.** List:
   - each sequence to create or update: name, bin, cut count, length and days;
   - anything that will be deleted inside `_UNSKIP AE`;
   - the backup path.
5. **Then build:** one sequence first, verify, then the batch, verify again, and `save_project`.
6. **After:** diff the item list against the snapshot. Nothing outside `_UNSKIP AE` may change. Report the diff.

## 5. "Update" = change what exists

- **Not touched by the editor:** import the new version (it merges into `_UNSKIP AE`), delete the old one by ID, and rename.
- **Hand-edited by the editor:** edit in place with ExtendScript (remove, trim, close gaps, reorder; `premiere-recipes.md` §3), so their
  edits stay. **Never rebuild or overwrite a timeline the editor may have touched without asking.** Don't add back what they removed,
  and don't recreate timelines they deleted.
- **Verify by round trip** (`premiere-recipes.md` §2).
