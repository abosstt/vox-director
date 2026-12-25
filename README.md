# vox-director

[English](README.md) | [简体中文](README.zh-CN.md)

<p align="center">
  <img src="assets/logo.svg" alt="vox-director logo" width="96" height="96">
</p>

An independent open-source **Agent Skill** and **Antigravity Plugin** for directing, producing, and surgically expanding original **Vox-style Chinese explainer animations**. It prioritizes visual evidence and frame-driven motion over text-heavy slides, and ships with deterministic FFmpeg verification scripts for contact-sheet review and lossless-timeline insert checks.

> **Disclaimer**: `vox-director` is an independent project inspired by visual-journalism explainer craft. It is **not** affiliated with, sponsored by, or endorsed by Vox Media. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Showcase

![Reference Storyboard](skills/vox-director/references/moon-board.jpg)

*Reference composition board (`moon-board.jpg`): question hook → physical evidence → mechanism scale → quantified takeaway. Uses NASA Apollo 14 public-domain imagery and lunar laser ranging data (~3.8 cm/year); see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).*

## What It Does

### Use this skill when
- **Creating original Chinese explainer short films** (science, news, geography, visual journalism) with a clear visual change that corrects an intuition gap.
- **Surgically inserting missing context** into an existing explainer video while preserving original frames, voiceover, pacing, and shifting subtitles cleanly.
- **Replacing text-heavy slides** with diagrams, spatial comparisons, or evidence-led motion where removing the title still explains most of the story.
- **Choosing the right implementation** per shot (Python/Pillow/NumPy + FFmpeg, Remotion, interactive HTML/SVG/Canvas, or 3D when occlusion matters).

### Do NOT use this skill for
- Legacy paper-collage template generation.
- Simple video transcoding, compression, or format conversion.
- General conceptual Q&A without video directing or storyboard work.

## Repository Structure

```text
vox-director/
├── plugin.json                         # Antigravity plugin manifest
├── assets/
│   └── logo.svg                        # Square vector plugin icon
├── skills/
│   └── vox-director/                   # Self-contained cross-client skill payload
│       ├── SKILL.md                    # Core directing instructions
│       ├── agents/
│       │   └── openai.yaml             # Codex / OpenAI display metadata
│       ├── references/
│       │   └── moon-board.jpg          # Reference 4-panel storyboard
│       └── scripts/
│           ├── review_frames.py        # Full-decode contact-sheet reviewer
│           └── verify_insert.py        # Video insert & SRT shift verifier
├── scripts/
│   └── package-release.ps1             # Builds offline release zips + SHA256SUMS
├── tests/
│   └── test_vox_director.py            # Metadata, hygiene & FFmpeg e2e tests
├── install.ps1                         # PowerShell installer (Windows / pwsh)
├── install.sh                          # Bash installer (macOS / Linux / Git Bash)
├── .github/workflows/ci.yml            # Automated CI checks
├── CHANGELOG.md
├── LICENSE                             # MIT License
└── THIRD_PARTY_NOTICES.md              # NASA credit & trademark notices
```

## Installation

### Option 1: Universal Skills CLI (`npx skills`)

```bash
npx skills add abosstt/vox-director
```

### Option 2: Installer Scripts

Clone this repository, then run the installer for your target client. By default, installers refuse to overwrite an existing folder unless `-Force` / `--force` is specified.

**PowerShell (Windows / pwsh):**

```powershell
# Targets: codex | claude | antigravity-skill | antigravity-plugin | cursor | all
.\install.ps1 -Target codex
.\install.ps1 -Target antigravity-plugin
.\install.ps1 -Target all -Force

# Or install the skill payload to a custom path
.\install.ps1 -Dest "D:\path\to\skills\vox-director"
```

**Bash (macOS / Linux / Git Bash):**

```bash
chmod +x install.sh
# Targets: codex | claude | antigravity-skill | antigravity-plugin | cursor | all
./install.sh --target codex
./install.sh --target antigravity-plugin
./install.sh --target all --force

# Or install the skill payload to a custom path
./install.sh --dest /path/to/skills/vox-director
```

### Option 3: Manual Copy

Copy `skills/vox-director/` into your client's skills directory:

| Client | Destination |
| --- | --- |
| Codex | `~/.codex/skills/vox-director/` |
| Claude Code | `~/.claude/skills/vox-director/` |
| Antigravity (Skill) | `~/.gemini/config/skills/vox-director/` |
| Cursor | `~/.cursor/skills/vox-director/` |
| Antigravity (Plugin) | Copy `plugin.json`, `assets/logo.svg`, `skills/vox-director/`, `README*.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md` into `~/.gemini/config/plugins/vox-director/` |

### Option 4: Offline Release ZIPs

You can build or download two self-contained ZIP packages:
- `vox-director-skill-v1.0.0.zip` — Extract into a client's `skills/` directory.
- `vox-director-plugin-v1.0.0.zip` — Extract into `~/.gemini/config/plugins/`.

## Bundled Verification Scripts

### Prerequisites

- **Python 3.10+**
- **Pillow** (`pip install pillow` or `uv run --with pillow`)
- **FFmpeg & FFprobe** available on `PATH` (or explicitly set via `FFMPEG` and `FFPROBE` environment variables)

### 1. Contact-Sheet Frame Reviewer (`review_frames.py`)

Fully decodes the first video stream (and optional audio stream) and renders a timestamped PNG contact sheet without overwriting existing files:

```bash
# Evenly sample 12 frames automatically
python skills/vox-director/scripts/review_frames.py input.mp4 review/sheet.png

# Sample specific timestamps (in seconds, max 30 per sheet)
python skills/vox-director/scripts/review_frames.py input.mp4 review/check.png --at 1.2 3.8 4.1
```

### 2. Pure-Insert & SRT Shift Verifier (`verify_insert.py`)

Checks that a pure insertion into a constant-frame-rate video retains every original frame (`new_frames == old_frames + added_frames`) and properly shifts optional UTF-8 SRT subtitles:

```bash
python skills/vox-director/scripts/verify_insert.py \
  original.mp4 updated.mp4 \
  --at-frame 1108 \
  --added-frames 439 \
  --srt original.srt updated.srt
```

## Development & Testing

Run the full automated suite (metadata validation, privacy hygiene scan, JPEG EXIF check, and end-to-end FFmpeg script tests):

```bash
# Standard Python environment (with Pillow installed)
python -m unittest discover -s tests -v

# Or with uv (zero global setup)
uv run --python 3.12 --with pillow python -m unittest discover -s tests -v
```

Build offline release archives and checksums into `dist/`:

```powershell
pwsh -NoLogo -NoProfile -NonInteractive -File .\scripts\package-release.ps1
```

## License & Notices

- Released under the [MIT License](LICENSE) (`Copyright (c) 2026 abosstt`).
- Third-party imagery credits and trademark notices are documented in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
