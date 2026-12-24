"""Tokoh utama siap tampil: tubuh, pakaian, topi, tongkat, dan geraknya."""

import os

import bpy
import numpy as np
from jalur import KERJA

TOPI = ((0, -0.050, 1.826), 0.0825, 0.106)
MIRING = -5


def naik(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def gerak(r, awal=90, akhir=520):
    """Rekaman m_idle_neutral_08: menoleh, menyentuh topi, memindah beban. Tangan kiri di kepala tongkat."""
    import rekaman as rk
    from topi import letak

    G = rk.pindah(r, "m_idle_neutral_08", awal, akhir)
    n = G["n"]
    t = np.arange(n)
    p = G["pinggul"]
    geser = rk.halus(p - p[0], 14) * [0.45, 0.45, 0]
    puncak = np.array([p[0][0] + 0.35, p[0][1] - 0.19, 0.945]) + geser
    tekuk = {(j, m): v for j in (2, 3, 4, 5) for m, v in ((1, 40 + 3 * j), (2, 46), (3, 26))} | {(1, 1): 6}
    rk.lengan(r, G, "L", puncak + [-0.012, 0.082, 0.030], [0.14, -0.97, -0.20], [0.05, -0.2, -1], [0.75, 0.65, -0.1], 1.0, tekuk)
    # tangan kanan menjepit tepi topi, mengikuti gerak kepala
    W, _, D = rk.dunia(r, G)
    K = W["head"] @ np.linalg.inv(D["head"])
    A = np.array(letak(TOPI[0], MIRING))
    titik = lambda q: np.einsum("nij,j->ni", K, A @ np.array([*q, 1.0]))[:, :3]
    arah = lambda q: np.einsum("nij,j->ni", K[:, :3, :3] @ A[:3, :3], np.array(q, float))
    jepit = titik((-0.118, -0.098, 0.030))
    jari = arah((0.60, 0.22, 0.77))
    jari /= np.linalg.norm(jari, axis=1, keepdims=True)
    k = naik(t, 36, 68) * (1 - naik(t, 124, 158))
    tekuk = {(2, 1): 18, (2, 2): 22, (2, 3): 12, (3, 1): 26, (3, 2): 26, (3, 3): 14, (4, 1): 34, (4, 2): 34, (4, 3): 18}
    tekuk |= {(5, 1): 40, (5, 2): 36, (5, 3): 18, (1, 1): 4, (1, 2): 8}
    rk.lengan(r, G, "R", jepit - jari * 0.165 + arah((-0.02, 0.0, -0.012)), jari, arah((0.72, 0.25, -0.62)), [-0.75, -0.1, -0.7], k, tekuk)
    return G, puncak


def ikut_kepala(r, benda):
    """Benda menempel di tulang kepala tanpa berpindah tempat."""
    from mathutils import Matrix

    b = r.data.bones["head"]
    for o in benda:
        M = o.matrix_world.copy()
        o.parent, o.parent_type, o.parent_bone = r, "BONE", "head"
        o.matrix_parent_inverse = (r.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
        o.matrix_world = M
        o.matrix_basis = M


def pasang_tongkat(puncak, langkah=1.25):
    """Ujung tongkat diam di lantai, kepalanya mengikuti telapak tangan."""
    from mathutils import Vector
    from topi import tongkat

    o = tongkat()
    ujung = puncak[0] * [1, 1, 0] + [0.03, -0.035, 0]
    o.rotation_mode = "QUATERNION"
    for i in range(0, len(puncak), 5):
        a = puncak[i] + [0, 0, 0.0]
        d = Vector(a - ujung)
        o.location = Vector(ujung) + d.normalized() * 0.93
        o.rotation_quaternion = d.to_track_quat("Z", "Y")
        for jalan in ("location", "rotation_quaternion"):
            o.keyframe_insert(jalan, frame=1 + i / langkah)
    return o
