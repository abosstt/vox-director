# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-25

### Added

- Standalone open-source packaging of the `vox-director` Agent Skill under `skills/vox-director/`.
- Core skill specification (`SKILL.md`), Codex/OpenAI UI metadata (`agents/openai.yaml`), and reference storyboard (`references/moon-board.jpg`).
- Frame-accurate verification utilities:
  - `scripts/review_frames.py` — Full-decode FFmpeg/FFprobe contact sheet generator with exact presentation timestamps.
  - `scripts/verify_insert.py` — Constant-frame-rate video insertion and UTF-8 SRT shift verifier.
- Antigravity plugin manifest (`plugin.json`) and custom vector logo (`assets/logo.svg`).
- Cross-platform installers (`install.ps1` and `install.sh`) supporting Codex, Claude Code, Antigravity (skill & plugin), Cursor, and custom destinations with overwrite protection.
- Release packager (`scripts/package-release.ps1`) producing cross-platform POSIX-slash zip archives and SHA-256 checksums.
- Automated `unittest` suite (`tests/test_vox_director.py`) covering metadata, privacy hygiene, and end-to-end FFmpeg script verification.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`), bilingual READMEs (`README.md`, `README.zh-CN.md`), MIT `LICENSE`, and `THIRD_PARTY_NOTICES.md`.
