# Spec: game-style theme, Silksong map, and the map tracker (desktop)

Written 2026-12-13. Read `CLAUDE.md` and `docs/HANDOFF.md` first. This plans the next three pieces of work. **Mobile is out of scope:** the current board page stays as the narrow-screen layout until a later mobile pass.

The model for the new UI is the Hollow Knight progression map in `~/projects/unrest-game-ui` (`demo/src/MapView.vue`, `demo/src/usePanZoom.js`, `demo/src/demo.css`, `docs/hollow-knight-map.md`). Fish List must still build from a clean clone, so code and data are **copied** from there and never imported.

## Phases

| # | What | Size | Depends on |
|---|---|---|---|
| 1 | Game-style theme: black background, white text | small, **done 2026-12-13** | none |
| 2 | Fish → rooms data in `fish.json` | small to medium, **done 2026-12-13** | scene bundles (downloaded) |
| 3 | Render the Silksong map from the game files | large, **done 2026-12-13** (unrest-game-ui `native-map`) | none |
| 4 | Map tracker UI: sidebar, modes, popper, room fading | medium | 2 and 3 |

Phases 1 and 2 can ship on their own. Phase 4 can begin against a placeholder map (rooms as plain boxes from the phase 3 manifest) before the room art is done.

---

## Phase 1: Game-style theme

**Done 2026-12-13.** Palette tokens are `void`/`paper`/`mute`/`rule` in `client/src/css/app.css`; headings use Cinzel (`@fontsource/cinzel`); `FishSlot` takes `selected` for the corner brackets. What follows is the original brief.

Goal: look like Silksong's own menus, which are white text on black with thin white rules and no colored panels.

- Background `#000`, text `#fff`. Secondary text is a neutral grey (around `#9a9a9a`), not the current blue-grey `foam`.
- Drop the sea palette (`abyss`, `tide`, `kelp`) from `@theme` in `client/src/css/app.css`. Panels and inputs are black with a 1px white border at low alpha (around 25%), which goes to full white on hover or focus. There are no filled card backgrounds.
- Keep the colors that carry meaning: the fish ring colors (`fish.color`, with 22% black mixed in), the lava and lifeblood lure accents, and a red for destructive buttons.
- Selection uses the game's **white corner brackets** around a slot (seen on Scratch's board), not a colored outline. Phase 4 needs this, so build it now as a `.-selected` state on `FishSlot`.
- Font: the game's menus use a Trajan-style capital serif. Recommendation: **Cinzel** for headings and the fish name in the tooltip/popper, and keep a plain readable sans for body text. Self-host the font or use a system fallback. Loading it from a CDN is fine for the Pages site, but check that it still works under `?embed`.
- Update the favicon colors to match.
- Verify: screenshot the board at 1100px next to the Reddit board screenshot (`docs/HANDOFF.md`) and check text contrast on the dimmed (filtered) slots.

## Phase 2: Fish → rooms data

This is `docs/backlog/fish-rooms.md`. **The scan is done** (commit `1978b9e`): `scan_scenes()` in `tools/extract_fish.py` writes each fish's rooms into `lib/reelbugs.json` (gitignored). The 662 scene bundles are in `lib/depot/`, and 159 scenes have a reelbug group. The remaining work for the map:

- Write `rooms` into each fish in `fish.json`: `{ "<scene>": <best probability> }`. The scene name must match the map's room names from phase 3. Bundle stems are lowercase (`bay_13`), but map objects probably aren't (`Bay_13`), so normalise case when joining and store the **map's** spelling.
- Some fishing scenes may not be rooms on the map (interiors, `tut_*`, `room_*`, `sprintmaster_*`). HK solved the same problem with `map_scenes.py` (interior → host room). Do the same here and have the script **fail on anything unmatched** so nothing drops silently.
- A fish with no rooms keeps its guide `spot` text, and the UI says the room is unknown (see phase 4).
- `reelbugGroupPersistent` (with `reelbugGroupPersistentChance`) is a second roll on the same water body. Decide whether its odds are combined with the main group's or listed separately. Recommendation: show the best single number and keep the raw numbers in `lib/reelbugs.json`.
- Then check the guide's unconfirmed spots (Whitewing, Fleur, Floonid, Shardfin, Greenleaf) against the game data and update `spot`/`note`.

## Phase 3: Render the Silksong map

The HK map took a full pass of its own. Expect the same here, and reuse what HK taught (`unrest-game-ui/docs/hollow-knight-map.md`, "Gotchas").

