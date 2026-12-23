import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
from kota import *

PD = KERJA + "prop/"


def put(V, F, A, pos, rz, sc, g=misc):
    with at(pos, rz=rz, sc=sc):
        g.add(V, F, A)


def attr(C, r, m):
    n = len(C)
    return np.hstack([C, np.full((n, 1), r), np.full((n, 1), m)])


for name, pos, rz, sc, mode in PROPS:
    base, _, v = name.partition(":")
    z = np.load(PD + base + ".npz")
    keys = sorted({k.split("|")[0] for k in z.files})
    if base == "wine_bottles_01":
        keys = [keys[int(v)]]
    for k in keys:
        V, F, C, M = (z[f"{k}|{q}"] for q in "VFCM")
        V = V.copy()
        r, m = 0.6, 0.0
        if base.startswith("street_lamp"):
            gl = np.char.find(M, "_glass") >= 0
            bu = np.char.find(M, "_bulb") >= 0
            b = ~(gl | bu)
            if mode == "wall":
                rz2 = rz + math.pi / 2
            else:
                rz2 = rz
            put(V, F[b], attr(np.tile([0.014, 0.016, 0.017], (b.sum(), 1)), 0.42, 0.55), pos, rz2, sc)
            put(V, F[bu], attr(np.tile([26, 14, 4.6], (bu.sum(), 1)), 1, 0), pos, rz2, sc, emit)
            put(V, F[gl], attr(np.tile([2.1, 1.12, 0.42], (gl.sum(), 1)), 1, 0), pos, rz2, sc, emit)
            c = V[F[bu].ravel()].mean(0)
            cc, ss = math.cos(rz2), math.sin(rz2)
            p = np.array([cc * c[0] - ss * c[1], ss * c[0] + cc * c[1], c[2]]) * sc + pos
            LAMPS.append((tuple(p - [0, 0, 0.0]), 75 if mode != "wall" else 42, (1, 0.6, 0.28), 0.13))
            continue
        if base == "horse_statue_01":
            sc2 = 8.0
            l = C.mean(1)
            C = np.array([0.10, 0.105, 0.085])[None] * (0.5 + l[:, None] * 0.9)
            put(V, F, attr(C, 0.38, 0.75), pos, rz, sc2)
            continue
        if base == "wine_bottles_01":
            V[:, :2] -= V[:, :2].mean(0)
            gl = np.char.find(M, "_glass") >= 0
            wi = np.char.find(M, "_wine_") >= 0
            co = np.char.find(M, "seal") >= 0
            keep = ~wi
            C[gl] = [0.012, 0.03, 0.014]
            C[co] = [0.22, 0.03, 0.03] if v != "1" else [0.4, 0.28, 0.1]
            r = 0.1
            lab = ~(gl | wi | co)
            C[lab] = C[lab] * 0.7
            put(V, F[keep], attr(C[keep], 0.14, 0), pos, rz, sc)
            continue
        if base == "tea_set_01":
            if "plate" in k or "saucer" in k:
                continue
            c = V.mean(0)
            V[:, :2] -= np.array(
                {
                    "tea_set_01_teapot_01": (-0.345, -0.065),
                    "tea_set_01_teapot_01_lid": (-0.345, -0.065),
                    "tea_set_01_sugar_cup_01": (-0.1, -0.06),
                    "tea_set_01_sugar_cup_01_lid": (-0.1, -0.06),
                    "tea_set_01_cup_small_01": (0.155, -0.045),
                    "tea_set_01_cup_small_02": (0.405, -0.045),
                }[k]
            )
            V[:, :2] += np.array(
                {"t": (0.0, 0.1), "s": (0.14, -0.02), "1": (-0.14, -0.1), "2": (0.1, -0.2)}[
                    "t" if "teapot" in k else ("s" if "sugar" in k else k[-1])
                ]
            )
            r = 0.12
        if "leaves" in k:
            r = 0.45
            C = C * 1.15
        if base == "standing_chalkboard_01":
            b = np.char.find(M, "_board") >= 0
            C[b] = [0.018, 0.021, 0.02]
        put(V, F, attr(C, r, m), pos, rz, sc)
    if base == "standing_chalkboard_01":
        z = np.load(PD + "teks_papan.npz")
        V = z["V"] * 0.128
        V = np.stack([V[:, 0], V[:, 2] * 0, V[:, 1]], 1)
        ch = np.load(PD + base + ".npz")
        k = keys[0]
        b = np.char.find(ch[k + "|M"], "_board") >= 0
        Q = ch[k + "|V"][ch[k + "|F"][b].ravel()]
        fr = Q[Q[:, 1] < 0]
        lo = fr[fr[:, 2].argmin()]
        hi = fr[fr[:, 2].argmax()]
        print("papan", lo, hi)
        t = (V[:, 2] + 0.62) / 1.24
        V[:, 1] = lo[1] + (hi[1] - lo[1]) * np.clip((V[:, 2] + 0.80 - lo[2]) / (hi[2] - lo[2]), 0, 1) - 0.012
        V[:, 2] += 0.80
        put(V, z["F"], attr(np.tile([0.62, 0.6, 0.54], (len(z["F"]), 1)), 0.9, 0), pos, rz, sc)
# papan nama
z = np.load(PD + "teks_kafe.npz")
V = z["V"]
s = 0.33
with at((-6, Y0 + 4.5 * W, 4.355)):
    misc.add(np.stack([0.176 + V[:, 2] * s * 0.6 + 0.008, V[:, 0] * s * 1.25, V[:, 1] * s - 0.03], 1), z["F"], GOLD)
OUT = KERJA + "geo.npz"
D = {}
for g in (stone, misc, slate, glass, emit, floor):
    V, F, A = g.tris()
    D[g.name + "V"] = V.astype("f4")
    D[g.name + "F"] = F.astype("i4")
    D[g.name + "A"] = A.astype("f4")
    print(g.name, len(V), len(F))
D["cityV"] = np.concatenate(K.V).astype("f4")
D["cityF"] = np.concatenate(K.F).astype("i4")
D["cityA"] = np.concatenate(K.A).astype("f4")
D["cityU"] = np.concatenate(K.U).astype("f4")
print("city", len(D["cityV"]), len(D["cityF"]))
D["lamps"] = np.array([(*p, w, *c, r) for p, w, c, r in LAMPS], "f4")
D["bulb"] = np.array(BULB, "f4")
D["light"] = np.array(LIGHT, "f4")
D["river"] = RIV.astype("f4")
np.savez(OUT, **D)
print("lampu", len(LAMPS))
