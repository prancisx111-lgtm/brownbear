# npz hasil bake -> berkas biner ringkas per petak + tekstur
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import numpy as np, json, os, sys, cv2, math, glob
from PIL import Image

A = KERJA
OUT = KERJA + "paket/"
os.makedirs(OUT, exist_ok=True)
GEO = np.load(A + "geo.npz")
PLES = "beige_wall_001"
RN, RL, RE = 6.0, 14.0, 30.0


def enc(x, m):
    return np.round(np.sqrt(np.clip(x / m, 0, 1)) * 255).astype("u1")


def nrm(v):
    return v / (np.linalg.norm(v, axis=1)[:, None] + 1e-12)


blob = []
off = 0
man = []
MODE = sys.argv[1]


def put(a):
    global off
    b = np.ascontiguousarray(a).tobytes()
    p = (-len(b)) % 4
    blob.append(b + b"\0" * p)
    o = off
    off += len(b) + p
    return [o, len(b)]


def smooth(L, key):
    # rata-rata per (posisi, normal); sampel hitam total = titik terkubur, tidak dihitung lalu diisi dari sudut lain segitiganya
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = inv.max() + 1
    L = L.astype("f8").copy()
    w = (L.sum(1) > 2e-4).astype("f8")
    for it in range(5):
        c = np.bincount(inv, w, n)
        M = np.stack([np.bincount(inv, L[:, i] * w, n) / np.maximum(c, 1e-9) for i in range(3)], 1)[inv]
        ok = c[inv] > 0
        L[ok] = M[ok]
        w = ok.astype("f8")
        if it == 4 or ok.all():
            break
        t = L.reshape(-1, 3, 3)
        tw = w.reshape(-1, 3, 1)
        s = (t * tw).sum(1) / np.maximum(tw.sum(1), 1)
        f = (~ok) & np.repeat(tw.sum(1)[:, 0] > 0, 3)
        L[f] = np.repeat(s, 3, 0)[f] * 0.8
        w[f] = 1
    return L.astype("f4")


def terang(g, k, n):
    # satu benda bisa dihitung dalam beberapa potongan di mesin berbeda
    L = np.concatenate([np.load(p)["L"] for p in sorted(glob.glob(f"{A}bk_{g}_{k}_*.npz"))])
    assert len(L) == n, f"potongan cahaya {g} {k} tidak lengkap: {len(L)} dari {n}"
    return L


def pack(name, g, box, cell, mid):
    z = np.load(f"{A}bk_{g}_alam_0.npz")
    V = z["V"][z["I"]]
    N = nrm(z["N"])
    T = len(V) // 3
    t = np.repeat(z["t"], 3, 0)
    p = np.repeat(z["p"], 3, 0)
    La = terang(g, "alam", len(V))
    Lb = terang(g, "lampu", len(V)) if g != "city" else np.zeros_like(La)
    k = np.hstack([np.round(V * 500), np.round(N * 8)]).astype("i4")
    La = smooth(np.minimum(La, RN), k)
    Lb = smooth(np.minimum(Lb, RL), k)
    lo, hi = np.array(box[0], float), np.array(box[1], float)
    q = np.round((V - lo) / (hi - lo) * 65535).clip(0, 65535).astype("u2")
    R = np.zeros((T * 3, 8 if g == "city" else 6), "<u4")
    P = np.zeros((T * 3, 4), "<u2")
    P[:, :3] = q
    P[:, 3] = (
        np.round(p[:, 1] * 255).astype("u2") * 257
        if g != "city"
        else np.round(np.minimum(p[:, 1], 1) * 65535).astype("u2")
    )
    R[:, :2] = P.view("<u4")
    n = np.zeros((T * 3, 4), "i1")
    n[:, :3] = np.round(N * 127)
    n[:, 3] = mid
    R[:, 2] = n.view("<u4")[:, 0]
    c = np.zeros((T * 3, 4), "u1")
    c[:, :3] = enc(t, 1)
    c[:, 3] = np.round(p[:, 0].clip(0, 1) * 255)
    R[:, 3] = c.view("<u4")[:, 0]
    a = np.zeros((T * 3, 4), "u1")
    a[:, :3] = enc(La, RN)
    R[:, 4] = a.view("<u4")[:, 0]
    a = np.zeros((T * 3, 4), "u1")
    a[:, :3] = enc(Lb, RL)
    R[:, 5] = a.view("<u4")[:, 0]
    if g == "city":
        R[:, 6:] = z["U"].astype("<f4").view("<u4")
    C = V.reshape(-1, 3, 3).mean(1)
    if cell == "az":
        key = (
            np.floor((np.degrees(np.arctan2(C[:, 0], C[:, 1])) + 180) / 20) * 2 + (np.hypot(C[:, 0], C[:, 1]) > 230)
        ).astype(int)
    else:
        ij = np.floor((C - lo) / cell).astype(int)
        key = ij[:, 0] * 10000 + ij[:, 1] * 100 + ij[:, 2]
    for u in np.unique(key):
        f = np.where(key == u)[0]
        ix = (f[:, None] * 3 + np.arange(3)).ravel()
        r, inv = np.unique(R[ix], axis=0, return_inverse=True)
        inv = inv.ravel()
        vv = V[ix]
        mn, mx = vv.min(0), vv.max(0)
        man.append(
            dict(
                g=name,
                n=len(r),
                i=len(inv),
                s=R.shape[1] * 4,
                v=put(r),
                x=put(inv.astype("<u4")),
                c=[*((mn + mx) / 2).round(3).tolist(), round(float(np.linalg.norm(mx - mn) / 2), 3)],
            )
        )
    print(name, T, "segitiga")


