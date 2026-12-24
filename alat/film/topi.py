"""Topi tinggi sutra: badan putar, tepi melengkung, pita grosgrain, simpul pipih."""

import math

import bpy
import numpy as np
from mathutils import Matrix


def jala(nama, P, tutup_u=True, bahan=None):
    """Jala dari kisi titik P[v][u]; u melingkar."""
    v, u = P.shape[:2]
    F = []
    for i in range(v - 1):
        for j in range(u if tutup_u else u - 1):
            k = (j + 1) % u
            F.append((i * u + j, i * u + k, (i + 1) * u + k, (i + 1) * u + j))
    me = bpy.data.meshes.new(nama)
    me.from_pydata(P.reshape(-1, 3).tolist(), [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    uv = me.uv_layers.new(name="UVMap")
    lu = np.array([l.vertex_index for l in me.loops])
    U = (lu % u) / u
    U = np.where((np.arange(len(lu)) % 4 % 3 != 0) & (U == 0), 1.0, U)
    uv.data.foreach_set("uv", np.stack([U, (lu // u) / (v - 1)], 1).astype("f4").ravel())
    o = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(o)
    if bahan:
        me.materials.append(bahan)
    return o


def bahan(nama, warna, kasar, kilap=0.0, aniso=0.0, garis=None, kuat=0.2):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*warna, 1)
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Sheen Weight"].default_value = kilap
    p.inputs["Sheen Roughness"].default_value = 0.35
    p.inputs["Anisotropic"].default_value = aniso
    if aniso:
        t = N.new("ShaderNodeTangent")
        t.direction_type, t.axis = "RADIAL", "Z"
        L.new(t.outputs["Tangent"], p.inputs["Tangent"])
    if garis:
        c = N.new("ShaderNodeTexCoord")
        g = N.new("ShaderNodeMapping")
        g.inputs["Scale"].default_value = garis
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 3
        b = N.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = kuat, 0.0006
        L.new(c.outputs["UV"], g.inputs["Vector"])
        L.new(g.outputs["Vector"], n.inputs["Vector"])
        L.new(n.outputs["Fac"], b.inputs["Height"])
        L.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def topi(pusat, lebar, dalam, miring=-7.0, serong=3.0, tinggi=0.158, tepi=0.050):
    """pusat = tengah lubang topi; lebar, dalam = setengah ukuran kepala di garis topi (sudah termasuk rambut)."""
    n = 128
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    sutra = bahan("topi_sutra", (0.0065, 0.006, 0.0075), 0.30, 0.35, 0.65, (420, 14, 1), 0.35)
    pita = bahan("topi_pita", (0.21, 0.010, 0.016), 0.42, 0.25, 0.0, (6, 46, 1), 0.7)
    kulit = bahan("topi_dalam", (0.10, 0.045, 0.02), 0.55)
    O = []

    def cincin(r, z, tambah=0.0):
        return np.stack([c * (lebar * r + tambah), s * (dalam * r + tambah), np.full(n, z)], 1)

    pr = [(1.0, 0.0), (0.992, 0.015), (0.975, 0.045), (0.962, 0.075), (0.966, 0.105), (0.995, 0.132), (1.028, 0.150)]
    pr += [
        (1.038, 0.1545),
        (1.036, 0.1575),
        (1.02, 0.1592),
        (0.99, 0.1597),
        (0.7, 0.1605),
        (0.35, 0.161),
        (0.001, 0.161),
    ]
    O.append(jala("topi_badan", np.array([cincin(r, z * tinggi / 0.16) for r, z in pr]), bahan=sutra))
    # tepi: sisi kiri kanan melengkung naik, depan belakang turun sedikit
    naik = np.abs(c) ** 2.2
    P = []
    lap = [(0.0, 0.0), (0.12, -0.0012), (0.35, -0.0016), (0.6, 0.0005), (0.8, 0.004), (0.92, 0.0072), (1.0, 0.0098)]
    for t, z in lap:
        q = cincin(1.0, 0.0, tepi * t * (1 - 0.0 * naik))
        q[:, :2] -= np.stack([c, s], 1) * (0.007 * naik * t**3)[:, None]
        q[:, 2] = z * (0.35 + 1.0 * naik) + 0.020 * naik * t**2.4 - 0.007 * (1 - naik) * t**1.5
        P.append(q)
    P = np.array(P)
    b = jala("topi_tepi", P, bahan=sutra)
    m = b.modifiers.new("tebal", "SOLIDIFY")
    m.thickness, m.offset = 0.0028, -1
    O.append(b)
    # bis di ujung tepi
    U, V = P[-1], P[-2]
    luar = (U - V) / np.linalg.norm(U - V, axis=1, keepdims=True)
    atas = np.cross(np.roll(U, -1, 0) - np.roll(U, 1, 0), luar)
    atas /= np.linalg.norm(atas, axis=1, keepdims=True)
    B = []
    for k in np.linspace(0, 2 * math.pi, 13):
        B.append(U + luar * (0.0022 * math.cos(k)) + atas * (0.0030 * math.sin(k)) - atas * 0.0014)
    O.append(
        jala("topi_bis", np.array(B), bahan=bahan("topi_bis", (0.007, 0.006, 0.008), 0.38, 0.3, 0, (300, 2, 1), 0.5))
    )
    # pita: ikut lengkung badan, tebal tipis
    z = np.linspace(0.0015, 0.043, 9)
    r = np.interp(z, [k[1] * tinggi / 0.16 for k in pr[:7]], [k[0] for k in pr[:7]])
    tb = np.array([0.0004, 0.0017, 0.0020, 0.0021, 0.0021, 0.0021, 0.0020, 0.0017, 0.0004])
    O.append(jala("topi_pita", np.array([cincin(k, h, t) for k, h, t in zip(r, z, tb)]), bahan=pita))
    # simpul pipih di sisi kiri
    for lb, tg, geser in ((0.034, 0.036, 0.0), (0.011, 0.040, 0.0)):
        u = np.linspace(-1, 1, 15)
        w = np.linspace(-1, 1, 9)
        k = 0.0045 if lb > 0.02 else 0.0068
        Q = np.zeros((9, 15, 3))
        for i, y in enumerate(w):
            sud = u * lb / dalam
            tebal = k * (1 - 0.75 * np.abs(u) ** 6) * (1 - 0.6 * abs(y) ** 6) - 0.0014 * np.cos(u * 9) * (lb > 0.02)
            rr = lebar * 0.985 + tebal
            Q[i] = np.stack([rr * np.cos(sud), (dalam * 0.985 + tebal) * np.sin(sud), 0.0225 + y * tg / 2 + 0 * u], 1)
        o = jala("topi_simpul", Q, tutup_u=False, bahan=pita)
        d = o.modifiers.new("tebal", "SOLIDIFY")
        d.thickness = 0.0016
        O.append(o)
    # sabuk kulit di dalam
    O.append(jala("topi_dalam", np.array([cincin(0.985, h) for h in (0.0, 0.02, 0.04)]), bahan=kulit))
    for o in O:
        if o.name.startswith(("topi_badan", "topi_tepi", "topi_pita", "topi_simpul", "topi_bis")):
            q = o.modifiers.new("halus", "SUBSURF")
            q.levels = q.render_levels = 1
    M = letak(pusat, miring, serong)
    for o in O:
        o.matrix_world = M
    return O


def letak(pusat, miring=-7.0, serong=3.0):
    a = Matrix.Translation(pusat) @ Matrix.Rotation(math.radians(serong), 4, "Y")
    return a @ Matrix.Rotation(math.radians(miring), 4, "X")


def rapikan(o, M, lebar, dalam, dahi=True):
    """Rambut di dalam topi ditekan ke dinding topi; helai yang jatuh di dahi dibuang."""
    d = o.data
    P = np.empty(len(d.points) * 3, "f4")
    d.points.foreach_get("position", P)
    P = P.reshape(-1, 3)
    W = np.array(o.matrix_world)
    I = np.array(M.inverted())
    q = (P @ W[:3, :3].T + W[:3, 3]) @ I[:3, :3].T + I[:3, 3]
    awal = np.array([c.first_point_index for c in d.curves])
    jml = np.array([c.points_length for c in d.curves])
    akar = q[awal]
    buang = akar[:, 2] > 0.028
    if dahi:
        buang |= (akar[:, 1] < -dalam * 0.62) & (akar[:, 2] > -0.03) & (np.abs(akar[:, 0]) < lebar * 0.72)
    masuk = np.clip((q[:, 2] + 0.012) / 0.012, 0, 1)
    r = np.hypot(q[:, 0] / lebar, q[:, 1] / dalam)
    k = np.where(r > 0.955, 0.955 / np.maximum(r, 1e-6), 1)
    q[:, :2] *= (1 - masuk + masuk * k)[:, None]
    q[:, 2] = np.minimum(q[:, 2], 0.05)
    A = np.array(M)
    p = q @ A[:3, :3].T + A[:3, 3]
    B = np.linalg.inv(W)
    P[:] = p @ B[:3, :3].T + B[:3, 3]
    d.points.foreach_set("position", P.ravel())
    d.remove_curves(indices=np.nonzero(buang)[0].tolist())
    d.update_tag()
    print("rambut dalam topi", int(buang.sum()), "dibuang dari", len(jml))


def tongkat(panjang=0.93):
    """Tongkat kayu hitam mengilap, leher perak berukir, kepala bulat emas. Pangkal = puncak kepala, sumbu z."""
    n = 64
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    kayu = bahan("tongkat_kayu", (0.012, 0.006, 0.004), 0.16)
    kayu.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.8
    emas = bahan("tongkat_emas", (0.86, 0.56, 0.22), 0.20)
    perak = bahan("tongkat_perak", (0.72, 0.70, 0.67), 0.24)
    for m in (emas, perak):
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1

    def putar(nama, pr, b, ukir=None):
        P = []
        for r, z in pr:
            q = r + (ukir(a, z) if ukir else 0)
            P.append(np.stack([c * q, s * q, np.full(n, -z)], 1))
        o = jala(nama, np.array(P), bahan=b)
        o.data.flip_normals()
        h = o.modifiers.new("halus", "SUBSURF")
        h.levels = h.render_levels = 1
        return o

    bola = [(0.0225 * math.sin(k), 0.0225 - 0.0225 * math.cos(k)) for k in np.linspace(0.01, 2.62, 26)]
    # galur memutar di kepala tongkat
    O = [putar("tongkat_kepala", bola, emas, lambda a, z: 0.0007 * np.cos(12 * a + z * 260) * math.sin(min(1, z / 0.042) * math.pi))]
    leher = [(0.0112, 0.0415), (0.0135, 0.043), (0.0135, 0.046), (0.0108, 0.048), (0.0104, 0.052), (0.0104, 0.072)]
    leher += [(0.0108, 0.076), (0.0130, 0.078), (0.0130, 0.081), (0.0105, 0.083), (0.0098, 0.0835)]
    O.append(putar("tongkat_leher", leher, perak, lambda a, z: 0.0004 * np.cos(16 * a + z * 700) * (0.053 < z < 0.071)))
    O.append(putar("tongkat_batang", [(0.0094, 0.082), (0.0092, 0.2), (0.0078, 0.6), (0.0070, panjang - 0.03)], kayu))
    ujung = [(0.0072, panjang - 0.032), (0.0080, panjang - 0.031), (0.0076, panjang - 0.004), (0.006, panjang), (0.0001, panjang)]
    O.append(putar("tongkat_ujung", ujung, perak))
    p = bpy.data.objects.new("tongkat", None)
    bpy.context.scene.collection.objects.link(p)
    for o in O:
        o.parent = p
    return p
