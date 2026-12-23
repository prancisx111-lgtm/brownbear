# Blender: render film pembuka. argumen: <lebar> <sampel> <frame,frame,...>
# Keluarannya cahaya mentah + jarak per titik. Awan, kabut, dan warna ditambahkan di pasca.py.
import math
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy
import kamera as K
import numpy as np
import tokoh
from bl import KERJA, cycles, load, material, mesh, sun, world
from mathutils import Matrix, Vector

LEBAR, SPP = (int(x) for x in sys.argv[-3:-1])
FRAME = [int(x) for x in sys.argv[-1].split(",")]
OUT = KERJA + "film/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = cycles(SPP)
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 3, 2, 2
s.cycles.denoising_prefilter = "FAST"
s.cycles.sample_clamp_indirect, s.cycles.sample_clamp_direct = 3, 12
s.render.use_persistent_data = True
D = load()
acak = np.random.default_rng(3)


# ---------- bahan ----------
class Simpul:
    """Rumus kecil untuk node Blender: n('MULTIPLY', a, b)."""

    def __init__(self, m):
        self.N, self.L = m.node_tree.nodes, m.node_tree.links

    def baru(self, jenis, *masuk, **sifat):
        x = self.N.new(jenis)
        for k, v in sifat.items():
            setattr(x, k, v)
        for i, v in enumerate(masuk):
            if hasattr(v, "is_output"):
                self.L.new(v, x.inputs[i])
            elif v is not None:
                x.inputs[i].default_value = v
        return x.outputs[0]

    def __call__(self, op, *a):
        return self.baru("ShaderNodeMath", *a, operation=op)


def bahan_kota():
    m = material("kota", full=True)
    n = Simpul(m)
    P = next(x for x in n.N if x.type == "BSDF_PRINCIPLED")
    P.inputs["Metallic"].default_value = 0
    for l in list(m.node_tree.links):
        if l.to_socket.name in ("Metallic", "Roughness"):
            m.node_tree.links.remove(l)
    uv = n.N.new("ShaderNodeUVMap")
    uv.uv_map = "u"
    pis = n.N.new("ShaderNodeSeparateXYZ")
    n.L.new(uv.outputs[0], pis.inputs[0])
    at = n.N.new("ShaderNodeAttribute")
    at.attribute_name = "p"
    ap = n.N.new("ShaderNodeSeparateColor")
    n.L.new(at.outputs["Color"], ap.inputs[0])
    x, y = pis.outputs[0], n("MULTIPLY", pis.outputs[1], 5.0)
    fx, fy = n("FRACT", x), n("FRACT", y)
    di = lambda v, a, b: n("MULTIPLY", n("GREATER_THAN", v, a), n("LESS_THAN", v, b))
    jendela = n("MULTIPLY", n("MULTIPLY", di(fx, 0.33, 0.67), di(fy, 0.2, 0.82)), ap.outputs[0])
    id_ = n.baru("ShaderNodeCombineXYZ", n("FLOOR", x), n("FLOOR", y), n("MULTIPLY", ap.outputs[1], 97.0))
    wn = n.N.new("ShaderNodeTexWhiteNoise")
    n.L.new(id_, wn.inputs[0])
    nyala = n("MULTIPLY", n("LESS_THAN", wn.outputs[0], 0.4), jendela)
    pc = n.N.new("ShaderNodeSeparateColor")
    n.L.new(wn.outputs[1], pc.inputs[0])
    P.inputs["Emission Color"].default_value = (1, 0.52, 0.2, 1)
    n.L.new(n("MULTIPLY", nyala, n("ADD", 0.5, n("MULTIPLY", pc.outputs[1], 2.6))), P.inputs["Emission Strength"])
    n.L.new(n("SUBTRACT", 0.8, n("MULTIPLY", jendela, 0.68)), P.inputs["Roughness"])
    warna = P.inputs["Base Color"].links[0].from_socket
    campur = n.baru("ShaderNodeMix", data_type="RGBA")
    c = campur.node
    n.L.new(jendela, c.inputs[0])
    n.L.new(warna, c.inputs[6])
    c.inputs[7].default_value = (0.02, 0.02, 0.025, 1)
    n.L.new(c.outputs[2], P.inputs["Base Color"])
    return m


