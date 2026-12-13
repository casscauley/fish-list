"""Extract Silksong reelbug (fish) data, text and board sprites from the game files.

Reads files fetched by `tools/fetch-depot.sh <user> tools/filelist.txt` into lib/depot/ and writes:
  lib/reelbugs.json             full dump (gitignored) for inspection
  client/public/fish/<id>.png   board sprite per fish
  client/src/data/fish.json     merged: game fields added, existing ids/spots kept

Usage: .venv/bin/python -I tools/extract_fish.py [--write]
Without --write it only writes lib/reelbugs.json and prints a comparison.
"""

import base64
import html
import json
import math
import re
import struct
import subprocess
import sys
import warnings
from pathlib import Path

import UnityPy

warnings.filterwarnings("ignore")
UnityPy.config.FALLBACK_UNITY_VERSION = "6000.0.61f1"  # bundles leave the version blank

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "lib/depot/Hollow Knight Silksong_Data"
AA = DATA / "StreamingAssets/aa/StandaloneLinux64"
FISH_JSON = ROOT / "client/src/data/fish.json"
ICON_DIR = ROOT / "client/public/fish"
# Team Cherry's language files are base64 AES-256-ECB, same key as Hollow Knight.
LANG_KEY = b"UKu52ePUBwetZ9wNX88o54dnfKRu0T1l"

BUNDLES = [
    "dataassetsmasterlists_assets_all.bundle",
    "dataassets_assets_assets/dataassets/collectables/reelbugs.bundle",
    "dataassets_assets_assets/dataassets/collectables/collectableitems.bundle",
    "dataassets_assets_assets/dataassets/reelbugreferences.bundle",
    "dataassets_assets_assets/dataassets/reelbugregions.bundle",
    "dataassets_assets_assets/dataassets/reelbuggroups.bundle",
]


def load_text():
    """Return {(sheet, key): text} for every English sheet."""
    env = UnityPy.load(str(DATA / "resources.assets"))
    text = {}
    for o in env.objects:
        if o.type.name != "TextAsset":
            continue
        d = o.read()
        if not d.m_Name.startswith("EN_"):
            continue
        sheet = d.m_Name[3:]
        raw = d.m_Script
        raw = raw.encode("utf-8", "surrogateescape") if isinstance(raw, str) else raw
        xml = subprocess.run(
            ["openssl", "enc", "-d", "-aes-256-ecb", "-nosalt", "-K", LANG_KEY.hex()],
            input=base64.b64decode(raw), capture_output=True, check=True,
        ).stdout.decode("utf-8")
        for key, value in re.findall(r'<entry name="([^"]+)">(.*?)</entry>', xml, re.S):
            text[(sheet, key)] = clean(value)
    return text


def clean(s):
    s = html.unescape(s)
    s = s.replace("<br>", "\n")
    return re.sub(r"<[^>]+>", "", s).strip()


def load_objects():
    """Return {path_id: typetree} for MonoBehaviours across the data bundles."""
    objs = {}
    for b in BUNDLES:
        for o in UnityPy.load(str(AA / b)).objects:
            if o.type.name == "MonoBehaviour":
                objs[o.path_id] = o.read_typetree()
    return objs


def localise(text, ref):
    return text.get((ref["Sheet"], ref["Key"])) if ref and ref["Key"] else None


def norm(name):
    return name.lower().replace("’", "'")


def hex_color(c):
    return "#" + "".join(f"{round(c[k] * 255):02x}" for k in "rgb")


