# Sync, multicam, lip sync, motion, focus and exposure

Source: combined AE brief §10, §12, Trees E and H (`sources/`, private in this edition). Marks as in SKILL.md. Measurement
definitions and threshold values: `tools.md` §7–8.

Contents: 1 Sync rules for every job · 2 Stage multicam and angle choice · 3 Lip sync · 4 Sync-check routine ·
5 Motion and focus (MOT rules, fail rules) · 6 Log footage and exposure · 7 Tree E · 8 Tree H · 9 House tools for sync

---

## 1. Sync rules for every job

STUDY-A synced each stage day (programme feed, iso CAM 2, roaming cameras) and built one multicam; STUDY-B synced only interviews to a
DJI lav recorder, by hand, by sound. §2 was tested on STUDY-A only.

- **MC-1. Let the timecode type pick the method, then finish by sound.** Same-name stage files from one desk: by file start,
  checked on lips. Time-of-day cameras: one offset per day. Record-run cameras and recorders: clip by clip, by sound. *Why:*
  timecode alone leaves half-second errors, and some cameras share no timecode at all. (House: clocks disagree by 3–9 h across
  cameras; the day folder wins; `camera-notes.md`.)
- **MC-2. Verify every sync yourself; pass = residual within one frame (42 ms at 23.976), for every pairing.** Stage: five or six
  clips per camera per day (STUDY-A figure); hand-placed takes: every take (§4). *Why:* sync fails silently (STUDY-A had a 2.5 s error,
  STUDY-B a 2.27 s one, both unmarked).
- **MC-3. Re-check sync after every recorder break.** On set, ask for a clap in the first minute after every recorder restart. In
  post, re-measure each file's start after a break on the clap or a hard consonant. *Why:* one track gets moved, the other not.
  (provisional: STUDY-A)
- **MC-4. Measure each camera's own sound against its own picture, once per file; before using that sound, slip it if the median
  lag over at least 5 reliable windows (§3) exceeds one frame.** Under 5 windows it is a hint: listen, and slip only if the lag is
  heard (STUDY-B figure). *Why:* sound-to-sound sync passes a recorder delay to the picture. *E.g.* STUDY-A CAM 2 was 110 ms late.
- **MC-5. Picture placed by file time under sound from the same desk needs no slip if within about one frame; never slide the two
  to match their soundtracks.** *Why:* two desk sounds can differ by frames while the picture is right. (provisional: STUDY-A)
- **MC-6. Keep the camera's own sound in every stack, under the feed or recorder.** *Why:* it is the sync reference and the room
  sound; a board mix has almost no audience.
- **MC-7. State in the handoff which sound goes with each speech camera, and its slip.** *Why:* the editor cannot see it.
- **MC-8. "Synced" must mean "verified": mark "placed, not verified" with a clip marker, not a colour.** *Why:* colour is for
  grade (ORG-4); STUDY-B's "synced" colour sat on four non-matching pairings. (provisional: STUDY-B)
- **MC-9. One recorder file, one placement: a clip in two projects gets the same sound file at the same offset.** (provisional:
  STUDY-B)
- **MC-10. Stack clips and the day stringout: two versions.**
  - *Film job:* every stack clip is also in its day stringout. *Why:* stack-only clips are never labelled.
  - *Library job:* keep interview stacks off the picture reels. *Why:* the reels are picture-only B-roll.
  - *When:* a cut built from stringouts → film; a picture library with interviews held apart → library. Cause: project.
- **MC-11. Choose the stack's frame rate and size on purpose (default: delivery format, house 23.976 UHD) and name it.** *Why:*
  mixed formats make timecodes meaningless between days. (provisional: STUDY-A)
- **MC-12. Re-slip by ear any hand-placed pairing whose residual is over one frame.** (provisional: STUDY-B)

Team rule (`team-handoff.md`): clips stay inside the multicam nest; never pull raw camera clips out; never flatten a nest.

## 2. Stage multicam and angle choice (stage jobs; all provisional: STUDY-A)

- **MC-13. Sync first, in a plain sequence `D<N>_STAGE_SYNC_v<NN>`, every iso camera on every day, one camera per track.** *Why:*
  it shows what rolled when; the iso was the best non-programme picture for 121 of 147 STUDY-A lines.
