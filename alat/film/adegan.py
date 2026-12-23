# Blender: render film pembuka. argumen: <lebar> <sampel> <frame,frame,...>
# Keluarannya cahaya mentah + jarak per titik. Awan, kabut, dan warna ditambahkan di pasca.py.
import math
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy
import hidup
import kamera as K
import numpy as np
import panggung
from bl import KERJA, cycles, load, material, mesh, sun, world
from mathutils import Matrix, Vector

LEBAR, SPP = (int(x) for x in sys.argv[-3:-1])
FRAME = [int(x) for x in sys.argv[-1].split(",")]
OUT = KERJA + "film/"
os.makedirs(OUT, exist_ok=True)
RINGAN = os.environ.get("RINGAN")  # untuk uji di mesin bermemori kecil
bpy.ops.wm.read_factory_settings(use_empty=True)
s = cycles(SPP)
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 3, 2, 2
s.cycles.denoising_prefilter = "ACCURATE"
s.cycles.sample_clamp_indirect, s.cycles.sample_clamp_direct = 3, 12
s.render.use_persistent_data = not RINGAN
if RINGAN:
    s.cycles.texture_limit_render = "512"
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
S.kotak(380, 464, -420, 380, -36, K.DEK - 0.15, (0.10, 0.088, 0.078), 0.5)  # alun-alun pelabuhan
S.kotak(463.2, 465, -420, 380, -36, K.DEK + 0.25, (0.17, 0.14, 0.11))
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


kapal(690, -150, 26, 1.1, True)
kapal(980, 12, 32, 1.9, True)
kapal(760, 92, 24, 0.6, True)
for a, b, sk, putar in (
    (1500, 150, 30, 2.6),
    (1350, -230, 28, 0.9),
    (2100, -60, 36, 1.7),
    (1750, 420, 32, 0.4),
    (640, 190, 17, 2.2),
    (620, -290, 16, 0.3),
):
    kapal(a, b, sk, putar, True)
for a, b, sk, putar in (
    (585, 28, 3.4, 0.8),
    (600, 44, 3.0, 2.4),
    (566, -96, 3.2, 1.3),
    (640, -78, 3.6, 0.2),
    (655, 20, 3.2, 1.9),
):
    kapal(a, b, sk, putar, False)
kapal(498, -47.5, 2.6, 0.25, False)
kapal(511, -33.5, 2.4, -0.2, False)


# ---------- isi tepi laut ----------
def rantai_lampu(p, q, turun, jarak=0.62):
    """Kabel lampu melengkung di antara dua tiang, bohlam kecil berjajar."""
    p, q = np.array(p, float), np.array(q, float)
    n = max(4, int(np.linalg.norm(q - p) / jarak))
    t = np.linspace(0, 1, n + 1)
    P = p + (q - p) * t[:, None]
    P[:, 2] -= turun * 4 * t * (1 - t)
    for i in range(n):
        S.tiang(P[i], P[i + 1], 0.006, 0.006, BESI, 0.6, n=4)
    for x in P[1:-1]:
        L.tiang(x - (0, 0, 0.085), x - (0, 0, 0.02), 0.028, 0.016, (16, 8.2, 2.8), n=6)


for b in (-2.7, 2.7):
    for a0, a1 in ((465.5, 479), (479, 493), (493, 507), (507, 521)):
        if a1 == 521 and b < 0:
            continue
        rantai_lampu(K.dunia(a0, B0 + b, K.DEK + 2.7), K.dunia(a1, B0 + b, K.DEK + 2.7), 0.55)
for a in (479, 493, 507):  # melintang di atas dermaga
    rantai_lampu(K.dunia(a, B0 - 2.7, K.DEK + 2.75), K.dunia(a, B0 + 2.7, K.DEK + 2.75), 0.35, 0.5)