def main(write):
    text = load_text()
    objs = load_objects()
    reelbug_list = next(d for d in objs.values() if d.get("m_Name") == "Reelbug List")

    # group name -> fish (reference path ids) it can yield
    groups_by_ref = {}
    for d in objs.values():
        for entry in d.get("reelbugGroup", []):
            groups_by_ref.setdefault(entry["Reelbug"]["m_PathID"], []).append(
                {"group": d["m_Name"], "probability": entry["Probability"]}
            )

    fish = []
    for ptr in reelbug_list["list"]:
        ref = objs.get(ptr["m_PathID"])
        if not ref or not ref.get("showInCollection"):
            continue
        item = objs.get(ref["collectibleItem"]["m_PathID"], {})
        if "region" not in item:  # junk catches (rosaries, shards) are ordinary collectables
            continue
        region = objs.get(item["region"]["m_PathID"]) or {}
        fish.append({
            "asset": ref["m_Name"],
            "name": localise(text, item["displayName"]),
            "description": localise(text, item["description"]),
            "region_asset": region.get("m_Name"),
            "hint": localise(text, region.get("hintDescription")),
            "color": hex_color(region["hintColor"]) if region else None,
            "catchDifficulty": ref["catchDifficulty"],
            "requiredLureType": ref["requiredLureType"],
            "size": ref["size"],
            "rewardTier": item["rewardTier"],
            "boardSprite": ref["hangingBoardSprite"]["m_SubObjectName"],
            "groups": groups_by_ref.get(ptr["m_PathID"], []),
        })

    scene_groups = scan_scenes() if (AA / "scenes_scenes_scenes").is_dir() else {}
    for f in fish:
        rooms = {}
        for g in f["groups"]:
            for scene, scene_group_names in scene_groups.items():
                if g["group"] in scene_group_names:
                    rooms[scene] = max(rooms.get(scene, 0), g["probability"])
        f["rooms"] = dict(sorted(rooms.items()))

    out = ROOT / "lib/reelbugs.json"
    out.write_text(json.dumps(fish, indent=1, ensure_ascii=False))
    print(f"{len(fish)} fish -> {out.relative_to(ROOT)}")

    current = json.loads(FISH_JSON.read_text())
    by_name = {norm(f["name"]): f for f in current}
    for i, g in enumerate(fish):
        c = by_name.get(norm(g["name"]))
        pos = current.index(c) if c else None
        flag = "" if pos == i else f"  <-- guide pos {pos}"
        print(f"{i:2} {g['name']:<20} {g['region_asset'] or '':<22} {g['color']}{flag}")
    missing = set(by_name) - {norm(g["name"]) for g in fish}
    if missing:
        print("in fish.json but not in game:", missing)

    if write:
        spots = join_map(fish, text) if MAP_ROOMS.exists() else None
        if spots is None:
            print(f"no {MAP_ROOMS.relative_to(ROOT)}: run tools/sync-map.sh first to add rooms to fish.json")
        write_outputs(fish, current, spots)


def scan_scenes():
    """Return {scene: [group names]} for every water/lava body that sets a reelbug group.

    Needs the scene bundles (tools/filelist-scenes.txt, ~3 GB). The scan takes minutes,
    so the result is cached in lib/scene-groups.json; delete it after a game update.
    """
    cache = ROOT / "lib/scene-groups.json"
    if cache.exists():
        return json.loads(cache.read_text())
    groups = {}
    for o in UnityPy.load(str(AA / "dataassets_assets_assets/dataassets/reelbuggroups.bundle")).objects:
        if o.type.name == "MonoBehaviour":
            groups[o.path_id] = o.read_typetree()["m_Name"]
    needles = [struct.pack("<q", p) for p in groups]
    result = {}
    for path in sorted((AA / "scenes_scenes_scenes").glob("*.bundle")):
        for o in UnityPy.load(str(path)).objects:
            if o.type.name != "MonoBehaviour":
                continue
            raw = o.get_raw_data()
            if not any(n in raw for n in needles):  # cheap byte test before parsing
                continue
            d = o.read_typetree()
            for key in ("reelbugGroup", "reelbugGroupPersistent"):
                g = groups.get((d.get(key) or {}).get("m_PathID"))
                if g:
                    result.setdefault(path.stem, set()).add(g)
    result = {k: sorted(v) for k, v in sorted(result.items())}
    cache.write_text(json.dumps(result, indent=1))
    return result


def scene_zones(scenes):
    """Return {scene: MapZone name} for the given scenes, read from each scene's manager (`mapZone`).

    Cached in lib/scene-zones.json; delete it after a game update.
    """
    cache = ROOT / "lib/scene-zones.json"
    zones = json.loads(cache.read_text()) if cache.exists() else {}
    if all(s in zones for s in scenes):
        return zones
    names = map_zone_enum()
    for scene in scenes:
        if scene in zones:
            continue
        for o in UnityPy.load(str(AA / "scenes_scenes_scenes" / f"{scene}.bundle")).objects:
            if o.type.name == "MonoBehaviour":  # parse until the scene manager turns up
                try:
                    d = o.read_typetree()
                except Exception:
                    continue
                if "mapZone" in d:
                    zones[scene] = names[d["mapZone"]]
                    break
    cache.write_text(json.dumps(dict(sorted(zones.items())), indent=1))
    return zones


