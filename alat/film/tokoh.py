"""Empat tokoh Belle Époque dari bentuk sederhana (numpy murni). Untuk demo gerak kamera, belum untuk game.

Sumbu tiap tokoh: X kanan, Y ke depan, Z atas, satuan meter. Tiap titik punya bobot angin.
"""

import math

import numpy as np

HITAM = (0.012, 0.012, 0.015)
KULIT = (0.52, 0.30, 0.21)
EMAS = (0.75, 0.50, 0.16)
PUTIH = (0.62, 0.58, 0.52)


class Bentuk:
    def __init__(s):
        s.V, s.F, s.A, s.W, s.n = [], [], [], [], 0

    def kisi(s, P, warna, kasar=0.6, logam=0.0, tutup=False, angin=0.0):
        P = np.asarray(P, float)
        a, b = P.shape[:2]
        I = np.arange(a * b).reshape(a, b)
        if tutup:
            I = np.hstack([I, I[:, :1]])
        F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)
        s.V.append(P.reshape(-1, 3))
        s.F.append(F + s.n)
        s.A.append(np.tile((*warna, kasar, logam), (len(F), 1)))
        s.W.append(
            np.broadcast_to(np.asarray(angin, float).reshape(-1, 1) if np.ndim(angin) else angin, (a, b)).ravel()
        )
        s.n += a * b

    def badan(s, baris, warna, n=28, lipat=0, dalam=0.0, buka=0.0, angin=None, **k):
        """Irisan mendatar bertumpuk. baris: z, pusat x, pusat y, jari x, jari y. buka: celah di depan (radian)."""
        B = haluskan(np.array(baris, float), 5)
        t = np.linspace(0, 1, len(B))
        if buka:
            th = np.linspace(math.pi / 2 + buka, math.pi / 2 + 2 * math.pi - buka, n)
        else:
            th = np.arange(n) * 2 * math.pi / n
        g = 1 + dalam * (t[:, None] ** 1.2) * np.sin(lipat * th[None] + 1.3 * np.sin(3 * t[:, None])) if lipat else 1
        x = B[:, 1:2] + B[:, 3:4] * np.cos(th)[None] * g
        y = B[:, 2:3] + B[:, 4:5] * np.sin(th)[None] * g
        P = np.stack([x, y, np.broadcast_to(B[:, :1], x.shape)], -1)
        s.kisi(P, warna, tutup=not buka, angin=0 if angin is None else angin * t**1.6, **k)

    def ruas(s, titik, jari, warna, n=14, gepeng=1.0, **k):
        """Lengan, kaki, tongkat: tabung mengikuti lengkung titik."""
        Q = haluskan(np.column_stack([np.array(titik, float), np.array(jari, float)]), 6)
        p, r = Q[:, :3], Q[:, 3]
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        u = np.cross(d[0], [0, 1.0, 0.1])
        P = []
        th = np.arange(n) * 2 * math.pi / n
        # ujungnya dibulatkan
        isi = [(p[0] - d[0] * r[0] * 0.5, d[0], r[0] * 0.05), (p[0] - d[0] * r[0] * 0.3, d[0], r[0] * 0.75)]
        isi += list(zip(p, d, r))
        isi += [(p[-1] + d[-1] * r[-1] * 0.3, d[-1], r[-1] * 0.75), (p[-1] + d[-1] * r[-1] * 0.5, d[-1], r[-1] * 0.05)]
        for c, a, q in isi:
            u = u - a * u.dot(a)
            u /= np.linalg.norm(u)
            v = np.cross(a, u)
            P.append(c + q * (np.cos(th)[:, None] * u + gepeng * np.sin(th)[:, None] * v))
        s.kisi(P, warna, tutup=True, **k)

    def bola(s, c, r, warna, n=18, m=11, **k):
        ph, th = np.linspace(0.02, math.pi - 0.02, m), np.arange(n) * 2 * math.pi / n
        P = np.stack(
            [
                c[0] + r[0] * np.sin(ph)[:, None] * np.cos(th),
                c[1] + r[1] * np.sin(ph)[:, None] * np.sin(th),
                c[2] + r[2] * np.cos(ph)[:, None] * np.ones(n),
            ],
            -1,
        )
        s.kisi(P, warna, tutup=True, **k)

    def putar(s, profil, c, warna, miring=(0, 0), lonjong=1.12, n=32, **k):
        """Topi: profil (jari, tinggi) diputar, lalu dimiringkan (depan, samping)."""
        th = np.arange(n) * 2 * math.pi / n
        p = np.array(profil, float)
        P = np.stack(
            [p[:, :1] * np.cos(th), p[:, :1] * np.sin(th) * lonjong, np.broadcast_to(p[:, 1:], (len(p), n))], -1
        )
        a, b = miring
        X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        s.kisi(P @ (Y @ X).T + np.array(c), warna, tutup=True, **k)

    def pita(s, awal, panjang, lebar, t, warna, arah=(1, -0.25, -0.1), fase=0.0, runcing=0.6, **k):
        """Syal, rambut, dan bulu yang berkibar searah angin."""
        u = np.linspace(0, 1, 22)[:, None]
        d = np.array(arah, float) / np.linalg.norm(arah)
        g = np.sin(7 * u - 6.5 * t + fase) * 0.10 * u + np.sin(13 * u - 9 * t + fase * 2) * 0.03 * u
        g2 = np.cos(6 * u - 5 * t + fase) * 0.07 * u
        P = np.array(awal) + d * u * panjang + g * np.array([0, 0.3, 1.0]) + g2 * np.array([0.0, 1.0, 0.2])
        L = lebar * (1 - runcing * u**2) / 2
        s.kisi(np.stack([P + L * [0, 0.25, 1], P + L * 0.2 * [0, 1, 0], P - L * [0, 0.25, 1]], 1), warna, **k)

    def hasil(s):
        return np.concatenate(s.V), np.concatenate(s.F), np.concatenate(s.A), np.concatenate(s.W)


