# whitewing

Silksong (Sea of Sorrow) fish tracker. Static Vue 3 + Vite + Tailwind 4 site in `client/`, deployed to GitHub Pages by `.github/workflows/deploy.yml` on push to `main`. No backend: progress is a `Set` of fish ids in localStorage (`client/src/lib/caught.js`).

- Dev server: `cd client && npm run dev` → port **5193**, bound to 0.0.0.0.
- No dependency on `@unrest/ui`. This repo is public and meant to be forked or embedded, so it must build from a clean clone.
- `vite.config.js` uses `base: './'` so one build works under `/whitewing/`, a custom domain, or in an iframe. Don't add a router that needs absolute paths.
- Fish `id`s are the saved-progress keys and appear in progress codes (`ww1:` prefix). Renaming an id silently drops that fish from everyone's progress. If game data forces a rename, migrate old ids in `caught.js`.
- Data: `client/src/data/fish.json`. Its order **is** the board order (Scratch's 4-column grid), and filters dim slots rather than removing them so positions never shift. The guide's order matched the three area colors in an in-game screenshot, but the rest of the order is unconfirmed. Locations come from cixgaming (published 2026-12-12, one day after the update) and are partly unconfirmed. Names, order, descriptions and ring colors should come from the game files; see `docs/backlog/extract-game-assets.md`.
- Ring colors: `regionColors` in `client/src/lib/options.js`. Only the coast blue, Gamorga blue and Drowned Depths teal were seen in-game; the rest are guesses.
- Game files: never commit bundles, DLLs or dumps. Only cropped fish icons go in `client/public/`.
- Embedding: `?embed` hides the header and credits. Avoid `confirm()`/`prompt()` and don't rely on clipboard access: sandboxed iframes can block them.
