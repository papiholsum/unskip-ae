<p align="center">
  <img src="assets/banner.svg" alt="Unskip AE: the AI assistant editor for Premiere Pro" width="100%">
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-2.6.1-3DBB6A?style=flat-square">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-8C88D9?style=flat-square">
  <img alt="Premiere Pro" src="https://img.shields.io/badge/Premiere%20Pro-MCP%20connector-4A4790?style=flat-square">
  <img alt="macOS" src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%7C%20Intel-555?style=flat-square">
  <img alt="Auto-update" src="https://img.shields.io/badge/updates-automatic-E6B422?style=flat-square">
</p>

<p align="center">
  <b>Point it at a Premiere Pro project full of raw footage.<br>
  It organizes, measures, grades and builds clean selects timelines, the way a real assistant editor would.</b>
</p>

<p align="center">
  <a href="#-install">Install</a> ·
  <a href="#-set-up-everything">Set up everything</a> ·
  <a href="#-use-it">Use it</a> ·
  <a href="#%EF%B8%8F-what-you-get-in-premiere">What you get</a> ·
  <a href="#-your-style-stays-yours">Your style</a> ·
  <a href="#-updates">Updates</a> ·
  <a href="#%EF%B8%8F-troubleshooting">Troubleshooting</a>
</p>

---

## ✨ What it does

