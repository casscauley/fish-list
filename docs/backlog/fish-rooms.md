# Show fish rooms in the tracker

**Data done (2026-12-13):** `fish.json` has `rooms` keyed by map room and `scenes.json` has zone names and boxes. What's left is the map UI (`docs/map-spec.md`, phase 4) and the notes below.

**Done:** `tools/extract_fish.py` scans the scene bundles (fetch `tools/filelist-scenes.txt`, ~3 GB) and adds `rooms` to each fish in `lib/reelbugs.json`: scene name → best catch chance. Every body of water or lava in a scene has a `reelbugGroup` (and sometimes a `reelbugGroupPersistent`). 159 scenes have one. The scan is cached in `lib/scene-groups.json`.

**Left:**
- Scene names are internal (`bay_cave_10`, `shadow_24`, `hang_02`). They need human names before the tracker can show them. Each scene's map zone could come from its scene manager, but room-level names would still come from guides or a map site.
- Some results look odd and need checking in-game: the three hermits only appear in `bay_island_test`, `abyss_03` has the Lava group, and `bay_04` has swamp fish (Mucklip, Morg, Golsac).
- Nine groups are in no scene, including Bay Generic, Pharloom Generic, Greymoor, Peak, Shellwood, Swamp and Verdania. They may be fallbacks set from code. Verdania's only placed group is Memorium Verdania (`arborium_09`).