def bola_kasar(c, r, w, n=9):
    """Gumpal daun."""
    th, ph = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(0.15, math.pi - 0.3, 6))
    k = 1 + acak.uniform(-0.2, 0.2, th.shape)
    P = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph) * 0.85], -1) * (r * k)[..., None] + c
    F = hidup.kisi(6, n, True)
    S.tambah(P.reshape(-1, 3), F, (*np.array(w) * acak.uniform(0.7, 1.3), 0.9, 0))


def pohon(a, b, t):
    z = K.DEK - 0.15
    S.tiang(K.dunia(a, b, z), K.dunia(a, b, z + t * 0.55), 0.17, 0.10, (0.07, 0.05, 0.04), 0.9)
    for _ in range(9):
        q = acak.normal(size=3) * (t * 0.13, t * 0.13, t * 0.10)
        bola_kasar(
            K.dunia(a + q[0], b + q[1], z + t * 0.72 + q[2]), t * acak.uniform(0.11, 0.18), (0.055, 0.075, 0.028)
        )


def kios(a, b, w):
    """Gerobak beratap garis, lampu di dalam."""
    z = K.DEK - 0.15
    S.kotak(a - 0.9, a + 0.9, b - 1.3, b + 1.3, z + 0.1, z + 1.0, (0.10, 0.05, 0.03), 0.6)
    for x in (-0.9, 0.9):
        for y in (-1.3, 1.3):
            S.tiang(K.dunia(a + x, b + y, z), K.dunia(a + x, b + y, z + 2.4), 0.03, 0.03, (0.3, 0.2, 0.08), n=5)
    for i in range(8):
        y0, y1 = b - 1.6 + 0.4 * i, b - 1.2 + 0.4 * i
        S.tambah(
            [
                K.dunia(a - 1.3, y0, z + 2.3),
                K.dunia(a - 1.3, y1, z + 2.3),
                K.dunia(a, y1, z + 2.95),
                K.dunia(a, y0, z + 2.95),
            ]
            + [K.dunia(a + 1.3, y0, z + 2.3), K.dunia(a + 1.3, y1, z + 2.3)],
            [[0, 1, 2, 3], [3, 2, 5, 4]],
            (*(w if i % 2 else (0.62, 0.55, 0.45)), 0.8, 0),
        )
    L.tiang(K.dunia(a, b, z + 2.0), K.dunia(a, b, z + 2.25), 0.10, 0.07, (20, 10, 3.5), n=6)


def tugu(a, b):
    """Tugu iklan Morris: silinder poster beratap kubah."""
    z = K.DEK - 0.15
    S.tiang(K.dunia(a, b, z), K.dunia(a, b, z + 0.5), 0.72, 0.68, (0.03, 0.06, 0.045), 0.5, n=16)
    for i, w in enumerate(((0.42, 0.10, 0.06), (0.55, 0.42, 0.20), (0.10, 0.16, 0.24))):
        S.tiang(K.dunia(a, b, z + 0.5 + i * 0.75), K.dunia(a, b, z + 1.25 + i * 0.75), 0.6, 0.6, w, 0.7, n=16)
    S.tiang(K.dunia(a, b, z + 2.75), K.dunia(a, b, z + 2.95), 0.78, 0.74, (0.03, 0.06, 0.045), 0.5, n=16)
    S.tiang(K.dunia(a, b, z + 2.95), K.dunia(a, b, z + 3.7), 0.66, 0.08, (0.03, 0.06, 0.045), 0.5, n=16)


for b in np.arange(-330, 300, 11.0):
    if abs(b - B0) > 7:
        pohon(436 + acak.uniform(-1.5, 1.5), b + acak.uniform(-1.5, 1.5), acak.uniform(6.0, 8.5))
        pohon(414 + acak.uniform(-1.5, 1.5), b + 5 + acak.uniform(-1.5, 1.5), acak.uniform(6.0, 9))
