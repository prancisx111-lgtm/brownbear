"""Pola baju Belle Epoque dibuat dari tubuh masing-masing tokoh. Numpy saja; satuan meter, depan = -Y."""

import math

import numpy as np

TAU = 2 * math.pi
halus = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Bagian:
    """Satu potong kain: titik, sisi, bobot rangka, uv (meter), bahan, dan kekuatan jepit (None = ikut tubuh)."""

    def __init__(self, nama, V, F, W, bahan, uv=None, jepit=None, tebal=0.0, haluskan=1, **sifat):
        self.nama, self.V, self.F, self.W, self.bahan = (
            nama,
            np.asarray(V, "f8"),
            np.asarray(F, "i4"),
            np.asarray(W, "f4"),
            bahan,
        )
        self.uv = np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float)
        self.jepit, self.tebal, self.haluskan, self.sifat = jepit, tebal, haluskan, sifat


def normal(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def sisi(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
    E = E[E[:, 0] != E[:, 1]]
    return np.unique(E, axis=0, return_counts=True)


def ratakan(V, F, n, k=0.5, tahan=None):
    """Laplace; titik tepi hanya dirata-ratakan sepanjang tepinya."""
    E, c = sisi(F)
    tepi = np.zeros(len(V), bool)
    B = E[c == 1]
    tepi[B.ravel()] = True
    E = np.concatenate([E[~(tepi[E[:, 0]] | tepi[E[:, 1]])], E[tepi[E[:, 0]] ^ tepi[E[:, 1]]], B])
    V = V.copy()
    a, b = E[:, 0], E[:, 1]
    tb = np.isin(np.arange(len(E)), np.arange(len(E) - len(B), len(E)))
    ab, ba = ~tepi[a] | tb, ~tepi[b] | tb
    d = np.zeros(len(V))
    np.add.at(d, a, ab * 1.0)
    np.add.at(d, b, ba * 1.0)
    for _ in range(n):
        S = np.zeros_like(V)
        np.add.at(S, a, V[b] * ab[:, None])
        np.add.at(S, b, V[a] * ba[:, None])
        Q = V + k * (S / np.maximum(d, 1)[:, None] - V) * (d > 0)[:, None]
        V = Q if tahan is None else V + (Q - V) * tahan[:, None]
    return V


def bagi(V, F, *A):
    """Satu tingkat Catmull-Clark untuk sisi empat; larik lain dibagi rata."""
    n = len(V)
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
    U, iv, c = np.unique(E, axis=0, return_inverse=True, return_counts=True)
    iv = iv.reshape(-1)
    m = len(F)
    pf = V[F].mean(1)
    sf = np.zeros((len(U), 3))
    np.add.at(sf, iv, np.tile(pf, (4, 1)))
    tp = c == 1
    pe = np.where(tp[:, None], (V[U[:, 0]] + V[U[:, 1]]) / 2, (V[U[:, 0]] + V[U[:, 1]] + sf) / 4)
    val, sF, sE = np.zeros(n), np.zeros((n, 3)), np.zeros((n, 3))
    nf = np.zeros(n)
    for k in range(4):
        np.add.at(sF, F[:, k], pf)
        np.add.at(nf, F[:, k], 1)
    mid = (V[U[:, 0]] + V[U[:, 1]]) / 2
    for k in range(2):
        np.add.at(sE, U[:, k], mid)
        np.add.at(val, U[:, k], 1)
    v = np.maximum(val, 1)[:, None]
    pv = (sF / np.maximum(nf, 1)[:, None] + 2 * sE / v + (v - 3) * V) / v
    sb, nb = np.zeros((n, 3)), np.zeros(n)
    for k in range(2):
        np.add.at(sb, U[tp, k], mid[tp])
        np.add.at(nb, U[tp, k], 1)
    tb = nb > 0
    pv[tb] = (sb[tb] / nb[tb][:, None] + V[tb]) / 2
    ie, ic = n + iv.reshape(4, m).T, n + len(U) + np.arange(m)
    Fb = np.concatenate([np.stack([F[:, k], ie[:, k], ic, ie[:, k - 1]], 1) for k in range(4)])
    r = [np.concatenate([a, (a[U[:, 0]] + a[U[:, 1]]) / 2, a[F].mean(1)]) for a in A]
    return (np.concatenate([pv, pe, pf]), Fb, *r)


def ambil(V, F, pilih, *A):
    """Hanya sisi yang semua titiknya terpilih."""
    F = F[pilih[F].all(1)]
    u, iv = np.unique(F, return_inverse=True)
    return (V[u], iv.reshape(F.shape), *(a[u] for a in A))


def potong(V, F, f, *A):
    """Gunting di garis f = 0, sisakan f < 0. Tepinya mulus karena segitiga dibelah tepat di garis."""
    utuh = (f[F] < 0).all(1)
    F0, F = F[utuh], F[~utuh]
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    f = np.where(np.abs(f) < 1e-6, 1e-6, f)
    dl = f[T] < 0
    k = dl.sum(1)
    hasil, baru, ix, n = [F0, T[k == 3][:, [0, 1, 2, 2]]], [], {}, len(V)

    def tengah(a, b):
        q = (min(a, b), max(a, b))
        if q not in ix:
            ix[q] = n + len(baru)
            t = f[q[0]] / (f[q[0]] - f[q[1]])
            baru.append((q[0], q[1], t))
        return ix[q]

    R = []
    for t, d, c in zip(T[(k == 1) | (k == 2)], dl[(k == 1) | (k == 2)], k[(k == 1) | (k == 2)]):
        i = int(np.argmax(d) if c == 1 else np.argmin(d))
        a, b, e = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
        p, q = tengah(a, b), tengah(a, e)
        R.append([a, p, q, q] if c == 1 else [p, b, e, q])
    if R:
        hasil.append(np.array(R))
    F = np.concatenate(hasil)
    if baru:
        i, j, t = (np.array(x) for x in zip(*baru))
        i, j = i.astype(int), j.astype(int)
        cam = lambda a: np.concatenate([a, a[i] * (1 - t[:, None]) + a[j] * t[:, None]])
        V, A = cam(V), [cam(a) for a in A]
    u, iv = np.unique(F, return_inverse=True)
    return (V[u], iv.reshape(F.shape), *(a[u] for a in A))


def tepi(F):
    """Rantai titik di tiap tepi terbuka, urut."""
    E, c = sisi(F)
    tg = {}
    for a, b in E[c == 1]:
        tg.setdefault(a, []).append(b)
        tg.setdefault(b, []).append(a)
    sisa, R = set(tg), []
    while sisa:
        a = min(sisa, key=lambda q: len(tg[q]))
        r = [a]
        sisa.discard(a)
        while True:
            b = next((q for q in tg[r[-1]] if q in sisa), None)
            if b is None:
                break
            r.append(b)
            sisa.discard(b)
        R.append((np.array(r), r[0] in tg[r[-1]] and len(r) > 2))
    return R


def jala(P, tutup=False):
    """Kisi titik (baris, kolom, 3) menjadi titik, sisi, dan uv dalam meter."""
    r, c = P.shape[:2]
    I = np.arange(r * c).reshape(r, c)
    J = np.concatenate([I, I[:, :1]], 1) if tutup else I
    F = np.stack([J[:-1, :-1], J[:-1, 1:], J[1:, 1:], J[1:, :-1]], -1).reshape(-1, 4)
    du = np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0)
    dv = np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1)
    u, v = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
    return P.reshape(-1, 3), F, np.stack(np.broadcast_arrays(u[None], v[:, None]), -1).reshape(-1, 2)


