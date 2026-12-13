# Extract fish sprites and journal data from the game

**Run this on the laptop.** skade doesn't have the disk space for exploratory downloads.

## Today

Each caught fish shows a circle with its first letter (`FishSlot.vue`, `.fish-slot__icon.-placeholder`). `client/src/data/fish.json` was built by hand from the cixgaming guide. The names, order and spots have not been checked against the game.

## Goal

1. An `icon` field on every fish in `fish.json`, pointing at a small PNG in `client/public/fish/<id>.png`. `FishSlot.vue` already renders `fish.icon` when it is set.
2. Names checked against the game's localization text, plus each fish's journal description (in-game, Spindlefin's is "Common ocean dweller"). Add a `description` field and show it in the tooltip.
3. Fish ordered as in the in-game caught-fish list, if that order can be found in the data.
4. The uncaught-ring color for each area (`regionColors` in `client/src/lib/options.js`). Three were sampled from a screenshot; the rest are guesses. Also check whether colors go by area or by fish.
5. Optional: any per-fish data the game has (rarity, size, reward flags), if it is easy to read.

Locations still come from guides; the game won't say where a fish bites.

## Approach (based on `~/projects/shk`)

shk's `tools/fetch-game-dlls.sh` uses DepotDownloader with `-filelist` to download only the files it needs. Do the same here:

- Silksong's Steam app id is **1030300**. Get the self-contained Linux release of DepotDownloader from github.com/SteamRE/DepotDownloader (no dotnet needed) and put it in `lib/tools/` (gitignored).
- Write `tools/fetch-depot.sh <steam-user> <filelist>`, modelled on shk's script. Cass runs it with `!` because of the Steam Guard prompt.
- Start by downloading only small files: the Addressables catalog (`*_Data/StreamingAssets/aa/catalog*`) and whatever holds localization text. Read the catalog to find which bundles mention fish, then fetch only those bundles. The goal is hundreds of MB, not the whole game.
- Extract with UnityPy (`pip install UnityPy` into `.venv`), in a script at `tools/extract_fish.py` that writes the PNGs and merges fields into `fish.json` without changing existing `id`s.

## Done when

- `npm run build` succeeds and every tile shows a sprite.
- No bundles or dumps are committed: `git status` shows only `client/public/fish/*.png`, `fish.json` and the tools scripts.
- Any fish whose name in the game differs from the guide's is fixed, with an id migration in `caught.js` if the id changes.