for i, b in enumerate(np.arange(-330, 300, 16.0)):  # lampu taman tepi laut
    z = K.DEK - 0.15
    S.tiang(K.dunia(457, b, z), K.dunia(457, b, z + 3.6), 0.06, 0.04, BESI, 0.4, 0.5)
    for k in (-0.35, 0.35):
        L.tiang(K.dunia(457, b + k, z + 3.55), K.dunia(457, b + k, z + 3.85), 0.10, 0.15, (15, 7.6, 2.6), n=7)
    rantai_lampu(K.dunia(457, b, z + 3.5), K.dunia(457, b + 16, z + 3.5), 0.9, 1.0)
WARNA = [(0.36, 0.03, 0.03), (0.05, 0.12, 0.26), (0.10, 0.20, 0.10), (0.45, 0.26, 0.06)]
for i, b in enumerate((-118, -104, -91, -76, -64, -54, -25, -14, 0, 13, 28, 44)):
    kios(446 + 3 * (i % 2), b, WARNA[i % 4])
for b in (-84, -48, -31, 7, 36):
    tugu(452, b)
for _ in range(60):  # peti dan tong
    a, b = acak.uniform(452, 462), acak.uniform(-130, 60)
    if abs(b - B0) < 4:
        continue
    q, z = acak.uniform(0.3, 0.55), K.DEK - 0.15
    if acak.uniform() < 0.5:
        S.kotak(a - q, a + q, b - q, b + q, z, z + 1.6 * q, (0.16, 0.10, 0.06), 0.8)
    else:
        S.tiang(K.dunia(a, b, z), K.dunia(a, b, z + 1.0), 0.32, 0.32, (0.12, 0.07, 0.04), 0.7, n=10)
S.jadi("dermaga")
# lampu kota dan pelabuhan: titik pijar kecil, hanya terlihat, tidak ikut menerangi
T = [q for q in D["light"] if np.dot(q[:2], K.MAJU) < 440]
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


# ---------- yang bergerak ----------
AKAR = [(a, B0 + b, K.DEK + 2.55) for a in (479, 493, 507, 521) for b in ((-2.7, 2.7) if a != 521 else (2.7,))]
MERAH, GADING, BIRU, EMAS = (0.30, 0.012, 0.02), (0.62, 0.52, 0.38), (0.03, 0.07, 0.20), (0.55, 0.32, 0.08)
HIDUP = {
    "awan": lambda: [
        hidup.Kelopak(2600, (0, 26, 0, 26, 0, 14), (9.0, 1.5, -1.6), 1, 0.040, 1.5, kota=True, ikut=True),
        hidup.Camar(9, (17, -6.5, -1.5), (4, 2.8, 0.9), (0.5, 0.75, 0.12), 2, 0.95, ikut=True),
        hidup.Camar(26, (-20, 60, 142), (45, 34, 7), (8, 5, 0), 3, 0.95),
        hidup.Balon(
            [(70, 96, 146, 9, MERAH, GADING), (190, -10, 150, 10, BIRU, GADING), (330, 110, 158, 11, EMAS, MERAH)]
        ),
    ],
    "kota": lambda: [
        hidup.Kelopak(2800, (0, 28, 0, 28, 0, 15), (14.0, -2.2, -3.2), 4, 0.042, 2.0, kota=True, ikut=True),
        hidup.Camar(10, (15, 4.5, -3.0), (4, 2.6, 1.0), (1.6, -0.7, 0.1), 5, 0.95, ikut=True),
        hidup.Camar(30, (490, -30, 2), (40, 40, 12), (0, 0, 0), 6, 0.9, putar=0.16),
        hidup.Balon([(560, 70, 60, 8, MERAH, GADING), (720, -170, 95, 11, BIRU, GADING)]),
        hidup.Pita(AKAR),
    ],
}
DERMAGA = lambda n, kotak, benih: (
    lambda: [
        hidup.Kelopak(n, kotak, benih=benih, ukuran=0.024 if n > 1000 else 0.017),
        hidup.Kelopak(2600, (-2.8, 2.8, -40, 4.5, 0.009, 0.0101), benih=benih + 1, jatuh=2600, ukuran=0.016),
        hidup.Pita(AKAR),
        hidup.Camar(16, (560, -40, -14), (34, 30, 6), (0, 0, 0), 7, 0.9, putar=0.2),
        hidup.Camar(14, (440, -30, -6), (30, 40, 6), (0, 0, 0), 8, 0.9, putar=-0.18),
        hidup.Balon(
            [(735, -140, 34, 10, MERAH, GADING), (980, 95, 74, 13, BIRU, GADING), (330, -150, 40, 9, EMAS, MERAH)]
        ),
    ]
)
for nm, n, kotak in (
    ("langkah", 700, (-3.2, 3.2, -7, 1.6, 0.0, 2.2)),
    ("nyonya", 620, (-3.6, 2.2, -5, 2.0, 0.4, 2.9)),
    ("payung", 700, (-2.0, 4.0, -5, 3.0, 0.4, 3.1)),
    ("tuan", 620, (-3.0, 3.0, -5, 2.6, 0.4, 2.9)),
    ("ujung", 1500, (-7.5, 7.5, -7.4, 9, 0.0, 4.6)),
):
    HIDUP[nm] = DERMAGA(n, kotak, len(HIDUP) * 10)
