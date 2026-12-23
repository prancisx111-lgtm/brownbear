"""Benda bergerak di sekitar tokoh: kelopak mawar, camar, balon udara, dan pita di tiang lampu (numpy murni).

Tiap kelas punya .F, .A (warna, kasar, logam per sisi) dan .titik(t) -> titik dunia.
"""

import math

import numpy as np
from kamera import DEK, KANAN, MAJU, POS, dunia

TAU = 2 * math.pi
MATAHARI = np.array([*(MAJU * math.cos(math.radians(9))), math.sin(math.radians(9))])  # sama dengan SUN_EL di bl.py


def halus(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def kisi(m, n, tutup=False):
    I = np.arange(m * n).reshape(m, n)
    if tutup:
        I = np.concatenate([I, I[:, :1]], 1)
    return np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)


class Kelopak:
    """Kelopak terbawa angin di dalam kotak yang berulang. kotak = (x0, x1, y0, y1, z0, z1) panggung."""

    def __init__(
        s, n, kotak, angin=(1.5, -0.75, -0.16), benih=0, ukuran=0.017, pusar=0.5, kota=False, jatuh=0, ikut=False
    ):
        g = np.random.default_rng(benih)
        s.k, s.angin, s.pusar, s.kota, s.n = np.array(kotak, float), np.array(angin), pusar, kota, n
        s.ikut = ikut
        s.r = g.uniform(size=(n, 3))
        s.f = g.uniform(size=(n, 8))
        s.u = ukuran * g.uniform(0.65, 1.35, n)
        s.jatuh = jatuh  # sekian kelopak pertama sudah tergeletak di papan
        u, v = np.meshgrid(np.linspace(-1, 1, 3), np.linspace(-1, 1, 4), indexing="ij")
        w = 0.62 * np.sqrt(np.clip(1.05 - (v * 0.8 - 0.25) ** 2, 0.05, 1))
        s.P = np.stack([u * w, v, 0.42 * u**2 * w + 0.22 * v**2 - 0.2], -1).reshape(-1, 3)
        F = kisi(3, 4)
        s.F = (F[None] + np.arange(n)[:, None, None] * 12).reshape(-1, 4)
        c = np.array([(0.42, 0.008, 0.016), (0.30, 0.004, 0.012), (0.55, 0.030, 0.035), (0.72, 0.42, 0.26)])
        c = c[np.minimum((s.f[:, 7] * 3.35).astype(int), 3)] * (0.75 + 0.5 * s.f[:, 6:7])
        s.A = np.repeat(np.concatenate([c, np.full((n, 1), 0.5), np.zeros((n, 1))], 1), len(F), 0)

    def pusat(s, t):
        a, b = s.k[::2], s.k[1::2]
        L = b - a
        v = s.angin * (0.7 + 0.6 * s.f[:, :1])
        q = a + (s.r * L + v * t) % L
        w = 0.35 * s.pusar
        q = q + w * np.stack(
            [
                np.sin(1.1 * t + 9 * s.f[:, 1] + 0.6 * q[:, 2]) + 0.4 * np.sin(2.7 * t + 9 * s.f[:, 2]),
                np.cos(0.9 * t + 9 * s.f[:, 1] + 0.5 * q[:, 0]),
                0.8 * np.sin(1.3 * t + 9 * s.f[:, 3] + 0.8 * q[:, 0]),
            ],
            1,
        )
        if s.jatuh:
            i = np.arange(s.n) < s.jatuh
            q[i] = (a + s.r * L)[i]
            q[i, 2] = 0.010
        return q

    def titik(s, t, kamera=None, wajah=None):
        q = s.pusat(t)
        if s.ikut and kamera is not None:  # kotak ikut kamera, kelopaknya tetap di tempat
            c = np.array([kamera[:2] @ MAJU, kamera[:2] @ KANAN, kamera[2]])
            L = s.k[1::2] - s.k[::2]
            q = (q - c + L / 2) % L - L / 2 + c
        a = t * (1.2 + 2.6 * s.f[:, 3]) * np.where(s.f[:, 4] > 0.5, 1, -1) + TAU * s.f[:, 2]
        b = t * (0.8 + 2.0 * s.f[:, 5]) + TAU * s.f[:, 1]
        if s.jatuh:
            i = np.arange(s.n) < s.jatuh
            a[i], b[i] = TAU * s.f[i, 2], (s.f[i, 1] - 0.5) * 0.5
        ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
        R = np.stack(
            [np.stack([ca, -sa * cb, sa * sb], 1), np.stack([sa, ca * cb, -ca * sb], 1), np.stack([0 * a, sb, cb], 1)],
            1,
        )
        if s.kota:
            q = dunia(q[:, 0], q[:, 1], q[:, 2])
        else:
            q[:, 2] = np.maximum(q[:, 2], 0.010)
            q = dunia(POS[0] + q[:, 1], POS[1] + q[:, 0], DEK + q[:, 2])
        u = s.u.copy()
        if kamera is not None:  # terlalu dekat lensa: menciut supaya tidak menutup gambar
            e = q - kamera
            u *= halus(np.linalg.norm(e, axis=1), 0.45, 0.9)
            if wajah is not None:  # yang menutup wajah dari kamera atau dari matahari juga menciut
                a = wajah - kamera
                j = np.linalg.norm(a)
                z = e @ a / j
                samping = np.linalg.norm(e - z[:, None] * a / j, axis=1) * j / np.maximum(z, 0.1)
                u *= np.where((z > 0) & (z < j), halus(samping, 0.13, 0.22), 1)
                e = q - wajah
                z = e @ MATAHARI
                u *= np.where(
                    (z > 0) & (z < 4), halus(np.linalg.norm(e - z[:, None] * MATAHARI, axis=1), 0.13, 0.22), 1
                )
        return (q[:, None] + np.einsum("nij,kj->nki", R, s.P) * u[:, None, None]).reshape(-1, 3)