def bahan_air(besar):
    m = bpy.data.materials.new("air")
    m.use_nodes = True
    n = Simpul(m)
    P = next(x for x in n.N if x.type == "BSDF_PRINCIPLED")
    P.inputs["Base Color"].default_value = (0.012, 0.022, 0.028, 1)
    P.inputs["Roughness"].default_value = 0.09
    P.inputs["IOR"].default_value = 1.33
    g = n.N.new("ShaderNodeNewGeometry")
    tinggi = 0
    for skala, kuat, laju in ((0.09, 1.6, 0.35), (0.45, 0.42, 0.8), (2.1, 0.07, 1.5)):
        t = n.N.new("ShaderNodeTexNoise")
        t.noise_dimensions = "4D"
        t.inputs["Scale"].default_value = skala
        t.inputs["Detail"].default_value = 2
        n.L.new(g.outputs["Position"], t.inputs["Vector"])
        t["laju"] = laju
        tinggi = n("ADD", tinggi, n("MULTIPLY", t.outputs[0], kuat * besar))
    b = n.N.new("ShaderNodeBump")
    b.inputs["Distance"].default_value = 1.0
    b.inputs["Strength"].default_value = 0.55
    n.L.new(tinggi, b.inputs["Height"])
    n.L.new(b.outputs[0], P.inputs["Normal"])
    return m


biasa, pijar = material("m", full=True), material("e", True)


def benda(nama, V, F, A, bahan=biasa, U=None, weld=0):
    o = mesh(nama, np.asarray(V, "f4"), np.asarray(F, "i4"), np.asarray(A, "f4"), U, weld=weld)
    o.data.materials.append(bahan)
    return o


# ---------- kota dan teras ----------
# blok kota di tepi laut dibuang utuh supaya tidak ada gedung terpotong
V, F, A, U = D["cityV"], D["cityF"], D["cityA"], D["cityU"]
c = V[F].mean(1)
r14 = math.radians(14)
gx, gy = c[:, 0] - 30, c[:, 1] - 20
i = np.round((math.cos(r14) * gx + math.sin(r14) * gy) / 62) * 62
j = np.round((-math.sin(r14) * gx + math.cos(r14) * gy) / 50) * 50
blok = np.stack([math.cos(r14) * i - math.sin(r14) * j + 30, math.sin(r14) * i + math.cos(r14) * j + 20], 1)
jauh = np.hypot(c[:, 0], c[:, 1]) > 900
ke_laut = blok @ K.MAJU > 412
tanah = np.ptp(V[F][:, :, 2], axis=1) < 0.5
buang = (ke_laut & ~jauh & ~(tanah & (c[:, 2] < -30))) | (jauh & ((c[:, :2] @ K.MAJU) > 300))
F, A = F[~buang], A[~buang]
pakai = np.unique(F)
peta = np.zeros(len(V), "i4")
peta[pakai] = np.arange(len(pakai))
benda("kota", V[pakai], peta[F], A, bahan_kota(), U[pakai])
for g in ("stone", "slate"):
    benda(g, D[g + "V"], D[g + "F"], D[g + "A"])


# ---------- laut, dermaga, kapal ----------
class Susun:
    def __init__(self):
        self.V, self.F, self.A, self.n = [], [], [], 0

    def tambah(self, V, F, a):
        self.V.append(np.asarray(V, float))
        self.F.append(np.asarray(F, int) + self.n)
        self.A.append(np.tile(a, (len(F), 1)))
        self.n += len(V)

    def kotak(self, a0, a1, b0, b1, z0, z1, w, kasar=0.8, logam=0.0):
        V = [K.dunia(a, b, z) for a in (a0, a1) for b in (b0, b1) for z in (z0, z1)]
        F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3], [0, 2, 6, 4]]
        self.tambah(V, F, (*w, kasar, logam))

    def tiang(self, p, q, r0, r1, w, kasar=0.7, logam=0.0, n=10):
        p, q = np.array(p, float), np.array(q, float)
        d = (q - p) / np.linalg.norm(q - p)
        u = np.cross(d, [0.3, 0.9, 0.2])
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        th = np.arange(n) * 2 * math.pi / n
        k = np.cos(th)[:, None] * u + np.sin(th)[:, None] * v
        V = np.concatenate([p + r0 * k, q + r1 * k, [q]])
        F = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [
            [n + i, n + (i + 1) % n, 2 * n, 2 * n] for i in range(n)
        ]
        self.tambah(V, F, (*w, kasar, logam))

    def jadi(self, nama, bahan=biasa):
        return benda(nama, np.concatenate(self.V), np.concatenate(self.F), np.concatenate(self.A), bahan)