def haluskan(P, n):
    out = []
    for i in range(len(P) - 1):
        b, c = P[i], P[i + 1]
        a = P[i - 1] if i else 2 * b - c
        d = P[i + 2] if i + 2 < len(P) else 2 * c - b
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3)
            )
    return np.array([*out, P[-1]])


def kepala(b, z, sk=1.0, rambut=(0.05, 0.03, 0.02)):
    b.ruas([(0, -0.005, z - 0.17), (0, 0.005, z - 0.07)], [0.05 * sk, 0.048 * sk], KULIT)
    b.bola((0, 0, z), (0.074 * sk, 0.094 * sk, 0.113 * sk), KULIT, kasar=0.5)
    b.bola((0, 0.026, z - 0.055), (0.052 * sk, 0.064 * sk, 0.055 * sk), KULIT, kasar=0.5)
    b.bola((0, 0.098 * sk, z - 0.012), (0.012, 0.017, 0.024), KULIT, n=8, m=6)
    b.bola((0, -0.02, z + 0.014), (0.083 * sk, 0.094 * sk, 0.112 * sk), rambut, kasar=0.4)


def kaki(b, z, warna, buka=0.12, maju=0.05):
    for s, y in ((-1, maju), (1, -0.02)):
        b.ruas(
            [(s * 0.085, 0, z), (s * (0.085 + buka) / 1.75, y * 0.7 + 0.015, z * 0.53), (s * buka, y, 0.09)],
            [0.098, 0.072, 0.06],
            warna,
        )
        b.ruas([(s * buka, y - 0.05, 0.045), (s * (buka + 0.03), y + 0.17, 0.035)], [0.05, 0.042], HITAM, kasar=0.2)