- **MC-14. Make selects in the stack: walk-ons, gestures, whole-room moments, A lines, unique angles.** *Why:* 15 of 135 STUDY-A film
  shots came from unmarked stack material.
- **MC-15. Build a multicam only where two or more cameras run continuously on one action (over about a minute) and the editor
  will switch; build it from the nested stack, `D<N>_MC_<SUBJECT>_v<NN>`.** *Why:* otherwise it hides roaming clips; one sync fix
  then reaches every cut.
- **MC-16. If you sample a ceremony, say what was left out.** *Why:* gaps look unfilmed.
- **MC-17. Compare all angles at the same instant and on the seconds of the line: subject clean, nothing blocking, background
  helps, in sync.** *Why:* alone, every angle looks acceptable.
- **MC-18. Base angle: locked, frontal, unobstructed; for lines over about 5 s prefer an angle that does not cut.** *Why:* the
  base must never be blocked, and a cutting feed cannot be shortened cleanly.
- **MC-19. Pick the angle by what each does best.** *Why:* the live switcher served the room.

  | Angle | Wins when |
  |---|---|
  | Iso | the feed shows a slide with a boxed speaker, a far or dark wide, only the screen, or cuts mid-sentence |
  | Programme feed | it is frontal and the iso in profile; only its wide sees the stage; video-package words; no iso exists |
  | Roaming | close and low against the LED, scale from behind, two people, the brand, a line's end or applause (whole line in only 10 of 99) |

- **MC-20. Record each angle decision in a marker: angle, three-word reason, and second angle with its second ("then C50 `<clip>`
  from +N s").** *Why:* editors ask "when?".
- **MC-21. Hand over reaction shots with their lines.** *Why:* a visible reaction existed for only 16 of 166 compared lines.
  (provisional: STUDY-A, agent-only)
- **MC-22. Treat a quick angle pick as a first sort; view frames before trusting a roaming angle or rejecting the iso.** *Why:* 11
  of 55 agent picks changed on viewing.

## 3. Lip sync

SyncNet on both projects; a reading is reliable at confidence ≥ 3 and |lag| ≤ 300 ms (STUDY-A figure, reused on STUDY-B); positive = sound
late. Late sound is forgiven more than early. Where camera sound is unreadable, the recorder reading is the verdict.

| Check | STUDY-A | STUDY-B |
|---|---|---|
| Camera's own sound | iso 110 ms late on all 5 files: slip 110 ms earlier | roaming cam +80 ms (4 windows: a hint), others +30–60 ms (1 window) |
| Separate sound | iso under programme sound: within one frame | placed recorder: 22 reliable windows, median +55 ms, 5 at ≥ 80 ms |
| Gross error | 2 files 2.5 s early: moved 2.5 s later | one interview pairing 2.27 s off |

Measure with `measure.py lipsync` (`tools.md` §1a), one reading per call: for MC-4 run it on **at least 5 windows of 10–20 s**
spread over the file (`--start`, `--dur`), always with `--work "$W/lipsync"` (TOOL-4), and take the median of the reliable
readings. To check a separate recorder against picture, first mux it onto the picture at its placed offset into `$W`
(`ffmpeg -i PICTURE -itsoffset <offset> -i RECORDER -map 0:v -map 1:a -c:v copy -c:a pcm_s16le "$W/pair.mov"`) and measure
that. It reports lag_ms with the brief's sign (SyncNet's own offset is the
opposite sign). It needs a visible face of roughly 100 px or more: on proxies or wide shots it may find no face, and then lips are
checked by eye on frames (`frames.py --strip`) around hard consonants and marked "lips checked by eye".

## 4. Sync-check routine

1. Pick the method (MC-1); keep camera sound in the stack (MC-6).
2. Cross-correlate camera sound with the feed or recorder; for hand-placed takes, three 60 s windows spread over the take (STUDY-B).
   Under 180 s: three even windows of at least 20 s, or the whole take as one, marked "low sample" (a default; neither project
   measured short takes).