def pipa(P, r, n=6, tutup=False):
    """Pipa mengikuti garis P (titik, 3)."""
    P = np.asarray(P, float)
    t = np.gradient(P, axis=0) if not tutup else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    a = np.cross(t, [0.13, 0.31, 0.94])
    a /= np.maximum(np.linalg.norm(a, axis=1), 1e-9)[:, None]
    b = np.cross(t, a)
    q = np.arange(n) * TAU / n
    r = np.broadcast_to(r, len(P))
    G = P[:, None] + r[:, None, None] * (np.cos(q)[None, :, None] * a[:, None] + np.sin(q)[None, :, None] * b[:, None])
    if tutup:
        G = np.concatenate([G, G[:1]])
    return jala(G, True)


def bola(c, r, nu=12, nv=8):
    v, u = np.linspace(0, math.pi, nv), np.arange(nu) * TAU / nu
    P = np.stack([np.sin(v)[:, None] * np.cos(u), np.sin(v)[:, None] * np.sin(u), np.cos(v)[:, None] * np.ones(nu)], -1)
    return jala(P * np.asarray(r) + np.asarray(c), True)


def gabung(*X):
    V, F, U, n = [], [], [], 0
    for v, f, u in X:
        V.append(v)
        F.append(f + n)
        U.append(u)
        n += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(U)


