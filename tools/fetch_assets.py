#!/usr/bin/env python3
"""Fetch the scanned materials and models the game uses from Poly Haven (CC0).

Everything under assets/textures and assets/models comes from this script, so
the provenance of every shipped texture and mesh is on record: photo-scanned or
artist-made, public domain, no generator output.

    python3 -I tools/fetch_assets.py            # fetch what is missing
    python3 -I tools/fetch_assets.py --force    # fetch everything again

Needs Pillow. Textures are resized to the listed size to keep the phone build
small; the glTF files keep their original texture file names.
"""
import io
import json
import os
import sys
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "assets", "textures")
MODEL_DIR = os.path.join(ROOT, "assets", "models")
API = "https://api.polyhaven.com"
DL = "https://dl.polyhaven.org/file/ph-assets"
AGENT = {"User-Agent": "asset-fetch-script/1.0"}

# name: (pixel size, maps)
TEXTURES = {
    "worn_plaster_wall": (1024, ["diff", "nor_gl", "arm"]),
    "blue_plaster_weathered": (1024, ["diff", "nor_gl"]),
    "grey_plaster_02": (1024, ["diff", "nor_gl", "arm"]),
    "worn_tile_floor": (1024, ["diff", "nor_gl", "arm"]),
    "cracked_concrete_wall": (1024, ["diff", "nor_gl", "arm"]),
    "damaged_plaster": (1024, ["diff", "nor_gl", "arm"]),
    "dirty_tiles": (1024, ["diff", "nor_gl", "arm"]),
    "old_wood_floor": (1024, ["diff", "nor_gl", "arm"]),
    "worn_mossy_plasterwall": (1024, ["diff", "nor_gl", "arm"]),
    "mud_forest": (1024, ["diff", "nor_gl"]),
    "leaves_forest_ground": (1024, ["diff", "nor_gl"]),
    "concrete_moss": (512, ["diff", "nor_gl"]),
    "rusty_metal_sheet": (1024, ["diff", "nor_gl", "arm"]),
    "green_metal_rust": (1024, ["diff", "nor_gl", "arm"]),
    "wood_peeling_paint_weathered": (1024, ["diff", "nor_gl", "arm"]),
    "weathered_brown_planks": (1024, ["diff", "nor_gl", "arm"]),
    "bark_brown_02": (1024, ["diff", "nor_gl"]),
    "concrete_floor_damaged_01": (1024, ["diff", "nor_gl"]),
    "plywood": (512, ["diff", "nor_gl", "arm"]),
}

# What the street's wall and yard are painted from (tools/models/front_wall.py, front_ground.py). They are laid into
# pictures of the whole place at 2k and do not ship: `--scans FOLDER` fetches them, FRONT_SCANS=FOLDER finds them.
SCANS = ["worn_mossy_plasterwall", "red_brick_plaster_patch_02", "concrete_moss", "concrete_floor_damaged_01", "cracked_concrete_02", "leaves_forest_ground", "mud_forest"]

# The sculpted corridor is looked at from a hand away: these come at 2k, kept as <name>_2k.
HERO_TEXTURES = {
    "blue_plaster_weathered": ["diff", "nor_gl"],
    "plastered_wall": ["diff", "nor_gl"],
    "plastered_stone_wall": ["diff", "nor_gl"],
}

# Plants keep their cut-out in a separate alpha map; the plant shader reads it.
ALPHA_MODELS = ["fern_02", "weed_plant_02", "shrub_03", "shrub_sorrel_01", "nettle_plant"]

# Single leaves cut from the plant scans for the ivy, creepers and leaf litter:
# (model, left, top, right, bottom in the 1k atlas, clockwise quarter turns so
# the stem ends up at the bottom of the cell).
LEAF_CELLS = [
    ("weed_plant_02", 253, 7, 700, 293, 1),      # long green leaf
    ("weed_plant_02", 273, 317, 653, 456, 1),    # narrow green leaf
    ("shrub_03", 33, 320, 316, 660, 0),          # broad heart leaf
    ("shrub_03", 327, 127, 520, 357, 0),         # small heart leaf
    ("weed_plant_02", 13, 127, 256, 593, 2),     # dying leaf, eaten edge
    ("shrub_03", 56, 40, 269, 300, 0),           # yellowing heart leaf
    ("shrub_03", 490, 620, 767, 953, 0),         # broad heart leaf 2
    ("weed_plant_02", 353, 787, 927, 1020, 1),   # long green leaf 2
]
LEAF_CELL = 128