class Camar:
    """Burung camar. jalan(i, t) -> pusat (n,3) dalam (a, b, z)."""

    def __init__(s, n, pusat, sebar, laju, benih=0, ukuran=0.62, putar=0.0, ikut=False):
        s.ikut = ikut  # pusat diukur dari kamera: terbang bersama penonton
        g = np.random.default_rng(benih)
        s.n, s.p, s.v, s.f, s.uk, s.w = (
            n,
            np.array(pusat, float),
            np.array(laju, float),
            g.uniform(size=(n, 6)),
            ukuran,
            putar,
        )
        s.d = g.normal(size=(n, 3)) * np.array(sebar)
        # badan: 5 irisan x 6; sayap: 7 titik rentang x 2
        s.F1 = kisi(5, 6, True)
        s.F2 = kisi(9, 3)
        F = np.concatenate([s.F1, s.F2 + 30])
        s.F = (F[None] + np.arange(n)[:, None, None] * 57).reshape(-1, 4)
        putih, abu, ujung = (0.75, 0.72, 0.68, 0.7, 0), (0.42, 0.42, 0.44, 0.7, 0), (0.05, 0.05, 0.05, 0.7, 0)
        A = [putih] * len(s.F1) + [ujung if q[0] // 3 in (0, 7) else abu for q in s.F2]
        s.A = np.tile(np.array(A), (n, 1))

    def titik(s, t, kamera=None):
        th = s.w * t + TAU * s.f[:, 0]
        if s.w:
            r = np.linalg.norm(s.d[:, :2], axis=1)
            p = s.p + np.stack([r * np.cos(th), r * np.sin(th), s.d[:, 2] + 0.8 * np.sin(0.7 * t + 6 * s.f[:, 1])], 1)
            maju = np.stack([-np.sin(th), np.cos(th), 0 * th], 1) * np.sign(s.w)
        else:
            p = s.p + s.d + s.v * t * (0.85 + 0.3 * s.f[:, 1:2])
            if s.ikut:
                p += np.array([kamera[:2] @ MAJU, kamera[:2] @ KANAN, kamera[2]])
            p[:, 2] += 0.9 * np.sin(0.8 * t + 6 * s.f[:, 2])
            maju = np.tile(np.array([1.0, 0, -0.1]) if s.ikut else s.v / np.linalg.norm(s.v), (s.n, 1))
            maju[:, 1] += 0.25 * np.sin(0.6 * t + 6 * s.f[:, 2])
            maju /= np.linalg.norm(maju, axis=1)[:, None]
        naik = np.array([0, 0, 1.0])
        # kepak: sebagian melayang, sebagian mengepak
        q = np.sin(t * (0.5 + 0.3 * s.f[:, 3]) + TAU * s.f[:, 4])
        k = 0.12 + 0.5 * np.sin(TAU * t * (2.1 + 0.6 * s.f[:, 3]) + TAU * s.f[:, 5]) * halus(q, -0.2, 0.5)
        x = np.linspace(-1, 1, 9)
        ax = np.abs(x)
        V = np.zeros((s.n, 57, 3))
        lx = np.array([-0.42, -0.25, 0.0, 0.25, 0.40])
        rr = np.array([0.015, 0.05, 0.075, 0.055, 0.012])
        a = np.arange(6) * TAU / 6
        V[:, :30] = np.stack(
            [np.repeat(lx, 6), (rr[:, None] * np.cos(a)).ravel(), (rr[:, None] * np.sin(a)).ravel() * 0.9], -1
        )
        sudut = k[:, None] * np.minimum(ax / 0.5, 1) - 0.55 * k[:, None] * np.maximum(ax - 0.5, 0) / 0.5
        z = np.cumsum(np.concatenate([np.zeros((s.n, 1)), np.sin(sudut[:, 5:]) * 0.25], 1), 1)
        z = np.concatenate([z[:, :0:-1], z], 1) + 0.03
        for j, c in enumerate((0.0, 0.55, 1.0)):
            ch = 0.20 * (1 - 0.72 * ax**1.5)
            V[:, 30 + j :: 3] = np.stack(
                [np.tile(0.10 - 0.16 * ax**2 - c * ch, (s.n, 1)), np.tile(x * 1.05, (s.n, 1)), z + 0.012 * (c == 0.55)],
                -1,
            )
        kn = np.cross(maju, naik)
        up = np.cross(kn, maju)
        W = p[:, None] + s.uk * (V[..., :1] * maju[:, None] + V[..., 1:2] * kn[:, None] + V[..., 2:] * up[:, None])
        return dunia(W[..., 0], W[..., 1], W[..., 2]).reshape(-1, 3)


class Balon:
    """Balon udara bergaris dengan keranjang rotan. letak = [(a, b, z, jari-jari, warna1, warna2)]."""

    def __init__(s, letak):
        s.L = letak
        n = 32
        th = np.arange(n) * TAU / n
        u = np.linspace(0, 1, 15)
        z = np.cos(u * math.pi * 0.86)
        r = np.sin(u * math.pi * 0.86) ** 0.92
        r[-1] = 0.20
        z = np.where(u > 0.6, z * 1.0 - 0.42 * ((u - 0.6) / 0.4) ** 2, z)
        B = [
            np.stack(
                [
                    rr * (1 + 0.02 * np.cos(8 * th)) * np.cos(th),
                    rr * (1 + 0.02 * np.cos(8 * th)) * np.sin(th),
                    np.full(n, zz),
                ],
                -1,
            )
            for rr, zz in zip(r, z)
        ]
        V, F, A = [np.concatenate(B)], [kisi(15, n, True)], []
        s.garis = (np.arange(14 * n) % n // 4) % 2
        s.pita = np.arange(14 * n) // n
        k = len(V[0])
        kr = [
            (x, y, zz) for zz in (-2.05, -1.82) for x, y in ((-0.13, -0.13), (0.13, -0.13), (0.13, 0.13), (-0.13, 0.13))
        ]
        V.append(np.array(kr))
        F.append(np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [0, 3, 2, 1]]) + k)
        k += 8
        for i in range(4):
            a, b = (
                np.array(kr[4 + i]),
                np.array(
                    [
                        0.19 * math.cos(math.pi / 4 + i * math.pi / 2 + math.pi),
                        0.19 * math.sin(math.pi / 4 + i * math.pi / 2 + math.pi),
                        z[-1],
                    ]
                ),
            )
            e = np.array([0.008, 0.008, 0])
            V.append(np.array([a - e, a + e, b + e, b - e]))
            F.append(np.arange(4)[None] + k)
            k += 4
        s.V = np.concatenate(V)
        s.F = np.concatenate([np.concatenate(F) + i * len(s.V) for i in range(len(letak))])
        s.A = []
        for *_, w1, w2 in letak:
            c = np.where(s.garis[:, None] == 0, np.array(w1), np.array(w2))
            c = np.where(((s.pita == 6) | (s.pita == 13))[:, None], (0.55, 0.34, 0.10), c)
            A = np.concatenate([c, np.tile((0.22, 0.12, 0.06), (5, 1)), np.tile((0.1, 0.07, 0.04), (4, 1))])
            s.A.append(np.concatenate([A, np.full((len(A), 1), 0.55), np.zeros((len(A), 1))], 1))
        s.A = np.concatenate(s.A)

    def titik(s, t, kamera=None):
        o = []
        for i, (a, b, z, r, *_) in enumerate(s.L):
            q = 0.12 * t + i * 2
            c, d = math.cos(q), math.sin(q)
            g = 0.02 * math.sin(0.7 * t + i)
            V = s.V * r
            V = np.stack([V[:, 0] * c - V[:, 1] * d + g * V[:, 2], V[:, 0] * d + V[:, 1] * c, V[:, 2]], 1)
            o.append(
                dunia(
                    a + V[:, 0] - 0.5 * t, b + V[:, 1] + 0.9 * t, z + V[:, 2] + 0.5 * math.sin(0.4 * t + i) + 0.15 * t
                )
            )
        return np.concatenate(o)


