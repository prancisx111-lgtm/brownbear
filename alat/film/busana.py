"""Rancangan busana empat tokoh. Tiap fungsi mengembalikan daftar Bagian (lihat baju.py)."""

import math

import numpy as np
from baju import TAU, Badan, Bagian, bola, bulu, gabung, halus, jala, mawar, normal, pipa, potong, ratakan, tepi

deg = math.radians


def pas(B, nama, bahan, pilih, jarak, f, licin=0, **s):
    """Kain ikut tubuh, digunting menurut f(V diam, bobot lengan)."""
    V, F, W, V0, uv, d = B.lapis(pilih, jarak, licin)
    if f is not None:
        V, F, W, V0, uv = potong(V, F, f(V0, W), W, V0, uv)
    return Bagian(nama, V, F, W, bahan, uv, haluskan=0, **s)


def lengan_dari(B, W):
    return W[:, [B.ix[f"{b}_{s}"] for s in "lr" for b in ("upperarm", "lowerarm", "hand")]].sum(1)


def kelim(X, r, bahan, pilih=None, n=5):
    """Tali hias sepanjang tepi potongan."""
    R = []
    for i, (q, tutup) in enumerate(tepi(X.F)):
        if len(q) < 8 or (pilih is not None and not pilih(X.V[q])):
            continue
        v, f, u = pipa(ratakan_garis(X.V[q], tutup), r, n, tutup)
        k = np.concatenate([q, q[:1]]) if tutup else q
        R.append(Bagian(f"{X.nama}_kelim{i}", v, f, np.repeat(X.W[k], n, 0), bahan, u, haluskan=0))
    return R


def ratakan_garis(P, tutup, n=3):
    P = P.copy()
    for _ in range(n):
        Q = (np.roll(P, 1, 0) + np.roll(P, -1, 0) + 2 * P) / 4
        P = Q if tutup else np.concatenate([P[:1], Q[1:-1], P[-1:]])
    return P


def rumbai(X, L, bahan, arah, pilih=None, lipit=0.03, dalam=0.012, baris=6, nama="renda"):
    """Renda berombak menggantung di tepi potongan. arah(V) = arah jatuh tiap titik."""
    R = []
    for i, (q, tutup) in enumerate(tepi(X.F)):
        if len(q) < 8 or (pilih is not None and not pilih(X.V[q])):
            continue
        q = np.concatenate([q, q[:1]]) if tutup else q
        P = X.V[q]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = max(12, int(s[-1] / 0.006))
        k = np.linspace(0, s[-1], n)
        P = np.stack([np.interp(k, s, P[:, j]) for j in range(3)], 1)
        W = np.stack([np.interp(k, s, X.W[q][:, j]) for j in range(X.W.shape[1])], 1)
        d = arah(P)
        t = np.gradient(P, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        nr = np.cross(t, d)
        nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
        ph = np.round(s[-1] / lipit) * TAU * k / s[-1] if tutup else k * TAU / lipit
        G = np.stack(
            [P + d * L * a + nr * (0.004 + dalam * np.cos(ph)[:, None] * a**0.7) for a in np.linspace(0, 1, baris)]
        )
        v, f, uv = jala(G)
        uv = np.stack([np.tile(k * 1.6, baris), np.repeat(np.linspace(0, 1, baris), n)], 1)
        R.append(Bagian(f"{X.nama}_{nama}{i}", v, f, np.tile(W, (baris, 1)), bahan, uv, haluskan=0))
    return R


def tempel(B, X, x, z, depan=True):
    """Titik di permukaan potongan X terdekat ke (x, z), beserta arah keluar dan bobotnya."""
    N = normal(X.V, X.F)
    ok = np.nonzero(X.V[:, 1] < B.pusat(B.zw) if depan else X.V[:, 1] > B.pusat(B.zw))[0]
    i = ok[np.argmin((X.V[ok, 0] - x) ** 2 + (X.V[ok, 2] - z) ** 2)]
    n = N[i] if (N[i][1] < 0) == depan else -N[i]
    p = X.V[i].copy()
    p[0], p[2] = x, z
    return p, n, X.W[i]


def kancing(B, X, titik, r, bahan):
    Z, W = [], []
    for x, z in titik:
        p, n, w = tempel(B, X, x, z)
        Z.append(bola(p + n * r * 0.35, (r, r * 0.55, r), 10, 6))
        W.append(np.tile(w, (len(Z[-1][0]), 1)))
    v, f, u = gabung(*Z)
    return Bagian(f"kancing_{X.nama}", v, f, np.concatenate(W), bahan, u, haluskan=0)


def lingkar_kepala(B, z, longgar):
    """Pusat dan jari-jari elips kepala pada tinggi z."""
    q = B.kepala[np.abs(B.kepala[:, 2] - z) < 0.02]
    x, y = np.abs(q[:, 0]).max(), (q[:, 1].min(), q[:, 1].max())
    return np.array([0, (y[0] + y[1]) / 2, z]), x + longgar, (y[1] - y[0]) / 2 + longgar


def putaran(prof, c, rx, ry, n=56, lekuk=None):
    """Benda putar elips: prof = [(jari relatif, tambahan meter, tinggi)]."""
    th = np.arange(n) * TAU / n
    P = np.array(
        [np.stack([(k * rx + d) * np.sin(th), -(k * ry + d) * np.cos(th), np.full(n, h)], -1) for k, d, h in prof]
    )
    if lekuk is not None:
        P = lekuk(P, th)
    return jala(P + c, True)


def miringkan(v, c, ax, ay=0.0):
    """Miringkan topi: ax = turun ke depan, ay = turun ke kiri tokoh."""
    ca, sa, cb, sb = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)
    R = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    return (v - c) @ R.T + c


def di_kepala(B, nama, X, bahan, **s):
    v, f, u = X
    return Bagian(nama, v, f, B.kaku(len(v), "head"), bahan, u, **s)


