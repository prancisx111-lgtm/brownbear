"""Susunan film pembuka: tiap potong gambar, siapa di mana, gerak apa, dan jalan kameranya.

Panggung dermaga: x = kanan, y = ke arah laut, z = atas, meter, titik nol di tengah kelompok.
"""

import math

import numpy as np
from aksi import FPS, PRA, Pemain, data, halus, lerp, putar, putar_ke
from kamera import DEK, POS, dunia

TEMPAT = {"wanita1": (-1.28, 0.02), "pria1": (0.0, 0.22), "wanita2": (1.26, 0.0), "pria2": (2.42, -0.35)}


def ke_dunia(v):
    v = np.asarray(v, float)
    return dunia(POS[0] + v[..., 1], POS[1] + v[..., 0], DEK + v[..., 2])


# ---------- tangan ----------
def tangan_ke(s, G, sd, R, k):
    h = s.ix[f"hand_{sd}"]
    Q = np.asarray(R) @ np.swapaxes(G[:, h], 1, 2)
    c = np.clip((np.trace(Q, axis1=1, axis2=2) - 1) / 2, -1, 1)
    ax = np.stack([Q[:, 2, 1] - Q[:, 1, 2], Q[:, 0, 2] - Q[:, 2, 0], Q[:, 1, 0] - Q[:, 0, 1]], 1)
    ax /= np.maximum(np.linalg.norm(ax, axis=1), 1e-6)[:, None]
    th = np.arccos(c) * k
    x, y, z = ax.T
    K = np.zeros((len(G), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -z, y, z, -x, -y, x
    Q = np.eye(3) + np.sin(th)[:, None, None] * K + (1 - np.cos(th))[:, None, None] * (K @ K)
    for i in s.K.turunan(h):
        G[:, i] = Q @ G[:, i]


def tongkat(jalan=False, sd="r"):
    def f(s, G, P, t):
        n, sg = len(G), 1 if sd == "r" else -1
        kn, dp, up = s.kanan * sg, s.depan, np.array([0, 0, 1.0])
        hip = P[:, s.ix["pelvis"]]
        if jalan:
            pj = hip @ dp
            v = max((pj[-1] - pj[0]) / (t[-1] - t[0]), 0.2)
            T = 1.05
            u = t / T + 0.3
            q = np.floor(u) + halus(u - np.floor(u), 0.45, 1.0)
            maju = pj[0] + 0.30 + v * T * (q - u[0])
            x = (hip @ s.kanan).mean() * 0.4 + (hip @ s.kanan) * 0.6 + 0.34 * sg
            ujung = maju[:, None] * dp + x[:, None] * s.kanan
            ujung[:, 2] = 0.012 + 0.07 * np.sin(math.pi * np.clip((u - np.floor(u) - 0.45) / 0.55, 0, 1))
            atas = (pj + 0.24)[:, None] * dp + (x + 0.02 * sg)[:, None] * s.kanan
            atas[:, 2] = ujung[:, 2] + 0.8
            d = atas - ujung
            d /= np.linalg.norm(d, axis=1)[:, None]
        else:
            c = P[:, [s.ix["foot_l"], s.ix["foot_r"]]].mean((0, 1))
            ujung = np.tile(c * (1, 1, 0) + kn * 0.36 + dp * 0.26 + up * 0.012, (n, 1))
            a = hip * (1, 1, 0) + kn * 0.30 + dp * 0.22 + up * 0.8
            d = a - ujung
            d /= np.linalg.norm(d, axis=1)[:, None]
        atas = ujung + d * 0.90
        P = s.K.lengan(G, P, sd, atas + up * 0.042 - dp * 0.078 + kn * 0.01, kn * 0.6 - dp * 0.65 - up * 0.35)
        tangan_ke(s, G, sd, s.K.arah_tangan(sd, dp * 0.93 - up * 0.36, -up - dp * 0.3), 1.0)
        s.K.jari(G, sd, 0.62, 0.7)
        P = s.K.letak(G, P[:, s.ix["pelvis"]])
        R = np.tile(putar([0, 0, 1], math.pi + math.atan2(-dp[0], dp[1])), (n, 1, 1))
        R = putar_ke(np.tile(up, (n, 1)), d, 1.0) @ R
        s.alat["tongkat"] = (ujung, R)
        return P

    return f


def pegang_topi(kuat, sd="r", titik=None):
    """Tangan memegang pinggir topi. kuat(t) 0..1."""

    def f(s, G, P, t):
        sg = 1 if sd == "r" else -1
        k = np.broadcast_to(kuat(t) if callable(kuat) else kuat, len(t)).astype(float)
        x, y = titik
        V = np.concatenate([b["V"] for n, b in s.B.items() if n == "topi"])
        q = V[np.argmin((V[:, 0] - x) ** 2 + (V[:, 1] - y) ** 2 + 0.4 * np.maximum(V[:, 2] - s.puncak + 0.06, 0) ** 2)]
        H = G[:, s.ix["head"]]
        o = np.array([q[0], q[1] - s.K.p0("head")[1], 0.0])
        o /= np.linalg.norm(o)
        ke = H @ -o
        up = H @ np.array([0, 0, 1.0])
        tuju = s.titik(G, P, "head", q) - ke * 0.135 - up * 0.022
        P = s.K.lengan(G, P, sd, tuju, s.kanan * sg * 0.9 - np.array([0, 0, 0.55]) + s.depan * 0.1, k)
        tangan_ke(s, G, sd, s.K.arah_tangan(sd, ke + up * 0.12, -up + ke * 0.1), k)
        s.K.jari(G, sd, 0.32, 0.5)
        return s.K.letak(G, P[:, s.ix["pelvis"]])

    return f


def payung(sd="l", miring=(0.10, -0.30), laju=0.5):
    """Payung renda di atas kepala, berputar pelan."""

    def f(s, G, P, t):
        sg = 1 if sd == "r" else -1
        kn, dp, up = s.kanan * sg, s.depan, np.array([0, 0, 1.0])
        b = P[:, s.ix[f"upperarm_{sd}"]]
        g = np.exp(-(np.linspace(-2, 2, 21) ** 2))
        b = np.stack([np.convolve(np.pad(b[:, i], 10, "edge"), g / g.sum(), "valid") for i in range(3)], 1)
        c = b + dp * 0.27 - kn * 0.03 - up * 0.16 + up * 0.012 * np.sin(1.3 * t)[:, None]
        d = up + kn * miring[0] + dp * miring[1] + kn * 0.03 * np.sin(0.9 * t)[:, None]
        d /= np.linalg.norm(d, axis=1)[:, None]
        P = s.K.lengan(G, P, sd, c - dp * 0.082 + kn * 0.024 - up * 0.01, kn * 0.55 - up * 0.9)
        tangan_ke(s, G, sd, s.K.arah_tangan(sd, dp, -kn), 1.0)
        s.K.jari(G, sd, 1.15, 0.8)
        P = s.K.letak(G, P[:, s.ix["pelvis"]])
        R = putar_ke(np.tile(up, (len(t), 1)), d, 1.0) @ np.stack([putar([0, 0, 1], laju * x) for x in t])
        s.alat["payung"] = (c - d * 0.10, R)
        return P

    return f


def lihat(arah, kuat, datar=0.6):
    def f(s, G, P, t):
        s.kepala_datar(G, datar)
        a = np.asarray(arah(t) if callable(arah) else arah, float)
        k = np.broadcast_to(kuat(t) if callable(kuat) else kuat, len(t))
        s.pandang(G, a, k)
        return s.K.letak(G, P[:, s.ix["pelvis"]])

    return f


def urut(*F):
    def f(s, G, P, t):
        for q in F:
            P = q(s, G, P, t)
        return P

    return f


naik = lambda a, b, c=99, d=100: lambda t: halus(t, a, b) * (1 - halus(t, c, d))
ANGIN = (2.3, -1.1, 0.15)  # dari kiri depan

# ---------- potongan ----------
DIAM = {
    "pria1": dict(klip="137_41", mulai=32.0, laju=0.75),
    "wanita1": dict(klip="137_37", mulai=25.6, laju=0.75),
    "wanita2": dict(klip="137_23", mulai=20.5, laju=0.75),
    "pria2": dict(klip="137_28", mulai=14.0, laju=0.65),
}


def berdiri(geser=0.0, **ubah):
    r = {}
    for i, (n, k) in enumerate(DIAM.items()):
        u = ubah.get(n, {})
        r[n] = dict(
            k,
            mulai=k["mulai"] + geser,
            di=TEMPAT[n],
            hadap=u.get("hadap", {"wanita1": 0.12, "pria2": -0.1}.get(n, 0.0)),
            ubah=u.get("ubah"),
            t0=10 * i + geser,
        )
    return r


JALAN = {
    "pria1": dict(
        klip="104_35",
        mulai=2.6,
        di=(0.0, -3.6),
        gerak="gerak",
        laju=0.85,
        ubah=urut(lihat((0, 1, 0), 0.7), tongkat(True)),
    ),
    "wanita1": dict(klip="137_24", mulai=2.2, di=(-1.28, -4.3), gerak="gerak", laju=0.85, ubah=lihat((0.2, 1, 0), 0.6)),
    "wanita2": dict(
        klip="137_38", mulai=2.6, di=(1.26, -4.9), gerak="gerak", laju=0.85, ubah=lihat((0, 1, 0), 0.6), t0=3.0
    ),
    "pria2": dict(
        klip="137_29", mulai=2.4, di=(2.18, -4.4), gerak="gerak", laju=0.72, ubah=lihat((0, 1, 0), 0.6), t0=5.0
    ),
}
"""kamera: detik, posisi, titik pandang, sudut lensa (derajat). Dua potong pertama memakai koordinat kota (a, b, z)."""
POTONG = [
    dict(
        nama="awan",
        lama=7.5,
        kota=True,
        kamera=[
            (0, (-150, 118, 160), (500, 40, 128), 50),
            (2.5, (-106, 106, 154), (500, 28, 118), 51),
            (5, (-58, 92, 143), (480, 16, 92), 53),
            (7.5, (-4, 80, 110), (440, 6, 40), 55),
        ],
        terang=0.40,
    ),
    dict(
        nama="kota",
        lama=9.0,
        kota=True,
        kamera=[
            (0, (150, -20, 58), (470, -10, 6), 54),
            (2.4, (208, -11, 48), (508, -22, -6), 54),
            (4.9, (280, -7, 29), (522, -34, -14), 52),
            (7.2, (346, -20, 10), (526, -38, -21), 50),
            (9.0, (386, -30, -3), (527, -39, -25), 48),
        ],
        tokoh={k: dict(v, di=(v["di"][0], v["di"][1] - 11)) for k, v in JALAN.items()},
        terang=0.36,
    ),
    dict(
        nama="langkah",
        lama=3.6,
        kamera=[
            (0, (-2.15, 0.35, 0.22), (-0.35, -2.9, 0.50), 48),
            (3.6, (-2.05, 0.95, 0.30), (-0.45, -1.5, 0.52), 48),
        ],
        tokoh=JALAN,
        fokus="wanita1",
        fokus_tulang="calf_r",
        terang=0.62,
        bukaan=4.0,
    ),
    dict(
        nama="nyonya",
        lama=3.6,
        kamera=[
            (0, (-2.45, 1.95, 1.50), (-1.20, 0.02, 1.60), 33),
            (3.6, (-2.05, 1.92, 1.50), (-1.24, 0.04, 1.62), 31),
        ],
        tokoh=berdiri(
            3.2,
            wanita1=dict(
                ubah=urut(
                    lihat(lambda t: np.stack([-0.75 + 0.6 * halus(t, 0.8, 2.6), 1 + 0 * t, 0.05 + 0 * t], 1), 0.85),
                    pegang_topi(1.0, "l", (0.19, -0.06)),
                )
            ),
            pria1=dict(ubah=urut(lihat((0.1, 1, 0.0), 0.7), tongkat())),
            wanita2=dict(ubah=urut(lihat((0, 1, 0), 0.7), payung())),
            pria2=dict(ubah=lihat((0, 1, 0), 0.7)),
        ),
        fokus="wanita1",
        terang=0.62,
        bukaan=2.6,
    ),
    dict(
        nama="payung",
        lama=3.6,
        kamera=[
            (0, (2.35, 3.05, 1.42), (1.62, 0.05, 1.60), 41),
            (3.6, (1.95, 3.0, 1.46), (1.58, 0.05, 1.62), 40),
        ],
        tokoh=berdiri(
            2.2,
            wanita1=dict(ubah=lihat((0, 1, 0), 0.7)),
            pria1=dict(ubah=urut(lihat((0.1, 1, 0.0), 0.7), tongkat())),
            wanita2=dict(
                ubah=urut(
                    lihat(lambda t: np.stack([0.75 - 0.55 * halus(t, 0.6, 2.4), 1 + 0 * t, 0.06 + 0 * t], 1), 0.8),
                    payung(),
                )
            ),
            pria2=dict(ubah=lihat((-0.1, 1, 0), 0.8)),
        ),
        fokus="wanita2",
        terang=0.62,
        bukaan=3.2,
    ),
    dict(
        nama="tuan",
        lama=4.2,
        kamera=[
            (0, (0.75, 2.6, 1.40), (0.02, 0.35, 1.70), 35),
            (4.2, (0.42, 2.3, 1.45), (-0.02, 0.35, 1.76), 32),
        ],
        tokoh=berdiri(
            1.5,
            wanita1=dict(ubah=lihat((0, 1, 0), 0.7)),
            pria1=dict(
                ubah=urut(
                    lihat(
                        lambda t: np.stack(
                            [
                                0.15 + 0.2 * halus(t, 2.2, 3.4),
                                1 + 0 * t,
                                -0.42 * halus(t, 0.2, 1.1) * (1 - halus(t, 1.9, 3.0)) + 0.02,
                            ],
                            1,
                        ),
                        0.95,
                    ),
                    tongkat(),
                    pegang_topi(naik(-0.1, 1.0, 2.6, 3.9), "l", (0.10, -0.13)),
                )
            ),
            wanita2=dict(ubah=urut(lihat((0, 1, 0), 0.7), payung())),
            pria2=dict(ubah=lihat((0, 1, 0), 0.7)),
        ),
        fokus="pria1",
        terang=0.62,
        bukaan=2.4,
    ),
    dict(
        nama="ujung",
        lama=10.0,
        kamera=[
            (0, (2.1, -9.8, 0.50), (0.45, 0.4, 1.22), 45),
            (3.2, (1.35, -9.0, 0.86), (0.45, 0.4, 1.40), 45),
            (6.6, (0.75, -8.4, 1.22), (0.45, 0.4, 1.74), 45),
            (10.0, (0.50, -8.0, 1.38), (0.45, 0.4, 1.88), 45),
        ],
        tokoh=berdiri(
            0.4,
            wanita1=dict(ubah=urut(lihat((0.1, 1, 0), 0.7), pegang_topi(naik(0.6, 1.8, 6.5, 8.0), "r", (-0.19, 0.02)))),
            pria1=dict(
                ubah=urut(
                    lihat(lambda t: np.stack([-1.0 + 0 * t, 0.42 + 0 * t, 0 * t], 1), naik(2.4, 4.0, 7.0, 8.6)),
                    tongkat(),
                )
            ),
            wanita2=dict(ubah=urut(lihat((0.0, 1, 0), 0.7), payung())),
            pria2=dict(ubah=lihat((-0.3, 1, 0), 0.7)),
        ),
        fokus="pria1",
        fokus_tulang="spine_03",
        terang=0.27,
        bukaan=5.6,
        judul=(4.6, 6.4),
    ),
]
m = 0
for q in POTONG:
    q["mulai"], q["n"] = m, round(q["lama"] * FPS)
    m += q["n"]
JUMLAH = m


def potong(f):
    """Potongan gambar yang berisi frame f, dan nomor frame di dalamnya."""
    q = next(q for q in POTONG if q["mulai"] <= f < q["mulai"] + q["n"])
    return q, f - q["mulai"]


def _mulus(x, Y, q):
    """Lengkung kubik lewat semua kunci, laju awal dan akhir mengikuti kunci terdekat."""
    if len(x) == 2:
        k = ((q - x[0]) / (x[1] - x[0]))[:, None]
        return Y[0] + (Y[1] - Y[0]) * k
    m = np.gradient(Y, x, axis=0)
    m[0], m[-1] = (Y[1] - Y[0]) / (x[1] - x[0]), (Y[-1] - Y[-2]) / (x[-1] - x[-2]) * 0.6
    i = np.clip(np.searchsorted(x, q, "right") - 1, 0, len(x) - 2)
    h = (x[i + 1] - x[i])[:, None]
    t = ((q - x[i]) / h[:, 0])[:, None]
    return (
        (2 * t**3 - 3 * t**2 + 1) * Y[i]
        + (t**3 - 2 * t**2 + t) * h * m[i]
        + (-2 * t**3 + 3 * t**2) * Y[i + 1]
        + (t**3 - t**2) * h * m[i + 1]
    )


def jalur(q):
    """Posisi, arah depan, arah atas, sudut lensa (radian) tiap frame potongan, satu frame ekstra di kedua ujung."""
    w = q.get("kota") and dunia or None
    x = np.array([k[0] for k in q["kamera"]], float)
    Y = np.array(
        [
            [*(dunia(*k[1]) if w else ke_dunia(k[1])), *(dunia(*k[2]) if w else ke_dunia(k[2])), k[3]]
            for k in q["kamera"]
        ]
    )
    t = np.arange(-1, q["n"] + 1) / FPS
    S = _mulus(x, Y, t)
    p, d = S[:, :3].copy(), S[:, 3:6] - S[:, :3]
    d /= np.linalg.norm(d, axis=1)[:, None]
    # getar halus kamera yang dipegang orang
    g = q["mulai"] * 0.37
    r = lambda a, b, c: np.sin(a * t + g + c) * 0.6 + np.sin(b * t + 2 * g + 1.7 * c) * 0.4
    ka = np.cross(d, [0, 0, 1.0])
    ka /= np.linalg.norm(ka, axis=1)[:, None]
    at = np.cross(ka, d)
    sd = np.radians(S[:, 6])
    d = d + (ka * r(1.1, 2.9, 0)[:, None] + at * r(0.9, 2.3, 2)[:, None]) * 0.0045 * (sd / 0.8)[:, None]
    d /= np.linalg.norm(d, axis=1)[:, None]
    m = 0.006 * r(0.7, 1.6, 4)
    if q.get("kota"):  # miring pelan saat berbelok
        v = np.gradient(np.arctan2(d[:, 0], d[:, 1]), 1 / FPS)
        m = m + np.clip(v * 0.9, -0.12, 0.12)
    ka = np.cross(d, [0, 0, 1.0])
    ka /= np.linalg.norm(ka, axis=1)[:, None]
    at = np.cross(ka, d)
    at = at * np.cos(m)[:, None] + ka * np.sin(m)[:, None]
    return p, d, at, sd


def pemain(q, sampai=None):
    """Siapkan semua tokoh di potongan ini."""
    return {n: Pemain(n).mainkan(q["n"], angin=ANGIN, **k) for n, k in q.get("tokoh", {}).items()}


__all__ = ["DEK", "FPS", "JUMLAH", "POS", "POTONG", "PRA", "data", "jalur", "ke_dunia", "lerp", "pemain", "potong"]
