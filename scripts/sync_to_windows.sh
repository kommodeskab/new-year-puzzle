#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

detect_default_dest() {
  local win_profile=""
  if command -v cmd.exe >/dev/null 2>&1 && command -v wslpath >/dev/null 2>&1; then
    win_profile="$(cmd.exe /c "echo %USERPROFILE%" 2>/dev/null | tr -d '\r\n' || true)"
    if [[ -n "$win_profile" && "$win_profile" != "%USERPROFILE%" ]]; then
      echo "$(wslpath -u "$win_profile")/new-year-puzzle"
      return
    fi
  fi
  echo "/mnt/c/Users/Andba/new-year-puzzle"
}

usage() {
  cat <<'EOF'
Usage: ./scripts/sync_to_windows.sh [OPTIONS] [DEST_DIR]

Syncs the project from WSL to a Windows folder under /mnt/ so it can be run
natively on Windows (for physical USB detection and phone LAN Wi-Fi access).

Options:
  --dry-run     Preview files that would be copied without writing anything
  --no-assets   Skip syncing assets/ (preserves custom photos/audio on Windows)
  -h, --help    Show this help message

Arguments:
  DEST_DIR      Optional destination directory (default: <USERPROFILE>/new-year-puzzle)
EOF
}

DRY_RUN=false
NO_ASSETS=false
DEST_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    --no-assets)
      NO_ASSETS=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    -*)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
    *)
      if [[ -n "$DEST_DIR" ]]; then
        echo "Multiple destination directories provided: $DEST_DIR and $1" >&2
        exit 1
      fi
      DEST_DIR="$1"
      shift
      ;;
  esac
done

if [[ -z "$DEST_DIR" ]]; then
  DEST_DIR="$(detect_default_dest)"
fi

if ! command -v rsync >/dev/null 2>&1; then
  echo "Error: rsync is required. Install it with: sudo apt install rsync" >&2
  exit 1
fi

RSYNC_ARGS=(
  -rltv
  --no-perms
  --no-owner
  --no-group
  --delete
  --exclude=.git/
  --exclude=.venv/
  --exclude=__pycache__/
  --exclude=*.pyc
  --exclude=.pytest_cache/
  --exclude=.mypy_cache/
  --exclude=assets/usb_files/qr_spectrogram.png
  --exclude=assets/usb_files/qr_filter.png
)

if [[ "$NO_ASSETS" == "true" ]]; then
  RSYNC_ARGS+=(--exclude=assets/)
fi

if [[ "$DRY_RUN" == "true" ]]; then
  RSYNC_ARGS+=(--dry-run)
  mkdir_note="(dry-run: not creating destination if absent)"
else
  mkdir -p "$DEST_DIR"
  mkdir_note=""
fi

echo "Source      : $REPO_ROOT"
echo "Destination : $DEST_DIR ${mkdir_note}"
echo ""

if [[ "$DRY_RUN" == "true" && ! -d "$DEST_DIR" ]]; then
  # Avoid rsync failing when --dry-run targets a directory that has not been created yet.
  TMP_DRY_DEST="$(mktemp -d)"
  trap 'rm -rf "$TMP_DRY_DEST"' EXIT
  rsync "${RSYNC_ARGS[@]}" "$REPO_ROOT/" "$TMP_DRY_DEST/"
else
  rsync "${RSYNC_ARGS[@]}" "$REPO_ROOT/" "$DEST_DIR/"
fi

WIN_PATH="$DEST_DIR"
if command -v wslpath >/dev/null 2>&1; then
  WIN_PATH="$(wslpath -w "$DEST_DIR" 2>/dev/null || echo "$DEST_DIR")"
fi

echo ""
echo "Sync complete."
echo "Windows path: $WIN_PATH"
echo "Next on Windows PowerShell:"
echo "  cd \"$WIN_PATH\""
echo "  uv sync          # first time only"
echo "  .\\run_game.bat   # or: uv run uvicorn src.main:app --host 127.0.0.1 --port 8000"
