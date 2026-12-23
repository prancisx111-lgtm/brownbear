"""Bahan kain, logam, renda, dan bulu untuk Blender (Cycles)."""

import os

import bpy

TEKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tekstur/")

# warna dasar, kasar, logam, sheen, warna sheen, coat
POLOS = {
    "wol_hitam": ((0.013, 0.012, 0.016), 0.88, 0, 0.16, (0.22, 0.22, 0.28), 0),
    "wol_abu": ((0.10, 0.095, 0.095), 0.85, 0, 0.4, (0.4, 0.38, 0.36), 0),
    "wol_hijau": ((0.014, 0.044, 0.034), 0.82, 0, 0.6, (0.25, 0.45, 0.36), 0),
    "satin_hitam": ((0.014, 0.013, 0.017), 0.42, 0, 0.1, (0.4, 0.4, 0.5), 0),
    "satin_merah": ((0.17, 0.004, 0.012), 0.46, 0, 0.35, (1, 0.35, 0.35), 0),
    "satin_biru": ((0.012, 0.030, 0.11), 0.46, 0, 0.35, (0.4, 0.55, 1), 0),
    "satin_gading": ((0.70, 0.60, 0.46), 0.36, 0, 0.2, (1, 0.95, 0.85), 0.05),
    "kemeja": ((0.78, 0.75, 0.70), 0.65, 0, 0.2, (1, 1, 1), 0),
    "beludru_topi": ((0.016, 0.014, 0.018), 0.42, 0, 0.9, (0.45, 0.42, 0.5), 0.12),
    "beludru_hitam": ((0.012, 0.010, 0.013), 0.8, 0, 1.0, (0.42, 0.36, 0.42), 0),
    "beludru_merah": ((0.085, 0.003, 0.008), 0.85, 0, 0.35, (0.6, 0.08, 0.10), 0),
    "felt_cokelat": ((0.085, 0.045, 0.026), 0.85, 0, 0.7, (0.6, 0.42, 0.3), 0),
    "syal": ((0.13, 0.006, 0.016), 0.88, 0, 0.8, (0.9, 0.35, 0.35), 0),
    "kulit_hitam": ((0.012, 0.011, 0.012), 0.22, 0, 0, (1, 1, 1), 0.6),
    "kulit_cokelat": ((0.075, 0.032, 0.014), 0.28, 0, 0, (1, 1, 1), 0.5),
    "lak_hitam": ((0.010, 0.008, 0.008), 0.16, 0, 0, (1, 1, 1), 0.8),
    "kayu": ((0.10, 0.045, 0.020), 0.35, 0, 0, (1, 1, 1), 0.5),
    "emas": ((0.92, 0.60, 0.24), 0.24, 1, 0, (1, 1, 1), 0),
    "rubi": ((0.42, 0.004, 0.015), 0.05, 0, 0, (1, 1, 1), 1),
    "safir": ((0.01, 0.05, 0.40), 0.05, 0, 0, (1, 1, 1), 1),
    "mawar": ((0.42, 0.010, 0.022), 0.55, 0, 0.5, (1, 0.4, 0.4), 0),
    "mawar_krem": ((0.78, 0.58, 0.42), 0.55, 0, 0.4, (1, 0.9, 0.8), 0),
    "bulu_hitam": ((0.016, 0.014, 0.018), 0.55, 0, 0.6, (0.6, 0.5, 0.6), 0),
    "bulu_merah": ((0.34, 0.010, 0.024), 0.55, 0, 0.6, (1, 0.4, 0.4), 0),
    "bulu_gading": ((0.80, 0.72, 0.60), 0.55, 0, 0.5, (1, 1, 0.95), 0),
    "rambut_tua": ((0.030, 0.017, 0.010), 0.42, 0, 0.3, (0.7, 0.5, 0.35), 0),
    "sarung_hitam": ((0.012, 0.011, 0.014), 0.34, 0, 0.3, (0.5, 0.5, 0.6), 0.1),
    "sarung_putih": ((0.74, 0.70, 0.64), 0.6, 0, 0.3, (1, 1, 1), 0),
}
EMAS = (0.90, 0.56, 0.20)
# dasar, corak, kasar dasar, kasar corak, logam corak, ukuran corak (meter)
BROKAT = {
    "brokat_emas": ((0.16, 0.055, 0.016), (0.95, 0.62, 0.24), 0.55, 0.28, 0.85, 0.115),
    "brokat_merah": ((0.085, 0.003, 0.008), (0.27, 0.014, 0.020), 0.7, 0.30, 0.15, 0.15),
    "brokat_biru": ((0.016, 0.036, 0.12), (0.10, 0.20, 0.46), 0.7, 0.30, 0.2, 0.13),
}
# gaun: dasar satin + corak samar + sulaman emas di kelim. (dasar, corak, tinggi sulam)
GAUN = {
    "gaun_merah": ((0.15, 0.004, 0.011), (0.21, 0.008, 0.016), 0.34),
    "gaun_gading": ((0.66, 0.56, 0.42), (0.80, 0.70, 0.55), 0.26),
    "gaun_biru": ((0.010, 0.026, 0.095), (0.017, 0.042, 0.14), 0.30),
}
RENDA = {"renda_hitam": (0.014, 0.012, 0.015), "renda_gading": (0.80, 0.72, 0.58)}


