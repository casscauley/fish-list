# Map fish to rooms from the scene files

The game has no per-fish location. Each fishing spot in a scene points at a **reelbug group** (102 of them, e.g. "Bay Kelp Deep", "Swamp Bilewater Pens"), and each group lists the fish it can yield with a probability. `tools/extract_fish.py` already records every fish's groups in `lib/reelbugs.json`.

To turn groups into rooms, fetch the scene bundles (`StreamingAssets/aa/StandaloneLinux64/scenes_scenes_scenes/*.bundle`; 662 files, about 3 GB in all, but only the areas with water are needed), find the fishing-spot MonoBehaviours, and record which group each one uses. That gives scene name → group → fish with odds. Scene names (e.g. `Bay_13`) would then need mapping to human names, which probably still means a guide or the map.

Then `spot` could be checked against the game, and the tooltip could show odds per spot.