class Pita:
    """Pita sutra merah di tiang lampu. akar = [(a, b, z)] dunia kota."""

    def __init__(s, akar, panjang=1.7, lebar=0.13, angin=(0.92, -0.38)):
        s.akar, s.L, s.l, s.angin = np.array(akar, float), panjang, lebar, np.array(angin)
        s.m, s.n = 34, 4
        s.F = np.concatenate([kisi(s.m, s.n) + i * s.m * s.n for i in range(len(akar))])
        s.A = np.tile((0.32, 0.006, 0.014, 0.4, 0.0), (len(s.F), 1))

    def titik(s, t, kamera=None):
        o = []
        u = np.linspace(0, 1, s.m)
        ds = s.L / (s.m - 1)
        for i, (a, b, z) in enumerate(s.akar):
            fz = i * 2.4
            g = 0.75 + 0.25 * math.sin(0.9 * t + fz)
            # arah tiap ruas: jatuh oleh berat, terangkat angin, bergelombang
            tk = -0.95 + 0.75 * g + 0.45 * u * np.sin(4.2 * t - 7.5 * u + fz) + 0.18 * np.sin(9 * t - 15 * u + fz)
            ay = 0.45 * u * np.sin(3.1 * t - 6 * u + fz * 1.7) + 0.2 * np.sin(7 * t - 12 * u)
            ax = np.cos(tk)
            db, da = (
                s.angin[0] * np.cos(ay) - s.angin[1] * np.sin(ay),
                s.angin[1] * np.cos(ay) + s.angin[0] * np.sin(ay),
            )
            P = np.stack([a + np.cumsum(da * ax) * ds, b + np.cumsum(db * ax) * ds, z + np.cumsum(np.sin(tk)) * ds], 1)
            T = np.gradient(P, axis=0)
            T /= np.linalg.norm(T, axis=1)[:, None]
            pl = 0.9 * np.sin(2.6 * t - 5 * u + fz)
            N = np.stack([-T[:, 1], T[:, 0], 0 * u], 1)
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-3)[:, None]
            B = np.cross(T, N)
            W = N * np.sin(pl)[:, None] + B * np.cos(pl)[:, None]
            l = s.l * (0.35 + 0.65 * halus(u, 0, 0.15)) * (1 - 0.35 * u)
            o.append(
                (P[:, None] + W[:, None] * (np.linspace(-0.5, 0.5, s.n)[:, None] * l[:, None, None])).reshape(-1, 3)
            )
        o = np.concatenate(o)
        return dunia(o[:, 0], o[:, 1], o[:, 2])
