#!/usr/bin/env bash
# Copy the Silksong map (room images + rooms.json) rendered in unrest-game-ui into client/public/map/.
# The map is rendered there (tools/silksong/map_render.py); whitewing only copies the output, so it still
# builds from a clean clone without unrest-game-ui.
#   tools/sync-map.sh [path to unrest-game-ui]   (default: ../unrest-game-ui)
set -euo pipefail
cd "$(dirname "$0")/.."
src="${1:-../unrest-game-ui}/demo/public/games/silksong/maps"
[[ -f $src/rooms.json ]] || { echo "no map at $src" >&2; exit 1; }
rm -rf client/public/map
mkdir -p client/public/map
cp "$src/rooms.json" client/public/map/
cp -r "$src/rooms" client/public/map/
echo "$(ls client/public/map/rooms | wc -l) rooms -> client/public/map/ ($(du -sh client/public/map | cut -f1))"