3. In sync only if the windows agree with each other within 100 ms **and** the residual is ≤ 1 frame (42 ms at 23.976); else
   re-slip (MC-12). Then check lips (MC-4).
4. Re-check after recorder breaks (MC-3); one placement per clip across projects (MC-9).
5. Write a clip marker (`sync checked, +N ms` / `not synced: <why>`); list slips in the handoff (MC-7).

On STUDY-B this caught all nine pairings over a frame off and the four false "synced".

## 5. Motion and focus

**Why stills are not enough:** bumps, reframes, focus pulls and flashes last 0.1–0.7 s, between contact-sheet frames. 17 of STUDY-A's
135 film shots used other seconds of an AE-selected clip.

- **MOT-1. View every frame of the first and last second of every hero and strong select at full rate; a measured flag in the 0.33
  s inside a point forces a move.** *Why:* faults sit at the edges (e.g. a hand over the face on frame 0).
- **MOT-2. Always look past the out: TRIM-12.**
- **MOT-3. The subject's action, not the camera move, decides the grade: G-8.**
- **MOT-4. Heroes are not the sharpest shots; still check tight faces at full size.** *Why:* moving faces in dim light score low.
- **MOT-5. Test the measuring code on a known clip before setting or changing a threshold: TOOL-6.**
- **MOT-6. The measurement nominates; viewing decides.** *Why:* flags miss faults and raise false alarms (a "soft" flag on a
  deliberate rack focus).
- **MOT-7. Move a point off a fault, no further than needed: TRIM-15.**
- **MOT-8. Leave points inside a steady move with no bump: TRIM-17.**
- **MOT-9. Fail on focus only for lost subject detail over the moment: trim, else lower one grade.** *Why:* sharpness is relative
  to the shot.
- **MOT-10. Judge shake by frame rate (fail rules below).** *Why:* 59.94 slows and stabilises; real time cannot.
- **MOT-11. If a re-trim drops a described beat, say so: TRIM-25.**
- **MOT-12. Prefer high frame rate for anything moving; 23.976 for sound, shot steadily.** *Why:* 4 of 6 STUDY-A shake downgrades
  were 23.976 handheld (median sway C80 23.976 2.02 % vs C80 59.94 0.62 %). Pass this to the shooters.
- **MOT-13. Never judge log footage by its flat look or through a LUT: Rule B.**
- **MOT-14. Flag exposure only on measured pixels (§6), then view.** *Why:* only clipped or crushed pixels are lost.
- **MOT-15. Dark is a description; ask whether the lit subject reads.** *Why:* stages and night scenes are dark by design.
- **MOT-16. Timecode: TOOL-15.**