def map_zone_enum():
    """GlobalEnums.MapZone value -> name, from Assembly-CSharp.dll (needs `dnfile` in .venv)."""
    import dnfile

    md = dnfile.dnPE(str(DATA / "Managed/Assembly-CSharp.dll")).net.mdtables
    consts = {c.Parent.row_index: c.Value for c in md.Constant if c.Parent.table and c.Parent.table.name == "Field"}
    enum = next(t for t in md.TypeDef if str(t.TypeName) == "MapZone" and str(t.TypeNamespace) == "GlobalEnums")
    out = {}
    for f in enum.FieldList:
        if str(f.row.Name) != "value__":
            v = consts[f.row_index]
            out[int.from_bytes(bytes(getattr(v, "value", v)), "little")] = str(f.row.Name)
    return out


def scan_water(scenes):
    """Return {scene: {size: [w, h], bodies: [{name, groups, rect}]}} for the given fishing scenes.

    A body is a water or lava object that sets a reelbug group; rect is its collider in scene units ([x0, y0, x1,
    y1], y up). size is the scene's tilemap in units: the game maps the scene onto its map sprite's full frame.
    Cached in lib/scene-water.json; delete it after a game update.
    """
    cache = ROOT / "lib/scene-water.json"
    data = json.loads(cache.read_text()) if cache.exists() else {}
    if all(s in data for s in scenes):
        return data
    groups = {}
    for o in UnityPy.load(str(AA / "dataassets_assets_assets/dataassets/reelbuggroups.bundle")).objects:
        if o.type.name == "MonoBehaviour":
            groups[o.path_id] = o.read_typetree()["m_Name"]
    for scene in scenes:
        if scene in data:
            continue
        env = UnityPy.load(str(AA / "scenes_scenes_scenes" / f"{scene}.bundle"))
        objs = {o.path_id: o for o in env.objects}
        size, bodies = None, []
        for o in env.objects:
            if o.type.name != "MonoBehaviour":
                continue
            try:
                d = o.read_typetree()
            except Exception:
                continue
            if "partitionSizeX" in d and size is None:  # tk2dTileMap
                size = [d["width"], d["height"]]
            gs = sorted({groups[g] for g in ((d.get(k) or {}).get("m_PathID") for k in ("reelbugGroup", "reelbugGroupPersistent")) if g in groups})
            if not gs:
                continue
            go = objs[d["m_GameObject"]["m_PathID"]].read()
            tr = box = None
            for ref in go.m_Component:
                c = (getattr(ref, "component", None) or ref).deref()
                if c.type.name == "Transform":
                    tr = c.read()
                elif c.type.name == "BoxCollider2D" and box is None:
                    box = c.read_typetree()
            m = world_matrix(tr)
            if box:
                ox, oy = box["m_Offset"]["x"], box["m_Offset"]["y"]
                w, h = box["m_Size"]["x"], box["m_Size"]["y"]
                xs, ys = zip(*[(m @ [x, y, 1])[:2] for x in (ox - w / 2, ox + w / 2) for y in (oy - h / 2, oy + h / 2)])
            else:
                xs, ys = (m[0, 2] - 1, m[0, 2] + 1), (m[1, 2] - 1, m[1, 2] + 1)
            bodies.append(dict(name=go.m_Name, groups=gs, rect=[round(float(v), 2) for v in (min(xs), min(ys), max(xs), max(ys))]))
        data[scene] = dict(size=size, bodies=bodies)
    cache.write_text(json.dumps(dict(sorted(data.items())), indent=1))
    return data