# name: texture pixel size
MODELS = {
    # plants
    "fern_02": 1024,
    "weed_plant_02": 1024,
    "shrub_03": 1024,
    "shrub_sorrel_01": 512,
    "nettle_plant": 1024,
    "dry_branches_medium_01": 512,
    # the clinic
    "wheelchair_01": 1024,
    "old_bed_frame": 1024,
    "metal_office_desk": 1024,
    "steel_frame_shelves_01": 1024,
    "worn_metal_rack": 512,
    "electric_stove": 512,
    "mounted_fluorescent_lights": 512,
    "modular_industrial_pipes_01": 512,
    "SchoolChair_01": 512,
    "plastic_monobloc_chair_01": 512,
    "metal_stool_02": 512,
    "wooden_crate_01": 512,
    "vintage_crutches_01": 512,
    "fire_alarm": 256,
    "korean_fire_extinguisher_01": 512,
    "utility_box_01": 512,
    "wall_clock": 512,
    "hanging_picture_frame_01": 512,
    "trashbag": 512,
    "pot_enamel_01": 512,
    "wooden_bucket_01": 512,
    "clipboard": 512,
    "Television_01": 512,
    "medical_box": 512,
    # small loose things
    "can_rusted": 256,
    "russian_food_cans_01": 256,
    "bleach_bottle": 256,
    "multi_cleaner_bottle": 256,
    "cleaner_tin_01": 256,
    "oil_tin": 256,
    "medical_tape": 256,
    "plastic_bottle_gallon": 256,
    "small_plastic_torch": 512,
    # outside
    "covered_car": 1024,
    "old_tyre": 512,
}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=AGENT)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def save_image(data: bytes, path: str, size: int) -> None:
    img = Image.open(io.BytesIO(data))
    if max(img.size) > size:
        img = img.resize((size, size * img.size[1] // img.size[0]), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if path.lower().endswith(".png"):
        img.save(path, optimize=True)
    else:
        img.convert("RGB").save(path, quality=88, optimize=True)


def fetch_texture(name: str, size: int, maps: list, force: bool) -> None:
    for m in maps:
        out = os.path.join(TEX_DIR, name, f"{name}_{m}.jpg")
        if os.path.exists(out) and not force:
            continue
        url = f"{DL}/Textures/jpg/1k/{name}/{name}_{m}_1k.jpg"
        save_image(get(url), out, size)
        print("texture", name, m)


def fetch_hero_texture(name: str, maps: list, force: bool) -> None:
    for m in maps:
        out = os.path.join(TEX_DIR, f"{name}_2k", f"{name}_2k_{m}.jpg")
        if os.path.exists(out) and not force:
            continue
        save_image(get(f"{DL}/Textures/jpg/2k/{name}/{name}_{m}_2k.jpg"), out, 2048)
        print("texture", name, m, "2k")


def fetch_scans(folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    for name in SCANS:
        for m in ("diff", "disp"):
            out = os.path.join(folder, f"{name}_{m}.jpg")
            if not os.path.exists(out):
                with open(out, "wb") as f:
                    f.write(get(f"{DL}/Textures/jpg/2k/{name}/{name}_{m}_2k.jpg"))
                print("scan", name, m)


def fetch_model(name: str, size: int, force: bool) -> None:
    folder = os.path.join(MODEL_DIR, name)
    marker = os.path.join(folder, f"{name}_1k.gltf")
    if os.path.exists(marker) and not force:
        return
    files = json.loads(get(f"{API}/files/{name}"))
    entry = files["gltf"]["1k"]["gltf"]
    os.makedirs(folder, exist_ok=True)
    for rel, info in entry["include"].items():
        rel = os.path.normpath(rel)
        if rel.startswith("..") or os.path.isabs(rel):
            raise SystemExit(f"unexpected path in {name}: {rel}")
        out = os.path.join(folder, rel)
        data = get(info["url"])
        if rel.lower().endswith((".jpg", ".jpeg", ".png")):
            save_image(data, out, size)
        else:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(data)
    if name in ALPHA_MODELS:
        alpha = files["Alpha"]["1k"]["jpg"]["url"]
        save_image(get(alpha), os.path.join(folder, "textures", f"{name}_alpha_1k.jpg"), size)
    with open(marker, "wb") as f:
        f.write(get(entry["url"]))
    print("model", name)


def build_leaf_atlas() -> None:
    """4 x 2 cells of single leaves, stem at the bottom, alpha from the scans."""
    atlas = Image.new("RGBA", (LEAF_CELL * 4, LEAF_CELL * 2), (0, 0, 0, 0))
    for i, (model, x0, y0, x1, y1, turns) in enumerate(LEAF_CELLS):
        tex = os.path.join(MODEL_DIR, model, "textures")
        rgb = Image.open(os.path.join(tex, f"{model}_diff_1k.jpg")).convert("RGB")
        alpha = Image.open(os.path.join(tex, f"{model}_alpha_1k.jpg")).convert("L")
        k = rgb.size[0] / 1024.0
        box = tuple(int(v * k) for v in (x0, y0, x1, y1))
        leaf = rgb.crop(box)
        leaf.putalpha(alpha.crop(box))
        for _ in range(turns):
            leaf = leaf.transpose(Image.ROTATE_270)
        leaf.thumbnail((LEAF_CELL - 4, LEAF_CELL - 4), Image.LANCZOS)
        cx = (i % 4) * LEAF_CELL + (LEAF_CELL - leaf.size[0]) // 2
        cy = (i // 4) * LEAF_CELL + (LEAF_CELL - 2 - leaf.size[1])
        atlas.paste(leaf, (cx, cy))
    out = os.path.join(TEX_DIR, "leaf_atlas", "leaf_atlas.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    atlas.save(out, optimize=True)
    print("leaf atlas")


def write_import_stubs() -> None:
    """Tell Godot how to import each image before it first sees it: compressed
    for the GPU with mipmaps, and normal maps stored as two channels. Godot
    fills in the rest of each .import file on its first import."""
    for base in (TEX_DIR, MODEL_DIR):
        for folder, _dirs, names in os.walk(base):
            for n in names:
                if not n.lower().endswith((".jpg", ".png")):
                    continue
                stub = os.path.join(folder, n + ".import")
                if os.path.exists(stub):
                    continue
                normal = 1 if "_nor_" in n else 2
                with open(stub, "w") as f:
                    f.write(
                        '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n'
                        "compress/mode=2\ncompress/high_quality=false\n"
                        f"compress/normal_map={normal}\nmipmaps/generate=true\n"
                        "detect_3d/compress_to=0\n"
                    )


def write_credits() -> None:
    lines = [
        "# Asset credits",
        "",
        "Every texture and model in `assets/textures` and `assets/models` is from",
        "[Poly Haven](https://polyhaven.com), released under CC0 (public domain).",
        "They are photo scans or artist-made models. Nothing here came out of an",
        "image or mesh generator. `tools/fetch_assets.py` downloads the exact set.",
        "",
        "`assets/textures/street` (the street's foliage atlas, birch bark and the clinic's",
        "sign) is made by the scripts in `tools/models`: Blender renders and painted noise,",
        "using only the Poly Haven scans below and the Inter typeface (SIL OFL, ships with Blender).",
        "",
        "| Asset | Kind | Authors |",
        "| --- | --- | --- |",
    ]
    for kind, names, query in (("texture", {**TEXTURES, **HERO_TEXTURES}, "textures"), ("model", MODELS, "models")):
        info = json.loads(get(f"{API}/assets?t={query}"))
        for name in sorted(names, key=str.lower):
            authors = ", ".join(sorted(info.get(name, {}).get("authors", {}).keys()))
            lines.append(f"| [{name}](https://polyhaven.com/a/{name}) | {kind} | {authors} |")
    with open(os.path.join(ROOT, "assets", "CREDITS.md"), "w") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    force = "--force" in sys.argv
    if "--scans" in sys.argv:
        return fetch_scans(sys.argv[sys.argv.index("--scans") + 1])
    for name, (size, maps) in TEXTURES.items():
        fetch_texture(name, size, maps, force)
    for name, maps in HERO_TEXTURES.items():
        fetch_hero_texture(name, maps, force)
    for name, size in MODELS.items():
        fetch_model(name, size, force)
    build_leaf_atlas()
    write_import_stubs()
    write_credits()
    print("done")


if __name__ == "__main__":
    main()