# ---------- pria ----------
def dasar_pria(B, rompi, celana):
    """Celana, kemeja, kerah, dan rompi."""
    X = []
    zw, zn, zb = B.zw, B.zn, B.zb
    lipatan = lambda V: 0.006 * np.sin(38 * V[:, 2] + 9 * V[:, 0]) * halus(V[:, 2], 0.42, 0.1)
    j = 0.013 + 0.016 * halus(B.V[:, 2], B.zh - 0.15, 0.1) + lipatan(B.V)
    X.append(
        pas(
            B,
            "celana",
            celana,
            (B.lengan < 0.4) & (B.V[:, 2] < zw),
            j,
            lambda V, W: np.maximum(0.045 - V[:, 2], V[:, 2] - zw + 0.045),
            licin=12,
        )
    )
    dada = (B.lengan < 0.7) & (B.V[:, 2] > zw - 0.12)
    X.append(
        pas(
            B,
            "kemeja",
            "kemeja",
            dada & (B.V[:, 2] > zb - 0.15),
            0.004,
            lambda V, W: np.maximum(V[:, 2] - zn - 0.045, (lengan_dari(B, W) - 0.25) * 0.3),
            licin=6,
        )
    )
    v = lambda V: np.where(V[:, 1] < B.pusat(zw), np.abs(V[:, 0]) - 0.012 - 0.36 * (V[:, 2] - (zb - 0.075)), -1)

    def f(V, W):
        bawah = (zw - 0.055 - 0.045 * np.exp(-(((np.abs(V[:, 0]) - 0.05) / 0.035) ** 2)) * (V[:, 1] < 0)) - V[:, 2]
        buka = -v(V)
        atas = np.where((V[:, 1] < B.pusat(zw)) & (V[:, 2] > zb - 0.075), buka, -1)
        return np.max([bawah * 6, atas, (lengan_dari(B, W) - 0.42) * 0.3, V[:, 2] - (zn - 0.0)], 0)

    r = pas(B, "rompi", rompi, dada, 0.0105 + 0.0075 * halus(B.V[:, 2], zw + 0.02, zw - 0.05), f, licin=10)
    X += [r, *kelim(r, 0.0028, "emas", lambda P: P[:, 1].min() < -0.03 and P[:, 2].mean() > zw - 0.2)]
    X.append(kancing(B, r, [(0, z) for z in np.linspace(zw - 0.03, zb - 0.1, 5)], 0.0085, "emas"))
    # rantai jam saku
    a, b = tempel(B, r, 0.0, zw + 0.055), tempel(B, r, 0.105, zw + 0.0)
    t = np.linspace(0, 1, 28)[:, None]
    P = a[0] * (1 - t) + b[0] * t
    P[:, 2] -= 0.045 * np.sin(math.pi * t[:, 0])
    N = a[1] * (1 - t) + b[1] * t
    vv, ff, uu = pipa(P + N * 0.009, 0.0022 + 0.0009 * np.cos(np.arange(28) * math.pi), 5)
    X.append(Bagian("rantai", vv, ff, np.repeat(a[2] * (1 - t) + b[2] * t, 5, 0), "emas", uu, haluskan=0))
    # kerah tegak dengan ujung sayap
    K = B.cincin_leher(-0.012, 0.052, 0.006, miring=0.012, buka=0.10)
    vv, ff, uu = jala(K)
    X.append(Bagian("kerah", vv, ff, B.kaku(len(vv), "neck_01"), "kemeja", uu, tebal=0.0016))
    for s in (1, -1):
        q = K[4, 0 if s > 0 else -1]
        d = K[0, 0 if s > 0 else -1]
        s3 = np.array(
            [
                [q + (0, -0.002, 0), q + (s * 0.034, 0.002, -0.004)],
                [q * 0.6 + d * 0.4 + (s * 0.004, -0.014, 0), q * 0.5 + d * 0.5 + (s * 0.033, -0.012, -0.004)],
            ]
        )
        vv, ff, uu = jala(s3)
        X.append(Bagian(f"sayap{s}", vv, ff, B.kaku(4, "neck_01"), "kemeja", uu, tebal=0.0014, haluskan=0))
    return X, K


def dasi_kupu(B, K, bahan):
    c = (K[1, 0] + K[1, -1]) / 2 + (0, -0.012, 0.006)
    Z = [bola(c, (0.011, 0.010, 0.013), 12, 8)]
    for s in (1, -1):
        P = np.zeros((9, 14, 3))
        for i, t in enumerate(np.linspace(0, 1, 9)):
            h, d = 0.009 + 0.021 * t**0.7, 0.004 + 0.009 * math.sin(math.pi * t * 0.9)
            a = np.arange(14) * TAU / 14
            P[i] = c + np.stack(
                [
                    np.full(14, s * (0.006 + 0.058 * t)),
                    d * np.cos(a) - 0.004 * t,
                    h * np.sin(a) * (1 + 0.12 * np.cos(4 * a)),
                ],
                -1,
            )
        Z.append(jala(P, True))
    v, f, u = gabung(*Z)
    return Bagian("dasi", v, f, B.kaku(len(v), "neck_01"), bahan, u, haluskan=0)