def world_matrix(tr):
    """2D affine (3x3) from a Transform's local space to scene space, walking up its parents."""
    import numpy as np

    chain = []
    while tr is not None:
        chain.append(tr)
        tr = tr.m_Father.read() if tr.m_Father.path_id else None
    m = np.eye(3)
    for t in reversed(chain):
        q = t.m_LocalRotation
        a = 2 * math.atan2(q.z, q.w)
        c, s = math.cos(a), math.sin(a)
        m = m @ np.array([[c * t.m_LocalScale.x, -s * t.m_LocalScale.y, t.m_LocalPosition.x],
                          [s * t.m_LocalScale.x, c * t.m_LocalScale.y, t.m_LocalPosition.y], [0, 0, 1]])
    return m


def snap_spots(spots, room_objects):
    """Keep each spot on its room's drawing: clip its water line to the drawn extent, and move a spot with no
    drawn pixel under it to the nearest one (near misses at a room's edge, and Abyss_09, whose scene doesn't map
    onto its frame the usual way). Moved spots get "snapped": true."""
    import numpy as np
    from PIL import Image

    for key in {sp["room"] for sp in spots}:
        objs = [o for o in room_objects.get(key, []) if (MAP_ROOMS.parent / "rooms" / f"{o['room']}.webp").exists()]
        objs = [o for o in objs if not o.get("placeholder")] or objs  # kept placeholders span more than the island
        if not objs:
            continue
        x0, y0 = min(o["box"][0] for o in objs), min(o["box"][1] for o in objs)
        x1, y1 = max(o["box"][2] for o in objs), max(o["box"][3] for o in objs)
        mask = np.zeros((y1 - y0, x1 - x0), bool)
        for o in objs:
            a = np.asarray(Image.open(MAP_ROOMS.parent / "rooms" / f"{o['room']}.webp").convert("RGBA"))[..., 3] > 40
            bx, by = o["box"][0] - x0, o["box"][1] - y0
            mask[by:by + a.shape[0], bx:bx + a.shape[1]] |= a
        ys, xs = np.nonzero(mask)
        for sp in (sp for sp in spots if sp["room"] == key):
            left, right = max(sp["x"] - sp["w"] / 2, x0), min(sp["x"] + sp["w"] / 2, x1)
            if right > left:
                sp["x"], sp["w"] = round((left + right) / 2, 1), round(right - left, 1)
            px, py = int(sp["x"]) - x0, int(sp["y"]) - y0
            win = mask[max(0, py - 4):max(0, py + 5), max(0, px - 4):max(0, px + 5)]
            if win.size and win.any():
                continue
            i = int(np.argmin((xs - px) ** 2 + (ys - py) ** 2))
            sp["x"], sp["y"], sp["snapped"] = float(xs[i] + x0), float(ys[i] + y0), True


# Fishing scenes that don't have map rooms of their own name: None means "not on the map".
SCENE_ALIASES = {
    "aqueduct_05_festival": "aqueduct_05",  # the same room during the Flea Festival
    "bay_open_sea": None,  # sailing between islands
    "bay_raft": None,  # Reelers' Raft drifts between the islands
    "bay_treasure_island": None,  # Hatchery Rock, not drawn on the map
    "room_caravan_spa": None,  # inside the flea caravan, which moves
}
# Place names for Sea of Sorrow scenes, which all share one map zone (UNDERSEA): text keys from EN_Bay
SEA_PLACES = {
    "bay_island_clam": "BAY_LOCATION_CLAM", "bay_island_pillars": "BAY_LOCATION_PILLARS",
    "bay_island_tavern": "BAY_LOCATION_TAVERN", "bay_island_twins": "BAY_LOCATION_TWINS",
    "bay_island_test": "BAY_LOCATION_REEF", "bay_mansion": "BAY_LOCATION_MANSION", "bay_island": "BAY_LOCATION_BLUEISLAND",
    "bay_treasure_island": "BAY_TREASURE_ISLAND_MAIN", "bay_raft": "BAY_LOCATION_RAFT", "bay_ship": "BAY_SHIP_MAIN",
}
MAP_ROOMS = ROOT / "client/public/map/rooms.json"
SCENES_JSON = ROOT / "client/src/data/scenes.json"


