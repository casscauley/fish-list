# whitewing

Silksong (Sea of Sorrow) fish tracker. Static Vue 3 + Vite + Tailwind 4 site in `client/`, deployed to GitHub Pages by `.github/workflows/deploy.yml` on push to `main`. No backend: progress is a `Set` of fish ids in localStorage (`client/src/lib/caught.js`).

- Dev server: `cd client && npm run dev` → port **5193**, bound to 0.0.0.0.
- No dependency on `@unrest/ui`. This repo is public and meant to be forked or embedded, so it must build from a clean clone.
- `vite.config.js` uses `base: './'` so one build works under `/whitewing/`, a custom domain, or in an iframe. Don't add a router that needs absolute paths.
- Fish `id`s are the saved-progress keys and appear in progress codes (`ww1:` prefix). Renaming an id silently drops that fish from everyone's progress. If game data forces a rename, migrate old ids in `caught.js`.
- Data: `client/src/data/fish.json`. Its order **is** the board order (Scratch's 4-column grid), and filters dim slots rather than removing them so positions never shift. `name`, `description`, `hint`, `color` and `icon` come from the game files via `tools/extract_fish.py`, and the order matches the game's Reelbug List. `region`, `spot` and `lure` come from the cixgaming guide (published 2026-12-12) and are partly unconfirmed; the game has no per-fish locations, only catch groups (see `lib/reelbugs.json` after extracting).
- Ring colors: each fish's `color` is its game hint region's `hintColor`. The game draws rings darker, so the CSS mixes in 22% black to match the screenshot. `regionColors` in `options.js` derives the guide-region swatches from it.
- Game data: `tools/fetch-depot.sh` downloads selected files from Steam into `lib/depot/` (gitignored), and `.venv/bin/python -I tools/extract_fish.py [--write]` rebuilds `fish.json` and `client/public/fish/`; with the scene bundles (`tools/filelist-scenes.txt`) it also maps fish to rooms in `lib/reelbugs.json`. Needs Python 3.10+ (`python3.13 -m venv .venv && .venv/bin/pip install UnityPy`) and Node 24 (`.nvmrc`).
- Game files: never commit bundles, DLLs or dumps. Only cropped fish icons go in `client/public/`.
- Embedding: `?embed` hides the header and credits. Avoid `confirm()`/`prompt()` and don't rely on clipboard access: sandboxed iframes can block them.
