# Soundbites, interviews and audio

Source: combined AE brief §11, Tree I and §13.5 (`sources/`, private in this edition), merged with the house soundbite
workflow (`ae-prep.md` steps 3–5, `assets/briefs/soundbite_brief.md`). Marks as in SKILL.md. Sync and lip sync are in
`motion-focus-sync.md`.

**Why words first.** STUDY-A: the film's 73 spoken pieces came from 26 lines in about 23 hours of speech; the editor searched
unaided, and 17 interviews were never imported. STUDY-B: nothing was transcribed, so 4.5 hours of interviews could only be played.
This editor builds anchors first and reads the transcript first (playbook 4.1), so this file is the AE's most valuable output.

Contents: 1 SB rules · 2 The A/B/C scale · 3 Edges and reactions · 4 Tree I · 5 How the house fields map

---

## 1. SB rules

- **SB-1. Words before pictures: P-6.** Transcribe and read everything on arrival; deliver graded lines with exact ins and outs
  (film: before picture selects; library: after them, or name the grader).
- **SB-2. On a library job, put the soundbite list beside the theme timelines, each line with its covering clip.** *Why:* a later
  editor pairs word and picture without the source. (provisional: STUDY-B)
- **SB-3. Read whole transcripts, one talk at a time; do not keyword-search.** *Why:* search finds only what you expect; whole
  reads catch lines that need earlier context.
- **SB-4. Import and transcribe every interview and recorder file, including second-crew cards, duplicate angles and files on no
  timeline.** *Why:* STUDY-A's never-imported files gave 52 A lines.
- **SB-5. Learn the event's theme phrase and tag every version.** *Why:* such lines cut together across days (STUDY-B: "<the theme word>",
  47 lines). (House: the theme word drives the Disruption and Identity hunt lists.)
- **SB-6. A soundbite is a complete thought that stands alone, usually 2–15 s (STUDY-A figure), ending on a strong word; else log
  "needs context: <what>" and grade lower.** *Why:* a film has no room for set-up.
- **SB-7. Grade A, B or C (§2); log no filler; deliver B too.** *Why:* the editor reads A first; grade predicts "good", not
  "used".
- **SB-8. Tag speaker, type, topic, energy, standalone (yes / needs context), use (open, middle, close, voiceover) and
  `clearance` (SB-10); add reaction, best picture and timing check.** Brief's types: strong line, quotable, story, emotional,
  joke, announcement, open, close, call-out. *Why:* editors search. House mapping: §5.
- **SB-9. Take topics from a fixed list of 15–20 (STUDY-A figure; STUDY-B used 16), written in phase 0 from the programme and story
  lines, approved by the editor, frozen before agents tag.** *Why:* free topics breed near-synonyms.
- **SB-10. Flag client-clearance issues (legal history, ethnic or religious jokes, prices, political symbols, promos) and lines
  recorded twice; tag sensitive remarks, never drop them.** *Why:* cheaper to know before the edit; the client decides.
- **SB-11. Cut on breaths, checked on the loudness curve; flag failing edges, do not force them.** *Why:* word times mark
  recognition, not sound edges. *E.g.* STUDY-A: 802 of 2,464 lines passed all checks; STUDY-B: 30.6 % of edges sat on a clear dip.
  Method: TOOL-16 (§3).
- **SB-12. Mark the strong words inside a long line.** *Why:* STUDY-A film pieces ran a median 1.4 s against 8.4 s logged lines.
  (provisional: STUDY-A)
- **SB-13. Log 1–3 s call-outs (chants, names, "Are you ready?") as their own type, in a second pass.** *Why:* the 9 STUDY-A film lines
  agents missed were such. (provisional: STUDY-A) (House: chants carry the peaks; vocab type `chant` / `call-response`.)
- **SB-14. Pair every crowd reaction with its line: start, length, strength, microphone.** *Why:* an answered line is worth more;
  the reaction is the natural out. (provisional: STUDY-A)
- **SB-15. On a stage job, the board mix does not hear the room; keep camera sound for reactions.** *Why:* a board-mix detector
  found 14 of 30 camera-confirmed reactions.
- **SB-16. Name each soundbite's picture: clip and second, plus any second angle.** *Why:* for 57 of 166 STUDY-A lines the feed was
  not the picture. (House field: `on_camera`.)
- **SB-17. Listen to every A line before delivering it; fix quote and speaker; mark every line you did not hear "unheard, needs a
  human listen".** *Why:* transcripts mishear names and numbers; whisper mishears room and PA audio. (House: quotes stay `[?]`
  until heard.) If you cannot play audio, say so and leave the mark.
- **SB-18. In AE mode, deliver timelines with markers, A first:** `SB_D<N>`, `SB_INTERVIEWS`, `SB_CALLOUTS`; best angle V1,
  second V2; a marker per line with grade, tags and flags; a one-page index. *Why:* a spreadsheet makes the editor type
  timecodes. (provisional: STUDY-A)
  **House rule (editor, 2026-12-11):** one `SB_<day folder>` sequence per day in `_UNSKIP AE/03_SOUNDBITES`, A lines first
  then B, the act in each clip name (no markers since v2.3.0); no act bins, no `SB_CALLOUTS` / `SB_INTERVIEWS` unless asked
  (`premiere-output.md`). Clip
  label by soundbite grade (A Green, B Yellow, C Rose; ORG-4). No script builds soundbite timelines yet (`soundbites.csv` has
  `strength`, not `rating`/`category`): map `strength`→`rating` (A→3, B→2, C→1) and `act`→`category` in a copy, then use
  `build_selects_reel.py --name SB_<day folder> --bin "_UNSKIP AE/03_SOUNDBITES"` on that day's export, back to back (house rule
  since v2.3.0; the team's 1 s / 3 s spacing applies only if the editor asks: `--clip-gap 1 --gap 3`). The CSV
  (`ae/soundbites.csv`) stays as the source table.
