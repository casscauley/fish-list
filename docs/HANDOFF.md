# Handoff (2026-12-13, xps2)

Read `CLAUDE.md` first, then **`docs/map-spec.md`**, which is the plan for the next stretch of work. This file covers where things stand and what to do next.

## Status

- **The tracker works.** All 60 fish are on a 4-column board laid out like Scratch's in-game grid, with sprites, names, text, ring colors and order taken from the game files. Hovering a fish shows a tooltip, and filters dim fish rather than hiding them. Progress is saved in localStorage and moves between devices with a `ww1:` code. `?embed` gives the iframe version.
- **The game-style theme is done** (commit `a395ca8`, spec phase 1): white on black, thin white rules, square corners and Cinzel headings. The palette tokens are `void`/`paper`/`mute`/`rule` in `client/src/css/app.css`. `FishSlot` takes a `selected` prop that shows the game's corner brackets. Nothing passes it yet; the map UI will.
- **Fish to rooms is partly done** (commit `1978b9e`, spec phase 2). `tools/extract_fish.py` scans the scene bundles and writes each fish's `rooms` (scene → best catch chance) into `lib/reelbugs.json`, which is gitignored. It does **not** write them into `client/src/data/fish.json` yet. `docs/backlog/fish-rooms.md` lists the suspicious results to check.
- **GitHub Pages is still not live.** Every deploy run fails at `configure-pages` with "Not Found" because Pages isn't enabled on the repo. Cass has to do this: Settings → Pages → Source: **GitHub Actions**, then re-run "Deploy to GitHub Pages". The site will be at https://casscauley.github.io/fish-list/ (the repo was renamed from whitewing). Until then, pushing to `main` doesn't publish anything.
- **`a395ca8` hadn't been pushed** when this was written. Check with `git status -sb`, and ask before pushing.

## What to do next (from `docs/map-spec.md`)

1. **Phase 3, render the Silksong map. This happens in `~/projects/unrest-game-ui`, not here** (decided by Cass). Read that repo's `CLAUDE.md` and `docs/hollow-knight-map.md` first. Its rules differ from this repo's: no em or en dashes anywhere, a `CHANGELOG.md` entry for every code change, and game sprites committed under `demo/public/games/silksong/`. Port `tools/hollow-knight/map_render.py` to `tools/silksong/map_render.py`. Start by probing `maps_assets_all.bundle` and the `hornet_map` / `hornet_map_patch` sprite atlases (see the spec for their paths). They aren't fetched yet: add them to the Silksong filelist in that repo. The 3 GB of scene bundles already in `whitewing/lib/depot/` can be reused rather than downloaded again.
2. **Phase 2, finish.** Once the map's room names are known, join them to the scene names (bundle stems are lowercase, so normalise case) and write `rooms` into `fish.json`, spelled the way the map spells them. The join must fail on any scene it can't match, as HK's `map_scenes.py` does. Write `tools/sync-map.sh` to copy the map output into `client/public/map/`. Then widen the `CLAUDE.md` rule that says only fish icons go in `client/public/`, and add the Team Cherry credit wherever the map shows (including under `?embed`).
3. **Phase 4, the map tracker UI (desktop only).** This is the sidebar with Find, Complete and Filters modes, the hover popper and room fading; the spec has the details. You can start it before the map art is ready by drawing rooms as plain boxes from `rooms.json`. Copy from unrest-game-ui's `demo/src/MapView.vue`, `usePanZoom.js` and `demo.css`; never import from it. Below about 900px wide, keep today's board page.

Before building phase 4, ask Cass the open questions at the end of the spec: which side the popper opens on, whether filters highlight rooms when no fish is selected, Cinzel or another font, and what the popper shows about rooms. Cass expects to tweak the UI once it's built, so get a first version working and show it rather than polishing it.

## Setup

```
cd client && npm install && npm run dev   # http://fish-list.localhost:5193/, bound to 0.0.0.0
```

Use Node 24 (`.nvmrc`; run `source ~/.nvm/nvm.sh && nvm use`). Node 20 is the default on this machine and Vite 8 complains about it. Python tools run from `.venv` (`.venv/bin/python -I ...`). Steam fetches need Cass's Steam Guard, so ask Cass to run `tools/fetch-depot.sh`.

## What we know about the in-game board

Source: a screenshot of Scratch's fish board, posted to Reddit (https://preview.redd.it/fish-collection-thread-v0-ik5aoj8biz6i1.png?width=1080&crop=smart&auto=webp&s=e863c0c904360fcc6cf142ded63c23558a5c208a). It isn't committed because it's someone else's image.

- 4 columns. Caught fish show their sprite, and uncaught fish show a small colored ring. The selected slot gets white corner brackets, and a panel on the right shows its text. An uncaught slot showed "They swim the vast, dark sea."
- The game's order matched the cixgaming guide's exactly. Ring colors are each fish's hint region `hintColor` from the game files, darkened in CSS.

## Open decisions and risks

- **Fish ids are the saved-progress keys.** If an id ever has to change, add an old→new migration in `client/src/lib/caught.js`. Otherwise people silently lose that fish from their progress.
- **Data freshness.** The cixgaming guide's `spot` text has five unconfirmed spots (Whitewing, Fleur, Floonid, Shardfin, Greenleaf). The rooms data from phase 2 should settle them.
- **Embedding.** The `?embed` snippet is in the README but hasn't been tested inside a real third-party iframe. Check that localStorage works there (Safari partitions third-party storage). Also check that tooltips, and later the popper, aren't clipped at the iframe's edges.
- **Mobile** is deliberately deferred. On a phone today, tapping a fish both marks it and shows the tooltip. The plan is for Find mode's tap-to-select, tap-again-to-mark to fix this later.

## Testing notes

There's no test suite. Checks are done by hand with a throwaway playwright-core script against the dev server: mark fish, reload, run the filters, export, clear and import a code, and take screenshots. One copy of playwright-core is at `~/incentfit/incentfit-storybook/node_modules/playwright-core`, and Chrome is at `/usr/bin/google-chrome`. Write screenshots to a scratch directory, never inside the repo. If this becomes a regular need, commit a small script under `tools/`.