# cahaya pengisi supaya wajah dan baju terbaca: letak panggung, arah, daya, warna, ukuran
ISI = {
    "ujung": [
        ((-5.5, -7.5, 3.4), (0.2, 0.2, 1.1), 3600, (0.80, 0.84, 1.0), 4.0),
        ((4.5, -4.5, 2.2), (0.8, 0, 1.2), 750, (1, 0.62, 0.36), 2.0),
    ],
    "nyonya": [((-3.6, 0.6, 2.2), (-1.3, 0, 1.5), 45, (0.75, 0.84, 1.0), 1.4)],
    "payung": [((0.2, 3.0, 2.0), (1.6, 0, 1.5), 60, (0.75, 0.84, 1.0), 1.6)],
    "tuan": [((-1.6, 1.8, 2.0), (0, 0.3, 1.6), 45, (0.75, 0.84, 1.0), 1.4)],
    "langkah": [((-3.6, 0.6, 1.4), (0, -2, 0.7), 60, (0.75, 0.84, 1.0), 1.6)],
}

# ---------- cahaya, kamera, keluaran ----------
world(0.62)
matahari = sun(2.6, (1, 0.5, 0.22), 1.2)
kam = bpy.data.cameras.new("k")
kam.clip_end = 20000
kam.clip_start = 0.05
kam.sensor_width = 36
ok = bpy.data.objects.new("k", kam)
ok.rotation_mode = "QUATERNION"
s.collection.objects.link(ok)
s.camera = ok
s.render.use_motion_blur = True
s.render.motion_blur_shutter = 0.5
s.render.fps = K.FPS
s.render.resolution_x, s.render.resolution_y = LEBAR, round(LEBAR / 2.39 / 2) * 2
s.view_layers[0].use_pass_z = True
# bagian tiap titik gambar yang melihat lebih jauh dari 30 m, halus di tepi benda buram; dipakai kabut di pasca.py
s.view_layers[0].use_pass_mist = True
kabur = s.world.mist_settings
kabur.start, kabur.depth, kabur.falloff = 30, 0.5, "LINEAR"
s.use_nodes = True
N, LK = s.node_tree.nodes, s.node_tree.links
N.clear()
rl, fo = N.new("CompositorNodeRLayers"), N.new("CompositorNodeOutputFile")
fo.base_path = OUT
fo.format.file_format, fo.format.color_depth, fo.format.color_mode = "OPEN_EXR", "32", "RGB"
fo.file_slots.clear()
for nama, dari in (("w_", "Image"), ("z_", "Depth"), ("j_", "Mist")):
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