def pria_utama(t):
    b = Bentuk()
    kaki(b, 0.95, (0.016, 0.016, 0.02), 0.15, 0.09)
    b.badan(
        [
            (0.92, 0, 0, 0.165, 0.115),
            (1.08, 0, 0, 0.15, 0.11),
            (1.25, 0, 0, 0.185, 0.128),
            (1.38, 0, 0, 0.2, 0.124),
            (1.46, 0, -0.005, 0.17, 0.095),
            (1.5, 0, -0.01, 0.1, 0.075),
            (1.54, 0, -0.01, 0.064, 0.062),
        ],
        HITAM,
        kasar=0.55,
    )
    b.badan([(1.5, 0, -0.005, 0.066, 0.064), (1.57, 0, -0.002, 0.058, 0.057)], PUTIH)  # kerah
    # ekor jas panjang, terbuka di depan
    b.badan(
        [
            (1.1, 0, 0, 0.156, 0.116),
            (0.95, 0, -0.01, 0.182, 0.135),
            (0.72, 0, -0.03, 0.215, 0.165),
            (0.46, 0, -0.06, 0.255, 0.2),
        ],
        HITAM,
        n=40,
        lipat=9,
        dalam=0.07,
        buka=0.55,
        angin=0.24,
        kasar=0.55,
    )
    # tangan kanan di tongkat, tangan kiri di saku
    b.ruas([(0.19, 0, 1.425), (0.3, -0.03, 1.17), (0.335, 0.12, 0.985)], [0.068, 0.054, 0.042], HITAM, kasar=0.55)
    b.bola((0.34, 0.145, 0.965), (0.036, 0.045, 0.04), PUTIH)
    b.ruas([(-0.19, 0, 1.425), (-0.33, -0.09, 1.16), (-0.2, 0.03, 0.95)], [0.068, 0.054, 0.044], HITAM, kasar=0.55)
    b.ruas([(0.34, 0.15, 0.93), (0.375, 0.2, 0.02)], [0.011, 0.009], (0.03, 0.012, 0.008), n=8, kasar=0.2)
    b.bola((0.339, 0.148, 0.955), (0.023, 0.023, 0.023), EMAS, kasar=0.2, logam=1)
    kepala(b, 1.665)
    c, m = (0, -0.008, 1.735), (-0.05, 0.07)
    b.putar(
        [
            (0.001, 0.2),
            (0.098, 0.2),
            (0.106, 0.194),
            (0.1, 0.12),
            (0.091, 0.04),
            (0.092, 0.004),
            (0.14, 0.004),
            (0.156, 0.018),
            (0.15, -0.002),
            (0.09, -0.008),
        ],
        c,
        HITAM,
        m,
        kasar=0.28,
    )
    b.putar([(0.0935, 0.004), (0.0935, 0.036)], c, (0.16, 0.01, 0.012), m, kasar=0.35)
    return b.hasil()


def pria_kedua(t):
    b = Bentuk()
    C = (0.05, 0.036, 0.026)
    kaki(b, 0.98, (0.03, 0.028, 0.03), 0.17, 0.02)
    b.badan(
        [
            (1.56, 0, -0.01, 0.07, 0.066),
            (1.5, 0, -0.005, 0.17, 0.1),
            (1.4, 0, 0, 0.215, 0.14),
            (1.12, 0, 0, 0.195, 0.145),
            (0.85, 0, -0.01, 0.23, 0.175),
            (0.4, 0, -0.04, 0.3, 0.23),
        ],
        C,
        n=40,
        lipat=8,
        dalam=0.06,
        angin=0.15,
        kasar=0.8,
    )
    b.badan(  # jubah bahu
        [
            (1.55, 0, -0.01, 0.075, 0.07),
            (1.47, 0, 0, 0.215, 0.13),
            (1.32, 0, 0, 0.285, 0.185),
            (1.14, 0, -0.01, 0.31, 0.22),
        ],
        (0.062, 0.045, 0.032),
        n=40,
        lipat=10,
        dalam=0.05,
        angin=0.1,
        kasar=0.8,
    )
    for s in (-1, 1):  # tangan di belakang punggung
        b.ruas(
            [(s * 0.21, 0, 1.43), (s * 0.33, -0.1, 1.16), (s * 0.05, -0.25, 1.0)], [0.075, 0.062, 0.046], C, kasar=0.8
        )
    b.bola((0, -0.265, 1.0), (0.055, 0.04, 0.045), (0.05, 0.03, 0.02))
    b.badan([(1.51, 0, 0, 0.1, 0.095), (1.6, 0, 0, 0.082, 0.082)], (0.3, 0.035, 0.03), kasar=0.9)
    b.pita((0.05, -0.08, 1.55), 0.85, 0.15, t, (0.3, 0.035, 0.03), fase=1.0, runcing=0.2, kasar=0.9)
    kepala(b, 1.735, 1.03, (0.12, 0.1, 0.085))
    b.putar(
        [
            (0.001, 0.125),
            (0.05, 0.118),
            (0.085, 0.09),
            (0.1, 0.045),
            (0.097, 0.004),
            (0.128, 0.004),
            (0.142, 0.016),
            (0.136, -0.004),
            (0.09, -0.006),
        ],
        (0, -0.008, 1.795),
        (0.03, 0.022, 0.018),
        (-0.04, -0.03),
        kasar=0.6,
    )
    return b.hasil()


