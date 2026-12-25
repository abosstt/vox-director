#!/usr/bin/env bash
# Purpose: Install the vox-director skill or Antigravity plugin into local client directories.
# Environment: Bash on macOS, Linux, or Git Bash / WSL on Windows.
# Safety: Refuses to overwrite existing target directories unless --force is supplied.
# Rollback: Remove the installed vox-director directory.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="${SCRIPT_DIR}/skills/vox-director"

TARGET="codex"
DEST=""
FORCE=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]

Options:
  --target <name>  Target client: codex | claude | antigravity-skill | antigravity-plugin | cursor | all (default: codex)
  --dest <path>    Install the skill payload directly to a custom directory (overrides --target)
  --force          Overwrite destination directory if it already exists
  -h, --help       Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      [[ $# -ge 2 ]] || { echo "Error: --target requires a value" >&2; exit 1; }
      TARGET="$2"
      shift 2
      ;;
    --dest)
      [[ $# -ge 2 ]] || { echo "Error: --dest requires a value" >&2; exit 1; }
      DEST="$2"
      shift 2
      ;;
    --force)
      FORCE=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ ! -f "${SKILL_SRC}/SKILL.md" ]]; then
  echo "Error: Cannot locate skill payload at ${SKILL_SRC}" >&2
  exit 1
fi

prepare_dir() {
  local dst="$1"
  if [[ -e "${dst}" ]]; then
    if [[ "${FORCE}" -ne 1 ]]; then
      echo "Error: Destination already exists: ${dst}. Re-run with --force to overwrite." >&2
      exit 1
    fi
    rm -rf "${dst}"
  fi
  mkdir -p "${dst}"
}

install_skill() {
  local dst="$1"
  prepare_dir "${dst}"
  cp -R "${SKILL_SRC}/." "${dst}/"
  find "${dst}" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
  find "${dst}" \( -name "*.pyc" -o -name "*.pyo" \) -type f -delete 2>/dev/null || true
  cp "${SCRIPT_DIR}/LICENSE" "${SCRIPT_DIR}/THIRD_PARTY_NOTICES.md" "${dst}/"
  echo "Installed vox-director skill -> ${dst}"
}

install_plugin() {
  local dst="$1"
  prepare_dir "${dst}"
  mkdir -p "${dst}/assets" "${dst}/skills/vox-director"
  cp "${SCRIPT_DIR}/plugin.json" "${dst}/plugin.json"
  cp "${SCRIPT_DIR}/assets/logo.svg" "${dst}/assets/logo.svg"
  cp -R "${SKILL_SRC}/." "${dst}/skills/vox-director/"
  find "${dst}/skills/vox-director" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
  find "${dst}/skills/vox-director" \( -name "*.pyc" -o -name "*.pyo" \) -type f -delete 2>/dev/null || true
  cp "${SCRIPT_DIR}/README.md" "${SCRIPT_DIR}/README.zh-CN.md" \
     "${SCRIPT_DIR}/LICENSE" "${SCRIPT_DIR}/THIRD_PARTY_NOTICES.md" "${dst}/"
  echo "Installed vox-director Antigravity plugin -> ${dst}"
}

if [[ -n "${DEST}" ]]; then
  install_skill "${DEST}"
  exit 0
fi

case "${TARGET}" in
  codex)
    install_skill "${HOME}/.codex/skills/vox-director"
    ;;
  claude)
    install_skill "${HOME}/.claude/skills/vox-director"
    ;;
  antigravity-skill)
    install_skill "${HOME}/.gemini/config/skills/vox-director"
    ;;
  antigravity-plugin)
    install_plugin "${HOME}/.gemini/config/plugins/vox-director"
    ;;
  cursor)
    install_skill "${HOME}/.cursor/skills/vox-director"
    ;;
  all)
    install_skill "${HOME}/.codex/skills/vox-director"
    install_skill "${HOME}/.claude/skills/vox-director"
    install_skill "${HOME}/.gemini/config/skills/vox-director"
    install_plugin "${HOME}/.gemini/config/plugins/vox-director"
    install_skill "${HOME}/.cursor/skills/vox-director"
    ;;
  *)
    echo "Error: Invalid --target value: ${TARGET}" >&2
    usage >&2
    exit 1
    ;;
esac
