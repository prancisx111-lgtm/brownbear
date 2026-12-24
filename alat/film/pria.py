"""Pria bertopi tinggi, dibangun dari pustaka MPFB: tubuh, kulit berpori, 52 gerak wajah ARKit, rambut helai."""

import glob
import os
import shutil
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy
from jalur import KERJA

MH = os.environ.get("MH", KERJA + "mh/")
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.faceservice import FaceService
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

TARGET = LocationService.get_mpfb_data("targets") + "/"
MAKRO = dict(gender=1.0, age=0.6, muscle=0.62, weight=0.46, proportions=0.9, height=0.62)
KULIT = "middleage_caucasian_male"
UBAH = {
    "head/head-oval": 0.45,
    "head/head-scale-horiz-decr": 0.55,
    "head/head-back-scale-depth-incr": 0.15,
    "forehead/forehead-scale-vert-decr": 0.15,
    "forehead/forehead-temple-decr": 0.2,
    "chin/chin-prominent-incr": 0.35,
    "chin/chin-height-incr": 0.15,
    "chin/chin-width-decr": 0.15,
    "chin/chin-bones-incr": 0.3,
    "nose/nose-hump-incr": 0.25,
    "nose/nose-scale-vert-incr": 0.15,
    "nose/nose-scale-depth-incr": 0.25,
    "nose/nose-width2-decr": 0.4,
    "nose/nose-point-width-decr": 0.35,
    "nose/nose-nostrils-width-decr": 0.35,
    "cheek/?-cheek-bones-incr": 0.6,
    "cheek/?-cheek-volume-decr": 0.55,
    "eyes/?-eye-bag-decr": 0.4,
    "eyes/?-eye-scale-incr": 0.3,
    "eyes/?-eye-push2-in": 0.25,
    "eyes/?-eye-trans-in": 0.15,
    "mouth/mouth-scale-horiz-decr": 0.2,
    "mouth/mouth-upperlip-volume-incr": 0.2,
    "neck/neck-scale-horiz-decr": 0.3,
    "torso/torso-vshape-incr": 0.35,
    "torso/measure-shoulder-dist-incr": 0.2,
}
WARNA_MATA = {"IrisMajorColor": (0.16, 0.075, 0.028, 1), "IrisMinorColor": (0.05, 0.02, 0.008, 1)}
WARNA_MATA |= {"IrisSection4Color": (0.012, 0.006, 0.004, 1), "EyeWhiteColor": (0.80, 0.74, 0.70, 1), "PupilSize": 0.26}


def pasang_paket():
    """Paket fungsi MPFB (rambut helai dan gerak wajah) masuk ke folder pengguna MPFB."""
    d = LocationService.get_user_data()
    for asal, tuju in (
        (MH + "fungsi/hr/hair/haireditor", "hair/haireditor"),
        (MH + "fungsi/fu/targets/faceunits", "targets/faceunits"),
        (MH + "fungsi/fu/packs", "packs"),
        (MH + "fungsi/hr/packs", "packs"),
    ):
        shutil.copytree(asal, os.path.join(d, tuju), dirs_exist_ok=True)


def aset(jenis, nama, akhir):
    r = glob.glob(f"{MH}aset/{jenis}/{nama}/*{akhir}")
    if not r:
        raise SystemExit(f"aset tidak ada: {jenis}/{nama}")
    return r[0]


def tubuh(rangka="default"):
    pasang_paket()
    makro = TargetService.get_default_macro_info_dict()
    makro.update(MAKRO)
    makro["race"] = {"asian": 0.03, "caucasian": 0.97, "african": 0.0}
    b = HumanService.create_human(macro_detail_dict=makro)
    b.name = "pria"
    for k, v in UBAH.items():
        for s in "lr" if "?" in k else "x":
            f = TARGET + k.replace("?", s) + ".target.gz"
            if not os.path.exists(f):
                raise SystemExit("bentuk tidak ada: " + f)
            TargetService.load_target(b, f, weight=v)
    r = HumanService.add_builtin_rig(b, rangka)
    HumanService.set_character_skin(aset("skins", KULIT, ".mhmat"), b, skin_type="ENHANCED_SSS")
    mata = HumanService.add_mhclo_asset(
        aset("eyes", "high-poly", ".mhclo"), b, asset_type="Eyes", subdiv_levels=1, material_type="PROCEDURAL_EYES"
    )
    for n in mata.active_material.node_tree.nodes:
        for i in getattr(n, "inputs", []):
            if n.type == "GROUP" and i.name in WARNA_MATA:
                i.default_value = WARNA_MATA[i.name]
    return b, r, mata