def gaun(b, warna, z, lebar, angin, lipat=14):
    b.badan(
        [
            (z, 0, 0, 0.108, 0.092),
            (z - 0.1, 0, -0.035, 0.155, 0.135),
            (z - 0.24, 0, -0.085, 0.2, 0.19),
            (z - 0.55, 0, -0.1, 0.26 * lebar, 0.27 * lebar),
            (z - 0.86, 0, -0.12, 0.34 * lebar, 0.36 * lebar),
            (0.01, 0, -0.17, 0.43 * lebar, 0.47 * lebar),
        ],
        warna,
        n=84,
        lipat=lipat,
        dalam=0.075,
        angin=angin,
        kasar=0.45,
    )


def dada(b, warna, z):
    b.badan(
        [
            (z - 0.02, 0, 0, 0.108, 0.092),
            (z + 0.12, 0, 0.004, 0.135, 0.112),
            (z + 0.24, 0, 0.018, 0.156, 0.126),
            (z + 0.33, 0, 0.004, 0.15, 0.094),
            (z + 0.375, 0, -0.005, 0.105, 0.072),
            (z + 0.41, 0, -0.008, 0.052, 0.052),
        ],
        warna,
        kasar=0.45,
    )


def wanita_utama(t):
    b = Bentuk()
    M, H = (0.2, 0.012, 0.022), (0.035, 0.018, 0.012)
    gaun(b, M, 1.06, 1.0, 0.2)
    dada(b, M, 1.06)
    b.badan([(1.045, 0, 0, 0.114, 0.098), (1.085, 0, 0, 0.113, 0.097)], EMAS, kasar=0.3, logam=0.8)
    # tangan kanan menahan topi, tangan kiri di pinggang
    b.ruas([(0.15, 0, 1.39), (0.27, -0.01, 1.42), (0.37, 0.0, 1.53)], [0.075, 0.09, 0.045], M, kasar=0.45)
    b.ruas([(0.37, 0, 1.53), (0.3, 0.02, 1.66), (0.225, 0.03, 1.735)], [0.042, 0.034, 0.026], HITAM, kasar=0.4)
    b.bola((0.215, 0.035, 1.75), (0.03, 0.035, 0.035), HITAM, kasar=0.4)
    b.ruas([(-0.15, 0, 1.39), (-0.24, -0.03, 1.31), (-0.31, -0.07, 1.18)], [0.075, 0.09, 0.045], M, kasar=0.45)
    b.ruas([(-0.31, -0.07, 1.18), (-0.13, 0.06, 1.03)], [0.042, 0.03], HITAM, kasar=0.4)
    kepala(b, 1.635, 0.93, H)
    b.bola((0, -0.065, 1.63), (0.07, 0.06, 0.07), H, kasar=0.4)
    c, m = (0.01, -0.01, 1.715), (-0.12, 0.22)
    b.putar(
        [
            (0.001, 0.1),
            (0.075, 0.098),
            (0.092, 0.075),
            (0.092, 0.012),
            (0.17, 0.004),
            (0.255, 0.028),
            (0.268, 0.02),
            (0.17, -0.008),
            (0.08, -0.01),
        ],
        c,
        HITAM,
        m,
        lonjong=1.0,
        kasar=0.5,
    )
    for k in range(9):
        a = k * 0.55 - 2.6
        b.bola(
            (c[0] + 0.105 * math.cos(a), c[1] + 0.105 * math.sin(a), c[2] + 0.045 - 0.022 * math.cos(a)),
            (0.03, 0.03, 0.026),
            (0.35, 0.02, 0.03),
            n=9,
            m=6,
        )
    for k in range(3):
        b.pita(
            (0.04, -0.09, 1.79), 0.42 + 0.06 * k, 0.1, t, (0.03, 0.028, 0.035), (0.9, -0.5, 0.45 - 0.25 * k), k * 1.1
        )
    return b.hasil()