**Where the code lives (decided 2026-12-13): unrest-game-ui.** Write `tools/silksong/map_render.py` there, next to HK's `map_render.py`, because the Silksong progression map needs the same output. Fish List gets the output files through a small copy script (`tools/sync-map.sh`) and never depends on unrest-game-ui at build time. Follow that repo's rules (its `CLAUDE.md`: no em/en dashes, a changelog entry per change, sprites under `demo/public/games/silksong/`).

**Asset rule change.** `CLAUDE.md` currently says only cropped fish icons go in `client/public/`. Room images are game art, so that rule has to be widened on purpose (unrest-game-ui already commits game sprites, with credits in NOTICE/README/footer, including under `?embed`). Add the Team Cherry credit wherever the map is shown.

**Where to look first** (from `lib/files.tsv`; none of these are in `tools/filelist.txt` yet):

- `StreamingAssets/aa/StandaloneLinux64/maps_assets_all.bundle` (1.5 MB): likely the map prefab, the Silksong version of HK's `Game_Map` with an area → room hierarchy and SpriteRenderers.
- `atlases_assets_assets/sprites/_atlases/hornet_map.spriteatlas.bundle` (18 MB) and `hornet_map_patch.spriteatlas.bundle` (5.5 MB). The patch atlas may hold the Sea of Sorrow additions. Confirm that the new areas are on the map at all.
- `bellway_map`, `tube_map`, `map_machines` atlases: separate travel maps and probably not needed.
- Silksong's map components are custom MonoBehaviours. Generate type trees from `Assembly-CSharp.dll` the way `unrest-game-ui/tools/silksong/extract.py` already does (`TypeTreeGeneratorAPI`). Decompile only into a scratch directory.

**Output**, in the same shape as HK so the UI code ports directly:

- `map/rooms/<room>.webp`: one lossless image per room, already placed and tinted.
- `map/rooms.json`: `size`, `px_per_unit`, `world_origin`, and `rooms` in draw order as `{ room, area, sprite, box: [x0, y0, x1, y1] }`.

**Expect to repeat HK's gotchas:** trimmed sprite offsets, sketch (Shakra) versus full sprites found by name, runtime "opened" variants, complementary pieces at the same position, the native px-per-unit scale, and seams between rooms (edge-padded sampling). Check the render against a full reference map with a ported `map_compare.py`. The reference image stays out of git.

**Done when** the whole map renders with no visible errors at 1x and 2x, and every scene in phase 2's `rooms` resolves to a map room.

## Phase 4: Map tracker UI (desktop)

### Layout

Full viewport, with no page scroll:

```
┌──────────────┬─────────────────────────────────────────┐
│ [🔍][✓][⚙]  │                                         │
│ 23 / 60 ──── │                                         │
│              │              map (pan/zoom)             │
│  4-col board │                                         │
│  of all fish │                                         │
│              │                                         │
└──────────────┴─────────────────────────────────────────┘
```

- **Sidebar** on the left, fixed width (about 18rem), scrolling on its own with a thin styled scrollbar and `scrollbar-gutter: stable` (copy HK's `.map__sidebar`).
  1. Mode tabs at the top (below).
  2. Progress: count out of 60, with ticks for Scratch's reward tiers (12/22/36/60). This replaces `ProgressLine`'s current spot.
  3. The fish: the existing **4-column board in `fish.json` order**, using `FishSlot`. Board order is a rule, and it keeps each fish where players expect it. Filters dim slots and never remove them.
- **Map** fills the rest: room images stacked on a CSS-transformed stage. Port `usePanZoom.js` (drag, wheel, pinch) and the device-pixel edge snapping from `MapView.vue`.
- The page header shrinks to the title in the sidebar or a small corner of the map. Footer credits become a small line at the bottom of the sidebar. `?embed` still hides both.
- Narrow screens (below about 900px) keep today's board page unchanged until the mobile phase.

### Modes (tabs at the top of the sidebar)

Icons are inline SVG with `aria-label`s and `title`s. Don't add Font Awesome: it would be a CDN dependency inside embeds. The mode is saved in localStorage.

| Mode | Icon | Sidebar shows | Click a fish |
|---|---|---|---|
| **Find** (default) | magnifying glass | the board | 1st click selects it. A click on the **selected** fish toggles caught. A click on another fish selects that one. |
| **Complete** | check mark | the board | one click selects **and** toggles caught |
| **Filters** | sliders | filter inputs in place of the board | (no board) |

- Selection is shared across modes. Switching tabs keeps the selected fish and its map highlight.
- Deselect with <kbd>Esc</kbd> or a click on empty map (a click, not the end of a drag).
- Filters: search, lure, status (all / not caught / caught) and region chips, which are today's `FishFilters`. `ProgressTransfer` (export/import code) moves to the bottom of this tab. Show a dot on the Filters tab while any filter is active, because it changes what Find and Complete show.

### Hover popper

Hovering a slot shows a popper **outside the sidebar, against its right edge**, at the pointer's height (HK's `.map__popper` with `popperY`: absolute, `left: 100%` of the sidebar, `translateY(-50%)`, `pointer-events: none`). It never covers the board. Contents:

