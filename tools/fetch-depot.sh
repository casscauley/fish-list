#!/usr/bin/env bash
# Download selected Silksong files from Steam into lib/depot/. Needs a Steam account that owns Silksong.
# Run interactively (Steam Guard prompt):
#   ! tools/fetch-depot.sh <steam-user> manifest          # list every file + size (no game data)
#   ! tools/fetch-depot.sh <steam-user> <filelist.txt>    # download only the files matching the list
# Filelist lines are exact paths or "regex:<pattern>" (DepotDownloader syntax).
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# -eq 2 ]] || { echo "usage: $0 STEAM_USERNAME manifest|FILELIST" >&2; exit 1; }
dd=(lib/tools/DepotDownloader/DepotDownloader -app 1030300 -os linux -username "$1" -remember-password -dir lib/depot)
if [[ $2 == manifest ]]; then
  "${dd[@]}" -manifest-only
  ls lib/depot/manifest_*.txt
else
  "${dd[@]}" -filelist "$2"
  du -sh lib/depot
fi
