"""Bentuk pakaian hasil TripoSG dipaskan ke tubuh: skala, pose, bobot tulang, lalu dibuka ke pose dasar.

Tubuh ditekuk supaya sama dengan pose pakaian, bobot tulang diambil dari kulit terdekat, lalu pakaian
dikembalikan ke pose dasar tubuh. Setelah itu pakaian bergerak dengan rangka yang sama."""

import numpy as np
import trimesh
from scipy import sparse
from scipy.spatial import cKDTree


class Tubuh:
    def __init__(self, f):
        d = np.load(f)
        self.P, self.W, self.F, self.body = d["P"].astype(float), d["W"].astype(float), d["F"], d["body"]
        self.nama = [str(x) for x in d["B"]]
        self.kepala, self.ujung, self.induk = d["H"].astype(float), d["T"].astype(float), d["I"]
        self.X = np.tile(np.eye(4), (len(self.nama), 1, 1))  # gerak tiap tulang dari pose dasar

    def i(self, n):
        return self.nama.index(n)

    def titik(self, n, p=None):
        """Letak pangkal tulang sesudah ditekuk."""
        i = self.i(n)
        p = self.kepala[i] if p is None else p
        return self.X[i, :3, :3] @ p + self.X[i, :3, 3]

    def turunan(self, i):
        o = [i]
        for k in range(i + 1, len(self.nama)):
            if self.induk[k] in o:
                o.append(k)
        return o

    def putar(self, n, R, pusat=None):
        """Putar tulang n dan semua turunannya mengelilingi pangkalnya."""
        c = self.titik(n) if pusat is None else pusat
        A = np.eye(4)
        A[:3, :3], A[:3, 3] = R, c - R @ c
        for k in self.turunan(self.i(n)):
            self.X[k] = A @ self.X[k]

    def arah(self, n, sampai, tuju):
        """Putar tulang n supaya pangkal tulang `sampai` mengarah ke titik tuju."""
        a = self.titik(sampai) - self.titik(n)
        b = np.asarray(tuju, float) - self.titik(n)
        self.putar(n, antar(a, b))

    def geser(self, n, d):
        A = np.eye(4)
        A[:3, 3] = d
        for k in self.turunan(self.i(n)):
            self.X[k] = A @ self.X[k]

    def kulit(self):
        M = (self.W / np.maximum(self.W.sum(1, keepdims=True), 1e-6) @ self.X.reshape(-1, 16)).reshape(-1, 4, 4)
        return np.einsum("vij,vj->vi", M[:, :3, :3], self.P) + M[:, :3, 3]