if MODE == "mesh":
    BX = [(-30, -30, -32), (34, 45, 34)]
    CX = [(-1900, -1900, -80), (1900, 1900, 180)]
    pack("batu", "stone", BX, (16, 8, 64), 1)
    pack("benda", "misc", BX, (6.5, 7, 64), 0)
    pack("batu", "slate", BX, (64, 64, 64), 2)
    pack("kota", "city", CX, "az", 0)

    # pemancar
    def simple(g, cols):
        V, F, Q = GEO[g + "V"], GEO[g + "F"], GEO[g + "A"]
        tri = np.concatenate([F[:, :3], F[F[:, 2] != F[:, 3]][:, [0, 2, 3]]])
        q = np.concatenate([Q, Q[F[:, 2] != F[:, 3]]])
        W = V[tri].reshape(-1, 3)
        n = nrm(np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]))
        return W, np.repeat(n, 3, 0), np.repeat(q, 3, 0)

    lo, hi = np.array(BX[0], float), np.array(BX[1], float)
    for g, nm in (("emit", "lampu"), ("glass", "kaca")):
        W, n, q = simple(g, 1)
        R = np.zeros((len(W), 4), "<u4")
        P = np.zeros((len(W), 4), "<u2")
        P[:, :3] = np.round((W - lo) / (hi - lo) * 65535)
        R[:, :2] = P.view("<u4")
        a = np.zeros((len(W), 4), "i1")
        a[:, :3] = np.round(n * 127) if g == "glass" else 0
        R[:, 2] = a.view("<u4")[:, 0]
        c = np.zeros((len(W), 4), "u1")
        c[:, :3] = enc(q[:, :3], RE)
        R[:, 3] = c.view("<u4")[:, 0]
        r, inv = np.unique(R, axis=0, return_inverse=True)
        inv = inv.ravel()
        man.append(dict(g=nm, n=len(r), i=len(inv), s=16, v=put(r), x=put(inv.astype("<u4")), c=[0, 0, 4, 40]))
        print(nm, len(inv) // 3)
    open(OUT + "mesh.bin", "wb").write(b"".join(blob))
    ex = dict(
        man=man,
        box=BX,
        cbox=CX,
        RN=RN,
        RL=RL,
        RE=RE,
        lamps=GEO["lamps"].round(3).tolist(),
        bulb=GEO["bulb"].round(3).tolist(),
        light=GEO["light"].round(2).tolist(),
        river=GEO["river"].round(2).tolist(),
        EW=256,
    )
    PL = cv2.imread(A + "tex/" + PLES + "_Diffuse.jpg") / 255.0
    ex["pAvg"] = float((PL**2).mean((0, 1)) @ [0.0722, 0.7152, 0.2126])
    TB = [
        (-3.4, -10.9),
        (-4.55, -7.7),
        (-3.1, -6.6),
        (-4.5, -3.9),
        (-3.15, -2.7),
        (-4.55, 0.1),
        (-3.2, 1.5),
        (-4.45, 4.1),
        (-3.1, 5.4),
        (-4.6, 8.6),
        (4.75, -8.4),
        (4.8, -3.2),
        (4.7, 4.6),
    ]
    VS = [(-2.1 if -6 < y < 7 else -5.0, y) for y in (-9.9, -5.95, -1.6, 4.2, 6.9, 10.6)]
    LPS = [(5.75, -7.0), (5.75, 1.4), (5.75, 9.8), (0.75, 13.7), (-5.3, 13.7), (-0.6, -11.6)]
    ex["halang"] = (
        [(*q, 0.72) for q in TB]
        + [(*q, 0.42) for q in VS]
        + [(*q, 0.2) for q in LPS]
        + [(-1.75, 7.75, 0.4), (5.9, 12.0, 0.35), (-5.35, -3.3, 0.3), (-5.45, 3.0, 0.35)]
    )
    json.dump(ex, open(OUT + "mesh.json", "w"))
    print("mesh.bin", off / 1e6, "MB")
    sys.exit()


# ---- tekstur ----
def web(n, a, q=88, ll=False):
    Image.fromarray(a).save(OUT + n + ".webp", quality=q, method=6, lossless=ll)
    print(n, a.shape, os.path.getsize(OUT + n + ".webp") // 1024, "KB")


# lantai: jumlah + rasio basis
for k, m in (("alam", RN), ("lampu", RL)):
    L = np.stack([np.concatenate([np.load(A + f"lt_{k}_{i}_{j}.npy") for j in (0, 1)]) for i in range(3)])
    S = L.mean(0)
    lum = L.mean(-1)
    r = lum / (lum.sum(0)[None] + 1e-5)
    web("lt_" + k, enc(S, m), 93)
    web("lr_" + k, np.moveaxis(np.round(r * 255).clip(0, 255).astype("u1"), 0, -1), 90)
# langit: el -6..90, kolom0 = az -180
I = cv2.imread(A + "hdri/belfast_sunset_puresky_4k.hdr", cv2.IMREAD_UNCHANGED)[..., ::-1]
h, w = I.shape[:2]
I = np.roll(I, -int(round((0.605 - 208 / 360) * w)), 1)
I = I[: int(h * (96 / 180))]
web("langit", enc(I * 0.5, RN), 90)
J = np.load(A + "langit.npy") * 0.5
lowres = cv2.resize(cv2.GaussianBlur(np.minimum(J, 8), (0, 0), 12), (64, 32), interpolation=cv2.INTER_AREA)
J2 = J.copy()
h2 = J2.shape[0]
J2[h2 // 2 :] = (
    J2[h2 // 2 - 1 : 0 : -1][: h2 - h2 // 2] if h2 - h2 // 2 <= h2 // 2 - 1 else J2[h2 // 2 - 1 :: -1][: h2 - h2 // 2]
)
lowres = cv2.resize(cv2.GaussianBlur(np.minimum(J2, 8), (0, 0), 14), (64, 32), interpolation=cv2.INTER_AREA)


# pantulan: mip berurut makin buram
def dirs(w, h):
    az = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
    el = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    a, e = np.meshgrid(az, el)
    return np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1), np.cos(e)


env = []
for k in ("alam", "lampu"):
    E = np.minimum(np.load(A + f"pano_{k}.npy"), 40.0)
    src = cv2.resize(E, (128, 64), interpolation=cv2.INTER_AREA)
    D, om = dirs(128, 64)
    D = D.reshape(-1, 3)
    S = src.reshape(-1, 3) * om.reshape(-1, 1)
    om = om.ravel()
    lv = []
    for l in range(7):
        w, h = 256 >> l, 128 >> l
        if l < 2:
            M = cv2.resize(E, (w, h), interpolation=cv2.INTER_AREA)
        else:
            a = (l / 6 * 0.95) ** 2 + 0.0
            d, _ = dirs(w, h)
            d = d.reshape(-1, 3)
            M = np.zeros((w * h, 3))
            DT = D.T.astype("f4")
            S4 = S.astype("f4")
            o4 = om.astype("f4")
            for q in range(0, w * h, 256):
                c = np.clip(d[q : q + 256].astype("f4") @ DT, -1, 1)
                h2_ = (1 + c) / 2
                G = (1 / ((h2_ * (a * a - 1) + 1) ** 2)) * np.maximum(c, 0) * o4
                M[q : q + 256] = (G @ S4) / G.sum(1)[:, None]
            M = M.reshape(h, w, 3)
        lv.append(np.concatenate([M, np.ones((h, w, 1))], -1).astype("<f2"))
    env += lv
env.append(np.concatenate([lowres, np.ones((32, 64, 1))], -1).astype("<f2"))
open(OUT + "env.bin", "wb").write(b"".join(e.tobytes() for e in env))
print("env", sum(e.nbytes for e in env) // 1024, "KB")
# bahan
T = A + "tex/"


def rd(n, s):
    return cv2.resize(cv2.imread(T + n + ".jpg")[..., ::-1], (s, s), interpolation=cv2.INTER_AREA)


def bahan(n, out, s, q):
    d = rd(n + "_Diffuse", s)
    nn = rd(n + "_nor_gl", s)
    r = rd(n + "_Rough", s)[..., 0]
    ao = rd(n + "_AO", s)[..., 0] if os.path.exists(T + n + "_AO.jpg") else np.full((s, s), 255, "u1")
    hh = rd(n + "_Displacement", s)[..., 0] if os.path.exists(T + n + "_Displacement.jpg") else ao
    web(out + "_d", d, q)
    web(out + "_n", np.stack([nn[..., 0], nn[..., 1], hh], -1), q + 6)
    web(out + "_r", np.stack([r, ao, hh], -1), q)
    print(n, "rata", (d / 255.0).mean((0, 1)))


bahan("patterned_cobblestone", "bata", 1024, 86)
bahan(PLES, "plester", 1024, 84)