def jas(B, bahan, kerah, zk, jarak=0.02, buka=0.02, lebar=0.09, manset=0.93, puncak=0.72, silang=0.0):
    """Badan jas dengan lengan, kerah, dan lapel. zk = tinggi kancing."""
    zw, zn = B.zw, B.zn
    y0 = B.pusat(zw)
    C, H = {s: B.P[f"lowerarm_{s}"] for s in "lr"}, {s: B.P[f"hand_{s}"] for s in "lr"}

    def lubang(V):
        u = np.clip((V[:, 2] - zk) / (zn + 0.02 - zk), 0, 1)
        return buka + 0.068 * u**0.85, u

    def f(V, W):
        x, u = lubang(V)
        dep = np.where((V[:, 1] < y0 + 0.02), x - np.abs(V[:, 0]), -1)
        if silang:
            dep = np.where((V[:, 2] < zk) & (V[:, 1] < y0 + 0.02), -silang - V[:, 0] * 0 - 1, dep)
        r = np.max([dep, (zw - 0.022 - V[:, 2]), V[:, 2] - (zn + 0.0)], 0)
        for s in "lr":
            w = W[:, [B.ix[f"{b}_{s}"] for b in ("lowerarm", "hand")]].sum(1)
            t = (V - C[s]) @ (H[s] - C[s]) / ((H[s] - C[s]) ** 2).sum()
            r = np.where(w > 0.5, np.maximum(r, (t - manset) * 0.2), r)
        return r

    # lengan jas agak longgar dan berkerut di siku
    ln = halus(B.lengan, 0.4, 0.9)
    L = np.zeros(len(B.V))
    for s in "lr":
        t = (B.V - C[s]) @ (H[s] - C[s]) / np.linalg.norm(H[s] - C[s])
        th = np.arctan2(*((B.V - C[s])[:, [1, 0]].T))
        L += B.wl[s] * (
            0.0045 * np.sin(95 * t + 2.2 * np.sin(2 * th)) * np.exp(-((t / 0.10) ** 2))
            + 0.002 * np.sin(60 * t + 3 * np.sin(th))
        )
    bahu = 0.010 * np.exp(-(((B.V[:, 2] - B.zs - 0.03) / 0.05) ** 2)) * halus(np.abs(B.V[:, 0]), 0.09, 0.16) * (1 - ln)
    j = jarak - 0.003 * ln + L + bahu
    pilih = (B.V[:, 2] > zw - 0.06) & (B.W[:, [B.ix["hand_l"], B.ix["hand_r"]]].sum(1) < 0.9)
    X = [pas(B, "jas", bahan, pilih, j, f, licin=9, tebal=0.0022)]

    def fl(V, W):
        x, u = lubang(V)
        a = np.abs(V[:, 0])
        w = np.where(
            u < puncak,
            0.012 + lebar * (u / puncak) ** 0.8,
            np.maximum(lebar * 0.86 * (1 - (u - puncak) / (1 - puncak)) + 0.028, 0.03),
        )
        w = w + 0.012 * np.exp(-(((u - puncak) / 0.05) ** 2))
        lp = np.where(V[:, 1] < y0 + 0.05, np.maximum(a - x - w, x - 0.004 - a), 1)
        lp = np.maximum(lp, zk - V[:, 2])
        c = B.P["neck_01"]
        kr = np.hypot(V[:, 0], V[:, 1] - c[1] - 0.01) - 0.092
        kr = np.maximum(kr, np.maximum(c[1] - 0.03 - V[:, 1], B.zs + 0.015 - V[:, 2]))
        return np.max([np.minimum(lp, kr), V[:, 2] - (zn + 0.006), (lengan_dari(B, W) - 0.5) * 0.2], 0)

    lap = pas(B, "lapel", kerah, pilih & (B.lengan < 0.8), jarak + 0.0085, fl, licin=9, tebal=0.003)
    X += [lap]
    # kerah belakang berdiri
    P = B.cincin_leher(-0.022, 0.030, 0.018, miring=0.030, buka=0.95, condong=0.006)
    P2 = np.concatenate(
        [
            P[::-1],
            [P[4] + (P[4] - P[0]) * 0.0 + np.array([0, 0, -0.004]) + (P[4] - P[4].mean(0)) * 0.10],
            [P[0] + (P[0] - P[0].mean(0)) * 0.30 + (0, 0, 0.012)],
        ]
    )
    v, g, u = jala(np.concatenate([P2[:5][::-1], P2[5:]]))
    X.append(
        Bagian(
            "kerah_jas",
            v,
            g,
            B.bobot(v, arm=False) * 0.0 + B.kaku(len(v), "neck_01") * 0.3 + B.kaku(len(v), "spine_03") * 0.7,
            kerah,
            u,
            tebal=0.0025,
        )
    )
    # manset kemeja
    for s in "lr":
        d = (H[s] - C[s]) / np.linalg.norm(H[s] - C[s])
        q = B.V[B.W[:, B.ix[f"lowerarm_{s}"]] + B.W[:, B.ix[f"hand_{s}"]] > 0.5]
        a = np.cross(d, [0, 1.0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        ph = np.arange(28) * TAU / 28
        c0 = C[s] + (H[s] - C[s]) * 0.9
        sl = q[np.abs((q - c0) @ d) < 0.02]
        c0 = c0 + ((sl.mean(0) - c0) - d * ((sl.mean(0) - c0) @ d))
        r = np.linalg.norm((sl - c0) - np.outer((sl - c0) @ d, d), axis=1).max() + 0.005
        P = np.stack(
            [c0 + d * t + r * (np.cos(ph)[:, None] * a + np.sin(ph)[:, None] * b) for t in np.linspace(-0.02, 0.034, 4)]
        )
        v, g, u = jala(P, True)
        X.append(Bagian(f"manset_{s}", v, g, B.kaku(len(v), f"lowerarm_{s}"), "kemeja", u, tebal=0.0014, haluskan=0))
        X.append(
            Bagian(
                f"manik_{s}",
                *bola(c0 + d * 0.02 + a * r * (1 if a[1] < 0 else -1), 0.0055, 10, 6)[:2],
                B.kaku(60, f"lowerarm_{s}"),
                "emas",
                haluskan=0,
            )
        )
    return X


def topi_tinggi(B):
    c, rx, ry = lingkar_kepala(B, B.puncak - 0.085, 0.010)
    ulir = lambda P, th: (
        P
        + np.stack(
            [
                0 * P[..., 0],
                0 * P[..., 0],
                1.9 * np.maximum(np.hypot(P[..., 0], P[..., 1]) - rx, 0) ** 1.35 * (np.sin(th) ** 2 * 1.35 - 0.32),
            ],
            -1,
        )
    )
    prof = [
        (0.97, -0.004, 0.0),
        (1, 0.002, -0.003),
        (1, 0.022, -0.002),
        (1, 0.043, 0.0),
        (1, 0.047, 0.004),
        (1, 0.043, 0.007),
        (1, 0.02, 0.006),
        (1, 0.001, 0.008),
    ]
    prof += [(1 - 0.05 * math.sin(math.pi * t) + 0.05 * t, 0, 0.008 + 0.150 * t) for t in np.linspace(0.08, 1, 9)]
    prof += [(1.04, -0.002, 0.1625), (1.0, -0.006, 0.1645), (0.5, 0, 0.164), (0.0, 0, 0.164)]
    v, f, u = putaran(prof, c, rx, ry, lekuk=ulir)
    M = lambda q: miringkan(q, c, deg(-7), deg(4))
    X = [di_kepala(B, "topi", (M(v), f, u), "beludru_topi")]
    pt = [(1 - 0.05 * math.sin(math.pi * t) + 0.05 * t, 0.0022, 0.008 + 0.150 * t) for t in np.linspace(0.02, 0.27, 5)]
    v, f, u = putaran(pt, c, rx, ry)
    X.append(di_kepala(B, "pita_topi", (M(v), f, u), "satin_merah"))
    p = c + np.array([rx * 0.80, -ry * 0.62, 0.032])
    X.append(
        di_kepala(
            B,
            "mawar_topi",
            (lambda q: (M(q[0]), q[1], q[2]))(mawar(p, (0.75, -0.62, 0.15), 0.021, 4)),
            "mawar",
            haluskan=0,
        )
    )
    return X


def topi_bulat(B):
    c, rx, ry = lingkar_kepala(B, B.puncak - 0.085, 0.010)
    ulir = lambda P, th: (
        P
        + np.stack(
            [
                0 * P[..., 0],
                0 * P[..., 0],
                2.6 * np.maximum(np.hypot(P[..., 0], P[..., 1]) - rx, 0) ** 1.35 * (np.sin(th) ** 2 * 1.2 - 0.2),
            ],
            -1,
        )
    )
    prof = [
        (0.97, -0.004, 0.0),
        (1, 0.002, -0.003),
        (1, 0.02, -0.002),
        (1, 0.037, 0.002),
        (1, 0.041, 0.007),
        (1, 0.036, 0.010),
        (1, 0.016, 0.006),
        (1, 0.001, 0.008),
    ]
    prof += [
        (math.cos(a) ** 0.62 if a < 1.57 else 0, 0, 0.02 + 0.108 * math.sin(a) ** 0.92)
        for a in np.linspace(0.02, math.pi / 2, 14)
    ]
    v, f, u = putaran(prof, c, rx, ry, lekuk=ulir)
    M = lambda q: miringkan(q, c, deg(-5), deg(-4))
    X = [di_kepala(B, "topi", (M(v), f, u), "felt_cokelat")]
    v, f, u = putaran([(1, 0.0022, h) for h in np.linspace(0.009, 0.034, 4)], c, rx, ry)
    X.append(di_kepala(B, "pita_topi", (M(v), f, u), "satin_hitam"))
    return X


def janggut(B, benih=0, n=15000, panjang=0.0105, kumis=True):
    """Janggut dan kumis pendek dari helai pipih di rahang, dagu, dan atas bibir."""
    V, F, W, G = B.D["badan"]
    V = V.astype("f8")
    g = np.random.default_rng(benih)
    bb = V[G["lips"]]
    zl0, zl1, yl, xl = bb[:, 2].min(), bb[:, 2].max(), bb[:, 1].min(), np.abs(bb[:, 0]).max()
    f = F[(F < 13380).all(1)]
    c = V[f].mean(1)
    f = f[(W[f[:, 0], B.ix["head"]] > 0.4) & (c[:, 1] < yl + 0.115) & (c[:, 2] < zl1 + 0.05) & (c[:, 2] > zl0 - 0.075)]
    c = V[f].mean(1)
    nr = np.cross(V[f[:, 2]] - V[f[:, 0]], V[f[:, 3]] - V[f[:, 1]])
    lu = np.linalg.norm(nr, axis=1)
    nr /= lu[:, None]
    if (nr[:, 1] * (c[:, 1] - c[:, 1].mean())).mean() < 0:
        nr = -nr
    x, dy, z = np.abs(c[:, 0]), c[:, 1] - yl, c[:, 2]
    zc = (zl0 + zl1) / 2
    bibir = np.isin(f, G["lips"]).any(1)
    # garis atas janggut naik dari sudut mulut ke depan telinga
    atas = zl0 - 0.004 + 0.052 * halus(dy, 0.035, 0.10) + 0.012 * halus(x, 0.02, 0.05)
    dg = (
        halus(z, zl0 - 0.066, zl0 - 0.046)
        * halus(z, atas + 0.004, atas - 0.006)
        * (1 - 0.8 * halus(x, 0.012, 0.0) * halus(z, zl0 - 0.012, zl0 - 0.002) * 0)
    )
    km = (z > zc) * halus(z, zl1 + 0.0145, zl1 + 0.009) * halus(x, xl + 0.012, xl + 0.004) * (dy < 0.05) if kumis else 0
    p = np.maximum(dg, km * 1.6) * lu * (~bibir) * (nr[:, 1] < 0.55)
    i = g.choice(len(f), n, p=p / p.sum())
    r = g.uniform(size=(n, 2))
    a, b, cc, d = (V[f[i, k]] for k in range(4))
    P = (a * (1 - r[:, :1]) + b * r[:, :1]) * (1 - r[:, 1:]) + (d * (1 - r[:, :1]) + cc * r[:, :1]) * r[:, 1:]
    N = nr[i]
    m = (z[i] > zc) & (x[i] < xl + 0.014)
    sx = np.sign(P[:, 0] + g.normal(0, 0.002, n))
    turun = np.where(
        m[:, None],
        np.stack([sx * 0.9, 0 * sx, -0.45 + 0 * sx], 1),
        np.stack([0.25 * sx, 0.1 + 0 * sx, -1.0 + 0 * sx], 1),
    ) + g.normal(0, 0.17, (n, 3))
    L = (panjang * np.where(m, 0.95, 0.75 + 0.55 * halus(np.abs(P[:, 0]), 0.045, 0.0)) * g.uniform(0.6, 1.25, n))[
        :, None
    ]
    s = np.cross(N, turun)
    s /= np.linalg.norm(s, axis=1)[:, None]
    Q = np.stack([P + N * L * h * (0.55 - 0.25 * h) + turun * L * 0.8 * h**1.25 for h in (0, 0.5, 1.0)], 1)
    w = np.array([0.00021, 0.00018, 0.00005])[None, :, None] * s[:, None]
    vv = np.stack([Q - w, Q + w], 2).reshape(-1, 3)
    I = np.arange(n)[:, None] * 6 + np.array([[0, 1, 3, 2, 2, 3, 5, 4]])
    return Bagian(
        "janggut", vv, I.reshape(-1, 4), np.repeat(W[f[i, 0]], 6, 0), "rambut_tua", np.zeros((len(vv), 2)), haluskan=0
    )


def sepatu(B, bahan):
    X = []
    for s in "lr":
        T, W = B.D["badan"][0], B.D["badan"][2]
        n = min(len(W), 13380)
        q = T[:n][W[:n][:, [B.ix[f"foot_{s}"], B.ix[f"ball_{s}"]]].sum(1) > 0.5]
        q = q[q[:, 2] < 0.13]
        y0, y1 = q[:, 1].min() - 0.012, q[:, 1].max() + 0.006
        P = []
        for t in np.linspace(0, 1, 18):
            y = y0 + (y1 - y0) * t
            sl = q[np.abs(q[:, 1] - np.clip(y, q[:, 1].min() + 0.012, q[:, 1].max() - 0.012)) < 0.016]
            cx, hx, h = (
                (sl[:, 0].min() + sl[:, 0].max()) / 2,
                (sl[:, 0].max() - sl[:, 0].min()) / 2 + 0.005,
                min(sl[:, 2].max(), 0.118) + 0.007,
            )
            e = math.sin(math.pi * np.clip(t * 6.5, 0.12, 0.5)) * (1 if t < 0.92 else 0.86)
            a = np.linspace(0, TAU, 20, endpoint=False)
            c, d = np.cos(a), np.sin(a)
            P.append(
                np.stack(
                    [
                        cx + hx * e * np.sign(c) * np.abs(c) ** 0.75,
                        np.full(20, y),
                        (h * e * 0.5) * (1 + np.sign(d) * np.abs(d) ** 0.7),
                    ],
                    -1,
                )
            )
        P = np.array(P)
        P = np.concatenate([P[:1].mean(1, keepdims=True).repeat(20, 1), P, P[-1:].mean(1, keepdims=True).repeat(20, 1)])
        v, f, u = jala(P, True)
        X.append(
            Bagian(
                f"sepatu_{s}",
                v,
                f,
                B.kaku(len(v), f"foot_{s}")
                * halus(v[:, 1], B.P[f"ball_{s}"][1] - 0.01, B.P[f"ball_{s}"][1] + 0.03)[:, None]
                + B.kaku(len(v), f"ball_{s}")
                * (1 - halus(v[:, 1], B.P[f"ball_{s}"][1] - 0.01, B.P[f"ball_{s}"][1] + 0.03))[:, None],
                bahan,
                u,
            )
        )
    return X


def pria1(D):
    """Tokoh utama: jas berekor hitam, rompi brokat emas, topi tinggi, tongkat kepala beruang."""
    B = Badan(D)
    X, K = dasar_pria(B, "brokat_emas", "wol_hitam")
    X.append(dasi_kupu(B, K, "satin_merah"))
    X += jas(B, "wol_hitam", "satin_hitam", B.zw + 0.015, buka=0.03)
    X += B.ekor_jas("ekor", "wol_hitam", deg(16), deg(118), 0.66, 0.07, tebal=0.002, kain="wol")
    p, n, w = tempel(B, next(x for x in X if x.nama == "jas"), 0.115, B.zb + 0.055)
    v, f, u = mawar(p + n * 0.008, n + (0, 0, 0.35), 0.024, 1)
    X.append(Bagian("mawar_jas", v, f, np.tile(w, (len(v), 1)), "mawar", u, haluskan=0))
    X += topi_tinggi(B) + sepatu(B, "kulit_hitam") + [janggut(B, 1)]
    return B, X


def pria2(D):
    """Mantel panjang hijau botol berkerah beludru, topi bulat, syal merah anggur."""
    B = Badan(D)
    X, K = dasar_pria(B, "brokat_biru", "wol_abu")
    X += jas(B, "wol_hijau", "beludru_hitam", B.zw + 0.10, jarak=0.026, buka=0.012, lebar=0.085)
    X += B.ekor_jas(
        "mantel",
        "wol_hijau",
        deg(4),
        deg(13),
        0.80,
        0.15,
        jarak=0.032,
        pangkat=1.0,
        baris=44,
        kolom=40,
        tebal=0.0025,
        kain="wol",
    )
    j = next(x for x in X if x.nama == "jas")
    X.append(
        kancing(
            B, j, [(s * 0.062, z) for s in (1, -1) for z in np.linspace(B.zw + 0.01, B.zw + 0.13, 3)], 0.0115, "emas"
        )
    )
    # syal: gulungan di leher, dua ujung dijahit di simulasi
    th = np.linspace(0, TAU, 60, endpoint=False)
    Q = B.cincin_leher(0.0, 0.03, 0.030, miring=0.03, kolom=60)[2]
    a = np.arange(18) * TAU / 18
    rr = 0.030 + 0.006 * np.cos(3 * a + 0 * a)
    c = Q.mean(0)
    P = []
    for i in range(60):
        o = Q[i] - c
        o[2] = 0
        o /= np.linalg.norm(o)
        k = 1 + 0.18 * math.sin(3 * th[i]) + 0.1 * math.sin(7 * th[i])
        P.append(
            Q[i]
            + (np.cos(a + 0.6 * th[i]) * rr * 0.62 * k)[:, None] * o
            + (np.sin(a + 0.6 * th[i]) * rr * 1.25)[:, None] * np.array([0, 0, 1])
        )
    P = np.array(P)
    v, f, u = jala(np.concatenate([P, P[:1]]), True)
    X.append(Bagian("syal", v, f, B.kaku(len(v), "neck_01") * 0.5 + B.kaku(len(v), "spine_03") * 0.5, "syal", u))
    for i, (x, L) in enumerate(((0.055, 0.62), (0.02, 0.78))):
        p = Q[np.argmin((Q[:, 0] - x) ** 2 + (Q[:, 1] - Q[:, 1].min()) ** 2)] + (0, -0.045 - 0.014 * i, -0.012)
        g = np.zeros((44, 12, 3))
        for r in range(44):
            t = r / 43
            g[r] = p + np.stack(
                [
                    (np.linspace(-1, 1, 12)) * (0.035 + 0.035 * min(t * 5, 1)),
                    -0.05 * min(t * 4, 1) - 0.10 * t + 0.004 * np.cos(np.arange(12) * 1.3),
                    np.full(12, -L * t),
                ],
                -1,
            )
        v, f, u = jala(g)
        jp = np.clip(1 - np.repeat(np.arange(44), 12) / 2.0, 0, 1)
        X.append(
            Bagian(
                f"ujung_syal{i}",
                v,
                f,
                B.kaku(len(v), "neck_01") * 0.5 + B.kaku(len(v), "spine_03") * 0.5,
                "syal",
                u,
                jp,
                tebal=0.0025,
                kain="syal",
                bentuk=(44, 12),
            )
        )
    X += topi_bulat(B) + sepatu(B, "kulit_cokelat") + [janggut(B, 2, 9000, 0.0055, True)]
    return B, X


# ---------- wanita ----------
def korset(B, bahan, depan, belakang, bahu=None, licin=26, jarak=0.0065):
    """Badan gaun. depan/belakang: tinggi garis leher sebagai fungsi x."""
    y0 = B.pusat(B.zw)

    def f(V, W):
        a = np.abs(V[:, 0])
        g = halus(V[:, 1], y0 - 0.03, y0 + 0.03)
        atas = V[:, 2] - (depan(a) * (1 - g) + belakang(a) * g)
        return np.max(
            [
                atas,
                (B.zw - 0.03 - 0.05 * np.exp(-((a / 0.05) ** 2)) * (V[:, 1] < y0)) - V[:, 2],
                (lengan_dari(B, W) - 0.55) * 0.2,
            ],
            0,
        )

    return pas(B, "korset", bahan, (B.lengan < 0.85) & (B.V[:, 2] > B.zw - 0.14), jarak, f, licin=licin, tebal=0.0015)


def tulang_korset(B, X, xs, bahan):
    """Jahitan tegak berhias di badan gaun."""
    R = []
    for i, (x0, x1) in enumerate(xs):
        z = np.linspace(B.zw - 0.03, B.zb + 0.02, 22)
        P, W = [], []
        for k, q in enumerate(z):
            p, n, w = tempel(B, X, x0 + (x1 - x0) * k / 21, q)
            P.append(p + n * 0.0022)
            W.append(w)
        v, f, u = pipa(np.array(P), 0.0019, 5)
        R.append(Bagian(f"jahitan{i}", v, f, np.repeat(np.array(W), 5, 0), bahan, u, haluskan=0))
    return R


def kalung(B, bahan, permata):
    P = B.cincin_leher(0.018, 0.045, 0.002, miring=0.004)
    v, f, u = jala(P, True)
    X = [
        Bagian(
            "kalung", v, f, B.kaku(len(v), "neck_01") * 0.75 + B.kaku(len(v), "spine_03") * 0.25, bahan, u, tebal=0.001
        )
    ]
    c = P[0, 0] + (0, -0.005, -0.012)
    X.append(
        Bagian(
            "bros",
            *bola(c, (0.012, 0.005, 0.015), 14, 8)[:2],
            B.kaku(14 * 8, "neck_01") * 0.6 + B.kaku(14 * 8, "spine_03") * 0.4,
            permata,
            haluskan=0,
        )
    )
    X.append(
        Bagian(
            "bros_emas",
            *pipa(
                c
                + np.stack(
                    [
                        0.013 * np.cos(np.arange(20) * TAU / 20),
                        0 * np.arange(20) - 0.001,
                        0.016 * np.sin(np.arange(20) * TAU / 20),
                    ],
                    1,
                ),
                0.002,
                5,
                True,
            )[:2],
            B.kaku(105, "neck_01") * 0.6 + B.kaku(105, "spine_03") * 0.4,
            "emas",
            haluskan=0,
        )
    )
    return X


def anting(B, permata):
    X = []
    T = B.kepala
    q = T[(T[:, 2] < B.puncak - 0.10) & (T[:, 2] > B.puncak - 0.19)]
    for s in (1, -1):
        p = q[np.argmax(q[:, 0] * s)]
        c = np.array([p[0] + s * 0.001, p[1], B.puncak - 0.158])
        v, f, u = gabung(
            bola(c, 0.004, 8, 6),
            pipa(np.array([c, c - (0, 0, 0.02)]), 0.0008, 5),
            bola(c - (0, 0, 0.028), (0.0055, 0.0055, 0.010), 10, 7),
        )
        X.append(Bagian(f"anting{s}", v, f, B.kaku(len(v), "head"), permata, u, haluskan=0))
    return X


def topi_lebar(B):
    """Topi lebar dengan bulu burung unta, pita, dan mawar."""
    c, rx, ry = lingkar_kepala(B, B.puncak - 0.055, 0.020)

    def gel(P, th):
        r = np.maximum(np.hypot(P[..., 0], P[..., 1]) - rx, 0)
        P[..., 2] += r * (
            0.10 + 0.30 * np.sin(th + 0.7) ** 2 * (np.sin(th) < 0) - 0.12 * np.cos(2 * th)
        ) + 0.05 * r * np.sin(5 * th)
        return P

    prof = [
        (0.96, -0.004, 0.012),
        (1, 0.0, 0.0),
        (1, 0.05, -0.004),
        (1, 0.10, -0.006),
        (1, 0.15, -0.008),
        (1, 0.185, -0.008),
        (1, 0.189, -0.004),
        (1, 0.185, 0.0),
    ]
    prof += [
        (1, 0.15, 0.0),
        (1, 0.09, 0.003),
        (1, 0.03, 0.006),
        (1, 0.002, 0.012),
        (1.02, 0, 0.04),
        (1.0, 0, 0.068),
        (0.9, 0, 0.084),
        (0.6, 0, 0.092),
        (0, 0, 0.094),
    ]
    M = lambda q: miringkan(q, c, deg(-9), deg(9))
    m = lambda X: (M(X[0]), X[1], X[2])
    X = [di_kepala(B, "topi", m(putaran(prof, c, rx, ry, 72, gel)), "beludru_merah")]
    X.append(
        di_kepala(
            B,
            "pita_topi",
            m(putaran([(1.02, 0.003, h) for h in np.linspace(0.012, 0.045, 4)], c, rx, ry)),
            "satin_hitam",
        )
    )
    akar = c + (rx * 0.75, -ry * 0.35, 0.03)
    for i, (a, L, t, w) in enumerate(
        (
            (150, 0.40, 0.17, 0.075),
            (120, 0.36, 0.21, 0.07),
            (178, 0.37, 0.12, 0.07),
            (95, 0.28, 0.17, 0.06),
            (205, 0.30, 0.10, 0.06),
        )
    ):
        s = np.linspace(0, 1, 16)[:, None]
        d = np.array([math.sin(deg(a)) * 0.75, -math.cos(deg(a)), 0])
        P = akar + d * L * s * (1 - 0.12 * s) + np.array([0, 0, 1]) * (t * np.sin(s * 2.5) * 0.95)
        X.append(
            di_kepala(
                B,
                f"bulu{i}",
                m(bulu(P, w, 80, i)),
                "bulu_hitam" if i % 2 else "bulu_merah",
                haluskan=0,
                goyang=(akar, 0.030),
            )
        )
    for i, (dx, dy, dz, r) in enumerate(
        (
            (0.0, -0.012, 0.004, 0.030),
            (0.028, 0.030, 0.0, 0.025),
            (-0.036, -0.036, -0.002, 0.024),
            (0.018, -0.030, -0.014, 0.018),
        )
    ):
        X.append(
            di_kepala(
                B,
                f"mawar_topi{i}",
                m(mawar(akar + (dx, dy, dz), (0.8, -0.5, 0.5), r, 20 + i)),
                "mawar" if i != 1 else "mawar_krem",
                haluskan=0,
            )
        )
    return X


def wanita1(D):
    """Gaun merah tua: korset brokat, lengan gigot, rok berekor bersulam emas, topi lebar berbulu."""
    B = Badan(D)
    zb = B.zb
    k = korset(
        B,
        "brokat_merah",
        lambda a: zb + 0.052 + 0.022 * np.sin(np.clip(a / 0.085, 0, 1) * math.pi) + 0.5 * np.maximum(a - 0.105, 0),
        lambda a: B.zs - 0.03 + 0 * a,
    )
    X = [k, *kelim(k, 0.0028, "emas", lambda P: P[:, 2].max() > zb)]
    X += rumbai(
        k,
        0.034,
        "renda_hitam",
        lambda P: np.array([0, -0.35, 1.0]) + 0 * P,
        lambda P: P[:, 2].max() > zb and np.abs(P[:, 0]).max() > 0.08,
        dalam=0.005,
    )
    X += tulang_korset(B, k, [(0.0, 0.0), (0.028, 0.055), (-0.028, -0.055), (0.06, 0.095), (-0.06, -0.095)], "emas")
    X.append(kancing(B, k, [(0, z) for z in np.linspace(B.zw - 0.04, zb - 0.0, 7)], 0.006, "emas"))
    for s in "lr":
        X.append(B.lengan_balon(s, "satin_merah", 0, akhir=1.06, balon=0.085))
        e = X[-1]
        X += rumbai(
            e,
            0.06,
            "renda_hitam",
            lambda P, s=s: np.tile(
                (B.P[f"hand_{s}"] - B.P[f"lowerarm_{s}"]) / np.linalg.norm(B.P[f"hand_{s}"] - B.P[f"lowerarm_{s}"]),
                (len(P), 1),
            ),
            lambda P, s=s: abs(P[:, 0]).mean() > abs(B.P[f"lowerarm_{s}"][0]) - 0.03,
            dalam=0.010,
        )
    X.append(B.rok("rok", "gaun_merah", 0.17, 0.24, 0.36, 0.42, lipit=24, kain="satin", tebal=0.0))
    # ikat pinggang
    th = np.arange(64) * TAU / 64
    r = B.sangga(B.zw, th) + 0.0125
    P = np.stack(
        [
            np.stack(
                [r * np.sin(th), B.pusat(B.zw) - r * np.cos(th), B.zw - 0.012 - 0.016 * np.cos(th) + h + 0 * th], -1
            )
            for h in np.linspace(0.02, -0.022, 5)
        ]
    )
    v, f, u = jala(P, True)
    X.append(Bagian("sabuk", v, f, B.bobot(v, arm=False), "beludru_hitam", u, tebal=0.0015))
    X.append(
        Bagian(
            "gesper",
            *pipa(
                np.array([0, r[0] * -1.0 + B.pusat(B.zw) - 0.003, B.zw - 0.029])
                + np.stack(
                    [
                        0.021 * np.cos(np.arange(24) * TAU / 24),
                        0 * np.arange(24),
                        0.025 * np.sin(np.arange(24) * TAU / 24),
                    ],
                    1,
                ),
                0.0034,
                6,
                True,
            )[:2],
            np.tile(B.bobot(P[2, :1], arm=False), (150, 1)),
            "emas",
            haluskan=0,
        )
    )
    X += kalung(B, "beludru_hitam", "rubi") + anting(B, "rubi") + topi_lebar(B)
    return B, X


def wanita2(D):
    """Gaun biru malam dan gading: bahu terbuka berenda, rok atas tersingkap, mawar di rambut, payung renda."""
    B = Badan(D)
    zb = B.zb
    k = korset(
        B,
        "brokat_biru",
        lambda a: zb + 0.062 - 0.018 * np.exp(-((a / 0.03) ** 2)) + 0 * a,
        lambda a: zb + 0.085 + 0 * a,
    )
    X = [k, *kelim(k, 0.0026, "emas", lambda P: P[:, 2].max() > zb)]
    X += tulang_korset(B, k, [(0.026, 0.05), (-0.026, -0.05), (0.058, 0.09), (-0.058, -0.09)], "emas")
    # bertha: renda lebar melingkari bahu, dua lapis
    th = np.arange(120) * TAU / 120
    T = B.V[(B.V[:, 2] > zb - 0.02) & (B.V[:, 2] < B.zs + 0.03)]
    for l, (z0, L, g, bh) in enumerate(
        ((zb + 0.066, 0.115, 0.014, "renda_gading"), (zb + 0.078, 0.07, 0.012, "satin_gading"))
    ):
        P = np.zeros((8, 120, 3))
        for i in range(8):
            t = i / 7
            zz = z0 + 0.022 * np.sin(th) ** 2 - L * t
            r = np.zeros(120)
            for h in (-0.05, -0.03, -0.01, 0.01, 0.02):
                q = T[np.abs(T[:, 2] - (z0 + h)) < 0.02]
                r = np.maximum(
                    r,
                    ((q[:, :2] - [0, B.pusat(zb)]) @ np.stack([np.sin(th), -np.cos(th)])).max(0)
                    * (0.985 if h < 0.01 else 0.95),
                )
            r = r + 0.006 + 0.004 * l + 0.03 * t + g * t**0.6 * np.cos(30 * th + l)
            P[i] = np.stack([r * np.sin(th), B.pusat(zb) - r * np.cos(th), zz], -1)
        v, f, u = jala(P, True)
        u = np.stack([np.tile(th * 0.36, 8), np.repeat(np.linspace(0, 1, 8), 120)], 1)
        W = B.bobot(np.tile(P[0], (8, 1)) * (0.9, 1, 1), arm=False) * 0.55 + B.bobot(np.tile(P[1], (8, 1))) * 0.45
        X.append(Bagian(f"bertha{l}", v, f, W, bh, u, haluskan=0 if l == 0 else 1))
    renda_atas = X[-1]
    for i in range(5):
        a = (i - 2) * 0.30
        ip = int(round(a / TAU * 120)) % 120
        q = renda_atas.V[ip]
        v, f, u = mawar(
            q + (0.022 * math.sin(a), -0.022 * math.cos(a), 0.004),
            (math.sin(a), -math.cos(a), 0.45),
            0.024 if i == 2 else 0.019,
            40 + i,
        )
        X.append(
            Bagian(
                f"mawar_dada{i}",
                v,
                f,
                np.tile(renda_atas.W[ip], (len(v), 1)),
                "mawar_krem" if i % 2 else "mawar",
                u,
                haluskan=0,
            )
        )
    for s in "lr":
        X.append(B.lengan_balon(s, "satin_biru", 0, akhir=0.80, balon=0.055, pusat=0.45, lipit=15))
        X += rumbai(
            X[-1],
            0.075,
            "renda_gading",
            lambda P, s=s: np.tile(
                (B.P[f"lowerarm_{s}"] - B.P[f"upperarm_{s}"])
                / np.linalg.norm(B.P[f"lowerarm_{s}"] - B.P[f"upperarm_{s}"]),
                (len(P), 1),
            ),
            lambda P, s=s: abs(P[:, 0]).mean() > abs(B.P[f"upperarm_{s}"][0]) + 0.05,
            dalam=0.012,
        )
    X.append(B.rok("rok", "gaun_gading", 0.17, 0.23, 0.30, 0.22, lipit=30, dalam=0.018, kain="satin"))
    # rok luar biru terbuka di depan, menggembung di belakang
    r = B.rok(
        "rok_luar", "gaun_biru", 0.21, 0.29, 0.46, 0.34, lipit=22, dalam=0.022, atas=0.004, kain="satin", dasar=0.02
    )
    V = r.V + normal(r.V, r.F) * 0.016
    a = np.arctan2(V[:, 0], -(V[:, 1] - B.pusat(B.zh)))
    t = np.clip((B.zw - V[:, 2]) / B.zw, 0, 1)
    f = (0.10 + 1.05 * t**0.75) - np.abs(a)
    m, n = r.sifat["bentuk"]
    rc = np.stack([np.repeat(np.arange(m), n), np.tile(np.arange(n), m)], 1).astype(float)
    Vp, F, W, uv, jp, rc = potong(V, r.F, f * 0.2, r.W, r.uv, r.jepit[:, None], rc)
    # simulasi memakai kisi utuh, potongannya ikut lewat rc (baris, kolom)
    kisi = (V, r.W, r.jepit)
    X.append(
        Bagian(
            "rok_luar",
            Vp,
            F,
            W,
            "gaun_biru",
            uv,
            jp[:, 0],
            kain="satin",
            tebal=0.0014,
            haluskan=0,
            bentuk=(m, n),
            kisi=kisi,
            rc=rc,
        )
    )
    X += kalung(B, "satin_gading", "safir") + anting(B, "safir")
    # mawar dan sisir emas di rambut
    c, rx, ry = lingkar_kepala(B, B.puncak - 0.045, 0.016)
    for i, (a, h, r_) in enumerate(((62, 0.012, 0.026), (88, -0.008, 0.022), (40, 0.022, 0.018), (112, 0.004, 0.019))):
        d = np.array([math.sin(deg(a)), -math.cos(deg(a)), 0.45])
        X.append(
            di_kepala(
                B,
                f"mawar_rambut{i}",
                mawar(c + (rx * d[0], ry * d[1], h + 0.01), d, r_, 60 + i),
                ("mawar", "mawar_krem")[i % 2],
                haluskan=0,
            )
        )
    for i, a in enumerate((70, 100)):
        s = np.linspace(0, 1, 12)[:, None]
        P = (
            c
            + (rx * math.sin(deg(a)), -ry * math.cos(deg(a)), 0.02)
            + np.array([0.05, 0.10 + 0.05 * i, 0]) * s
            + np.array([0, 0, 0.13]) * np.sin(s * 2.0)
        )
        X.append(di_kepala(B, f"bulu{i}", bulu(P, 0.045, 60, 9 + i), "bulu_gading", haluskan=0, goyang=(P[0], 0.02)))
    return B, X


def tongkat():
    """Tongkat hitam berkepala beruang emas, pangkal di titik nol, berdiri ke +Z."""
    L = 0.90
    b = [pipa(np.array([[0, 0, 0.03], [0, 0, L - 0.05]]), 0.0085, 12)]
    e = [
        pipa(np.array([[0, 0, 0], [0, 0, 0.034]]), 0.0098, 12),
        pipa(np.array([[0, 0, L - 0.075], [0, 0, L - 0.045]]), 0.0112, 12),
        bola((0, 0, 0.002), 0.0095, 12, 6),
    ]
    h = np.array([0, 0, L - 0.012])
    e += [
        bola(h, (0.026, 0.028, 0.026), 18, 12),
        bola(h + (0, -0.026, -0.007), (0.013, 0.017, 0.0115), 14, 9),
        bola(h + (0, -0.043, -0.003), (0.0052, 0.0035, 0.004), 8, 6),
    ]
    e += [bola(h + (s * 0.019, 0.003, 0.021), (0.0098, 0.006, 0.0098), 12, 8) for s in (1, -1)] + [
        bola(h + (0, 0.004, -0.026), (0.0165, 0.0165, 0.014), 14, 8)
    ]
    return [("tongkat", *gabung(*b), "lak_hitam"), ("beruang", *gabung(*e), "emas")]


def payung(n=10):
    """Payung renda terbuka, gagang di titik nol, berdiri ke +Z."""
    L, R, H = 0.86, 0.40, 0.17
    th = np.arange(n * 12) * TAU / (n * 12)
    P = []
    for t in np.linspace(0.02, 1, 12):
        c = np.abs(np.cos(th * n / 2))
        r = R * t * (1 - 0.075 * t * (1 - c) * 1.6)
        P.append(np.stack([r * np.cos(th), r * np.sin(th), L - H * t**2.1 + 0.012 * t * (1 - c)], -1))
    P = np.array(P)
    k = jala(P, True)
    s = np.linalg.norm(P[-1] - np.roll(P[-1], 1, 0), axis=1).cumsum()
    m = len(th) * 3
    q = np.linspace(0, len(th), m + 1)
    E = np.stack([np.interp(q, np.arange(len(th) + 1), np.append(P[-1, :, j], P[-1, 0, j])) for j in range(3)], 1)
    o = E * (1, 1, 0) / np.linalg.norm(E[:, :2], axis=1)[:, None]
    ph = np.linspace(0, TAU * 60, m + 1)
    G = np.stack(
        [
            E + o * (0.010 * t + 0.009 * t * np.cos(ph)[:, None]) + np.array([0, 0, -0.062]) * t
            for t in np.linspace(0, 1, 5)
        ]
    )
    v, f, _ = jala(G)
    renda = (
        v,
        f,
        np.stack([np.tile(np.linspace(0, s[-1] * 1.6, m + 1), 5), np.repeat(np.linspace(0, 1, 5), m + 1)], 1),
    )
    ru = [
        pipa(np.stack([R * t * np.cos(a) * 0.985, R * t * np.sin(a) * 0.985, L - 0.004 - H * t**2.1], -1), 0.0016, 5)
        for a in np.arange(n) * TAU / n
        for t in [np.linspace(0.02, 1, 12)]
    ]
    kayu = [pipa(np.array([[0, 0, 0.0], [0, 0, L + 0.05]]), 0.0055, 10)]
    g = np.linspace(0, math.pi * 1.1, 14)
    kayu.append(pipa(np.stack([0.026 * (1 - np.cos(g)), 0 * g, -0.03 * np.sin(g) * 1.2], -1), 0.0075, 9))
    return [
        ("payung", *k, "payung"),
        ("renda_payung", *renda, "renda_gading"),
        ("rusuk", *gabung(*ru), "emas"),
        ("gagang", *gabung(*kayu), "kayu"),
        ("ujung", *bola((0, 0, L + 0.055), (0.007, 0.007, 0.014), 10, 7), "emas"),
    ]


SEMUA = {"pria1": pria1, "pria2": pria2, "wanita1": wanita1, "wanita2": wanita2}
