"""Rakit empat tokoh jadi tokoh.blend (bentuk, bahan) dan tokoh.npz (bobot rangka, data kain).

Hanya langkah ini yang butuh MPFB dan aset MakeHuman. Hasilnya diunggah sebagai rilis `bahan-film`.
"""

import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy
import busana
import kain
import numpy as np
import orang
from jalur import KERJA

OUT = KERJA + "film/"
os.makedirs(OUT, exist_ok=True)
S = {}


def kecilkan(im, maks):
    if max(im.size) > maks:
        k = maks / max(im.size)
        im.scale(round(im.size[0] * k), round(im.size[1] * k))
    return im


def cari_gambar(m):
    q = [m.node_tree]
    while q:
        t = q.pop()
        for n in t.nodes:
            if n.type == "TEX_IMAGE" and n.image and "iffuse" in (n.name + n.label):
                return n.image
            if n.type == "GROUP":
                q.append(n.node_tree)
    for t in bpy.data.node_groups:
        if t.name.startswith(m.name.split(".")[0]):
            for n in t.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    return n.image
    raise SystemExit("gambar kulit tidak ada: " + m.name)


def kulit(nama, im, bibir=None, kuku=False, wanita=False):
    n = kain.N(nama)
    t = n.t.nodes.new("ShaderNodeTexImage")
    t.image = im
    w = t.outputs[0]
    w = n("HueSaturation", 0.495 if wanita else 0.5, 1.12 if wanita else 1.0, 0.90 if wanita else 0.88, 1.0, w)
    if wanita:  # perona pipi dan bayangan mata
        a = n.t.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "rias"
        p = n.t.nodes.new("ShaderNodeSeparateColor")
        n.t.links.new(a.outputs["Color"], p.inputs[0])
        w = n.campur(n.math("MULTIPLY", p.outputs[0], 0.34), w, (0.62, 0.13, 0.12))
        w = n.campur(n.math("MULTIPLY", p.outputs[1], 0.62), w, (0.085, 0.030, 0.030))
    if bibir:
        w = n.campur(0.62, w, bibir)
    n.set(
        Base_Color=w,
        Roughness=0.34 if bibir else 0.44,
        Specular_IOR_Level=0.42,
        Subsurface_Weight=0.16,
        Subsurface_Radius=(1.0, 0.32, 0.16),
        Subsurface_Scale=0.012,
    )
    b = n.t.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.10, 0.0006
    d = n("TexNoise", n.uv(420, 420), None, 1.0, 2.0)
    n.t.links.new(d, b.inputs["Height"])
    n.set(Normal=b.outputs[0])
    return n.m


def simpan(orang_, nama, V, W, **k):
    q = f"{orang_}|{nama}|"
    S[q + "V"], S[q + "W"] = np.asarray(V, "f4"), np.asarray(W, "f2")
    for a, b in k.items():
        S[q + a] = np.asarray(b)


