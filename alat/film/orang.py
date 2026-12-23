"""Empat orang film pembuka: tubuh, wajah, kulit, mata, dan rambut dari aset CC0 MakeHuman (lewat MPFB)."""

import glob
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy
from jalur import KERJA

MH = os.environ.get("MH", KERJA + "mh/")
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.user_default.mpfb.services.locationservice import LocationService  # noqa: E402
from bl_ext.user_default.mpfb.services.targetservice import TargetService  # noqa: E402

TARGET = LocationService.get_mpfb_data("targets") + "/"
WANITA = {"cupsize": 0.55, "firmness": 0.8}
# wajah dan tubuh; angka = kuat perubahan bentuk
ORANG = {
    "pria1": dict(
        makro=dict(gender=1.0, age=0.6, muscle=0.6, weight=0.47, proportions=0.85, height=0.62),
        kulit="middleage_caucasian_male",
        rambut="short02",
        alis="eyebrow009",
        mata="brown",
        ubah={"head/head-rectangular": 0.5, "chin/chin-prominent-incr": 0.35, "chin/chin-width-incr": 0.3}
        | {"nose/nose-hump-incr": 0.35, "nose/nose-scale-vert-incr": 0.2, "cheek/?-cheek-bones-incr": 0.5}
        | {"cheek/?-cheek-volume-decr": 0.45, "torso/torso-vshape-incr": 0.4, "torso/measure-shoulder-dist-incr": 0.25}
        | {"mouth/mouth-angles-up": 0.65},
    ),
    "pria2": dict(
        makro=dict(gender=1.0, age=0.5, muscle=0.62, weight=0.56, proportions=0.7, height=0.52),
        kulit="young_caucasian_male",
        rambut="short04",
        alis="eyebrow002",
        mata="green",
        ubah={"head/head-square": 0.4, "chin/chin-width-incr": 0.4, "nose/nose-scale-horiz-incr": 0.2}
        | {"cheek/?-cheek-bones-incr": 0.2, "torso/torso-vshape-incr": 0.3, "mouth/mouth-angles-up": 0.4},
    ),
    "wanita1": dict(
        makro=dict(gender=0.0, age=0.48, muscle=0.45, weight=0.42, proportions=0.95, height=0.6, **WANITA),
        kulit="young_caucasian_female2",
        rambut="rehmanpolanski_hair_bun_brown",
        alis="eyebrow001",
        mata="brown",
        ubah={"head/head-oval": 0.6, "cheek/?-cheek-bones-incr": 0.6, "mouth/mouth-lowerlip-volume-incr": 0.35}
        | {"mouth/mouth-upperlip-volume-incr": 0.3, "torso/measure-waist-circ-decr": 0.75, "nose/nose-width2-decr": 0.3}
        | {
            "nose/nose-point-up": 0.2,
            "eyebrows/eyebrows-angle-up": 0.45,
            "mouth/mouth-angles-up": 0.35,
            "eyes/?-eye-scale-incr": 0.35,
            "chin/chin-width-decr": 0.3,
        },
    ),
    "wanita2": dict(
        makro=dict(gender=0.0, age=0.46, muscle=0.45, weight=0.44, proportions=0.9, height=0.5, **WANITA),
        kulit="young_caucasian_female",
        rambut="rehmanpolanski_hair_bun_brown",
        alis="eyebrow008",
        mata="blue",
        ubah={"head/head-oval": 0.3, "head/head-diamond": 0.3, "mouth/mouth-lowerlip-volume-incr": 0.3}
        | {
            "torso/measure-waist-circ-decr": 0.7,
            "nose/nose-curve-concave": 0.25,
            "eyebrows/eyebrows-angle-up": 0.5,
            "mouth/mouth-angles-up": 0.4,
            "eyes/?-eye-scale-incr": 0.3,
            "chin/chin-width-decr": 0.25,
        },
    ),
}


def aset(jenis, nama, akhir):
    r = glob.glob(f"{MH}aset/{jenis}/{nama}/*{akhir}")
    if not r:
        raise SystemExit(f"aset tidak ada: {jenis}/{nama}")
    return r[0]


def tubuh(nama, rangka="game_engine"):
    """Kembalikan (tubuh, rangka, daftar tambahan)."""
    o = ORANG[nama]
    makro = TargetService.get_default_macro_info_dict()
    makro.update(o["makro"])
    makro["race"] = {"asian": 0.05, "caucasian": 0.95, "african": 0.0}
    b = HumanService.create_human(macro_detail_dict=makro)
    b.name = nama
    for k, v in o["ubah"].items():
        for s in "lr" if "?" in k else "x":
            f = TARGET + k.replace("?", s) + ".target.gz"
            if not os.path.exists(f):
                raise SystemExit("bentuk tidak ada: " + f)
            TargetService.load_target(b, f, weight=v)
    r = HumanService.add_builtin_rig(b, rangka)
    HumanService.set_character_skin(aset("skins", o["kulit"], ".mhmat"), b, skin_type="ENHANCED_SSS")
    T = {}
    pilih = [
        ("eyes", "high-poly", "Eyes"),
        ("eyebrows", o["alis"], "Eyebrows"),
        ("eyelashes", "eyelashes02", "Eyelashes"),
    ]
    for jenis, n, tipe in [*pilih, ("hair", o["rambut"], "Hair")]:
        T[jenis] = HumanService.add_mhclo_asset(aset(jenis, n, ".mhclo"), b, asset_type=tipe, subdiv_levels=0)
    return b, r, T


def data(b, r, T):
    """Tubuh jadi larik numpy: titik diam (bentuk sudah diterapkan), sisi, kelompok, bobot, tulang."""
    import numpy as np

    dg = bpy.context.evaluated_depsgraph_get()
    D = {"tulang": [x.name for x in r.data.bones]}
    ix = {n: i for i, n in enumerate(D["tulang"])}
    D["M"] = np.array([x.matrix_local for x in r.data.bones])
    D["ekor"] = np.array([x.tail_local for x in r.data.bones])
    D["induk"] = np.array([ix[x.parent.name] if x.parent else -1 for x in r.data.bones])

    def satu(o):
        mask = [m for m in o.modifiers if m.show_viewport]
        for m in mask:
            m.show_viewport = False
        dg.update()
        e = o.evaluated_get(dg).to_mesh()
        V = np.empty(len(e.vertices) * 3, "f4")
        e.vertices.foreach_get("co", V)
        for m in mask:
            m.show_viewport = True
        W = np.zeros((len(o.data.vertices), len(ix)), "f4")
        G = {}
        nama = [g.name for g in o.vertex_groups]
        for v in o.data.vertices:
            for g in v.groups:
                n = nama[g.group]
                if n in ix:
                    W[v.index, ix[n]] = g.weight
                else:
                    G.setdefault(n, []).append(v.index)
        W /= np.maximum(W.sum(1), 1e-6)[:, None]
        F = np.array(
            [tuple(p.vertices) if len(p.vertices) == 4 else (*p.vertices, p.vertices[-1]) for p in o.data.polygons],
            "i4",
        )
        M = np.array(o.matrix_world)
        return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], F, W, G

    D["badan"] = satu(b)
    for k, o in T.items():
        D[k] = satu(o)
    return D