BATU, KAYU = (0.36, 0.30, 0.23), (0.13, 0.085, 0.055)
A0, B0 = 465.0, K.POS[1]
S, L = Susun(), Susun()
S.kotak(380, 464, -420, 380, -36, K.DEK - 0.15, (0.17, 0.15, 0.13), 0.55)  # alun-alun pelabuhan
S.kotak(463.2, 465, -420, 380, -36, K.DEK + 0.25, BATU)
a = A0 - 1
while a < 531.5:  # papan dermaga
    g = acak.uniform(0.7, 1.25)
    S.kotak(
        a, a + 0.235, B0 - 2.9, B0 + 2.9, K.DEK - 0.09, K.DEK + acak.uniform(-0.008, 0.008), np.array(KAYU) * g, 0.42
    )
    a += 0.25
for b in (-2.6, 0, 2.6):
    S.kotak(A0, 531.3, B0 + b - 0.12, B0 + b + 0.12, K.DEK - 0.4, K.DEK - 0.09, KAYU)
for a in np.arange(A0 + 2.5, 532, 4.0):
    for b in (-3.0, 3.0):
        z = K.DEK + (1.0 if round((a - A0) / 4) % 2 else 0.55)
        S.tiang(K.dunia(a, B0 + b, -37), K.dunia(a, B0 + b, z), 0.16, 0.14, np.array(KAYU) * 0.7)
BESI = (0.015, 0.017, 0.018)
lampu = []
for a in (479, 493, 507, 521):
    for b in (-2.7, 2.7) if a != 521 else (2.7,):
        z = K.DEK
        S.tiang(K.dunia(a, B0 + b, z), K.dunia(a, B0 + b, z + 0.5), 0.11, 0.06, BESI, 0.4, 0.5)
        S.tiang(K.dunia(a, B0 + b, z + 0.5), K.dunia(a, B0 + b, z + 2.9), 0.045, 0.035, BESI, 0.4, 0.5)
        L.tiang(K.dunia(a, B0 + b, z + 2.95), K.dunia(a, B0 + b, z + 3.25), 0.07, 0.12, (22, 11.5, 4), n=8)
        S.tiang(K.dunia(a, B0 + b, z + 3.26), K.dunia(a, B0 + b, z + 3.46), 0.16, 0.02, BESI, 0.4, 0.5)
        lampu.append(K.dunia(a, B0 + b, z + 3.1))