class N:
    def __init__(self, nama):
        self.m = bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.P = next(x for x in self.t.nodes if x.type == "BSDF_PRINCIPLED")

    def __call__(self, jenis, *masuk, keluar=0, **sifat):
        x = self.t.nodes.new("ShaderNode" + jenis)
        for k, v in sifat.items():
            setattr(x, k, v)
        for i, v in enumerate(masuk):
            self.isi(x.inputs[i], v)
        return x.outputs[keluar]

    def isi(self, s, v):
        if v is None:
            return
        if hasattr(v, "is_output"):
            self.t.links.new(v, s)
        else:
            s.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and s.type == "RGBA" else v

    def set(self, **k):
        for n, v in k.items():
            self.isi(self.P.inputs[n.replace("_", " ")], v)

    def math(self, op, *a):
        return self("Math", *a, operation=op)

    def campur(self, f, a, b):
        x = self.t.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        self.isi(x.inputs[0], f)
        self.isi(x.inputs[6], a)
        self.isi(x.inputs[7], b)
        return x.outputs[2]

    def gambar(self, berkas, uv):
        im = bpy.data.images.get(berkas) or bpy.data.images.load(TEKS + berkas)
        im.colorspace_settings.name = "Non-Color"
        x = self.t.nodes.new("ShaderNodeTexImage")
        x.image = im
        self.t.links.new(uv, x.inputs[0])
        return x.outputs[0]

    def uv(self, sx=1.0, sy=1.0, oy=0.0):
        u = self("UVMap")
        return self("Mapping", u, (0, oy, 0), None, (sx, sy, 1))

    def anyam(self, kuat, skala=900.0):
        """Serat kain halus."""
        w = self("TexNoise", self.uv(skala, skala * 0.35), None, 1.0, 2.0)
        b = self.t.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = kuat
        b.inputs["Distance"].default_value = 0.0006
        self.t.links.new(w, b.inputs["Height"])
        return b.outputs[0]


