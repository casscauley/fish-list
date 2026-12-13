# Handoff: skade → laptop (2026-12-13)

This repo was started on skade, the production server. Development continues on the laptop. Read `CLAUDE.md` first; this file covers where things stand and what comes next.

## Status

- The tracker works and is pushed to `casscauley/whitewing` (public). It has all 60 fish on a 4-column board laid out like Scratch's in-game grid. An uncaught fish is a ring in its area's color, and a caught fish is a letter circle until sprites exist. Hovering a fish shows a tooltip, and filters dim fish rather than hiding them. Progress is saved in localStorage and can be moved with a `ww1:` code. `?embed` gives the iframe version.
- **GitHub Pages is not live yet.** As of this handoff, the repo has `has_pages: false` and no Actions runs. To fix it: Settings → Pages → Source: **GitHub Actions**, then Actions → "Deploy to GitHub Pages" → Run workflow. If no run appears, check Settings → Actions → General. The site will be at https://casscauley.github.io/whitewing/.
- The skade dev server (`www.unrest.io:5193`) was temporary and has stopped. Nothing on skade needs cleaning up apart from the checkout itself.

## Laptop setup

```
cd ~/projects && git clone git@github.com:casscauley/whitewing.git
cd whitewing/client && npm install && npm run dev   # http://whitewing.localhost:5193/
```

`vite.config.js` already binds to 0.0.0.0, so Crostini forwards it to Chrome.

## Next: extract game assets

The main remaining work is `docs/backlog/extract-game-assets.md`: fish sprites, journal descriptions, the real board order, and ring colors. It's meant to be done on the laptop, using DepotDownloader with a file filter as in shk, then UnityPy. Cass runs the Steam login (`!` prefix, for Steam Guard).

## What we know about the in-game board

Source: a screenshot of Scratch's fish board, posted to Reddit (https://preview.redd.it/fish-collection-thread-v0-ik5aoj8biz6i1.png?width=1080&crop=smart&auto=webp&s=e863c0c904360fcc6cf142ded63c23558a5c208a). It isn't committed because it's someone else's image.

- 4 columns. Caught fish show their sprite and uncaught fish show a small colored ring. The selected slot gets white corner brackets, and a panel on the right shows its text. An uncaught slot showed "They swim the vast, dark sea."
- Ring colors sampled from the screenshot: `#3f8db2` for slots 1–11 (the guide's coast fish), `#305ba7` for slots 12–14 (Gamorga), `#43a094` for slots 15 onward (Drowned Depths). This is the evidence for two assumptions: that the cixgaming list follows the game's order, and that colors go by area, not by region. Every other color in `regionColors` is a guess.
- Shardfin was moved from Far Fields to The Underworks because it sits next to Smelg in the guide's order. Its spot is still unconfirmed.

## Open decisions and risks

- **Mobile taps.** Tapping a fish both marks it and shows the tooltip, so looking a fish up on a phone also toggles it. If that's a problem, copy the game: the first tap selects and shows the info, the second tap marks.
- **Fish ids are the saved-progress keys.** If the game files spell a fish differently from the guide and its id has to change, add an old→new migration in `client/src/lib/caught.js`. Otherwise people silently lose that fish from their progress. This matters once the site is public.
- **Data freshness.** The cixgaming guide was published the day after the update, and five spots are marked unconfirmed (Whitewing, Fleur, Floonid, Shardfin, Greenleaf). Check other guides before pitching the tracker.
- **Pitching to cixgaming.** The `?embed` snippet is in the README. The embed hasn't been tested inside a real third-party iframe yet: check that localStorage works there (Safari partitions third-party storage) and that the tooltips don't get clipped at the iframe's edges.

## Testing notes

There's no test suite. On skade, checks were done by hand with a throwaway playwright-core script against the dev server: mark fish, reload, run the filters, export, clear and import a code, and take screenshots at 1100px and 390px wide. If this becomes a regular need, commit a small script under `tools/`.
