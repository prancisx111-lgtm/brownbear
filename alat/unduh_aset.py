"""Unduh aset CC0 dari Poly Haven dan dua huruf OFL ke folder kerja."""

import json, urllib.request, os, sys, concurrent.futures as cf
from jalur import KERJA

os.makedirs(KERJA, exist_ok=True)
os.chdir(KERJA)
H = {"User-Agent": "brownbear-game/0.1"}


def j(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=30))


def get(u, p):
    if os.path.exists(p) and os.path.getsize(p) > 0:
        return
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    d = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=120).read()
    open(p, "wb").write(d)


jobs = [
    (f"https://raw.githubusercontent.com/google/fonts/main/ofl/{a}/{b}.ttf", b + ".ttf")
    for a, b in (("federo", "Federo-Regular"), ("tangerine", "Tangerine-Bold"))
]
for h in ["belfast_sunset_puresky", "citrus_orchard_road_puresky", "industrial_sunset_02_puresky"]:
    f = j("https://api.polyhaven.com/files/" + h)
    jobs.append((f["hdri"]["4k"]["hdr"]["url"], f"hdri/{h}_4k.hdr"))
models = [
    "street_lamp_01",
    "street_lamp_02",
    "horse_statue_01",
    "tea_set_01",
    "wine_bottles_01",
    "potted_plant_01",
    "potted_plant_02",
    "brass_candleholders",
    "standing_chalkboard_01",
    "Chandelier_01",
    "vintage_oil_lamp",
    "planter_box_02",
    "antique_ceramic_vase_01",
    "shrub_sorrel_01",
]
for m in models:
    f = j("https://api.polyhaven.com/files/" + m)["gltf"]["1k"]["gltf"]
    jobs.append((f["url"], f"models/{m}/{m}.gltf"))
    for k, v in f["include"].items():
        jobs.append((v["url"], f"models/{m}/{k}"))
tex = [
    "patterned_cobblestone",
    "marble_01",
    "beige_wall_001",
    "white_plaster_02",
    "plastered_wall_04",
    "grey_roof_01",
    "white_sandstone_blocks_02",
    "cobblestone_pavement",
]
for t in tex:
    f = j("https://api.polyhaven.com/files/" + t)
    r = "2k"
    for k in f:
        if k in ("Diffuse", "nor_gl", "Rough", "AO", "Displacement") and r in f[k] and "jpg" in f[k][r]:
            jobs.append((f[k][r]["jpg"]["url"], f"tex/{t}_{k}.jpg"))
with cf.ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda a: get(*a), jobs))
print(len(jobs))
