"""Gerak tokoh: rekaman gerak + tangan, kepala, telapak kaki, dan kain. Panggung: x = kanan, y = ke laut, z = atas."""

import math

import numpy as np
from gerak import Rangka, putar
from jalur import KERJA
from simulasi import Kain, halus

FPS = 24
PRA = 40  # frame pemanasan supaya kain sudah jatuh wajar
BVH = KERJA + "film/bvh/"
_npz = None


def data():
    global _npz
    if _npz is None:
        with np.load(KERJA + "film/tokoh.npz") as z:
            _npz = {k: z[k] for k in z.files}
    return _npz


def lerp(a, b, t):
    return a + (b - a) * t


def putar_ke(a, b, k):
    """Putaran sebagian k dari arah a ke arah b, tiap frame."""
    a, b = a / np.linalg.norm(a, axis=1)[:, None], b / np.linalg.norm(b, axis=1)[:, None]
    ax = np.cross(a, b)
    s = np.linalg.norm(ax, axis=1)
    th = np.arctan2(s, (a * b).sum(1)) * k
    ax = ax / np.maximum(s, 1e-6)[:, None]
    x, y, z = ax.T
    c, s = np.cos(th), np.sin(th)
    C = 1 - c
    return np.stack(
        [c + x * x * C, x * y * C - z * s, x * z * C + y * s, y * x * C + z * s, c + y * y * C, y * z * C - x * s]
        + [z * x * C - y * s, z * y * C + x * s, c + z * z * C],
        1,
    ).reshape(-1, 3, 3)


