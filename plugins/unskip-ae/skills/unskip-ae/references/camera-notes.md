# Camera and media notes

What the files actually are, from ffprobe and sidecar reads on the PROJECT-C shoot (2026-11-04) unless marked unverified.
`inventory.py` reports most of this per clip. Add a row when a new camera shows up.

## Formats seen

| Camera | Container / codec | Frame | Rates seen | Audio | Look | Notes |
|---|---|---|---|---|---|---|
| Canon EOS C50 | MXF, H.264 High 4:2:2 10-bit | 3840×2160 | 59.94 and 23.976, mixed on one card | 4 mono pcm_s24le streams (+ smpte_436m data) | Canon Log 2 (from the .CPF) | some shots rotated 90° in a 16:9 frame (vertical material); TC in the format tags, seen as both DF (`09:24:10;46`) and NDF |
| Canon EOS C80 | same as C50 | 3840×2160 | 59.94 | 4 mono streams; on C80_007 track 2 was dead (−93 dBFS), tracks 3–4 live | Canon Log 2 | |
| DJI Mavic 4 Pro | MP4, HEVC Main10 | 3840×2160 | 23.976 | none | flat, probably D-Log M (unverified) | no TC; DNG stills beside the clips; LRF = proxy; SRT = per-frame telemetry |
| Insta360 | MP4, HEVC Main10 | 1728×3072 (native 9:16) and 3840×2160 | 59.94 and 120 | AAC stereo | standard | `_backup.wav` (pcm_s32le stereo) beside each MP4; LRV = proxy |
| Canon EOS R1 (PROJECT-E 2026-12) | MP4, HEVC | 4096×2160 DCI and 2K | 59.94 (real-time HFR) and 23.976 | AAC; **none in HFR / slow & fast** | Canon Log 2 (CPF tags 0x60–0x6F) | **TC is record-run** and wraps past midnight mid-card: use the file-name clock. Sideways shots carry no rotation flag. ExifTool maker notes show the stills settings (Canon Log OFF): don't trust them for movies |
| Canon EOS C80 (RB) | MXF | 3840×2160 | 59.94 | 4 mono; none in HFR | Canon Log 2 (CPF; MXF CaptureGammaEquation UL `…0e150001.02000000`) | sideways shots carry no rotation flag |
| Sony FX3 (RB) | MP4, H.264/HEVC | 3840×2160 stored | 23.976 and 59.94 | stereo | S-Log3 / S-Gamut3.Cine (`<clip>M01.XML`) | **display-matrix rotation flag** (−90 on some clips, +90 on others): Premiere shows them upright at 2160×3840; `M01.XML` `<VideoFrame captureFps formatFps>` gives the capture rate. Its clock was set to 2021 on RB |

## Folder layout (PROJECT-C)

`01_SOURCE/<YYYY-MM-DD>_<PRE_EVENT|EVENT_DAY|POST_EVENT>_<NNN>/<C50|C80|Drone|Insta 360>/<CARD>/...`. Inside a card folder is
the camera's own tree: Canon `CONTENTS/CLIPS001/`, Insta360 `SD Card/DCIM/Camera01/`. `_Reports` folders hold copy reports
(PDF). `_common.source_parts()` assumes day/camera/card; adjust it for another layout.

## Sidecars

- **Canon `.CPF`:** the custom picture file, stored as (tag, value) byte pairs. Tags 0x60–0x6F spell the picture-setting name
  ("Canon Log 2"); `_common.canon_gamma()` reads it, for MXF and MP4 cards alike. It holds no readable frame rate.
- **Sony `<clip>M01.XML`:** capture and format fps, CaptureGammaEquation and CaptureColorPrimaries; `_common.sony_xml()` reads it.
- **Canon `.XML`:** a NewsML stub with nothing useful. `.MIF`, `.list` and `.db` are card management files.
- **DJI `.SRT`:** per-frame telemetry. Its exact fields are unverified; it may help find dusk flights.
- **DJI `.DNG`:** stills that Premiere rejects. `sips -s format tiff|jpeg` converts them (verified on one file); writing the
  converted files to the drive needs the editor's yes.
- None of these belong in Premiere. Exclude them from imports.

## Audio

- **Canon:** which of the 4 tracks carries the mic varies per clip. `batch_transcribe.py` measures them all and keeps the strongest.
  A track around −90 dBFS is an unplugged input.
- **Insta360:** the `_backup.wav` is the same moment as the MP4. It started 0.48 s earlier than the MP4 on the one clip measured
  (`sync_offset.py`, confidence 8.2) and ran about 0.5 s longer. Measure each pair; don't assume the offset is constant.

## Clocks: don't trust them for day assignment

- **Insta360:** the file name is local time; the `creation_time` tag is UTC, 7 h later.
- **DJI:** the file name runs 9 h ahead of the `creation_time` tag, so a flight filed under one day can carry the next date in its
  name.
- **Canon:** the clip-name time runs about 3 h ahead of the clip's timecode, on both C50 and C80. Late sessions roll past midnight
  and carry the next date.
- **The day folder is ground truth.** Align cameras by audio (`sync_offset.py`), never by clock alone. If a folder holds two clock
  dates, ask the editor (ORG-16). Group clock audits by camera + card, never by card name (ORG-15).

## Practical consequences

- **Slow motion:** 59.94 material in a 23.976 timeline gives 2.5× slow motion (40 %); 120 fps gives 5× (20 %). Default 100 %; ask
  first. Speed goes on the timeline clip, never Interpret Footage (`motion-focus-sync.md` §10, `capture_rate.py`).
- **Log footage:** it looks flat on sheets and proxies, so judge moments and framing, not color. The optional Rec.709 pass with the makers'
  official LUTs is in `rec709-pass.md`.
- **Vertical deliverables:** come from Insta360 9:16 originals, rotated Canon shots, and centre-safe 16:9 framing, never from a
  matted master.
- **Drone:** has no audio and no TC, so place it by content and time of day.