Unskip AE is a [Claude Code](https://code.claude.com) plugin that does the assistant-editor pass on a shoot: from a project with imported footage to finished, graded, categorized selects timelines in Premiere Pro.

- **Organizes like a human AE.** Day stringouts, selects razored in place and coloured by grade, category timelines, a vertical 9×16 timeline and a best-of reel, all inside one bin.
- **Measures, then looks.** Focus, shake, motion, exposure, audio events and real capture frame rates are measured on every clip, then the best moments are checked by eye.
- **Grades every select.** Hero, strong or backup, with clean in and out points that land on settled frames.
- **Handles the fiddly parts.** Slow motion at the every-frame speed for high-frame-rate clips, vertical shots rotated upright, and an optional Rec.709 pass with the right camera LUT per clip.
- **Learns how you work.** Categories are learned from the project's existing timelines and from how real AEs organize, then named to fit each event. Your own trims and removals become lessons for next time.
- **Knows who's who (optional).** The people pass groups faces locally so you can name the main people, or matches them against reference photos you give it, and builds a timeline per person.
- **Never touches your media.** It builds only inside `_UNSKIP AE`, backs up the project first, and frame-checks every cut against the source.

## 🎬 How it works

<p align="center">
  <img src="assets/workflow.svg" alt="How a job runs: inventory, coverage, measure, grade, categorize, build, QC" width="100%">
</p>

Every job stops at checkpoints: you see the plan and the categories before any analysis, and the grades before anything is built in Premiere.

## 📦 Install

**Requirements**

| | |
|---|---|
| **Claude Code** | v2.1.292 or later (terminal, desktop app or IDE) |
| **Premiere Pro** | with a Premiere Pro MCP connector, so Claude can read and build timelines |
| **Mac** | macOS; Apple Silicon recommended (Intel works, CPU only) |
| **Disk** | about 8 GB free for the analysis tools and models |

**One-line install**, in your Mac's Terminal:

```bash
claude plugin install unskip-ae --marketplace papiholsum/unskip-ae
```

Or inside a Claude Code session:

```text
/plugin install unskip-ae --marketplace papiholsum/unskip-ae
```

Then **turn on automatic updates** (once per Mac): run `/plugin`, open the **Marketplaces** tab, select **unskip-ae** and turn auto-update on.

The first time you use the skill, it checks for its tools (ffmpeg, Whisper, audio and motion analysis, face grouping), installs anything missing and profiles your Mac's hardware.

## 🧰 Set up everything

Want the whole thing done for you? Start a new Claude Code session and paste this:

```text
Set up the Unskip AE plugin on this Mac, fully, and turn on everything it needs.

1. Make sure the unskip-ae plugin is installed and up to date. Check `claude plugin list`:
   - Not installed: add the marketplace papiholsum/unskip-ae and install unskip-ae. This needs Claude Code v2.1.292+; if it's older, tell me exactly what to run.
   - Already installed: update it to the latest version with `claude plugin update unskip-ae@unskip-ae`.
   - Either way, turn on auto-update for that marketplace.
2. If an older unskip-ae skill exists in ~/.claude/skills/, back it up to ~/.claude/skill-backups/ and move it out, so there aren't two copies. Keep any local learnings so I can send them back.
3. Run the skill's setup in full: setup.sh, setup.sh --measure and setup.sh --people, so every tool and model is downloaded (ffmpeg, Whisper models, measurement tools, lip sync, face grouping). Tell me the disk space used.
4. Run the hardware profile and show me the settings it chose for this Mac.
5. Check that the Premiere Pro connector is available. If it isn't, tell me how to connect it.
6. Run the skill's self-checks and a quick measurement test on a short sample clip.
7. Report: whether the plugin was installed fresh or updated (and from which version), the installed version, auto-update on/off, tools status, hardware settings, Premiere connection, and anything that failed.
```

## 🚀 Use it

Open your project in Premiere, start a Claude Code session, and say what you want. A few examples:

**A full B-roll job from zero**
```text
Use the unskip-ae skill. New project, footage is imported, nothing else done.
B-roll only, library job. Take it from organizing to finished selects, with checkpoints.
```

**One timeline only**
```text
Use the unskip-ae skill on the open timeline <TIMELINE_NAME> only. Plan first, then wait for my OK.
```

**Name the main people**
```text
Use the unskip-ae skill. Run the people pass on this project and show me the top people to name.
```
Or attach a few photos and say *"these are Jane Smith"* to give it references.

**Colour conversion**
```text
Add the Rec.709 pass: one adjustment layer per clip with that camera's LUT.
```

**Export**
```text
Queue the selects timelines in Media Encoder (H.264 UHD) to <FOLDER>. Don't start the queue.
```

**Audit a finished project (read-only)**
```text
Use the unskip-ae skill in audit mode on the open project. Learn how the AE organized and selected. Change nothing.
```

### Options

| Option | Choices | Default |
|---|---|---|
| Job mode | B-roll only · with soundbites · soundbites only | asks you |
| Job type | library · film | asks you |
| Vertical 9×16 timeline | yes · no | asks if vertical shots exist |
| Best-of reel | yes · no | yes |
| Rec.709 pass | yes · no | asks you |
| People pass | on · off | on (local only) |
| Mode | AE (builds timelines) · audit (read-only) | AE |

### Grade colours

| Colour | Grade | Meaning |
|---|---|---|
| 🟩 Green | Hero | The best moments of the shoot |
| 🟨 Yellow | Strong | Clearly usable, good options |
| 🟥 Rose | Backup | Usable if needed |
| 🟪 Iris | Unselected | Left in the stringouts only |

## 🗂️ What you get in Premiere

Everything lands in one bin, so nothing else in your project moves:

```text
_UNSKIP AE
├── 01_STRINGOUTS     one per day, selects razored in place and coloured by grade
├── 02_SELECTS        one timeline per category, plus the vertical 9×16 timeline
├── 03_SOUNDBITES     only when the job includes soundbites
├── 04_BEST_OF        the strongest moments across the whole shoot
└── 05_PEOPLE         one timeline per named person (people pass)
```

Selects are real cut clips on timelines, back to back with no gaps. No markers, no subclips.

The AE notes, tables, QC frames and backups go to the project's `04_AE` folder.

## 🔒 Safety and privacy

- Media files are never written, renamed or moved.
- The project is backed up before any build, and only `_UNSKIP AE` is changed.
- Every slowed or trimmed cut is frame-checked against the source file.
- Face data stays in the project's `04_AE/people` folder, on your machine. Faces are only compared with reference photos you provide or people you name. Nothing is searched online, and face prints are deleted when you close out the project.

## 🧠 Your style stays yours

Each Mac keeps its own learnings in `~/.cache/unskip-ae/learnings-local.md`: every correction you make and every preference the skill picks up from your edits. Plugin updates never touch that file, and where it disagrees with the shared skill, your local file wins. So the skill keeps improving for everyone, and nothing it learned from you on your Mac is lost. When you release a new version, the skill offers to share selected lessons with everyone, only with your OK.

## 📥 What gets downloaded

The repo holds the skill itself. Tools and models are downloaded on each Mac by the skill's `setup.sh` (it runs on first use, and the setup prompt above runs all of it), into `~/.cache/unskip-ae`:

| Setup | Downloads |
|---|---|
| `setup.sh` | Python environment, Whisper transcription model; checks ffmpeg and whisper-cli |
| `setup.sh --measure` | WhisperX, audio-event model (PANNs), loudness, scene detection, OpenCV, SyncNet lip-sync model |
| `setup.sh --people` | Face detection and grouping (dlib) for the people pass |

Models stay out of the repo on purpose: they're large, they vary by Mac, and git doesn't carry them well. If `ffmpeg` or `whisper-cli` is missing, the setup prints the exact install command.

## 🔄 Updates

- **Automatic:** with auto-update on, new versions download when a Claude Code session starts. Run `/reload-plugins` or start a new session to use them.
- **Safety net:** at the start of every job, the skill compares its version with the latest release and updates itself if it's behind.
- **By hand:** `claude plugin update unskip-ae@unskip-ae`

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| The skill isn't listed | Start a new session, or run `/reload-plugins` |
| Two AE skills compete | Move the old `~/.claude/skills/unskip-ae` out (the setup prompt does this) |
| Premiere doesn't respond | Make sure Premiere is open and the Premiere connector is enabled |
| A huge stringout won't open through the connector | Click a smaller timeline tab in Premiere, then ask Claude to continue |
| The Mac runs hot or slows down | The hardware profile limits parallel jobs; ask Claude to show and lower them |

## 🧑‍💻 For maintainers

When the skill has been improved on any Mac, say **"release the skill"** in Claude Code. It bumps the version, updates `CHANGELOG.md`, commits, tags and pushes, publishes the anonymized public edition to [papiholsum/unskip-ae](https://github.com/papiholsum/unskip-ae), and every other Mac picks up the new version at its next session.

See [`CHANGELOG.md`](plugins/unskip-ae/skills/unskip-ae/CHANGELOG.md) for the release history.

---

<p align="center">
  Built from studies of how human assistant editors work on real productions.<br>
  © 2026 Unskip Productions LLC · 130 Films. All rights reserved.
</p>