bpy.ops.wm.read_factory_settings(use_empty=True)
hasil = []
for nama in orang.ORANG:
    b, r, T = orang.tubuh(nama)
    D = orang.data(b, r, T)
    B, X = busana.SEMUA[nama](D)
    wanita = nama.startswith("w")
    for k in ("tulang", "M", "ekor", "induk"):
        S[f"{nama}||{k}"] = np.asarray(D[k])
    S[f"{nama}||ukuran"] = np.array([B.zw, B.zh, B.zb, B.zn, B.zs, B.puncak])
    # tubuh: buang bagian yang tertutup baju
    V, F, W, G = D["badan"]
    ix = B.ix
    ambil = lambda *n: W[:, [ix[q] for q in n]].sum(1)
    tangan = [q for q in ix if q.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")]
    pakai = ambil("head", "neck_01") + ambil(*tangan) > 0.12
    if wanita:
        pakai |= ambil(*[f"{q}_{s}" for q in ("upperarm", "lowerarm", "clavicle") for s in "lr"]) > 0.02
        pakai |= (V[:, 2] > B.zb - 0.05) & (ambil("spine_03", "spine_02") > 0.1)
    pakai[13380:] = False
    im = kecilkan(cari_gambar(b.data.materials[0]), 2048)
    bahan = {
        m.name: kulit(
            f"kulit_{m.name}",
            im,
            ((0.26, 0.012, 0.02) if nama == "wanita1" else (0.34, 0.05, 0.06))
            if wanita and m.name.endswith("lips")
            else None,
            wanita=wanita,
        )
        for m in b.data.materials
        if m.name.split(".")[-1] in ("body", "lips")
    }
    dasar = next(v for k, v in bahan.items() if k.endswith("body"))
    me = b.data
    lu = np.empty(len(me.loops) * 2, "f4")
    me.uv_layers[0].data.foreach_get("uv", lu)
    lu = lu.reshape(-1, 2)
    mi = np.empty(len(me.polygons), "i4")
    me.polygons.foreach_get("material_index", mi)
    ls = np.empty(len(me.polygons), "i4")
    me.polygons.foreach_get("loop_start", ls)
    pf = pakai[F].all(1)
    nm = [m.name for m in me.materials]
    # titik yang dipakai saja; uv per sudut
    u, iv = np.unique(F[pf], return_inverse=True)
    f2 = iv.reshape(-1, 4)
    uvl = np.stack([lu[ls[pf] + np.minimum(k, np.where(F[pf][:, 2] == F[pf][:, 3], 2, 3))] for k in range(4)], 1)
    uv0 = np.zeros((len(u), 2))
    o = kain.benda(f"{nama}|badan", V[u], f2, uv0, dasar, 0, 1)
    tri = f2[:, 2] == f2[:, 3]
    p4 = np.ones((len(f2), 4), bool)
    p4[tri, 3] = False
    o.data.uv_layers[0].data.foreach_set("uv", uvl[p4].astype("f4").ravel())
    o.data.materials.clear()
    for q in nm:
        o.data.materials.append(bahan.get(q, dasar))
    o.data.polygons.foreach_set("material_index", mi[pf])
    if wanita:
        bb = V[G["lips"]].mean(0)
        q = V[u]
        mt = D["eyes"][0]
        g = lambda c, r: np.exp(-(((q - c) / r) ** 2).sum(1))
        R = np.zeros((len(u), 4), "f4")
        for sd in (1, -1):
            R[:, 0] += g(bb + (sd * 0.044, 0.030, 0.034), (0.020, 0.030, 0.014))
            m = mt[mt[:, 0] * sd > 0]
            e = np.array([m[:, 0].mean(), m[:, 1].min(), m[:, 2].mean()])
            R[:, 1] += g(e + (sd * 0.003, 0, 0.009), (0.017, 0.02, 0.0065)) + 0.35 * g(
                e + (sd * 0.004, 0, -0.008), (0.014, 0.02, 0.004)
            )
        a = o.data.color_attributes.new("rias", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", R.clip(0, 1).ravel())
    simpan(nama, "badan", V[u], W[u])
    hasil.append(o)
    for k, x in T.items():
        V2, F2, W2, _ = D[k]
        for m in list(x.modifiers):
            x.modifiers.remove(m)
        x.parent = None
        x.matrix_world.identity()
        if x.data.shape_keys:
            x.shape_key_clear()
        x.data.vertices.foreach_set("co", V2.ravel())
        x.name = f"{nama}|{k}"
        for m in x.data.materials:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    kecilkan(n.image, 1024)
            P = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            if k == "eyes":
                P.inputs["Roughness"].default_value, P.inputs["Coat Weight"].default_value = 0.12, 1.0
                w = orang.ORANG[nama]["mata"]
                t = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
                t.image = bpy.data.images.load(f"{orang.MH}aset/eyes/materials/{w}_eye.png")
            else:
                if k in ("eyebrows", "eyelashes"):
                    L = m.node_tree.links
                    for n in ("Base Color", "Normal"):
                        for l in list(P.inputs[n].links):
                            L.remove(l)
                    P.inputs["Base Color"].default_value = (0.020, 0.011, 0.007, 1)
                P.inputs["Roughness"].default_value = 0.45
                P.inputs["Specular IOR Level"].default_value = 0.35
        x.data.polygons.foreach_set("use_smooth", np.ones(len(x.data.polygons), bool))
        simpan(nama, k, V2, W2)
        hasil.append(x)
    for x in X:
        hasil.append(kain.benda(f"{nama}|{x.nama}", x.V, x.F, x.uv, kain.bahan(x.bahan), x.tebal, x.haluskan))
        k = {}
        if "kain" in x.sifat:
            k = {"jepit": x.jepit, "bentuk": x.sifat["bentuk"]}
            if "kisi" in x.sifat:
                a, w, jp = x.sifat["kisi"]
                k |= {
                    "kV": np.asarray(a, "f4"),
                    "kW": np.asarray(w, "f2"),
                    "jepit": jp,
                    "rc": np.asarray(x.sifat["rc"], "f4"),
                }
        if "goyang" in x.sifat:
            k["goyang"] = np.array([*x.sifat["goyang"][0], x.sifat["goyang"][1]])
        simpan(nama, x.nama, x.V, x.W, **k)
    bpy.data.objects.remove(b)
    bpy.data.objects.remove(r)
    print("##", nama, len(X), "bagian")
for alat, X in (("tongkat", busana.tongkat()), ("payung", busana.payung())):
    for n, v, f, u, bh in X:
        hasil.append(kain.benda(f"{alat}|{n}", v, f, u, kain.bahan(bh), 0, 0))
        S[f"{alat}|{n}|V"] = np.asarray(v, "f4")
np.savez_compressed(OUT + "tokoh.npz", **S)
for im in bpy.data.images:
    if im.users and im.size[0] and im.source == "FILE":
        im.pack()
bpy.data.libraries.write(OUT + "tokoh.blend", set(hasil), fake_user=True, compress=True)
print(
    "##",
    len(hasil),
    "benda",
    os.path.getsize(OUT + "tokoh.blend") >> 20,
    "MB",
    os.path.getsize(OUT + "tokoh.npz") >> 20,
    "MB",
)