class Pemain:
    def __init__(s, nama):
        z = data()
        s.nama = nama
        D = {k: z[f"{nama}||{k}"] for k in ("tulang", "M", "ekor", "induk")}
        D["tulang"] = [str(x) for x in D["tulang"]]
        s.K = Rangka(D)
        s.ix = s.K.ix
        s.zw, s.zh, s.zb, s.zn, s.zs, s.puncak = z[f"{nama}||ukuran"]
        s.B = {}
        for k in z:
            q = k.split("|")
            if q[0] == nama and q[1]:
                s.B.setdefault(q[1], {})[q[2]] = z[k]
        s.pria = nama.startswith("p")
        s.sol = min(s.B[k]["V"][:, 2].min() for k in ("sepatu_l", "sepatu_r")) if s.pria else -0.03

    def mainkan(s, n, klip, mulai, di, hadap=0.0, laju=1.0, gerak=None, ubah=None, angin=(1.9, -0.9, 0.1), t0=0.0):
        """Siapkan n frame. di = (x, y) panggung di frame 0; hadap = 0 menghadap laut, positif ke kanan (radian)."""
        K, N = s.K, n + PRA
        G, p = K.pose(f"{BVH}{klip}.bvh", mulai - PRA / FPS * laju, N, laju, FPS, gerak)
        if gerak:  # luruskan jalannya: arah tempuh diputar ke -Y, ayunan badan tetap ada
            g = np.exp(-(np.linspace(-2.6, 2.6, 61) ** 2) / 2)
            c = np.stack(
                [np.convolve(np.pad(p[:, i], 30, "reflect", reflect_type="odd"), g / g.sum(), "valid") for i in (0, 1)],
                1,
            )
            v = np.gradient(c, axis=0)
            a = np.unwrap(np.arctan2(v[:, 0], -v[:, 1]))
            q = np.stack([putar([0, 0, 1], -x) for x in a])
            G = q[:, None] @ G
            r = np.concatenate([p[:, :2] - c, np.zeros((N, 1))], 1)
            r = np.einsum("nij,nj->ni", q, r)[:, :2]
            p[:, 0], p[:, 1] = r[:, 0], r[:, 1] - np.cumsum(np.linalg.norm(v, axis=1))
        R = putar([0, 0, 1], math.pi - hadap)
        G = R @ G
        p = p @ R.T
        p[:, :2] += np.array(di) - p[PRA, :2]
        P = K.letak(G, p)
        # telapak kaki menapak lantai
        q = []
        for sd in "lr":
            f, b = K.p0(f"foot_{sd}"), K.p0(f"ball_{sd}")
            for i, c in (
                ("foot", (f[0], f[1] + 0.045, s.sol)),
                ("ball", (b[0], b[1], s.sol)),
                ("ball", (b[0], b[1] - 0.05, s.sol)),
            ):
                k = s.ix[f"{i}_{sd}"]
                q.append((P[:, k] + G[:, k] @ (np.array(c) - K.P0[k]))[:, 2])
        lo = np.min(q, 0)
        g = np.exp(-(np.linspace(-2, 2, 9) ** 2))
        lo = np.convolve(np.pad(lo, 4, "edge"), g / g.sum(), "valid")
        p[:, 2] -= lo - 0.004
        P = K.letak(G, p)
        s.t = (np.arange(N) - PRA) / FPS
        s.t0 = t0
        s.depan = np.array([math.sin(hadap), math.cos(hadap), 0.0])
        s.kanan = np.array([math.cos(hadap), -math.sin(hadap), 0.0])
        s.alat = {}
        if ubah:
            P = ubah(s, G, P, s.t)
        s.G, s.P, s.N, s.angin = G, P, N, np.array(angin, "f4")
        s.kain = {}
        for nm in sorted(s.B, key=lambda k: k == "rok_luar"):
            b = s.B[nm]
            if "bentuk" not in b:
                continue
            jenis = "satin" if nm.startswith("rok") else "syal" if "syal" in nm else "wol"
            V, W = (b["kV"], b["kW"]) if "kV" in b else (b["V"], b["W"])
            s.kain[nm] = [Kain(V, b["jepit"], b["bentuk"], jenis, nm.startswith("rok")), V, W.astype("f4")]
        s.f, s.ingat = -1, {}
        return s

    # ---------- pembantu untuk `ubah` ----------
    def pandang(s, G, arah, kuat):
        """Kepala dan leher menoleh ke arah panggung `arah`."""
        kuat = np.broadcast_to(kuat, len(G)).astype(float)
        arah = np.broadcast_to(np.asarray(arah, float), (len(G), 3))
        for tl, k in (("neck_01", 0.45), ("head", 1.0)):
            i = s.ix[tl]
            Q = putar_ke(G[:, s.ix["head"]] @ np.array([0, -1.0, 0]), arah, kuat * k)
            for j in s.K.turunan(i):
                G[:, j] = Q @ G[:, j]

    def kepala_datar(s, G, k=0.5):
        """Kurangi kepala menunduk dari rekaman."""
        d = G[:, s.ix["head"]] @ np.array([0, -1.0, 0])
        d[:, 2] *= 1 - k
        s.pandang(G, d, 1.0)

    def titik(s, G, P, tulang, geser):
        """Titik (n,3) yang menempel di tulang; geser diukur dari sikap diam."""
        i = s.ix[tulang]
        return P[:, i] + G[:, i] @ (np.asarray(geser, float) - s.K.P0[i])

    # ---------- hasil ----------
    def _kaki(s, f):
        P = s.P[f]
        q = lambda n: P[s.ix[n]].astype("f4")
        # jari-jari di pangkal dan ujung; rok wanita disangga rok dalam yang mengembang
        r = ((0.110, 0.108), (0.105, 0.100), (0.08, 0.06)) if s.pria else ((0.100, 0.128), (0.128, 0.145), (0.10, 0.08))
        o = []
        for sd in "lr":
            h = {n: q(f"{n}_{sd}") for n in ("thigh", "calf", "foot", "ball")}
            if not s.pria:  # rok dalam yang kaku meratakan lutut, jadi lututnya tidak menonjol dari gaun
                h["calf"] = h["calf"] * 0.45 + (h["thigh"] + h["foot"]) * 0.275
            for (a, b), q0 in zip((("thigh", "calf"), ("calf", "foot"), ("foot", "ball")), r):
                o.append((h[a], h[b], *q0))
        return o

    def _maju(s):
        """Satu langkah simulasi; s.f menunjuk frame yang sudah jadi."""
        f = s.f + 1
        f0 = max(f - 1, 0)
        for nm, (k, V, W) in s.kain.items():
            T0, T1 = s.K.kulit(s.G[[f0, f]], s.P[[f0, f]], V, W).reshape(2, k.m, k.n, 3)
            d = s.kain["rok"][0] if nm == "rok_luar" else None
            for _ in range(1):
                k.langkah(T0, T1, s._kaki(f0), s._kaki(f), s.angin, s.t0 + s.t[f], dalam=d)
        s.f = f

    def titik_semua(s, i):
        """Semua bagian di frame i: {nama: titik panggung}."""
        if i in s.ingat:
            return s.ingat[i]
        while s.f < i + PRA:
            s._maju()
        f = i + PRA
        assert s.f == f, "frame harus diminta berurutan"
        o = {}
        t = s.t0 + s.t[f]
        for nm, b in s.B.items():
            if nm in s.kain:
                x = s.kain[nm][0].x
                if "rc" in b:
                    r, c = b["rc"].T
                    i0, j0 = np.floor(r).astype(int), np.floor(c).astype(int)
                    fr, fc = (r - i0)[:, None], (c - j0)[:, None]
                    m, n = x.shape[:2]
                    g = lambda a, e: x[np.minimum(a, m - 1), e % n]
                    x = lerp(lerp(g(i0, j0), g(i0, j0 + 1), fc), lerp(g(i0 + 1, j0), g(i0 + 1, j0 + 1), fc), fr)
                o[nm] = x.reshape(-1, 3)
                continue
            V = b["V"]
            if "goyang" in b:
                a, q = b["goyang"][:3], b["goyang"][3]
                d = np.linalg.norm(V - a, axis=1)
                k = q * (d / 0.22) ** 1.5
                V = V + np.stack(
                    [
                        k * (0.5 * np.sin(2.2 * t + 5 * d) + 0.4 * np.sin(6.1 * t + 15 * d) + 0.4),
                        k * (0.35 * np.sin(3.1 * t + 9 * d + 1) + 0.5),
                        k * 0.5 * np.sin(4.3 * t + 11 * d + 2),
                    ],
                    1,
                )
            o[nm] = s.K.kulit(s.G[f : f + 1], s.P[f : f + 1], V, b["W"].astype("f4"))[0]
        z = data()
        for alat, (T, R) in s.alat.items():
            for k in z:
                q = k.split("|")
                if q[0] == alat:
                    o[f"{alat}|{q[1]}"] = (z[k] @ R[f].T + T[f]).astype("f4")
        s.ingat = {k: v for k, v in s.ingat.items() if k == i - 1} | {i: o}
        return o