- **SB-19. In audit mode, deliver a CSV with source timecodes and say so.** *Why:* the editor must know why timelines are
  missing. (provisional: STUDY-B)
- **SB-20. Say what was not covered.** *Why:* an editor who thinks the log complete stops looking.

## 2. The A/B/C scale

- **A:** could open, turn or close a film (house: anchor-grade). Well under one in five (STUDY-B: 57 of 594).
- **B:** solid body line; one of several, needs context, or long.
- **C:** fragment, bridge, name, announcement or call-out.

STUDY-A medians: A 11.1 s, B 8.8 s, C 6.9 s (agent-only). `anchor=yes` still needs the playbook's three-question reason.

## 3. Edges and reactions

**TOOL-16. Soundbite edge method (rule SB-11): script edges from word times and the loudness curve; flag an edge with no clear
dip, never force it; deliver every flag.** *P/F/E/N* = end of the word before, first word start, last word end, next word start.

- *STUDY-A method (default, provisional: STUDY-A; its flags say why):* in at the quietest point in [max(*P*+0.04, *F*−0.6), *F*−0.05];
  out in [*E*+0.1, min(*N*−0.04, *E*+0.85)], never before *E*+0.12. Flags: in-gap < 0.15 s; out-gap < 0.2 s; edge less than 6 dB
  under the line's 80th-percentile level; alignment score < 0.3.
- *STUDY-B method (provisional: STUDY-B):* quietest 20 ms within 0.40 s before *F* and 0.50 s after *E*, never into a neighbouring word;
  fallback pads 0.12 / 0.25 s; flag an edge within 12 dB of speech.
- *Team method (`team-handoff.md`):* pad 0.08–0.14 s before and 0.18 s after, never into a neighbouring word. When an edge is
  flagged (no clear dip), **keep the flag** (SB-11: never force it) and write the team pad as a suggested edge in `notes`.

Loudness curve = RMS dB, 0.4 s window every 0.1 s. `batch_transcribe.py` gives segment times only; for word times and scripted
edges run `measure.py words` then `measure.py edges` on the clips holding A and B lines (`tools.md` §1a). Its edges are per
WhisperX segment, which won't match whisper.cpp's segments in `soundbites.csv`: match by time overlap, then take the first
overlapping segment's t_in and the last one's t_out. `measure.py` mixes all audio channels to mono; for Canon 4-track clips with
dead inputs, extract the chosen track from `clips.tsv` into `$W` first (`ffmpeg -i CLIP -map 0:a:<track> -ac 1 "$W/x.wav"`).
Crowd reactions: `measure.py events` on a camera's own sound (not the board mix, SB-15).

A flag means "the cut will be heard": move to the nearest real pause, find the same thought said again, or keep it and note a 2–4
frame fade. An out that fails because the crowd comes in is no fault: extend through it.

**Reactions (STUDY-A figures):** detect on camera mics (sound-event score > 0.25, ≥ 0.6 s); on a board mix log "likely", never
"none". Pair if it starts 0.8 s before to 4.0 s after the last word (median 0.8 s after, lasting 2.6 s). STUDY-B graded strength by
the peak score within 6 s after the out: 0.2 / 0.4 / 0.6 = light / medium / strong. Reactions raise grades.

## 4. Tree I: soundbite
1. Needs context → note what, one grade lower; filler → skip.
2. Usually 2–15 s; 1–3 s call-outs are their own type (provisional: STUDY-A).
3. A opens, turns or closes; B body; C fragment. Tag per SB-8.
4. Edges by §3. Reaction on a room mic: heard, likely, none, unknown. (provisional: STUDY-A)
5. Picture: Tree H (`motion-focus-sync.md`), or the interview clip and second.
6. Check by ear; else "unheard, needs a human listen".
7. Deliver: AE mode → timelines with markers, A first (provisional: STUDY-A); audit mode → CSV with source TCs; library → beside the
   themes (both provisional: STUDY-B).

## 5. How the house fields map

`vocab.json soundbite_columns` already holds most SB-8 tags: `speaker_role`/`speaker_label` = speaker; `act` + `type` = the
house's structural type (richer than the brief's list; keep it); `strength` = A/B/C; `standalone`; `on_camera` = picture;
`audio` = audio grade. Not yet columns: **topic, use, energy, clearance, reaction, heard, edge flags**. Until the vocab gains
them, write them into `notes` as `key=value; ...` (e.g. `topic=family; clearance=price-claim; heard=no; reaction=strong`), so
`validate_ae.py` still passes.

**One usable track (house):** `batch_transcribe.py` keeps the strongest track per clip and records per-track dBFS in
`clips.tsv`; a Canon track near −90 dBFS is a dead input. On a stage job keep the camera's own room sound for reactions (SB-15,
MC-6) even when a cleaner feed exists.