def join_map(fish, text):
    """Point each fish's rooms at map rooms (spelled as on the map) and write scenes.json: zone name and box.

    A map object belongs to the longest fishing scene its name starts with (Bay_Cave_05_right -> bay_cave_05,
    Bay_Island_Clam_Top -> bay_island_clam, not bay_island). Fails on any fishing scene it can't place.
    """
    data = json.loads(MAP_ROOMS.read_text())
    rooms = data["rooms"]
    # Scenes the map marks without drawing them: a placeholder frame or just a point (interiors, side rooms)
    undrawn = {u["scene"].lower(): u for u in data.get("scenes", [])}
    frames = {u["scene"].lower(): u["frame"] for u in data.get("scenes", []) if u.get("frame")}
    frames.update({r["room"].lower(): r["frame"] for r in rooms if "~" not in r["room"]})
    scenes = sorted({s for f in fish for s in f["rooms"]})
    targets = {s: SCENE_ALIASES.get(s, s) for s in scenes}
    objects = {}
    for r in rooms:
        name = r["room"].split("~")[0].lower()
        owners = [t for t in set(targets.values()) if t and (name == t or (name.startswith(t + "_") and not name[len(t) + 1].isdigit()))]
        if owners:
            objects.setdefault(max(owners, key=len), []).append(r)
    for t in set(targets.values()):
        if t and t not in objects and t in undrawn:
            u = undrawn[t]
            box = u.get("box") or [u["point"][0] - 20, u["point"][1] - 20, u["point"][0] + 20, u["point"][1] + 20]
            objects[t] = [dict(room=u["scene"], box=box)]
    unmatched = [s for s, t in targets.items() if t and t not in objects]
    if unmatched:
        raise SystemExit(f"fishing scenes with no map room (add to SCENE_ALIASES): {unmatched}")
    zones = scene_zones(scenes)
    zone_text = {k: v for (sheet, k), v in text.items() if sheet == "Map Zones"}
    out = {}
    for s in scenes:
        t = targets[s]
        objs = objects.get(t, [])
        # Transparent placeholders (Bay_Island_Test) span more than the rooms you can see; use the visible ones
        objs = [o for o in objs if not o.get("placeholder")] or objs
        exact = next((o["room"] for o in objs if o["room"].lower() == t), None)
        key = exact or (objs[0]["room"][: len(t)] if objs else "_".join(w.capitalize() for w in s.split("_")))
        place = next((k for p, k in sorted(SEA_PLACES.items(), key=lambda kv: -len(kv[0])) if s == p or s.startswith(p + "_")), None)
        zone = text.get(("Bay", place)) if place else zone_text.get(zones.get(s), zones.get(s))
        box = [min(o["box"][0] for o in objs), min(o["box"][1] for o in objs),
               max(o["box"][2] for o in objs), max(o["box"][3] for o in objs)] if objs else None
        out[s] = dict(key=key, zone=zone, box=box)
    spots = water_spots(fish, scenes, targets, out, frames)
    snap_spots(spots, {out[s]["key"]: objects.get(targets[s], []) for s in scenes if targets[s]})
    for f in fish:
        f["rooms"] = {out[s]["key"]: p for s, p in sorted(f["rooms"].items(), key=lambda kv: -kv[1])}
    # An alias (aqueduct_05_festival) shares its room's key; the room's own scene describes it
    scenes_json = {}
    for s, v in sorted(out.items(), key=lambda kv: SCENE_ALIASES.get(kv[0], kv[0]) != kv[0]):
        scenes_json.setdefault(v["key"], {"zone": v["zone"], "box": v["box"]})
    SCENES_JSON.write_text(json.dumps(dict(sorted(scenes_json.items())), indent=1, ensure_ascii=False) + "\n")
    print(f"{len(scenes_json)} fishing rooms -> {SCENES_JSON.relative_to(ROOT)}"
          f" ({sum(1 for v in scenes_json.values() if v['box'] is None)} not on the map)")
    return spots


