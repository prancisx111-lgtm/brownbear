"""Pakaian hasil pas.py dipasang ke rangka di Blender, lengkap dengan bahan."""

import os

import bpy
import numpy as np


def pasang(f, rangka, nama):
    """Jala pakaian pada pose dasar, bobot tulang, dan semua atribut titik dari berkas .npz."""
    d = np.load(f)
    V, F, W, B = d["P"], d["F"], d["W"], d["B"]
    me = bpy.data.meshes.new(nama)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel().astype("i4"))
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True)
    o = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(o)
    for k in d.files:
        if k.startswith("a_"):
            v = d[k].astype("f4")
            jenis, isi = {1: ("FLOAT", "value"), 2: ("FLOAT2", "vector"), 3: ("FLOAT_VECTOR", "vector")}[
                1 if v.ndim == 1 else v.shape[1]
            ]
            me.attributes.new(k[2:], jenis, "POINT").data.foreach_set(isi, v.ravel())
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for i, b in enumerate(B):
        me.attributes.new(str(b), "FLOAT", "POINT").data.foreach_set("value", W[:, i])
        me.attributes.active = me.attributes[str(b)]
        bpy.ops.geometry.attribute_convert(mode="VERTEX_GROUP")
    m = o.modifiers.new("rangka", "ARMATURE")
    m.object = rangka
    return o


class Simpul:
    """Pembantu kecil untuk merangkai simpul bahan."""

    def __init__(self, nama):
        self.m = bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.N, self.L = self.m.node_tree.nodes, self.m.node_tree.links
        self.p = self.N["Principled BSDF"]

    def masuk(self, i, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, i)
        elif v is not None:
            i.default_value = v

    def baru(self, jenis, masukan=None, **atur):
        n = self.N.new("ShaderNode" + jenis)
        for k, v in atur.items():
            setattr(n, k, v)
        for k, v in (masukan or {}).items():
            self.masuk(n.inputs[k], v)
        return n

    def atr(self, nama, jenis="Fac"):
        return self.baru("Attribute", attribute_name=nama).outputs[jenis]

    def campur(self, k, a, b, cara="MIX"):
        n = self.baru("Mix", data_type="RGBA", blend_type=cara, clamp_result=False)
        for i, v in zip((0, 6, 7), (k, a, b)):
            self.masuk(n.inputs[i], v)
        return n.outputs[2]

    def hitung(self, cara, a, b=None, c=None, jepit=False):
        n = self.baru("Math", operation=cara, use_clamp=jepit)
        for i, v in enumerate((a, b, c)):
            self.masuk(n.inputs[i], v)
        return n.outputs[0]

    def rentang(self, v, a, b, c, d):
        n = self.baru("MapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": c, "To Max": d})
        return n.outputs[0]

    def gambar(self, f, vek, data=False, ulang="EXTEND"):
        n = self.baru("TexImage", extension=ulang, interpolation="Cubic")
        n.image = bpy.data.images.load(f, check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        self.masuk(n.inputs["Vector"], vek)
        return n.outputs["Color"]

    def benjol(self, tinggi, kuat, jarak, sebelum=None):
        n = self.baru("Bump", {"Height": tinggi, "Strength": kuat, "Distance": jarak, "Normal": sebelum})
        return n.outputs["Normal"]

    def tenun(self, rapat):
        """Anyaman benang halus: dua arah benang di permukaan, dari letak kain saat difoto."""
        p = self.atr("letak", "Vector")
        a = self.baru("TexWave", {"Vector": p, "Scale": rapat, "Distortion": 0.6, "Detail": 1}, wave_type="BANDS", bands_direction="DIAGONAL")
        b = self.baru("TexWave", {"Vector": p, "Scale": rapat, "Distortion": 0.6, "Detail": 1}, wave_type="BANDS", bands_direction="Z")
        return self.hitung("MULTIPLY", a.outputs["Fac"], b.outputs["Fac"])


def foto_campur(s, foto, dasar):
    """Warna dari foto depan dan belakang; tempat yang tidak terfoto memakai warna dasar."""
    w = dasar
    for sudut, f in foto.items():
        w = s.campur(s.atr(f"w{sudut}"), w, s.gambar(f, s.atr(f"uv{sudut}", "Vector")))
    return w


def bahan_celana(folder):
    s = Simpul("celana")
    foto = {k: os.path.join(folder, f"celana-{k}.png") for k in (180, 0)}
    letak = s.atr("letak", "Vector")
    bintik = s.baru("TexNoise", {"Vector": letak, "Scale": 700, "Detail": 3}).outputs["Fac"]
    wol = s.campur(bintik, (0.022, 0.021, 0.023, 1), (0.062, 0.060, 0.063, 1))
    warna = foto_campur(s, foto, wol)
    kulit = s.atr("kulit")
    warna = s.campur(kulit, warna, s.campur(0.8, warna, (0.008, 0.0075, 0.007, 1)))
    s.masuk(s.p.inputs["Base Color"], warna)
    s.masuk(s.p.inputs["Roughness"], s.rentang(kulit, 0, 1, 0.82, 0.24))
    s.masuk(s.p.inputs["Sheen Weight"], s.rentang(kulit, 0, 1, 0.25, 0))
    s.p.inputs["Sheen Roughness"].default_value = 0.4
    s.masuk(s.p.inputs["Coat Weight"], s.rentang(kulit, 0, 1, 0, 0.5))
    s.p.inputs["Coat Roughness"].default_value = 0.12
    terang = s.baru("RGBToBW", {"Color": warna}).outputs[0]
    n = s.benjol(s.tenun(260), s.rentang(kulit, 0, 1, 0.22, 0), 0.0005)
    n = s.benjol(terang, 0.5, 0.006, n)
    s.masuk(s.p.inputs["Normal"], n)
    return s.m


def bahan_jas(folder):
    """Jas ekor hitam Belle Époque: wol matte dengan kilau satin, motif dari foto depan/belakang."""
    s = Simpul("jas")
    foto = {k: os.path.join(folder, f"jas-{k}.png") for k in (180, 0)}
    letak = s.atr("letak", "Vector")
    warna = foto_campur(s, foto, (0.02, 0.02, 0.022, 1))
    # anyaman halus di atas foto, supaya kain terasa berbenang
    wol = s.tenun(220)
    n = s.benjol(wol, 0.18, 0.0004)
    terang = s.baru("RGBToBW", {"Color": warna}).outputs[0]
    n = s.benjol(terang, 0.10, 0.002, n)
    s.masuk(s.p.inputs["Normal"], n)
    kulit = s.atr("kulit")
    # tepi (kulit tinggi) sedikit lebih gelap sebagai rongga bayangan
    warna = s.campur(kulit, warna, s.campur(0.55, warna, (0.004, 0.004, 0.005, 1)))
    s.masuk(s.p.inputs["Base Color"], warna)
    s.masuk(s.p.inputs["Roughness"], 0.68)
    s.masuk(s.p.inputs["Sheen Weight"], 0.12)
    s.p.inputs["Sheen Roughness"].default_value = 0.35
    s.masuk(s.p.inputs["Sheen Tint"], (0.9, 0.9, 0.95, 1))
    s.masuk(s.p.inputs["Coat Weight"], s.rentang(kulit, 0, 1, 0.10, 0.03))
    s.p.inputs["Coat Roughness"].default_value = 0.18
    return s.m