- Name (in the heading font), then the game text: `hint` until caught, `description` after (same as today's tooltip).
- Where: the number of rooms and the best odds ("Bites in 4 rooms, up to 35%"), the guide's `spot`, the lure if it isn't the Linecaster, and any `note`.
- What a click will do **in the current mode**: "Click to show on the map", "Click again to mark caught", "Click to mark caught" or "Click to unmark".
- With no room data: "Room not known yet" and the guide spot.

The existing in-slot CSS tooltip (`.fish-slot__tip`) is dropped in the map layout and kept for the narrow layout.

### Map behaviour

**Changed by Cass (2026-12-13): the map shows fish, not faded rooms.** Each fish's sprite is drawn on the map at the center of every room in its `rooms`. The rooms themselves never fade.

- **Fish icons on the map:** one small sprite per (fish, room), placed at the room's center. A room with several fish shows them as a small cluster around its center (a tight grid or ring), so icons don't overlap. Caught fish look caught and uncaught fish look uncaught, matching the board (the sprite versus its colored ring, or a dimmer sprite; decide once it's on screen).
- **Filters dim icons, not rooms.** Fish that don't match the filters dim on the map the same way they dim on the board (about 0.2 opacity). Nothing on the map fades because of a filter.
- **Fish selected:** its icons on the map get the corner brackets (or a highlight ring), and the other fish's icons dim. On select, **fit the view** to its rooms (animated, with padding) if any are off-screen. Leave the view alone if they're all visible, so clicking around the board doesn't jerk the map.
- **Hovering an icon on the map** shows the same popper as the board (fish, text, odds in that room). Clicking it acts like clicking the fish on the board in the current mode.
- A selected fish with no rooms: a small notice on the map says so.

### State

- `localStorage['whitewing:ui']`: `{ mode, filters }`. Progress stays in `caught.js` and is untouched.
- The selected fish isn't saved (start with no selection). Optionally put it in the URL hash so a link can point at one fish. This works with `base: './'` because there's no router.

### Accessibility and keyboard

- Slots stay `<button>`s with `aria-pressed` for caught, and `aria-current` or similar for selected.
- Nice to have: arrow keys move the selection around the 4-column board, and <kbd>Enter</kbd>/<kbd>Space</kbd> does what a click would do in the current mode.

### Checks (no test suite yet)

Do these by hand or with a throwaway playwright script at 1280px and 1920px wide. In Find mode, select a fish, click it again to toggle, then pick another fish. In Complete mode, one click toggles. Set filters, go back to Find, and check that the board is dimmed and the Filters tab shows its dot. Check the popper beside the top and bottom slots. Pan and zoom, then select a fish whose rooms are off-screen. Reload and check that the mode and filters survive. Check `?embed` in an iframe 900px tall.

## Decisions (Cass, 2026-12-13)

0. **Fish sit on their actual water** (later the same day): `spots.json` has one entry per fishing water body, converted from the scene into map px (the game maps each scene onto its map sprite's untrimmed frame). Zoomed out, each room is one marker counting the fish still to catch; zoomed in, a spot's fish stand on its surface. **Filters are gone from the map layout** (the map makes them redundant); the narrow board page keeps them. A "✕ Deselect" button sits at the map's bottom right.

1. **Popper side:** anchored to the sidebar's right edge, opening over the map.
2. **Map behaviour:** fish icons at room centers, and filters dim icons rather than rooms (see "Map behaviour").
3. **Heading font:** Cinzel is fine. Matching the game's font isn't a priority.
4. **Rooms in the popper:** list the room names and the count. The game's scene names are internal (`bay_cave_10`), so human names have to come from the map's area names or from guides. Until then, show the area plus the scene name.

**Branching:** the Silksong map work in unrest-game-ui goes on its `native-map` branch, which is merged into main when done.

## Later (not in this spec)

- Mobile layout (first tap selects, second marks, which matches Find mode).
- Clicking a room to filter the board to the fish that bite there.
- Pins for the exact water bodies inside a room (positions from the scene MonoBehaviours).
- Sharing the Silksong map with the unrest-game-ui progression tracker.