def wanita_kedua(t):
    b = Bentuk()
    N, K, H = (0.022, 0.04, 0.085), (0.5, 0.44, 0.35), (0.2, 0.07, 0.025)
    gaun(b, N, 1.02, 0.8, 0.17, 12)
    dada(b, K, 1.02)
    b.badan(  # rompi pendek
        [
            (1.0, 0, 0, 0.122, 0.106),
            (1.05, 0, 0, 0.114, 0.098),
            (1.15, 0, 0.004, 0.141, 0.118),
            (1.26, 0, 0.016, 0.162, 0.131),
        ],
        N,
        kasar=0.6,
    )
    b.ruas([(0.145, 0, 1.345), (0.23, 0.0, 1.26), (0.27, 0.0, 1.13)], [0.07, 0.078, 0.042], K)
    b.ruas([(0.27, 0, 1.13), (0.12, 0.17, 1.17)], [0.04, 0.028], K)
    b.bola((0.105, 0.185, 1.18), (0.028, 0.034, 0.034), KULIT)
    b.ruas([(0.1, 0.19, 1.05), (0.1, 0.2, 1.3)], [0.004, 0.004], (0.04, 0.09, 0.02), n=6)
    b.bola((0.1, 0.2, 1.32), (0.034, 0.034, 0.03), (0.45, 0.015, 0.02), n=10, m=7)
    b.ruas([(-0.145, 0, 1.345), (-0.22, -0.01, 1.25), (-0.27, -0.02, 1.1)], [0.07, 0.078, 0.042], K)
    b.ruas([(-0.27, -0.02, 1.1), (-0.3, 0.03, 0.86)], [0.04, 0.028], K)
    b.bola((-0.303, 0.035, 0.835), (0.028, 0.034, 0.04), KULIT)
    b.putar(  # topi jerami di tangan
        [(0.001, 0.07), (0.088, 0.07), (0.088, 0.006), (0.155, 0.006), (0.155, -0.004), (0.08, -0.004)],
        (-0.33, 0.05, 0.7),
        (0.5, 0.36, 0.17),
        (0.2, -1.35),
        lonjong=1.0,
        kasar=0.8,
    )
    kepala(b, 1.59, 0.92, H)
    for k in range(9):
        a = k * 0.35 - 1.4
        b.pita(
            (0.05 * math.sin(a), -0.075, 1.63 - 0.022 * k),
            0.5 - 0.02 * k,
            0.075,
            t,
            H,
            (0.9, -0.45, -0.22 - 0.06 * k),
            k * 0.45,
            0.75,
            kasar=0.4,
        )
    return b.hasil()


# tokoh, geser kanan, geser ke laut, putar badan
BARISAN = [
    (wanita_kedua, -1.7, -0.2, 0.16),
    (pria_utama, -0.5, 0.55, -0.04),
    (wanita_utama, 0.72, 0.0, -0.2),
    (pria_kedua, 1.95, -0.3, 0.1),
]


def semua(t):
    V, F, A, n = [], [], [], 0
    for k, (f, x, y, r) in enumerate(BARISAN):
        v, q, a, w = f(t)
        c, s = math.cos(r), math.sin(r)
        v = v @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + [x, y, 0]
        # angin dari kiri, bergelombang merambat ke bawah kain
        g = np.sin(5.5 * v[:, 2] + 4 * v[:, 0] + 3 * v[:, 1] + 4.6 * t + k) * 0.38
        g2 = np.sin(9 * v[:, 2] - 6 * v[:, 0] + 6.3 * t + 2 * k) * 0.22
        emb = 0.75 + 0.25 * math.sin(0.9 * t + k)
        v = v + w[:, None] * np.stack([emb + g, -0.3 + g2, 0.12 * emb + 0.4 * g], -1)
        v[:, 2] = np.maximum(v[:, 2], 0.004)
        V.append(v)
        F.append(q + n)
        A.append(a)
        n += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(A)