def kapal(a, b, sk, putar, layar):
    """Lambung dari irisan, tiang, dan layar tergulung."""
    ca, sa = math.cos(putar), math.sin(putar)
    ke = lambda x, y, z: K.dunia(a + sk * (ca * x - sa * y), b + sk * (sa * x + ca * y), -33 + sk * z)
    x = np.linspace(-1, 1, 15)
    w = 0.23 * np.sqrt(np.clip(1 - np.abs(x) ** 2.6, 0, 1)) + 0.004
    h = 0.17 + 0.1 * x**2
    P = np.array([[ke(xx, k * ww * m, z) for k, m, z in ((-1, 1, hh), (-1, 0.8, 0.06), (0, 0, -0.08), (1, 0.8, 0.06), (1, 1, hh))]
                  for xx, ww, hh in zip(x, w, h)])  # fmt: skip
    I = np.arange(75).reshape(15, 5)
    S.tambah(
        P.reshape(-1, 3),
        np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4),
        (0.03, 0.022, 0.018, 0.5, 0),
    )
    S.tambah(
        P[:, [0, 4]].reshape(-1, 3), [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(14)], (*KAYU, 0.7, 0)
    )
    if not layar:
        return
    S.tiang(ke(0.95, 0, 0.27), ke(1.45, 0, 0.45), 0.012 * sk, 0.005 * sk, KAYU)
    for xx, t in ((-0.55, 1.0), (0.02, 1.3), (0.55, 1.1)):
        S.tiang(ke(xx, 0, 0.1), ke(xx, 0, t), 0.014 * sk, 0.005 * sk, KAYU)
        for q in (0.42, 0.66, 0.86):
            l = 0.36 * (1.25 - q)
            S.tiang(ke(xx, -l, q * t), ke(xx, l, q * t), 0.007 * sk, 0.005 * sk, KAYU, n=6)
            S.tiang(
                ke(xx + 0.012, -l * 0.9, q * t - 0.018),
                ke(xx + 0.012, l * 0.9, q * t - 0.018),
                0.02 * sk,
                0.018 * sk,
                (0.4, 0.33, 0.25),
                0.9,
                n=7,
            )
        for k in (-1, 1):
            S.tiang(ke(xx, 0, t * 0.88), ke(xx - 0.12, k * 0.2, 0.2), 0.0022 * sk, 0.0022 * sk, KAYU, n=4)


kapal(645, -118, 26, 1.1, True)
kapal(790, -8, 30, 1.9, True)
kapal(700, 62, 24, 0.6, True)
kapal(498, -47.5, 2.6, 0.25, False)
kapal(511, -33.5, 2.4, -0.2, False)
S.jadi("dermaga")
# lampu kota dan pelabuhan: titik pijar kecil, hanya terlihat, tidak ikut menerangi
T = [q for q in D["light"] if np.dot(q[:2], K.MAJU) < 440]
T += [(*K.dunia(461, b, K.DEK + 4), 0.4) for b in np.arange(-400, 360, 22)]
for q in T:
    L.tiang(
        (q[0], q[1], q[2] - q[3] * 0.6), (q[0], q[1], q[2] + q[3] * 0.6), q[3] * 0.5, q[3] * 0.5, (9, 4.6, 1.5), n=5
    )
o = L.jadi("lampu", pijar)
for k in ("diffuse", "shadow"):
    setattr(o, "visible_" + k, False)
for p in lampu:
    q = bpy.data.lights.new("l", "POINT")
    q.energy, q.color, q.shadow_soft_size = 60, (1, 0.6, 0.28), 0.12
    x = bpy.data.objects.new("l", q)
    x.location = p
    s.collection.objects.link(x)

laut = bahan_air(1.0)
V = [K.dunia(a, b, -32.95) for a, b in ((464, -9000), (464, 9000), (14000, 9000), (14000, -9000))]
benda("laut", V, [[0, 1, 2, 3]], [(0, 0, 0, 0, 0)], laut)
R = D["river"]
I = np.arange(R.shape[0] * 5).reshape(-1, 5)
sungai = bahan_air(0.25)
benda(
    "sungai",
    R.reshape(-1, 3),
    np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4),
    np.zeros((4 * (len(I) - 1), 5)),
    sungai,
)


# ---------- tokoh dan kelopak ----------
def di_dermaga(v):
    a, b = K.POS[0] + v[:, 1], K.POS[1] + v[:, 0]
    return K.dunia(a, b, K.DEK + v[:, 2]).astype("f4")


V, F, A = tokoh.semua(0)
orang = benda("orang", di_dermaga(V), F, A)
NK = 260
rumah, sifat = acak.uniform(0, 1, (NK, 3)), acak.uniform(0, 1, (NK, 4))


