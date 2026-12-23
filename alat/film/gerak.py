"""Pindahkan rekaman gerak CMU (BVH) ke rangka tokoh. Semua dalam numpy; tokoh menghadap -Y, Z ke atas."""

import math

import numpy as np

PETA = {
    "pelvis": "Hips", "spine_01": "LowerBack", "spine_02": "Spine", "spine_03": "Spine1", "neck_01": "Neck", "head": "Head",
}  # fmt: skip
for _s, _p in (("l", "Left"), ("r", "Right")):
    for _a, _b in (("clavicle", "Shoulder"), ("upperarm", "Arm"), ("lowerarm", "ForeArm"), ("hand", "Hand")):
        PETA[f"{_a}_{_s}"] = _p + _b
    for _a, _b in (("thigh", "UpLeg"), ("calf", "Leg"), ("foot", "Foot"), ("ball", "ToeBase")):
        PETA[f"{_a}_{_s}"] = _p + _b


def putar(sumbu, a):
    """Matriks putar (…,3,3) dari sumbu dan sudut."""
    s = np.asarray(sumbu, float)
    s = s / np.linalg.norm(s, axis=-1, keepdims=True)
    a = np.asarray(a, float)
    s, a = (
        np.broadcast_to(s, (*np.broadcast_shapes(s.shape[:-1], a.shape), 3)),
        np.broadcast_to(a, np.broadcast_shapes(s.shape[:-1], a.shape)),
    )
    K = np.zeros((*a.shape, 3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 2] = -s[..., 2], s[..., 1], -s[..., 0]
    K[..., 1, 0], K[..., 2, 0], K[..., 2, 1] = s[..., 2], -s[..., 1], s[..., 0]
    a = a[..., None, None]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def arahkan(a, b):
    """Putaran terpendek yang membawa arah a ke arah b (boleh banyak sekaligus)."""
    a = a / np.linalg.norm(a, axis=-1, keepdims=True)
    b = b / np.linalg.norm(b, axis=-1, keepdims=True)
    k = np.cross(a, b)
    n = np.linalg.norm(k, axis=-1)
    k = np.where(n[..., None] < 1e-8, np.array([1.0, 0, 0]), k)
    return putar(k, np.arctan2(n, (a * b).sum(-1)))


def baca(f):
    T = open(f).read().split()
    J, S, ch, i, cur = [], [], [], 0, -1
    while T[i] != "MOTION":
        t = T[i]
        if t in ("ROOT", "JOINT"):
            J.append([T[i + 1], S[-1] if S else -1, None])
            cur = len(J) - 1
            i += 2
        elif t == "End":
            cur = -9
            i += 2
        elif t == "OFFSET":
            if cur >= 0:
                J[cur][2] = [float(x) for x in T[i + 1 : i + 4]]
            i += 4
        elif t == "CHANNELS":
            n = int(T[i + 1])
            ch += [(cur, c) for c in T[i + 2 : i + 2 + n]]
            i += 2 + n
        else:
            if t == "{":
                S.append(cur)
            elif t == "}":
                S.pop()
            i += 1
    n = int(T[i + 2])
    return J, ch, float(T[i + 5]), np.array(T[i + 6 :], float).reshape(n, -1)


def rekaman(f, mulai, n, fps=24, laju=1.0):
    """Putaran global tiap sendi dan letak pinggul, n gambar mulai dari detik tertentu."""
    J, ch, dt, D = baca(f)
    D = D[1:]  # gambar pertama pose T
    k = np.arange(-4, 5)
    g = np.exp(-(k**2) / 8.0)
    # sudut dilunakkan sedikit supaya getar rekaman hilang
    for c in range(D.shape[1]):
        d = np.unwrap(np.radians(D[:, c])) if c > 2 else D[:, c]
        D[:, c] = np.convolve(np.pad(d, 4, "edge"), g / g.sum(), "valid")
    t = (mulai + np.arange(n) / fps * laju) / dt
    D = np.stack([np.interp(t, np.arange(len(D)), D[:, c]) for c in range(D.shape[1])], 1)
    ke = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # Y atas -> Z atas
    R, sum_ = {}, {"X": [1, 0, 0], "Y": [0, 1, 0], "Z": [0, 0, 1]}
    lokal = [np.tile(np.eye(3), (n, 1, 1)) for _ in J]
    for c, (j, nama) in enumerate(ch):
        if "rotation" in nama:
            lokal[j] = lokal[j] @ putar(sum_[nama[0]], D[:, c])
    glob, off = [], np.array([j[2] for j in J])
    for i, (nama, p, _) in enumerate(J):
        glob.append(lokal[i] if p < 0 else glob[p] @ lokal[i])
        R[nama] = ke @ glob[i] @ ke.T
    anak = {}
    for i, (_, p, _) in enumerate(J):
        if p >= 0 and np.linalg.norm(off[i]) > 1e-6:
            anak.setdefault(J[p][0], ke @ off[i])
    kaki = sum(np.linalg.norm(off[i]) for i, j in enumerate(J) if j[0] in ("LeftLeg", "LeftFoot"))
    return R, D[:, :3] @ ke.T, anak, kaki


class Rangka:
    def __init__(self, D):
        self.nama, self.M, self.ekor, self.induk = D["tulang"], np.asarray(D["M"]), np.asarray(D["ekor"]), D["induk"]
        self.ix = {n: i for i, n in enumerate(self.nama)}
        self.P0 = self.M[:, :3, 3]
        self.urut = sorted(range(len(self.nama)), key=self.dalam)

    def dalam(self, i):
        return 0 if self.induk[i] < 0 else 1 + self.dalam(self.induk[i])

    def p0(self, n):
        return self.P0[self.ix[n]]

    def pose(self, f, mulai, n, laju=1.0, fps=24, hadap=None):
        """Putaran global dari sikap diam (n, tulang, 3, 3) dan letak pinggul (n, 3)."""
        S, hip, anak, kaki = rekaman(f, mulai, n, fps, laju)
        ix, G = self.ix, np.tile(np.eye(3), (n, len(self.nama), 1, 1))
        # arah hadap awal diputar ke -Y; jalan mengikuti arah gerak
        d = hip[-1] - hip[0] if hadap == "gerak" else S["Hips"][: max(1, n // 6)].mean(0) @ np.array([0, -1.0, 0])
        a = math.atan2(d[0], -d[1])
        H = putar([0, 0, 1], -a)
        for i in self.urut:
            nm = self.nama[i]
            src = PETA.get(nm)
            if src is None:
                G[:, i] = G[:, self.induk[i]] if self.induk[i] >= 0 else np.eye(3)
                continue
            A = np.eye(3)
            if nm.split("_")[0] in ("upperarm", "lowerarm", "hand", "thigh", "calf"):
                nxt = {
                    "clavicle": "upperarm",
                    "upperarm": "lowerarm",
                    "lowerarm": "hand",
                    "thigh": "calf",
                    "calf": "foot",
                }
                a_, s_ = nm.split("_")
                ujung = self.p0(f"{nxt[a_]}_{s_}") if a_ in nxt else self.p0(f"middle_01_{s_}")
                A = arahkan(ujung - self.P0[i], anak.get(src, anak[src.replace("Hand", "ForeArm")]))
            G[:, i] = H @ S[src] @ A
        sk = (
            np.linalg.norm(self.p0("thigh_l") - self.p0("calf_l"))
            + np.linalg.norm(self.p0("calf_l") - self.p0("foot_l"))
        ) / kaki
        p = (hip - hip[0]) @ H.T * sk
        p[:, 2] = hip[:, 2] * sk
        p[:, :2] += self.p0("pelvis")[:2]
        return G, p

    def letak(self, G, p):
        """Letak pangkal tiap tulang (n, tulang, 3)."""
        P = np.zeros((*G.shape[:2], 3))
        ip = self.ix["pelvis"]
        for i in self.urut:
            j = self.induk[i]
            if i == ip:
                P[:, i] = p
            elif j >= 0:
                P[:, i] = P[:, j] + np.einsum("nij,j->ni", G[:, j], self.P0[i] - self.P0[j])
        return P

    def turunan(self, i):
        r = [i]
        for j, k in enumerate(self.induk):
            if k == i:
                r += self.turunan(j)
        return r

    def lengan(self, G, P, sisi, tuju, siku, kuat=1.0):
        """IK dua tulang: pergelangan ke titik `tuju` (n,3), siku condong ke arah `siku`."""
        u, l, h = (self.ix[f"{x}_{sisi}"] for x in ("upperarm", "lowerarm", "hand"))
        a, b, c = P[:, u], P[:, l], P[:, h]
        L1, L2 = np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)
        tuju = c + (tuju - c) * np.asarray(kuat).reshape(-1, 1)
        d = tuju - a
        r = np.clip(np.linalg.norm(d, axis=1), abs(L1 - L2) + 1e-3, (L1 + L2) * 0.995)
        d = d / np.linalg.norm(d, axis=1)[:, None]
        x = (L1**2 - L2**2 + r**2) / (2 * r)
        y = np.sqrt(np.maximum(L1**2 - x**2, 0))
        s0 = b - a - d * ((b - a) * d).sum(1)[:, None]
        s = np.asarray(siku, float) + 0 * d
        s = s - d * (s * d).sum(1)[:, None]
        s = s / np.linalg.norm(s, axis=1)[:, None]
        s0 = s0 / np.maximum(np.linalg.norm(s0, axis=1), 1e-6)[:, None]
        k = np.asarray(kuat).reshape(-1, 1)
        s = s0 * (1 - k) + s * k
        s = s - d * (s * d).sum(1)[:, None]
        s = s / np.linalg.norm(s, axis=1)[:, None]
        b2, c2 = a + d * x[:, None] + s * y[:, None], a + d * r[:, None]
        Ru, Rl = arahkan(b - a, b2 - a), arahkan(c - b, c2 - b2)
        G[:, u] = Ru @ G[:, u]
        for i in self.turunan(l):
            G[:, i] = Rl @ G[:, i]
        return self.letak(G, P[:, self.ix["pelvis"]])

    def tangan(self, G, sisi, R, kuat=1.0):
        """Setel putaran tangan (global dari sikap diam) beserta jarinya."""
        h = self.ix[f"hand_{sisi}"]
        B = np.asarray(R) @ np.swapaxes(G[:, h], 1, 2)
        for i in self.turunan(h):
            G[:, i] = B @ G[:, i]

    def jari(self, G, sisi, lipat, jempol=0.35, sebar=0.0):
        """Tekuk jari, 0 = lurus, 1 = menggenggam."""
        h = self.ix[f"hand_{sisi}"]
        tl = self.p0(f"middle_01_{sisi}") - self.P0[h]
        ln = self.p0(f"index_01_{sisi}") - self.p0(f"pinky_01_{sisi}")
        ln = ln / np.linalg.norm(ln)
        tg = 1.0 if np.cross(ln, tl)[2] < 0 else -1.0
        for nm in ("index", "middle", "ring", "pinky", "thumb"):
            for k in (1, 2, 3):
                i = self.ix[f"{nm}_0{k}_{sisi}"]
                a = (jempol * 0.5 if nm == "thumb" else lipat * (1.25 if k < 3 else 0.8)) * tg
                ax = ln if nm != "thumb" else ln * 0.5 + tl / np.linalg.norm(tl) * 0.6
                R = putar(ax, a)
                for j in self.turunan(i):
                    # putar di ruang diam tulang, lalu bawa putaran induk
                    G[:, j] = G[:, h] @ R @ np.swapaxes(G[:, h], 1, 2) @ G[:, j]

    def kulit(self, G, P, V, W, pilih=None):
        """Titik hasil lipat rangka: (n, titik, 3)."""
        n = len(G)
        o = np.empty((n, len(V), 3), "f4")
        b = np.nonzero(W.sum(0) > 1e-5)[0]
        T = P[:, b] - np.einsum("nbij,bj->nbi", G[:, b], self.P0[b])
        M = np.concatenate([G[:, b].reshape(n, len(b), 9), T], 2).astype("f4")
        V, W = np.asarray(V, "f4"), np.asarray(W[:, b], "f4")
        for i in range(n):
            q = W @ M[i]
            o[i] = np.einsum("vij,vj->vi", q[:, :9].reshape(-1, 3, 3), V) + q[:, 9:]
        return o

    def arah_tangan(self, sisi, jari, telapak):
        """Putaran tangan supaya jari menunjuk `jari` dan telapak menghadap `telapak`."""
        h = self.ix[f"hand_{sisi}"]
        f = self.p0(f"middle_01_{sisi}") - self.P0[h]
        l = self.p0(f"index_01_{sisi}") - self.p0(f"pinky_01_{sisi}")
        t = np.cross(l, f)
        t = t if t[0] * (1 if sisi == "l" else -1) < 0 else -t  # telapak diam menghadap badan

        def bingkai(f, t):
            f = np.asarray(f, float) / np.linalg.norm(f, axis=-1, keepdims=True)
            t = np.asarray(t, float) - f * (np.asarray(t, float) * f).sum(-1, keepdims=True)
            t = t / np.linalg.norm(t, axis=-1, keepdims=True)
            return np.stack([f, t, np.cross(f, t)], -1)

        f2, t2 = np.broadcast_arrays(np.asarray(jari, float), np.asarray(telapak, float))
        return bingkai(f2, t2) @ bingkai(f, t).T