def rambut(b, nama, warna=None, **atur):
    """Rambut helai dari pustaka 'hair editor' MPFB. atur = nama pengatur di hairproperties.py."""
    from bl_ext.user_default.mpfb.services.modifierservice import ModifierService
    from bl_ext.user_default.mpfb.ui.haireditorpanel.hairproperties import (
        DYNAMIC_HAIR_PROPS_DEFINITIONS as D,
    )

    bpy.context.view_layer.objects.active = b
    b.select_set(True)
    bpy.ops.mpfb.apply_hair_operator(hair_asset=nama)
    o = bpy.data.objects[nama]
    for k, v in atur.items():
        ModifierService.set_node_group_input(o.modifiers[D[k][0]], D[k][1], v)
    if warna:
        for n in o.active_material.node_tree.nodes:
            if n.type == "GROUP":
                for i in n.inputs:
                    if i.name in warna:
                        i.default_value = warna[i.name]
    return o


NODE_RAMBUT = "datafiles/assets/geometry_nodes/procedural_hair_node_assets.blend"


def node_rambut(nama):
    """Node rambut resmi yang ikut Blender."""
    if nama + " B" not in bpy.data.node_groups:
        f = os.path.join(bpy.utils.resource_path("LOCAL"), NODE_RAMBUT)
        with bpy.data.libraries.load(f) as (_, tuju):
            tuju.node_groups = [nama]
        tuju.node_groups[0].name = nama + " B"
    return bpy.data.node_groups[nama + " B"]


def secuil(b, akar, jauh):
    """Salinan kulit di sekitar akar saja, supaya sebaran rambut tidak menghitung seluruh tubuh."""
    import numpy as np
    from mathutils.kdtree import KDTree

    kd = KDTree(len(akar))
    for i, p in enumerate(akar):
        kd.insert(p, i)
    kd.balance()
    me = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    t = bpy.data.objects.new("secuil", me)
    bpy.context.scene.collection.objects.link(t)
    buang = np.array([kd.find(f.center)[2] > jauh for f in me.polygons])
    me.polygons.foreach_set("select", buang)
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if buang[f.index]], context="FACES")
    bm.to_mesh(me)
    bm.free()
    return t


def lepas(o):
    """Pindahkan helai ke bentuk wajah sekarang untuk seterusnya."""
    import numpy as np

    m = o.modifiers["Surface Deform"]
    o["tempel"] = m.node_group.name
    lain = [k for k in o.modifiers if k != m and k.show_viewport]
    for k in lain:
        k.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    p = np.empty(len(o.data.points) * 3, "f4")
    o.evaluated_get(dg).data.attributes["position"].data.foreach_get("vector", p)
    for k in lain:
        k.show_viewport = True
    o.modifiers.remove(m)
    o.data.attributes["position"].data.foreach_set("vector", p)
    o.data.update_tag()


def tempel(b, semua):
    """Bentuk wajah dijadikan dasar, lalu semua rambut ikut kulit saat wajah bergerak."""
    TargetService.bake_targets(b)
    b.add_rest_position_attribute = True
    FaceService.load_targets(b, load_microsoft_visemes=False, load_arkit_faceunits=True)
    for o in semua:
        o.data.surface, o.data.surface_uv_map = b, b.data.uv_layers.active.name
        m = o.modifiers.new("Surface Deform", "NODES")
        m.node_group = bpy.data.node_groups[o["tempel"]]
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)


def rapatkan(o, b, rapat, jauh, benih=1):
    """Sebar akar rambut merata di kulit; helai pustaka jadi panduan arah dan panjang."""
    for m in [m for m in o.modifiers if m.name.startswith(("GeometryNodes", "Duplicate", "lashes"))]:
        o.modifiers.remove(m)
    lepas(o)
    d = o.data
    kulit = secuil(b, [d.points[c.first_point_index].position.copy() for c in d.curves], jauh + 0.02)
    m = o.modifiers.new("sebar", "NODES")
    m.node_group = node_rambut("Interpolate Hair Curves")
    m["Input_2"] = kulit
    m["Input_18_use_attribute"], m["Input_18_attribute_name"] = True, b.data.uv_layers.active.name
    m["Input_24"], m["Input_26"], m["Input_10"] = False, False, 5
    m["Input_28"], m["Input_15"], m["Input_16"] = jauh, float(rapat), benih
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(kulit)
    print("rambut", o.name, len(o.data.curves), "helai")


ACUAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "acuan") + "/"
# kamera saat wajah dipotret (lihat potret_muka): titik bidik, sudut, berkas, cermin
KAMERA_MUKA = [((0, -0.12, 1.76), 0, "muka_depan", 1), ((0, -0.06, 1.76), 52, "muka_samping", 1)]
KAMERA_MUKA += [((0, -0.06, 1.76), 52, "muka_samping", -1)]


def lekat_foto(b):
    """Foto kulit dari tiga kamera ditempel ke wajah: koordinat dan bobot tiap kamera disimpan di titik."""
    import math

    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    lain = [m for m in b.modifiers if m.show_viewport]
    for m in lain:
        m.show_viewport = False
    h = b.modifiers.new("ukur", "SUBSURF")
    h.levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    e = b.evaluated_get(dg).to_mesh()
    n = len(b.data.vertices)
    P = np.empty(len(e.vertices) * 3, "f4")
    N = P.copy()
    e.vertices.foreach_get("co", P)
    e.vertices.foreach_get("normal", N)
    P, N = P.reshape(-1, 3)[:n], N.reshape(-1, 3)[:n]
    tubuh_saja = {v.index for v in b.data.vertices for g in v.groups if b.vertex_groups[g.group].name == "body"}
    pohon = BVHTree.FromPolygons(
        [v.co[:] for v in e.vertices],
        [p.vertices[:] for p in e.polygons if all(v < n and v in tubuh_saja for v in p.vertices[:1])],
    )
    b.modifiers.remove(h)
    for m in lain:
        m.show_viewport = True
    bobot = []
    ed = np.empty(len(b.data.edges) * 2, "i4")
    b.data.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    for i, (t, sudut, _, cermin) in enumerate(KAMERA_MUKA):
        a = math.radians(sudut - 90)
        K = np.array([t[0] + math.cos(a) * 2, t[1] + math.sin(a) * 2, t[2]])
        S = np.array([cermin, 1, 1])
        p, nn = P * S, N * S
        z = np.array([-math.cos(a), -math.sin(a), 0])
        x = np.array([-math.sin(a), math.cos(a), 0])
        d = p - K
        w = d @ z
        uv = np.stack([0.5 + d @ x / w * 250 / 36, 0.5 + d[:, 2] / w * 250 / 36], 1)
        arah = -d / np.linalg.norm(d, axis=1, keepdims=True)
        hadap = (nn * arah).sum(1)
        g = np.clip((hadap - 0.25) / 0.5, 0, 1)
        g = g * g * (3 - 2 * g)
        tutup = np.zeros(n)
        for j in np.nonzero((g > 0) & (P[:, 2] > 1.5))[0]:
            asal = Vector(P[j] + N[j] * 0.003)
            if pohon.ray_cast(asal, Vector(arah[j] * S), 1.0)[0]:
                tutup[j] = 1
        # tetangga titik yang terhalang ikut dilepas, supaya gambar telinga tidak tercetak di leher
        rata = np.zeros(n)
        np.add.at(rata, ed[:, 0], tutup[ed[:, 1]])
        np.add.at(rata, ed[:, 1], tutup[ed[:, 0]])
        g = np.where(tutup + rata > 0, 0, g)
        if i == 0:
            g *= np.clip((0.072 - np.abs(P[:, 0])) / 0.01, 0, 1)
        g *= ((uv > 0.03) & (uv < 0.97)).all(1) * np.clip((P[:, 2] - 1.57) / 0.05, 0, 1)
        bobot.append(g**1.5 * (1.6 if i == 0 else 1.0))
        k = b.data.attributes.new(f"foto{i}", "FLOAT2", "POINT")
        k.data.foreach_set("vector", uv.astype("f4").ravel())
    # haluskan bobot lewat tetangga supaya sambungan tidak terlihat
    W = np.stack(bobot, 1)
    der = np.bincount(ed.ravel(), minlength=n)[:, None]
    for _ in range(3):
        T = np.zeros_like(W)
        np.add.at(T, ed[:, 0], W[ed[:, 1]])
        np.add.at(T, ed[:, 1], W[ed[:, 0]])
        W = np.where(W > 0, W * 0.5 + 0.5 * T / np.maximum(der, 1), W)
    jumlah = W.sum(1, keepdims=True)
    W = np.where(jumlah > 1e-4, W / np.maximum(jumlah, 0.35), 0)
    k = b.data.attributes.new("foto_bobot", "FLOAT_COLOR", "POINT")
    k.data.foreach_set("color", np.concatenate([W, np.ones((n, 1))], 1).astype("f4").ravel())


