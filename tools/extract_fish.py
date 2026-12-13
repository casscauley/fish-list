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
        write_outputs(fish, current)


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


def write_outputs(fish, current):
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
        merged.append(c)
    FISH_JSON.write_text(json.dumps(merged, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {len(merged)} fish and icons")


if __name__ == "__main__":
    main("--write" in sys.argv)