def mawar(c, arah, r, benih=0, lapis=5):
    """Bunga mawar dari kelopak melengkung bertumpuk."""
    g = np.random.default_rng(benih)
    a = np.asarray(arah, float) / np.linalg.norm(arah)
    x = np.cross(a, [0.3, 0.2, 0.93])
    x /= np.linalg.norm(x)
    y = np.cross(a, x)
    X = []
    for l in range(lapis):
        n, k = 3 + l, (l + 0.6) / lapis
        for i in range(n):
            q = i * TAU / n + l * 0.9 + g.uniform(-0.15, 0.15)
            s, t = np.meshgrid(np.linspace(0, 1, 5), np.linspace(-1, 1, 6), indexing="ij")
            lb = 0.95 * TAU / n / 2 * (0.5 + 0.7 * s) * 1.35
            buka = 0.15 + 1.25 * k**1.4
            rr = r * (0.12 + 0.88 * k) * (s ** (0.75)) * (0.45 + 0.55 * math.sin(min(buka, 1.5)))
            tt = r * (1.05 - 0.55 * k) * s**1.2 * math.cos(buka * 0.75) - r * 0.12 * k * s**6 * 2.2
            rr = rr * (1 - 0.1 * t**2)
            w = q + lb * t
            X.append(
                jala((c + rr[..., None] * (np.cos(w)[..., None] * x + np.sin(w)[..., None] * y) + tt[..., None] * a))
            )
    return gabung(*X)


def bulu(P, lebar, n=70, benih=0):
    """Bulu burung unta: tulang sepanjang P, helai kiri kanan yang melengkung turun."""
    g = np.random.default_rng(benih)
    P = np.asarray(P, float)
    k = np.linspace(0, 1, len(P))
    pos = lambda t: np.stack([np.interp(t, k, P[:, i]) for i in range(3)], -1)
    T = np.gradient(P, axis=0)
    X = [pipa(P, np.linspace(0.0022, 0.0006, len(P)), 5)]
    for i in range(n):
        t = (i + 0.5) / n
        d = np.array([np.interp(t, k, T[:, j]) for j in range(3)])
        d /= np.linalg.norm(d)
        s0 = np.cross(d, [0, 0, 1.0])
        s0 /= np.linalg.norm(s0) + 1e-9
        for sg in (-1, 1):
            L = lebar * (0.35 + 0.65 * math.sin(math.pi * min(t * 0.85 + 0.15, 1)) ** 0.7) * g.uniform(0.8, 1.15)
            q = np.linspace(0, 1, 7)[:, None]
            o = g.uniform(-0.25, 0.25)
            h = pos(t) + L * q * (
                s0 * sg * (1 - 0.25 * q) + d * (0.45 + 0.3 * q) + np.array([0, 0, 1]) * (0.18 + o - (0.75 + o) * q**1.6)
            )
            w = np.cross(np.gradient(h, axis=0), s0 * 0.2 + [0, 0, 1.0])
            w /= np.linalg.norm(w, axis=1)[:, None] + 1e-9
            w = w * (0.0032 * (1 - 0.75 * q))
            X.append(jala(np.stack([h - w, h + w], 1)))
    return gabung(*X)