**Fail rules** (STUDY-A values, reused unchanged on STUDY-B):
- **Move a point** when the 0.33 s just inside it holds a jolt, a soft frame (below 72 % of the shot's in-focus level) or, in a
  shot whose median travel is under 6 px/frame, a fast-move frame; or a flash lies within two frames. Move until clean (three
  frames from a flash), no further.
- **Lower a real-time row (23.976 or 25 fps) one grade** when all three hold: median sway ≥ 1.5 % of width; unstable for ≥ 90 % of
  the range; no steady 0.5 s window holds the moment.
- **Lower any row** whose peak is soft. **Keep a sharp-but-moving 59.94 row**, noted "needs stabilising or slow motion".

## 6. Log footage and exposure (Rule B)

Footage is usually log (house: Canon Log 2, DJI D-Log). Never judge a clip by its ungraded look or through a LUT. Flag exposure
only above 5 % of pixels clipped white (≥ 250) or 30 % crushed black (≤ 4), 8-bit, on the ungraded file, then view. Failures were
rare: STUDY-A 3 of 394 measured rows (no hero), STUDY-B 3 of 1,144.

> **Conflict resolved:** v1 used a rough display curve (`_vision.LOG_LOOK`) for model scoring and suggested a review LUT for
> proxies. Both may stay as *viewing aids* to see content, but no grade, reject or downgrade may rest on how the log or the LUT
> *looks*; exposure faults come only from the measured ungraded pixels above. A Lumetri look layer on a reel is switched off
> while judging.

## 7. Tree E: is a flag real?
1. Soft → view the subject close; detail lost → trim or one grade down; rack focus that is the point, or action blur → keep.
2. Focus pull at a point → move to a sharp frame. Real hunting → reject the stretch.
3. Jolt or unstable from a frame-filling moving subject → dismiss.
4. Shake: 59.94+ and sharp → keep, "needs stabilising"; real time → find a steady window ≥ 0.5 s; none, and the shake test fails →
   one down.
5. Fast move at a point: whip → move; steady pan → keep.
6. Flash → move; LED wall → ignore. (provisional: STUDY-A)
7. Exposure → view; dark by design → keep.
8. Write what you saw, with seconds.

## 8. Tree H: picture for a stage line (stage jobs only; provisional: STUDY-A)
1. Judge every camera rolling on the line's own seconds.
2. Feed shows a slide or split → sound only. Clean iso single → base.
3. Roaming camera close on the face → wins, or is the second angle.
4. Line over 5 s → an angle that does not cut. Log a reaction cutaway.
5. Sync each file (TOOL-17, TOOL-18). Multicam only for 2+ cameras on one action for over about a minute.
6. Write the choice in a marker.

## 9. House tools for sync

- `sync_offset.py A B`: audio cross-correlation, one offset plus a confidence score (≥ 3 solid, under 1.5 no match). Use it to
  *place*.
- The team method (`team-handoff.md`: 100 Hz envelope, FFT cross-correlation with z ≥ 25 and ≥ 20 s overlap, spanning tree,
  GCC-PHAT refine, drift splits) is stronger for large multicams.
- STUDY-A's placement test (onset envelopes slid ± 4 s; confidence = peak ÷ next-best peak > 50 ms away; trust ≥ 2.0) is TOOL-17.

> **Conflict resolved:** each tool keeps its own confidence scale (they measure different things); none is a pass by itself.
> A placement from any tool counts as *verified* only after the §4 routine: three windows agreeing within 100 ms and a residual
> ≤ 1 frame. Until then it is marked `placed, not verified`. (`sync_offset.py` reads only the first `--seconds` of each file, so
> cut each window into `$W` first: `ffmpeg -ss <t> -t 60 -i CAM -vn -ac 1 "$W/w1_cam.wav"` and the same `-ss <t + offset>` on
> the recorder, then `sync_offset.py w1_cam.wav w1_rec.wav --seconds 60`; the residual is the reading minus the placed
> offset.)

- Insta360 `_backup.wav` vs its MP4: measure every pair (one measured at 0.48 s); `camera-notes.md`.
- Record groups and offsets in `ae/sync.tsv` (group, reference clip, other clip, offset_s, confidence) and add the verification
  result to its notes.

## 10. Capture rate and slow motion (editor's rules, PROJECT-E 2026-12-11)

**Default: every clip at 100 %. Ask before slowing anything.**
- After a long slow-motion pass, when the editor needed to deliver, they chose plain 100 %. Then they slowed by hand only
  people-free office detail (50 %) and two gimbal moves (40 %).
- So deliver at 100 % and let them slow per clip, or ask. Don't slow whole reels or stringouts.

**Detect the real capture rate:** `"$PY" -I "$S/capture_rate.py" ingest/inventory.csv --timeline-fps 23.976 --out ae/framerates.csv`.

| Evidence | Camera | Reads |
|---|---|---|
| `<clip>M01.XML` `<VideoFrame captureFps formatFps>` | Sony (FX3 …) | direct; S&Q shows captureFps ≠ formatFps |
| an audio stream with live sound | Canon C80/R1 (binary CPF/maker notes have no readable rate) | Canon slow & fast and HFR modes record **no audio**, so audio present = real time |
| file duration ≤ the gap to the next file-name clock | any | a clip longer than the time between takes was slowed in camera |

Decisions are written to `ae/framerates.csv`:

| Decision | Speed |
|---|---|
| `real-time-hfr` (e.g. 59.94 or 119.88 captured and played in real time) | the every-frame speed = timeline fps ÷ capture fps (59.94→40 %, 119.88→20 %, 50→48 %), only if the editor says yes |
| `in-camera-slow`, `real-time` (23.976/24/25) | 100 % |
| `odd-rate` (29.97, mixed), `unclear` | 100 %, listed for the editor; if still unclear, judge the motion cadence |

RB check: 303 clips at 40 % and 120 at 100 %, matching the hand-made table.

**If the editor says slow:**
- Speed goes on the **timeline clip only**, as frame sampling with no optical flow or blending. **Never Interpret Footage.**
- Build with `--speed-col` (XML Time Remap, `premiere-recipes.md` §7). Slowed clips carry video only.
- Re-select at the slow speed (`trimming.md` §10).
- **Then run `frame_match.py`** on a sample: every hero plus one per clip type. The round trip can't catch a wrong in point. The
  v2.2 builder put every slowed clip at 0.4× its intended source time, and only a frame match caught it. Say how long the check will take first
  (about 2.2 s per frame with Premiere blocked).

## 11. Orientation and the vertical timeline (editor's rules, RB 2026-12-11)

- **Vertical-shot clips go only in the vertical timeline** (`VERTICAL_9x16`, frame 2160×3840 at the project rate), grouped by category
  in the 16:9 category order, hero → strong → backup within each group. They stay in the stringouts, upright and pillarboxed, and are
  left out of the 16:9 themes and BEST_OF. A best-of pick that leaves is replaced by the next horizontal strong pick.
- **Rotation is judged per clip from the picture:** the horizon, verticals, people, faces and text glyphs. It is applied on the timeline clip only (Motion),
  with the same value everywhere the clip is used.
  - Motion −90 = counter-clockwise. It fixes a clip whose scene "up" points to the **right** of the raw frame (text reads top to
    bottom). Up to the left → +90. The FCP XML export carries the same sign.
  - A clip can change orientation mid-shot (RB C156 rolls upright at about 12 s), so decide per piece. The builder warns instead
    of guessing when the `rotation` cell isn't a single number.
  - Judge on 640-px sheets with 3 frames per clip, using neighbouring clips for ambiguous ones. 216-px tiles misread about 10 %
    (plaques, figurines, close faces). A steep Dutch angle fooled the eye (C248 came out upside down), so read text glyphs.
    Keep `cant_tell` and `basis` columns, and **check every rotated clip with an exported frame**.
- **Rotation flags:** Premiere honours the Sony FX3 display-matrix flag (it shows 2160×3840), so FX3 clips get scale only. Canon
  R1/C80 sideways clips carry no flag and need rotation. `inventory.py` reads the flag into `rotation`.
- **Scale:**
  - Fill in vertical timelines: seq_w ÷ src_h × 100 (R1 4K 100, R1 2K 200, C80 100, FX3 100).
  - Fit to height (pillarbox) in 16:9 ones: seq_h ÷ src_w × 100 (R1 4K 52.734375, R1 2K 105.46875, C80/FX3 56.25).

  `build_theme_timelines.py --vertical NAME --inventory INV` writes `<NAME>.motion.tsv`. Apply it with `set_motion.jsx`.
- **Framing:** check the source resolution before suggesting a reposition. An R1 4096×2160 clip rotated has 128 px of spare height;
  a C80 UHD 3840×2160 clip rotated has none.
- **Clips that don't fill 16:9** (2K in a 4K sequence, UHD in DCI): the editor deleted most of them from the themes. List them and ask.
  Leave them out with `--skip-nonfilling`; never scale them up silently.

## 12. Motion-measure caveats on log footage (RB, provisional)

- **Soft is over-flagged on log:** sharp, locked-off wides read `soft_stretch=True` at both edges. The 0.72 threshold was set on STUDY-A
  material, so calibrate it per camera before trusting it.
- **After `--start`, the first frames can show alternating 0 / 35–50 px travel** on a static shot (OpenCV seek on long-GOP
  HEVC/H.264 or rotated files). `in_edge_faults` are unreliable with `--start`, so view the frames or seek with ffmpeg.
- **Cost:** motion decodes every frame at full 4K, which took about 4.3 s of compute per second of 59.94 HEVC on a CPU-only Mac Pro
  2019 over SMB. Keep the default scope (hero and strong rows).