def kelopak(t):
    """Kelopak mawar terbawa angin di sekitar dermaga."""
    x = (rumah[:, 0] * 22 + t * (1.5 + sifat[:, 0])) % 22 - 11
    y = (rumah[:, 1] * 20 - t * 0.5) % 20 - 11
    z = (rumah[:, 2] * 4.5 - t * (0.28 + 0.2 * sifat[:, 1])) % 4.5 + 0.02
    z = z + 0.18 * np.sin(1.7 * t + 9 * sifat[:, 2])
    p = np.stack([x, y, np.maximum(z, 0.02)], 1)
    a, b = t * (2 + 2 * sifat[:, 3]) + 20 * sifat[:, 2], t * 1.7 + 20 * sifat[:, 1]
    u = np.stack([np.cos(a), np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)], 1)
    w = np.stack([-np.sin(a) * np.cos(b), np.cos(a), np.sin(b)], 1)
    w -= u * (u * w).sum(1)[:, None]
    w /= np.linalg.norm(w, axis=1)[:, None]
    n = np.cross(u, w)
    q = 0.03
    V = np.stack([p - u * q, p - w * q * 0.7 + n * 0.008, p + u * q, p + w * q * 0.7 + n * 0.008], 1)
    return di_dermaga(V.reshape(-1, 3))


merah = np.tile((3.2, 0.2, 0.22), (NK, 1))  # sedikit pijar supaya tetap merah melawan matahari
daun = benda("kelopak", kelopak(0), np.arange(NK * 4).reshape(-1, 4), merah, pijar)

# ---------- cahaya, kamera, keluaran ----------
world(0.62)
sun(2.6, (1, 0.5, 0.22), 1.2)
p, d, at, fov = K.jalur()
kam = bpy.data.cameras.new("k")
kam.clip_end = 20000
kam.sensor_width = 36
ok = bpy.data.objects.new("k", kam)
ok.rotation_mode = "QUATERNION"
s.collection.objects.link(ok)
s.camera = ok
for i in sorted({min(max(f + k, 0), K.JUMLAH - 1) for f in FRAME for k in (-1, 0, 1)}):
    kn = np.cross(d[i], at[i])
    ok.location = p[i]
    ok.rotation_quaternion = Matrix([Vector(v) for v in (kn, at[i], -d[i])]).transposed().to_quaternion()
    kam.lens = 18 / math.tan(fov[i] / 2)
    ok.keyframe_insert("location", frame=i)
    ok.keyframe_insert("rotation_quaternion", frame=i)
    kam.keyframe_insert("lens", frame=i)
s.render.use_motion_blur = True
s.render.motion_blur_shutter = 0.5
s.render.resolution_x, s.render.resolution_y = LEBAR, round(LEBAR / 2.39 / 2) * 2
s.view_layers[0].use_pass_z = True
s.use_nodes = True
N, LK = s.node_tree.nodes, s.node_tree.links
N.clear()
rl, fo = N.new("CompositorNodeRLayers"), N.new("CompositorNodeOutputFile")
fo.base_path = OUT
fo.format.file_format, fo.format.color_depth, fo.format.color_mode = "OPEN_EXR", "32", "RGB"
fo.file_slots.clear()
for nama, dari in (("w_", "Image"), ("z_", "Depth")):
    fo.file_slots.new(nama)
    LK.new(rl.outputs[dari], fo.inputs[nama])


def baca(pola):
    im = bpy.data.images.load(pola)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    q = np.empty(w * h * 4, "f4")
    im.pixels.foreach_get(q)
    bpy.data.images.remove(im)
    os.remove(pola)
    return q.reshape(h, w, 4)[::-1]


for f in FRAME:
    t0 = time.time()
    s.frame_set(f)
    t = f / K.FPS
    for o, v in ((orang, di_dermaga(tokoh.semua(t)[0])), (daun, kelopak(t))):
        o.data.vertices.foreach_set("co", v.ravel())
        o.data.update()
    for m in (laut, sungai):
        for x in m.node_tree.nodes:
            if x.type == "TEX_NOISE":
                x.inputs["W"].default_value = t * x["laju"]
    bpy.ops.render.render()
    np.savez(
        OUT + f"m_{f:04d}.npz",
        w=baca(f"{OUT}w_{f:04d}.exr")[..., :3].astype("f2"),
        z=baca(f"{OUT}z_{f:04d}.exr")[..., 0],
    )
    print("##", f, round(time.time() - t0, 1), "s", flush=True)
