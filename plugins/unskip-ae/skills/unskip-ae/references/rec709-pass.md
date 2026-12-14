# Rec.709 pass (optional; only when the editor asks)

Rule B still holds: never judge a clip through a LUT. This pass only gives the editor a viewable starting point on Claude's timelines.
It was tested on PROJECT-E on 2026-12-11 (Canon R1 and C80 in Canon Log 2, Sony FX3 in S-Log3/S-Gamut3.Cine).

## 1. What it is, and what it is not

- **One Lumetri Color per clip on Claude's timelines, with only the Input LUT set** to the camera maker's official log→709 LUT.
  No other Lumetri setting changes. Source clips, master clips and the editor's own timelines are not touched.
- **It is not an adjustment layer.** Premiere has no API that creates one:
  - QE and the DOM have no `newAdjustmentLayer`.
  - FCP XML exports an adjustment layer as a "Black Video" slug, so importing XML can't make one.
  - The connector's `add_adjustment_layer` only reuses an item that already exists.

  If the editor wants adjustment layers, they make one by hand (File > New > Adjustment Layer) and Claude places it. Say this up
  front when they ask for "an adjustment layer per clip".

## 2. Detect each clip's profile (`inventory.py` → `gamma` column)

| Camera | Where the profile is | Reads as |
|---|---|---|
| Canon (C80, C70, R1, R5C) | `.CPF` sidecar: (tag, value) byte pairs. Tags 0x60–0x6F spell the picture-setting name. MXF also carries CaptureGammaEquation UL `…0e150001.02000000` | `Canon Log 2` / `Canon Log 3` |
| Sony (FX3, FX6, FX30, A7S) | `<clip>M01.XML`: `CaptureGammaEquation`, `CaptureColorPrimaries` | `s-log3-cine` + `s-gamut3-cine` |
| Anything else | ffprobe gives no transfer function | `profile unknown`: ask, or judge the picture |

Don't trust the R1's ExifTool maker notes for movies: they show the stills settings ("Canon Log OFF").

## 3. Get the official LUTs (Premiere 26.5 ships none for Canon or Sony)

- **Sony:** sony-cinematography.com/resources/luts (pro.sony returns 403 to scripts). File: `SLog3SGamut3.CineToLC-709` or
  `…To_s709` variants. Pick the one the editor uses; default to `s709` for a modern Sony look.
- **Canon:** "3D LUT for Canon 709" pack, downloaded from gdlp01.c-wss.com. Pick the file matching the gamma and gamut
  (e.g. `CinemaGamut_CanonLog2-to-Canon709_65_Ver.1.0.cube`).
- Keep the LUTs in `$UNSKIP_AE_HOME/luts/`, or in a folder the editor names on the drive. Write the exact file name of each LUT into
  the read-me.

## 4. Apply (`assets/extendscript/lumetri_lut.jsx`)

- Fill `__SEQ_IDS__` with the sequence IDs from the `_UNSKIP AE` walk.
- Fill `__RULES__` with `[[path substring, LUT path], …, ['', default LUT]]`, e.g. `['/FX3/', sony.cube]`. The first matching rule wins.
- **How it works:** it adds Lumetri via QE `addVideoEffect`, then on the DOM component sets Basic Correction+1 = 1, +2 = LUT path + "/",
  +4 = 1, and reads all three back. That takes about 15–75 ms per clip.
- It skips clips that already have the same LUT, and **stops on a clip with a different Lumetri** (the editor's grade: report it,
  never overwrite).
- Keep each call under about 1,000 clips. Past 45 s the bridge times out but the script keeps running: wait for Premiere's CPU to go
  idle, then verify with a read-only call.

## 5. Verify

Run the round trip (`premiere-recipes.md` §2): export the XML, remove the Lumetri filters and the zoom attributes, and diff against the
last verified export. It must be byte-identical. Then view one exported frame per camera.