def isi(o, V, V0):
    """Titik baru beserta kecepatannya (untuk blur gerak)."""
    me = o.data
    me.vertices.foreach_set("co", np.asarray(V, "f4").ravel())
    a = me.attributes.get("velocity") or me.attributes.new("velocity", "FLOAT_VECTOR", "POINT")
    v = (np.asarray(V, "f8") - V0) * K.FPS
    v[np.abs(v).max(1) > 40] = 0  # titik yang melompat ke sisi lain kotak
    a.data.foreach_set("vector", v.astype("f4").ravel())
    me.update()


kelopak_bahan = material("kelopak", full=True)
P = next(x for x in kelopak_bahan.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
P.inputs["Metallic"].default_value = 0
P.inputs["Subsurface Weight"].default_value = 0.5
P.inputs["Subsurface Radius"].default_value = (0.02, 0.006, 0.005)
P.inputs["Subsurface Scale"].default_value = 0.5
P.inputs["Emission Color"].default_value = (0.5, 0.01, 0.02, 1)
P.inputs["Emission Strength"].default_value = 1.1
TOKOH = {}


def mata(o):
    """Iris tidak ikut mengilap (bentuknya cekung), kilau mata datang dari kornea bening di depannya."""
    me = o.data
    v = np.zeros(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    iris = np.zeros(len(v), "f4")
    for sisi in (1, -1):
        m = np.nonzero(v[:, 0] * sisi > 0)[0]
        c = np.linalg.lstsq(np.c_[2 * v[m], np.ones(len(m))], (v[m] ** 2).sum(1), rcond=None)[0][:3]
        d = v[m] - c
        iris[m] = (np.linalg.norm(d, axis=1) < 0.0151) & (d[:, 1] < 0)
    me.attributes.new("iris", "FLOAT", "POINT").data.foreach_set("value", iris)
    for m in me.materials:
        N, L = m.node_tree.nodes, m.node_tree.links
        P = next(n for n in N if n.type == "BSDF_PRINCIPLED")
        O_ = next(n for n in N if n.type == "OUTPUT_MATERIAL")
        bening = P.inputs["Alpha"].links[0].from_socket
        L.remove(P.inputs["Alpha"].links[0])
        P.inputs["Alpha"].default_value = 1
        P.inputs["Coat Weight"].default_value = 0
        A_ = N.new("ShaderNodeAttribute")
        A_.attribute_name = "iris"
        for nama, a, b in (("Roughness", 0.16, 0.75), ("Specular IOR Level", 0.45, 0.0)):
            r = N.new("ShaderNodeMapRange")
            r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = a, b
            L.new(A_.outputs["Fac"], r.inputs["Value"])
            L.new(r.outputs[0], P.inputs[nama])
        F_, T_, G_, K1, K2 = (
            N.new("ShaderNode" + n) for n in ("Fresnel", "BsdfTransparent", "BsdfGlossy", "MixShader", "MixShader")
        )
        F_.inputs["IOR"].default_value = 1.42
        G_.inputs["Roughness"].default_value = 0.06
        L.new(F_.outputs[0], K1.inputs[0])
        L.new(T_.outputs[0], K1.inputs[1])
        L.new(G_.outputs[0], K1.inputs[2])
        L.new(bening, K2.inputs[0])
        L.new(K1.outputs[0], K2.inputs[1])
        L.new(P.outputs[0], K2.inputs[2])
        L.new(K2.outputs[0], O_.inputs["Surface"])


def muat_tokoh():
    if TOKOH:
        return
    with bpy.data.libraries.load(OUT + "tokoh.blend") as (dari, ke):
        ke.objects = dari.objects
    for o in ke.objects:
        TOKOH[o.name] = o
        if o.name.endswith("|eyes"):
            mata(o)
        s.collection.objects.link(o)
        if RINGAN:
            for m in o.modifiers:
                m.show_render = False


sekarang = None
for f in sorted(FRAME):
    q, i = panggung.potong(f)
    if q is not sekarang:
        if sekarang:
            for o, _ in gerak:
                bpy.data.objects.remove(o)
            for o in lampu_isi:
                bpy.data.objects.remove(o)
        sekarang = q
        kp, kd, kat, fov = panggung.jalur(q)
        gerak = []
        for x in HIDUP[q["nama"]]():
            o = benda(
                type(x).__name__, x.titik(0, kp[0]), x.F, x.A, kelopak_bahan if isinstance(x, hidup.Kelopak) else biasa
            )
            o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
            gerak.append((o, x))
        lampu_isi = []
        for p, ke, daya, warna, besar in ISI.get(q["nama"], []):
            l = bpy.data.lights.new("isi", "AREA")
            l.energy, l.color, l.size = daya, warna, besar
            o = bpy.data.objects.new("isi", l)
            p, ke = (Vector(panggung.ke_dunia(v)) for v in (p, ke))
            o.location, o.rotation_euler = p, (ke - p).to_track_quat("-Z", "Y").to_euler()
            o.visible_camera = o.visible_glossy = False
            s.collection.objects.link(o)
            lampu_isi.append(o)
        if q.get("tokoh"):
            muat_tokoh()
        for o in TOKOH.values():
            o.hide_render = True
        ok.animation_data_clear()
        kam.animation_data_clear()
        for j in range(q["n"] + 2):
            kn = np.cross(kd[j], kat[j])
            ok.location = kp[j]
            ok.rotation_quaternion = Matrix([Vector(v) for v in (kn, kat[j], -kd[j])]).transposed().to_quaternion()
            kam.lens = 18 / math.tan(fov[j] / 2)
            ok.keyframe_insert("location", frame=q["mulai"] + j - 1)
            ok.keyframe_insert("rotation_quaternion", frame=q["mulai"] + j - 1)
            kam.keyframe_insert("lens", frame=q["mulai"] + j - 1)
    matahari.data.energy = 2.6 if q.get("kota") or q["nama"] == "ujung" else 4.6
    t0 = time.time()
    s.frame_set(f)
    t = i / K.FPS
    wajah = None
    if q.get("tokoh") and not (RINGAN and not os.path.exists(f"{OUT}titik/{f:04d}.npz")):
        with np.load(f"{OUT}titik/{f:04d}.npz") as z:
            for k in z.files:
                if k[0] == "1":
                    o = TOKOH[k[2:]]
                    o.hide_render = False
                    isi(o, panggung.ke_dunia(z[k]), panggung.ke_dunia(z["0" + k[1:]]))
            if "fokus" in z.files:
                pusat = panggung.ke_dunia(z["fokus"])
                wajah = pusat if q.get("fokus_tulang", "head") == "head" else None
                jarak = float((pusat - kp[i + 1]) @ kd[i + 1])
                kam.dof.use_dof = True
                kam.dof.focus_distance, kam.dof.aperture_fstop = jarak - 0.09, q["bukaan"]
    if not q.get("fokus"):
        kam.dof.use_dof = False
    for o, x in gerak:
        k = {"wajah": wajah} if isinstance(x, hidup.Kelopak) else {}
        isi(o, x.titik(t, kp[i + 1], **k), x.titik(t - 1 / K.FPS, kp[i], **k))
    for m in (laut, sungai):
        for x in m.node_tree.nodes:
            if x.type == "TEX_NOISE":
                x.inputs["W"].default_value = (q["mulai"] / K.FPS + t) * x["laju"]
    t1 = time.time()
    bpy.ops.render.render()
    np.savez(
        OUT + f"m_{f:04d}.npz",
        w=baca(f"{OUT}w_{f:04d}.exr")[..., :3].astype("f2"),
        z=baca(f"{OUT}z_{f:04d}.exr")[..., 0],
        j=baca(f"{OUT}j_{f:04d}.exr")[..., 0].astype("f2"),
    )
    print("##", f, q["nama"], round(t1 - t0, 1), "+", round(time.time() - t1, 1), "s", flush=True)