def kulit(b):
    """Bahan kulit: foto wajah di depan, foto tubuh di tempat lain, cahaya menembus kulit, pori dari foto."""
    lekat_foto(b)
    m = bpy.data.materials.new("kulit")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N["Principled BSDF"]

    def baru(t, **a):
        x = N.new(t)
        for k, v in a.items():
            setattr(x, k, v)
        return x

    def gambar(f, uv, data=False):
        g = baru("ShaderNodeTexImage", extension="EXTEND", interpolation="Cubic")
        g.image = bpy.data.images.load(f, check_existing=True)
        if data:
            g.image.colorspace_settings.name = "Non-Color"
        if uv:
            a = baru("ShaderNodeAttribute", attribute_name=uv)
            L.new(a.outputs["Vector"], g.inputs["Vector"])
        return g.outputs["Color"]

    def kali(c, f, warna=True):
        x = baru("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", clamp_result=False)
        x.inputs["Factor"].default_value = 1
        L.new(c, x.inputs["A"])
        L.new(f, x.inputs["B"])
        return x.outputs["Result"]

    def tambah(a, c):
        x = baru("ShaderNodeMix", data_type="RGBA", blend_type="ADD", clamp_result=False)
        x.inputs["Factor"].default_value = 1
        L.new(a, x.inputs["A"])
        L.new(c, x.inputs["B"])
        return x.outputs["Result"]

    w = baru("ShaderNodeAttribute", attribute_name="foto_bobot")
    pisah = baru("ShaderNodeSeparateColor")
    L.new(w.outputs["Color"], pisah.inputs["Color"])
    warna = pori = None
    for i, (_, _, f, _) in enumerate(KAMERA_MUKA):
        c = kali(gambar(ACUAN + f + ".png", f"foto{i}"), pisah.outputs[i])
        q = kali(gambar(ACUAN + f + "_pori.png", f"foto{i}", True), pisah.outputs[i])
        warna, pori = (tambah(warna, c), tambah(pori, q)) if warna else (c, q)
    j = baru("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    j.inputs[1].default_value = (1, 1, 1)
    L.new(w.outputs["Vector"], j.inputs[0])
    sisa = baru("ShaderNodeMath", operation="SUBTRACT", use_clamp=True)
    sisa.inputs[0].default_value = 1
    L.new(j.outputs["Value"], sisa.inputs[1])
    badan = baru("ShaderNodeHueSaturation")
    badan.inputs["Saturation"].default_value = 1.12
    badan.inputs["Value"].default_value = 0.86
    L.new(gambar(aset("skins", KULIT, "_diffuse.png"), None), badan.inputs["Color"])
    warna = tambah(warna, kali(badan.outputs["Color"], sisa.outputs[0]))
    L.new(warna, p.inputs["Base Color"])
    p.inputs["Subsurface Weight"].default_value = 0.22
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.32, 0.18)
    p.inputs["Subsurface Scale"].default_value = 0.0045
    p.inputs["Specular IOR Level"].default_value = 0.42
    # minyak kulit: licin tidak rata
    co = baru("ShaderNodeTexCoord")
    t = baru("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = 38, 5
    L.new(co.outputs["Object"], t.inputs["Vector"])
    r = baru("ShaderNodeMapRange")
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 0.36, 0.56
    L.new(t.outputs["Fac"], r.inputs["Value"])
    L.new(r.outputs["Result"], p.inputs["Roughness"])
    p.inputs["Coat Weight"].default_value = 0.06
    p.inputs["Coat Roughness"].default_value = 0.25
    # pori: dari foto di wajah, dari pola sel di bagian lain
    v = baru("ShaderNodeTexVoronoi", feature="F1")
    v.inputs["Scale"].default_value = 900
    L.new(co.outputs["Object"], v.inputs["Vector"])
    b1 = baru("ShaderNodeBump")
    b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = 0.10, 0.0004
    L.new(v.outputs["Distance"], b1.inputs["Height"])
    b2 = baru("ShaderNodeBump")
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.38, 0.0010
    L.new(pori, b2.inputs["Height"])
    L.new(b1.outputs["Normal"], b2.inputs["Normal"])
    L.new(b2.outputs["Normal"], p.inputs["Normal"])
    b.data.materials.clear()
    b.data.materials.append(m)
    return m


RAMBUT = [
    ("basic_short_hair", 900000, 0.016, dict(density=1.0, thickness=0.0001, frizz=0.03)),
    ("wild_beard", 900000, 0.007, dict(density=1.0, length=0.30, thickness=0.00008, frizz=0.05, noise=0.5)),
    ("wild_eyebrow", 1100000, 0.0022, dict(density=1.0, length=0.42, thickness=0.00007, frizz=0.0)),
    ("wild_moustache", 3500000, 0.0045, dict(density=1.0, length=1.0, thickness=0.00008, frizz=0.0)),
]
WARNA_RAMBUT = {"Color 1": (0.040, 0.022, 0.012, 1), "Color 2": (0.012, 0.007, 0.004, 1)}


def kumis(o):
    """Kumis melintir: helai mengikuti satu garis lengkung ke samping lalu naik di ujung."""
    import numpy as np

    d = o.data
    P = np.empty(len(d.points) * 3, "f4")
    d.points.foreach_get("position", P)
    P = P.reshape(-1, 3)
    awal = np.array([c.first_point_index for c in d.curves])
    jml = np.array([c.points_length for c in d.curves])
    akar = P[awal]
    y0, z0 = akar[:, 1].min(), np.median(akar[:, 2])
    print("akar kumis", akar.min(0).round(4), akar.max(0).round(4), "tengah z", z0.round(4))
    # garis tengah sisi kanan: x, y dari titik terdepan, z dari tengah akar
    G = np.array(
        [(0.002, -0.0030, 0.001), (0.010, -0.0035, -0.0015), (0.019, 0.0005, -0.0050), (0.028, 0.0065, -0.0062)]
        + [(0.0345, 0.0120, -0.0035), (0.0390, 0.0150, 0.0020), (0.0400, 0.0160, 0.0080), (0.0375, 0.0155, 0.0115)]
    )
    pj = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]
    pj /= pj[-1]
    acak = np.random.default_rng(3)
    for a, n, k in zip(awal, jml, akar):
        sisi = 1 if k[0] >= 0 else -1
        u0 = np.interp(abs(k[0]), G[:4, 0], pj[:4])
        u1 = min(1.0, u0 + 0.22 + 0.62 * acak.random() ** 0.8)
        t = np.linspace(0, 1, n)
        u = u0 + (u1 - u0) * t
        # halus lewat titik-titik garis
        ps = np.stack([np.interp(np.clip(u + e, 0, 1), pj, G[:, j]) for e in (-0.05, 0, 0.05) for j in range(3)], 1)
        C = ps.reshape(n, 3, 3).mean(1) * [sisi, 1, 1] + [0, y0, z0]
        geser = k - C[0]
        rapat = (1 - np.clip(t * 1.5, 0, 1)) ** 1.5
        tebal = 0.0032 * np.clip((1 - u) / 0.75, 0.04, 1) ** 0.8
        v = acak.normal(size=3) * [0.35, 0.8, 1.0]
        v /= max(1.0, np.linalg.norm(v))
        angkat = np.sin(np.clip(t * 1.6, 0, 1) * np.pi / 2) * 0.0016
        P[a : a + n] = (
            C + geser * rapat[:, None] + (v * tebal[:, None]) * (1 - rapat)[:, None] - [0, 1, 0] * angkat[:, None]
        )
    d.points.foreach_set("position", P.ravel())
    d.update_tag()


def lengkap(topi=None):
    """Tubuh, rambut, janggut, kumis, bulu mata, dan kulit sekaligus. topi = (letak, lebar, dalam)."""
    b, r, m = tubuh()
    bpy.ops.object.select_all(action="DESELECT")
    b.select_set(True)
    bpy.context.view_layer.objects.active = b
    bpy.ops.mpfb.setup_hair_operator()
    semua = []
    for nama, rapat, jauh, atur in RAMBUT:
        o = rambut(b, nama, WARNA_RAMBUT, **atur)
        rapatkan(o, b, rapat, jauh)
        if nama == "wild_moustache":
            kumis(o)
        if topi and nama == "basic_short_hair":
            from topi import rapikan

            rapikan(o, *topi)
        semua.append(o)
    for nama in ("basic_lashes_upper", "basic_lashes_lower"):
        o = rambut(b, nama, WARNA_RAMBUT)
        lepas(o)
        semua.append(o)
    tempel(b, semua)
    kulit(b)
    h = b.modifiers.new("halus", "SUBSURF")
    h.levels, h.render_levels = 0, 1
    return b, r, m