class Badan:
    """Ukuran tubuh dan kain dasar dari sebuah tokoh."""

    def __init__(self, D):
        V, F, W, G = D["badan"]
        V = V.astype("f8")
        self.D, self.ix = D, {n: i for i, n in enumerate(D["tulang"])}
        self.P = {n: np.asarray(D["M"])[i, :3, 3] for n, i in self.ix.items()}
        m = np.zeros(len(V), bool)
        m[G["helper-tights"]] = True
        self.V, self.F, self.W = ambil(V, F, m, W)
        self.V, self.F, self.W = bagi(self.V, self.F, self.W)
        self.N = normal(self.V, self.F)
        if (self.N * (self.V - self.V.mean(0)))[:, 1].mean() < 0:
            self.F = self.F[:, ::-1]
            self.N = -self.N
        self.wl = {s: self.W[:, [self.ix[f"{b}_{s}"] for b in ("upperarm", "lowerarm", "hand")]].sum(1) for s in "lr"}
        self.lengan = self.wl["l"] + self.wl["r"]
        self.kaki = self.W[:, [self.ix[f"{b}_{s}"] for s in "lr" for b in ("thigh", "calf", "foot", "ball")]].sum(1)
        self.trs = self.V[self.lengan < 0.25]
        zp, zs = self.P["pelvis"][2], self.P["upperarm_l"][2]
        z = np.linspace(zp + 0.04, zs - 0.18, 40)
        kel = [self.sangga(q, np.linspace(0, TAU, 36, endpoint=False)).mean() for q in z]
        self.zw = z[int(np.argmin(kel))]  # pinggang
        dep = self.trs[(self.trs[:, 2] > self.zw + 0.08) & (self.trs[:, 2] < zs - 0.02)]
        self.zb = dep[np.argmin(dep[:, 1]), 2]  # dada
        z = np.linspace(zp - 0.1, zp + 0.08, 20)
        self.zh = z[int(np.argmax([self.sangga(q, np.linspace(0, TAU, 36, endpoint=False)).mean() for q in z]))]
        self.zn, self.zs = self.P["neck_01"][2], zs
        v, w = V[: len(W)], W
        kp = v[w[:, self.ix["head"]] > 0.95]
        self.kepala = kp[kp[:, 2] > kp[:, 2].max() - 0.2]
        self.puncak = kp[:, 2].max()

    def pusat(self, z):
        q = self.trs[np.abs(self.trs[:, 2] - z) < 0.02]
        return (q[:, 1].min() + q[:, 1].max()) / 2 if len(q) else 0.0

    def sangga(self, z, th, tebal=0.014, titik=None):
        """Jari-jari luar tubuh ke arah th pada tinggi z (th=0 ke depan, positif ke kiri tokoh)."""
        T = self.trs if titik is None else titik
        q = T[np.abs(T[:, 2] - z) < tebal]
        y = (q[:, 1].min() + q[:, 1].max()) / 2
        A = np.stack([np.sin(th), -np.cos(th)], -1)
        s = ((q[:, :2] - [0, y]) @ A.T).max(0)
        # dari fungsi sangga ke jari-jari hampiran
        S = np.stack([s * np.interp(d, [0, 1.2], [1, 1 / math.cos(1.0)]) for d in (0,)])
        return S.min(0)

    def bobot(self, V, k=5, arm=True):
        """Bobot rangka untuk titik baru dari titik tubuh terdekat."""
        T, W = (self.V, self.W) if arm else (self.V[self.lengan < 0.25], self.W[self.lengan < 0.25])
        o = np.empty((len(V), W.shape[1]), "f4")
        for i in range(0, len(V), 800):
            d = ((V[i : i + 800, None] - T[None]) ** 2).sum(-1)
            j = np.argpartition(d, k, 1)[:, :k]
            q = 1 / (np.take_along_axis(d, j, 1) + 1e-5)
            o[i : i + 800] = (W[j] * (q / q.sum(1)[:, None])[..., None]).sum(1)
        return o

    def kaku(self, n, tulang):
        W = np.zeros((n, len(self.ix)), "f4")
        W[:, self.ix[tulang]] = 1
        return W

    def lapis(self, pilih, jarak, licin=0, kunci=0.6):
        """Lapisan kain sejauh `jarak` dari tubuh, boleh dilicinkan supaya tidak menempel seperti kulit."""
        d = np.broadcast_to(jarak, len(self.V)).astype(float)
        V = self.V + self.N * d[:, None]
        if licin:
            Q = ratakan(V, self.F, licin)
            # jangan sampai masuk ke tubuh
            k = ((Q - self.V) * self.N).sum(1)
            V = Q + self.N * np.maximum(d * kunci - k, 0)[:, None]
            V = ratakan(V, self.F, 2)
        return ambil(V, self.F, pilih, self.W, self.V, self.uv_badan(), d)

    def uv_badan(self):
        th = np.arctan2(self.V[:, 0], -(self.V[:, 1] - self.pusat(self.zw)))
        return np.stack([th * 0.14, self.V[:, 2] - self.zw], 1)

    # ---------- potongan yang dipakai beberapa baju ----------
    def rok(
        self,
        nama,
        bahan,
        maju,
        samping,
        belakang,
        ekor,
        lipit=26,
        dalam=0.016,
        atas=0.0,
        baris=64,
        kolom=168,
        dasar=0.012,
        **s,
    ):
        """Rok panjang: menempel di pinggul lalu melebar, bagian belakang menyapu lantai."""
        th = np.arange(kolom) * TAU / kolom
        z0, zh = self.zw + atas, self.zh
        rw, rh = self.sangga(self.zw, th) + 0.006, self.sangga(zh, th) + 0.014
        cb, cs = halus(-np.cos(th), 0.15, 1.0), np.sin(th) ** 2
        cf = np.clip(np.cos(th), 0, 1) ** 2
        lebar = maju * cf + samping * cs * (1 - cb) + belakang * cb
        P = np.zeros((baris, kolom, 3))
        for i in range(baris):
            t = i / (baris - 1)
            z = z0 + (dasar - z0) * t
            a = halus(np.array(z), zh, self.zw)
            r = rh + (rw - rh) * a
            k = np.clip((zh - z) / (zh - dasar), 0, 1)
            r = r + lebar * k**1.55 + ekor * cb * np.clip((t - 0.62) / 0.38, 0, 1) ** 1.7
            g = (
                np.cos(lipit * th + 1.3 * np.sin(3 * th))
                * dalam
                * (0.12 + 0.88 * k**0.8)
                * (0.55 + 0.45 * cb + 0.3 * cs)
            )
            r = r + g
            y = self.pusat(max(z, zh)) * (1 - 0.0 * k)
            P[i] = np.stack([r * np.sin(th), y - r * np.cos(th), np.full(kolom, z) + 0.006 * cb * k], -1)
        V, F, uv = jala(P, True)
        F = F[:, ::-1]
        W = self.bobot(V, arm=False)
        zz = V[:, 2]
        g = halus(zz, zh, self.zw)[:, None]
        W = W * g + self.kaku(len(V), "pelvis") * (1 - g)
        uv = np.stack([np.tile(th * 0.62, (baris, 1)).ravel(), np.repeat(np.linspace(z0 - dasar, 0, baris), kolom)], 1)
        jp = halus(zz, zh + 0.0 * zh, self.zw - 0.02)
        return Bagian(nama, V, F, W, bahan, uv, jp, bentuk=(baris, kolom), **s)

    def ekor_jas(
        self,
        nama,
        bahan,
        sudut_atas,
        sudut_bawah,
        panjang,
        kembang,
        jarak=0.026,
        naik=0.004,
        baris=36,
        kolom=30,
        pangkat=0.6,
        **s,
    ):
        """Bagian bawah jas: dua belah kiri dan kanan, terbuka di depan dan di tengah belakang."""
        R = []
        for sg in (1, -1):
            P = np.zeros((baris, kolom, 3))
            for i in range(baris):
                t = i / (baris - 1)
                z = self.zw + naik - t * panjang
                a = sudut_atas + (sudut_bawah - sudut_atas) * t**pangkat
                th = np.linspace(a, math.pi + 0.05, kolom)
                rh = self.sangga(max(min(z, self.zw), self.zh), th, 0.02)
                r = rh + jarak - 0.011 * halus(np.array(t), 0.09, 0.0) + kembang * t**1.2 + 0.006 * np.cos(9 * th) * t
                y = self.pusat(max(z, self.zh))
                P[i] = np.stack([sg * r * np.sin(th), y - r * np.cos(th), np.full(kolom, z)], -1)
            V, F, uv = jala(P)
            F = F if sg < 0 else F[:, ::-1]
            W = self.bobot(V, arm=False)
            g = halus(V[:, 2], self.zh, self.zw)[:, None]
            W = W * g + self.kaku(len(V), "pelvis") * (1 - g)
            q = np.repeat(np.linspace(0, 1, baris), kolom)
            jp = np.clip(1 - q * panjang / 0.05, 0, 1)
            R.append(Bagian(f"{nama}_{'l' if sg > 0 else 'r'}", V, F, W, bahan, uv, jp, bentuk=(baris, kolom), **s))
        return R

    def lengan_balon(
        self,
        sd,
        bahan,
        puncak,
        akhir=1.0,
        balon=0.075,
        pas=0.007,
        lipit=17,
        baris=46,
        kolom=56,
        pusat=0.38,
        nama="lengan",
        turun=0.0,
    ):
        """Lengan gigot: menggelembung dari bahu, mengecil ke siku, lalu pas. akhir: 1 = siku, 2 = pergelangan."""
        A, B, C = (self.P[f"{b}_{sd}"] for b in ("upperarm", "lowerarm", "hand"))
        q = self.V[self.wl[sd] > 0.5]
        us = np.linspace(-0.02, akhir, baris)
        P = np.zeros((baris, kolom, 3))
        ph = np.arange(kolom) * TAU / kolom
        d1, d2 = (B - A) / np.linalg.norm(B - A), (C - B) / np.linalg.norm(C - B)
        L1, L2 = np.linalg.norm(B - A), np.linalg.norm(C - B)
        t1, t2 = (q - A) @ d1, (q - B) @ d2
        for i, u in enumerate(us):
            c = A + (B - A) * u if u <= 1 else B + (C - B) * (u - 1)
            g = halus(np.array(u), 0.85, 1.15)
            d = d1 * (1 - g) + d2 * g
            d /= np.linalg.norm(d)
            a = np.cross(d, [0, 1.0, 0])
            a /= np.linalg.norm(a)
            b = np.cross(d, a)
            sl = q[np.abs((q - c) @ d) < 0.02]
            cc = sl.mean(0) if len(sl) > 6 else c
            cc = c + (cc - c) - d * ((cc - c) @ d)
            r0 = np.median(np.linalg.norm((sl - cc) - np.outer((sl - cc) @ d, d), axis=1)) if len(sl) > 6 else 0.045
            r0 = min(r0, 0.062)
            k = np.clip(u / 1.02, 0, 1)
            pf = (
                balon * np.sin(math.pi * np.clip(k, 0, 1) ** (math.log(0.5) / math.log(pusat))) ** 0.9
                if u < 1.02
                else 0.0
            )
            kr = np.exp(-((k / 0.13) ** 2)) + 0.5 * np.exp(-(((k - 1) / 0.12) ** 2))
            gl = 0.007 * np.cos(lipit * ph + 2 * np.sin(2 * ph)) * (min(pf / 0.03, 1) * (0.35 + kr))
            atas = np.cos(ph) * (1 if a[2] > 0 else -1)
            rr = r0 + pas + pf * (1 + 0.35 * atas) + gl
            P[i] = cc + rr[:, None] * (np.cos(ph)[:, None] * a + np.sin(ph)[:, None] * b)
            P[i, :, 2] -= turun * pf
        # tutup lubang bahu ke arah badan
        c = P[0].mean(0)
        P = np.concatenate([[c + (P[0] - c) * k - d1 * g for k, g in ((0.35, 0.012), (0.72, 0.010), (0.93, 0.004))], P])
        V, F, uv = jala(P, True)
        if (normal(V, F) * (V - P.mean(1).repeat(kolom, 0))).sum(1).mean() < 0:
            F = F[:, ::-1]
        W = self.bobot(P.mean(1).repeat(kolom, 0) * 0.45 + V * 0.55)
        return Bagian(f"{nama}_{sd}", V, F, W, bahan, uv, tebal=0.0)

    def cincin_leher(self, bawah, atas, jarak, miring=0.0, buka=0.0, kolom=48, condong=0.0):
        """Kerah tegak: kisi mengelilingi leher."""
        T, w = self.D["badan"][0][:13380], self.D["badan"][2][:13380]
        T = T[w[:, self.ix["neck_01"]] + w[:, self.ix["head"]] + w[:, self.ix["spine_03"]] > 0.8]
        a, b = self.P["neck_01"], self.P["head"]
        th = np.linspace(buka, TAU - buka, kolom, endpoint=buka > 0)
        A = np.stack([np.sin(th), -np.cos(th)])
        P = np.zeros((5, kolom, 3))
        for i in range(5):
            t = i / 4
            z = self.zn + bawah + (atas - bawah) * t
            # pusat leher mengikuti tulang; bahu dan rahang di luar 7,5 cm tidak dihitung
            y = a[1] + (b[1] - a[1]) * np.clip((z - a[2]) / (b[2] - a[2]), -0.5, 1.2)
            q = T[(np.abs(T[:, 2] - z) < 0.012) & (np.hypot(T[:, 0], T[:, 1] - y) < 0.078)]
            y = (q[:, 1].min() + q[:, 1].max()) / 2
            r = np.minimum(((q[:, :2] - [0, y]) @ A).max(0), 0.074) + jarak + condong * t
            if not buka:
                for _ in range(6):
                    r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
            P[i] = np.stack([r * np.sin(th), y - r * np.cos(th), z - miring * np.cos(th)], -1)
        return P