def bahan(nama):
    if nama in bpy.data.materials:
        return bpy.data.materials[nama]
    n = N(nama)
    if nama in POLOS:
        w, k, l, s, sw, c = POLOS[nama]
        n.set(
            Base_Color=w,
            Roughness=k,
            Metallic=float(l),
            Sheen_Weight=s,
            Sheen_Tint=sw,
            Sheen_Roughness=0.35,
            Coat_Weight=c,
            Coat_Roughness=0.12,
        )
        if nama.startswith(("wol", "syal", "felt")):
            v = n("TexNoise", n.uv(420, 420), None, 1.0, 2.0)
            n.set(
                Base_Color=n.campur(
                    n("MapRange", v, 0.35, 0.65, 0.0, 1.0),
                    tuple(x * 0.78 for x in w),
                    tuple(min(1, x * 1.25 + 0.002) for x in w),
                ),
                Normal=n.anyam(0.5, 700),
            )
        elif nama.startswith(("satin", "kemeja", "sarung")):
            n.set(Normal=n.anyam(0.16))
            if nama.startswith("satin"):  # kerut halus kain satin
                k = n("TexNoise", n.uv(9, 22), None, 1.0, 3.0)
                g = n.t.nodes.new("ShaderNodeBump")
                g.inputs["Strength"].default_value, g.inputs["Distance"].default_value = 0.55, 0.006
                n.t.links.new(k, g.inputs["Height"])
                n.t.links.new(n.anyam(0.2), g.inputs["Normal"])
                n.set(Normal=g.outputs[0], Specular_IOR_Level=0.42)
        if nama.startswith(("mawar", "bulu")):
            n.set(Subsurface_Weight=0.35, Subsurface_Radius=(0.02, 0.008, 0.006), Subsurface_Scale=0.4)
    elif nama in BROKAT:
        a, b, ka, kb, l, u = BROKAT[nama]
        f = n.gambar("damask.png", n.uv(1 / u, 1 / u))
        n.set(
            Base_Color=n.campur(f, a, b),
            Roughness=n("MapRange", f, 0.0, 1.0, ka, kb),
            Metallic=n.math("MULTIPLY", f, l),
            Sheen_Weight=0.3,
        )
        g = n.t.nodes.new("ShaderNodeBump")
        g.inputs["Strength"].default_value, g.inputs["Distance"].default_value = 0.5, 0.0008
        n.t.links.new(f, g.inputs["Height"])
        n.t.links.new(n.anyam(0.25), g.inputs["Normal"])
        n.set(Normal=g.outputs[0])
    elif nama in GAUN:
        a, b, t = GAUN[nama]
        f = n.gambar("damask.png", n.uv(1 / 0.24, 1 / 0.24))
        s = n.gambar("sulam.png", n.uv(1.3 * 292 / 1024 / t, 1 / t, 0.01))
        y = n("SeparateXYZ", n("UVMap"), keluar=1)
        s = n.math("MULTIPLY", s, n.math("LESS_THAN", y, t * 0.985))
        kel = n.math("LESS_THAN", y, 0.014)
        s = n.math("MAXIMUM", s, kel)
        w = n.campur(s, n.campur(n.math("MULTIPLY", f, 0.75), a, b), EMAS)
        n.set(
            Base_Color=w,
            Roughness=n("MapRange", s, 0.0, 1.0, 0.50, 0.30),
            Specular_IOR_Level=0.36,
            Metallic=n.math("MULTIPLY", s, 0.9),
            Sheen_Weight=0.25,
            Anisotropic=0.4,
        )
        g = n.t.nodes.new("ShaderNodeBump")
        g.inputs["Strength"].default_value, g.inputs["Distance"].default_value = 0.6, 0.0012
        n.t.links.new(s, g.inputs["Height"])
        r = n.t.nodes.new("ShaderNodeBump")  # kerut lembut memanjang, supaya kilaunya pecah seperti kain
        r.inputs["Strength"].default_value, r.inputs["Distance"].default_value = 0.5, 0.010
        n.t.links.new(n("TexNoise", n.uv(16, 3.5), None, 1.0, 3.0), r.inputs["Height"])
        n.t.links.new(n.anyam(0.2), r.inputs["Normal"])
        n.t.links.new(r.outputs[0], g.inputs["Normal"])
        n.set(Normal=g.outputs[0])
    elif nama in RENDA:
        u = n("UVMap")
        x, y = n("SeparateXYZ", u), n("SeparateXYZ", u, keluar=1)
        q = n("CombineXYZ", n.math("MULTIPLY", x, 2.4), n.math("SUBTRACT", 1.0, n.math("MULTIPLY", y, 0.985)))
        f = n.gambar("renda.png", q)
        n.set(Base_Color=RENDA[nama], Roughness=0.7, Sheen_Weight=0.4, Alpha=n("MapRange", f, 0.12, 0.45, 0.10, 1.0))
    elif nama == "payung":
        f = n.gambar("damask.png", n.uv(1 / 0.2, 1 / 0.2))
        n.set(
            Base_Color=n.campur(f, (0.70, 0.58, 0.42), (0.86, 0.78, 0.64)),
            Roughness=0.6,
            Transmission_Weight=0.0,
            Subsurface_Weight=0.0,
        )
        tr = n.t.nodes.new("ShaderNodeBsdfTranslucent")
        tr.inputs[0].default_value = (0.85, 0.62, 0.42, 1)
        mx = n.t.nodes.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = 0.45
        n.t.links.new(n.P.outputs[0], mx.inputs[1])
        n.t.links.new(tr.outputs[0], mx.inputs[2])
        o = next(x for x in n.t.nodes if x.type == "OUTPUT_MATERIAL")
        n.t.links.new(mx.outputs[0], o.inputs[0])
    else:
        raise SystemExit("bahan tidak dikenal: " + nama)
    return n.m


def benda(nama, V, F, uv, bh, tebal=0.0, haluskan=1):
    """Benda Blender dari larik; sisi dengan sudut kembar menjadi segitiga sungguhan."""
    import numpy as np

    F = np.asarray(F)
    tri = F[:, 2] == F[:, 3]
    n = np.where(tri, 3, 4)
    pilih = np.ones((len(F), 4), bool)
    pilih[tri, 3] = False
    L = F[pilih].astype("i4")
    me = bpy.data.meshes.new(nama)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.asarray(V, "f4").ravel())
    me.loops.add(len(L))
    me.loops.foreach_set("vertex_index", L)
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(n)[:-1]]).astype("i4"))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True)
    l = me.uv_layers.new(name="UVMap")
    l.data.foreach_set("uv", np.asarray(uv, "f4")[L].ravel())
    me.materials.append(bh)
    o = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(o)
    if tebal:
        m = o.modifiers.new("tebal", "SOLIDIFY")
        m.thickness, m.offset = tebal, 0
    if haluskan:
        m = o.modifiers.new("halus", "SUBSURF")
        m.levels, m.render_levels = 0, haluskan
    return o
