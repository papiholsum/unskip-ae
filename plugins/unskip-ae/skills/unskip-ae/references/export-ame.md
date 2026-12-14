# Exporting timelines through Adobe Media Encoder

This was tested on 2026-12-11 with Premiere 26.5.4 and AME 26.0: 7 PROJECT-E timelines (DCI 4K sequences) were exported to UHD H.264.
Only export when the editor asks, to a folder they name. **Never overwrite an existing file without asking.**

## 1. Queue, then start only when asked

- **Don't use the connector's `add_to_render_queue` to queue only.** It always calls `app.encoder.startBatch()` and ignores
  `startImmediately:false` (in dist/bridge/index.js).
- Use `assets/extendscript/ame_queue.jsx` instead. It calls `app.encoder.encodeSequence(seq, out, epr, ENCODE_ENTIRE, 0)` for each
  sequence ID. `__START__` = false queues the jobs; true starts them as well. It skips any output that already exists and lists it.
- **Stop, clear or check AME from Premiere** with `ame_control.jsx` through BridgeTalk (target `ame-26.0`). The calls are:
  - `app.getEncoderHost().stopBatch()` to stop;
  - `app.getExporter().removeAllBatchItems()` to clear;
  - `app.getFrontend().addFileToBatch(file,'H.264',epr,out)` to add a file.

  AME writes its answer to a file, because replies don't come back through the connector.
- **Never `addDLToBatch(prproj, …)` on a big project.** AME imported every media file for over 17 minutes, blocked its script
  engine, and had to be force-quit.

## 2. The preset: `assets/ame/DCI4K_to_UHD_H264_VBR2_80-100_AAC320_FILL.epr`

The preset encodes H.264 UHD 3840×2160 at the sequence rate, VBR 2-pass at a target of 80 Mbps and a maximum of 100 Mbps, with
AAC 320 kbps audio and maximum render quality. It **fills** the frame from a DCI 4096×2160 sequence.

- An .epr has no Scale to Fill or Scale to Fit field. AME defaults to Fit, which letterboxes a 4096-wide timeline in a 3840 output.
  This preset fills with a crop instead: `<CropState>true</CropState>` and `<CropRect>128,0,256,0</CropRect>`.
- **CropRect** is `x,y,dw,dh`: the left and top offset, then how much **smaller** the width and height get. These are not right and
  bottom insets. With `128,0,128,0` the picture was 3968 wide with 34 px bars.
- **Other sources:** for a UHD sequence, use no crop (`CropState false`). For any other size, work out the centre crop for the output
  aspect ratio and test it as below.
- **Test a preset change on a still first:** export a Premiere frame as PNG, run it through `addFileToBatch` (seconds, not a
  whole timeline), and compare.

## 3. Verify every file

1. **Run ffprobe on each output:** codec h264, 3840×2160, the sequence frame rate, AAC, and a duration within one frame of the sequence.
2. **Black bars:** sample frames and check that the outer rows and columns are not black.
3. **Framing:** correlate a centre crop of an output frame with a Premiere frame at the same time (1.00 on the RB test).
4. **AMEEncodingLog.txt** (UTF-16) records each job's real settings: size, fps, software or hardware encoding, VBR pass count,
   bitrates and audio. `ADBEVideoBitrateEncoding` 3 = VBR 2-pass and 2 = VBR 1-pass.
5. Report the list: file, size, duration, and pass or fail. Mention any file that was skipped because it already existed.