def water_spots(fish, scenes, targets, out, frames):
    """One spot per fishing water body, on the map: [{room, x, y, w, fish: {asset: chance}}] in map px.

    The game maps a scene (its tilemap, y up) onto its map sprite's untrimmed frame, so a body's collider converts
    linearly. x, y is the middle of the water's surface; w its width. Bodies with the same box (a pool's boss and
    normal variants) are one spot. A scene with no frame or no water data gets one spot in the middle of its room.
    """
    by_group = {}
    for f in fish:
        for g in f["groups"]:
            by_group.setdefault(g["group"], {})
            by_group[g["group"]][f["asset"]] = max(by_group[g["group"]].get(f["asset"], 0), g["probability"])
    water = scan_water(scenes)
    spots = []
    for s in scenes:
        t, info = targets[s], out[s]
        if not t or info["box"] is None:
            continue
        frame, size = frames.get(t), water.get(s, {}).get("size")
        merged = {}
        for b in water.get(s, {}).get("bodies", []):
            merged.setdefault(tuple(b["rect"]), set()).update(b["groups"])
        placed = []
        for rect, groups in merged.items():
            catch = {}
            for g in groups:
                for asset, p in by_group.get(g, {}).items():
                    catch[asset] = max(catch.get(asset, 0), p)
            if not catch:
                continue
            if frame and size:
                (W, H), (fx0, fy0, fx1, fy1) = size, frame
                x0, x1 = (min(max(v, 0), W) for v in (rect[0], rect[2]))
                top = min(max(rect[3], 0), H)
                sx = lambda x: fx0 + x / W * (fx1 - fx0)
                placed.append(dict(room=info["key"], x=round((sx(x0) + sx(x1)) / 2, 1), y=round(fy1 - top / H * (fy1 - fy0), 1),
                                   w=round(sx(x1) - sx(x0), 1), fish=catch))
            else:
                placed.append(dict(room=info["key"], fish=catch))
        if not placed or any("x" not in p for p in placed):
            # No conversion possible: everything that bites here goes in the middle of the room
            bx = info["box"]
            catch = {}
            for p in placed or [dict(fish={f["asset"]: f["rooms"][s] for f in fish if s in f["rooms"]})]:
                for a, c in p["fish"].items():
                    catch[a] = max(catch.get(a, 0), c)
            placed = [dict(room=info["key"], x=(bx[0] + bx[2]) / 2, y=(bx[1] + bx[3]) / 2, w=(bx[2] - bx[0]) / 2, fish=catch, approx=True)]
        spots.extend(placed)
    return spots


SPOTS_JSON = ROOT / "client/src/data/spots.json"


def write_outputs(fish, current, spots=None):
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    sprites = {}
    for o in UnityPy.load(str(AA / "reelbugboard_assets_all.bundle")).objects:
        # Each board Sprite points into an atlas in another bundle, but the bundle also ships
        # a same-named standalone Texture2D, which is all we need.
        if o.type.name == "Texture2D":
            t = o.read()
            sprites[t.m_Name] = t
    by_name = {norm(f["name"]): f for f in current}
    merged = []
    for g in fish:
        c = dict(by_name[norm(g["name"])])  # keeps id, spot, lure
        c["name"] = g["name"]
        c["description"] = g["description"]
        c["hint"] = g["hint"]
        c["color"] = g["color"]
        img = sprites[g["boardSprite"]].image
        img = img.crop(img.getbbox())
        img.save(ICON_DIR / f"{c['id']}.png", optimize=True)
        c["icon"] = f"fish/{c['id']}.png"
        if "rooms" in g and MAP_ROOMS.exists():
            c["rooms"] = g["rooms"]  # map room -> best catch chance (join_map)
        merged.append(c)
    FISH_JSON.write_text(json.dumps(merged, indent=1, ensure_ascii=False) + "\n")
    if spots is not None:
        ids = {g["asset"]: c["id"] for g, c in zip(fish, merged)}
        for sp in spots:
            sp["fish"] = {ids[a]: round(p, 3) for a, p in sorted(sp["fish"].items(), key=lambda kv: -kv[1])}
        SPOTS_JSON.write_text(json.dumps(spots, separators=(",", ":")).replace("},{", "},\n{") + "\n")
        print(f"{len(spots)} fishing spots -> {SPOTS_JSON.relative_to(ROOT)} ({sum(1 for s in spots if s.get('approx'))} placed by room only)")
    print(f"wrote {len(merged)} fish and icons")


if __name__ == "__main__":
    main("--write" in sys.argv)