def antar(a, b):
    """Putaran terpendek dari arah a ke arah b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def buka(f):
    """PLY TripoSG (y ke atas) menjadi z ke atas, tanpa serpihan kecil."""
    m = trimesh.load(f, process=False)
    lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(m.faces))
    n = np.bincount(lab)
    m.update_faces(n[lab] > max(200, n.max() * 0.002))
    m.remove_unreferenced_vertices()
    v = np.asarray(m.vertices)
    V = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    return V, np.asarray(m.faces)


def tetangga(n, F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    return sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def bobot(t, V, F, pakai, halus=40, k=6):
    """Bobot tulang dari kulit terdekat, dihaluskan di sepanjang kain. pakai = tulang yang boleh ikut."""
    S = t.kulit()
    boleh = np.array([any(n.startswith(p) for p in pakai) for n in t.nama])
    ada = t.body & ((t.W * boleh).sum(1) > 0.5)
    guna = np.nonzero(boleh & (t.W[ada].max(0) > 1e-3))[0]
    S, W = S[ada], t.W[ada][:, guna].astype("f4")
    W /= W.sum(1, keepdims=True)
    d, j = cKDTree(S).query(V, k=k)
    b = 1 / (d + 0.004) ** 2
    b /= b.sum(1, keepdims=True)
    w = sum(b[:, [i]].astype("f4") * W[j[:, i]] for i in range(k))
    A = tetangga(len(V), F).astype("f4")
    for _ in range(halus):
        w = 0.4 * w + 0.6 * (A @ w)
    return w / w.sum(1, keepdims=True), guna


def ke_dasar(t, V, w):
    """Kebalikan dari menekuk: titik kain pada pose dasar tubuh."""
    w, guna = w
    M = (w @ t.X[guna].reshape(-1, 16)).reshape(-1, 4, 4)
    return np.einsum("vij,vj->vi", np.linalg.inv(M[:, :3, :3]), V - M[:, :3, 3])


def irisan(V, z, tebal=0.012):
    return V[np.abs(V[:, 2] - z) < tebal]


def celana(t, f):
    V, F = buka(f)
    V[:, 2] -= V[:, 2].min()
    # selangkangan: irisan tertinggi yang masih terbelah dua di sekitar tengah
    tengah = np.median(irisan(V, 1.45)[:, 0])
    tengah = (irisan(V, 1.45)[:, 0].min() + irisan(V, 1.45)[:, 0].max()) / 2
    belah = 1.0
    for z in np.arange(1.0, 1.5, 0.01):
        q = irisan(V, z, 0.006)
        if (np.abs(q[:, 0] - tengah) < 0.05).any():
            x = np.sort(q[:, 0])
            if np.diff(x[(x > tengah - 0.15) & (x < tengah + 0.15)]).max() < 0.02:
                belah = z
                break
    print("celana: tengah", round(tengah, 3), "selangkangan", round(belah, 3), "tinggi", round(V[:, 2].max(), 3))
    q = irisan(V, belah + 0.2)
    ym = (q[:, 1].min() + q[:, 1].max()) / 2
    lebar = 0.405 / (q[:, 0].max() - q[:, 0].min())
    zt = 0.885
    V[:, 0] = (V[:, 0] - tengah) * lebar
    V[:, 1] = (V[:, 1] - ym) * lebar - 0.022
    V[:, 2] = np.where(V[:, 2] < belah, V[:, 2] / belah * zt, zt + (V[:, 2] - belah) * 0.56)
    for s, sisi in (("L", 1), ("R", -1)):

        def poros(z):
            q = irisan(V, z)
            q = q[q[:, 0] * sisi > 0]
            return np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2, z])

        lutut, kaki = poros(0.50), poros(0.14)
        t.arah(f"upperleg01.{s}", f"lowerleg01.{s}", lutut + [0, -0.008, 0.02])
        t.arah(f"lowerleg01.{s}", f"foot.{s}", [kaki[0], kaki[1] + 0.012, 0.085])
        sep = V[(V[:, 2] < 0.05) & (V[:, 0] * sisi > 0)]
        c = sep.mean(0)
        u = np.linalg.svd(sep[:, :2] - c[:2], full_matrices=False)[2][0]
        u = u if u[1] < 0 else -u
        a = t.titik(f"toe1-1.{s}") - t.titik(f"foot.{s}")
        a[2] = 0
        t.putar(f"foot.{s}", antar(a, np.array([u[0], u[1], 0])))
        print(s, "lutut", lutut.round(3), "mata kaki", kaki.round(3), "arah sepatu", u.round(2))
    w = bobot(t, V, F, ("root", "spine", "pelvis", "upperleg", "lowerleg", "foot", "toe"))
    return V, F, w


def simpan(f, t, V, F, w):
    """Simpan pakaian: titik saat difoto, titik pose dasar, muka, bobot, nama tulang."""
    R = ke_dasar(t, V, w)
    w, guna = w
    np.savez_compressed(f, foto=V.astype("f4"), P=R.astype("f4"), F=F.astype("i4"), W=w.astype("f4"), B=np.array(t.nama)[guna])
    return R


def licinkan(V, F, kali=8):
    """Hilangkan riak kisi tanpa mengecilkan bentuk (Taubin)."""
    A = tetangga(len(V), F)
    V = V.copy()
    for _ in range(kali):
        V += 0.5 * (A @ V - V)
        V -= 0.53 * (A @ V - V)
    return V


def arah_titik(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        for j in range(3):
            N[:, j] += np.bincount(F[:, i], n[:, j], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def terlihat(V, F, sudut, zc, H, px=700, tebal=0.012):
    """Titik yang tidak terhalang dari kamera lurus pada sudut itu (0 = depan)."""
    a = np.radians(sudut - 90)
    kam, kanan = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
    S = np.concatenate([V, V[F].mean(1)])
    u, z, d = S @ kanan, S[:, 2], S @ kam
    i = np.clip(((u / H + 0.5) * px).astype(int), 0, px - 1) * px + np.clip(((z - zc) / H + 0.5) * px, 0, px - 1).astype(int)
    m = np.full(px * px, -9.0)
    np.maximum.at(m, i, d)
    return d[: len(V)] > m[i[: len(V)]] - tebal, kam


def foto(V, F, gambar, zc, H, mulai=0.25, penuh=0.65):
    """Koordinat gambar, bobot, dan warna di tiap titik untuk foto {sudut: berkas}."""
    import cv2

    N = arah_titik(V, F)
    A = tetangga(len(V), F)
    o = {}
    for sudut, f in gambar.items():
        g = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB)
        h, l = g.shape[:2]
        lihat, kam = terlihat(V, F, sudut, zc, H)
        kanan = np.array([-kam[1], kam[0], 0])
        uv = np.stack([0.5 + V @ kanan / (H * l / h), 0.5 + (V[:, 2] - zc) / H], 1)
        w = np.clip((N @ kam - mulai) / (penuh - mulai), 0, 1) * lihat
        for _ in range(6):
            w = np.minimum(w, 0.5 * w + 0.5 * (A @ w))
        x = np.clip(uv[:, 0] * l, 0, l - 1).astype(int)
        y = np.clip((1 - uv[:, 1]) * h, 0, h - 1).astype(int)
        o[sudut] = (uv, w, g[y, x].astype(float))
    return o
