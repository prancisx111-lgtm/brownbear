from susun import *

C2 = np.random.default_rng(5)


class CityG:
    def __init__(s):
        s.V = []
        s.F = []
        s.A = []
        s.U = []
        s.n = 0

    def add(s, V, F, a, U=None, hint=None, center=None):
        V = np.asarray(V, float).reshape(-1, 3)
        F = np.asarray(F, int).reshape(-1, 4)
        p = V[F]
        nn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) + np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 0])
        if center is not None:
            fl = (nn * (p.mean(1) - np.asarray(center, float))).sum(1) < 0
            F = F.copy()
            F[fl] = F[fl][:, ::-1]
        elif hint is not None:
            fl = (nn * np.asarray(hint, float)).sum(1) < 0
            F = F.copy()
            F[fl] = F[fl][:, ::-1]
        s.V.append(V)
        s.F.append(F + s.n)
        s.A.append(np.tile(a, (len(F), 1)))
        s.U.append(np.zeros((len(V), 2)) if U is None else np.asarray(U, float).reshape(-1, 2))
        s.n += len(V)


K = CityG()
LIGHT = []
ST = [(0.46, 0.38, 0.28), (0.42, 0.35, 0.27), (0.50, 0.42, 0.32), (0.38, 0.32, 0.25), (0.44, 0.34, 0.24)]
RF = [(0.105, 0.12, 0.14), (0.075, 0.085, 0.10), (0.13, 0.14, 0.155), (0.09, 0.09, 0.10)]
BRK = (0.22, 0.10, 0.06)


def building(cx, cy, w, d, rot, z0, h, near=0):
    c, s = math.cos(rot), math.sin(rot)
    R = np.array([[c, -s], [s, c]])
    to = lambda x, y, z: np.array([*(R @ [x, y] + [cx, cy]), z])
    st = ST[C2.integers(len(ST))]
    st = tuple(np.array(st) * C2.uniform(0.8, 1.1))
    rf = RF[C2.integers(len(RF))]
    ctr = to(0, 0, z0 + h / 2)
    sd = C2.integers(1000)
    q = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    nz = 3 if near < 2 else 2
    for k in range(4):
        a, b = q[k], q[(k + 1) % 4]
        L = math.dist(a, b)
        nb = max(1, round(L / 3.3))
        nx = max(2, int(L / (9 if near < 2 else 20)) + 1)
        P = [
            [to(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z0 + h * v) for v in np.linspace(0, 1, nz)]
            for t in np.linspace(0, 1, nx)
        ]
        U = [[(sd + k * 17 + nb * t, v) for v in np.linspace(0, 1, nz)] for t in np.linspace(0, 1, nx)]
        I = np.arange(nx * nz).reshape(nx, nz)
        F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
        K.add(P, F, (*st, 1, sd % 97 / 97), U, center=ctr)
    # cornice
    e = 0.5

    def ring(o, z):
        return [to(x + np.sign(x) * o, y + np.sign(y) * o, z) for x, y in q]

    rs = [ring(0, z0 + h - 0.1), ring(e, z0 + h + 0.05), ring(e, z0 + h + 0.35), ring(-0.1, z0 + h + 0.4)]
    V = np.array(rs).reshape(-1, 3)
    F = [
        [i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k] for i in range(3) for k in range(4)
    ]
    K.add(V, F, (*st, 0, 0), center=ctr)
    mh = C2.uniform(2.6, 4.2)
    i1 = C2.uniform(0.9, 1.4)
    i2 = min(w, d) / 2 - 0.6
    rs = [ring(-0.1, z0 + h + 0.4), ring(-i1, z0 + h + 0.4 + mh), ring(-i2, z0 + h + 0.4 + mh + C2.uniform(0.7, 1.8))]
    V = np.array(rs).reshape(-1, 3)
    F = [
        [i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k] for i in range(2) for k in range(4)
    ] + [[8, 9, 10, 11]]
    K.add(V, F, (*rf, 0, 0), center=to(0, 0, z0 + h - 2))

    def bx(x0, x1, y0, y1, za, zb, col):
        V = [to(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (za, zb)]
        F = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [1, 3, 7, 5]]
        K.add(V, F, (*col, 0, 0), center=(np.array(V[0]) + V[7]) / 2)

    for sx in (-1, 1):
        if C2.random() < 0.85:
            y0 = C2.uniform(-d / 2 + 1, 0)
            x = sx * (w / 2 - 0.55)
            zt = z0 + h + 0.4 + mh + C2.uniform(1.4, 2.6)
            bx(
                x - 0.35,
                x + 0.35,
                y0,
                y0 + C2.uniform(2, min(5, d / 2)),
                z0 + h + 0.3,
                zt,
                BRK if C2.random() < 0.6 else st,
            )
            if near == 0:
                for t in np.linspace(0.3, 1.8, 4):
                    bx(x - 0.12, x + 0.12, y0 + t - 0.12, y0 + t + 0.12, zt, zt + 0.55, (0.30, 0.13, 0.07))
    if near < 1:
        nb = max(1, round(w / 3.3))
        for k in range(nb):
            x = -w / 2 + (k + 0.5) * w / nb
            for sy in (-1, 1):
                y = sy * (d / 2 - 0.1)
                bx(x - 0.6, x + 0.6, min(y, y - sy * 1.2), max(y, y - sy * 1.2), z0 + h + 0.5, z0 + h + 2.3, st)
    return


def gz(x, y):  # tinggi tanah kota
    r = math.hypot(x, y)
    return -23 - 10 * min(1, max(0, (r - 40) / 260))


def river(x, y):  # jarak tertanda ke sungai
    return (y - (300 - 0.55 * x + 26 * math.sin(x / 90))) / 1.14


rot = math.radians(14)
cr, sr = math.cos(rot), math.sin(rot)
nB = 0
TREES = []
for i in range(-16, 20):
    for j in range(-9, 18):
        bx0, by0 = i * 62.0, j * 50.0
        x = cr * bx0 - sr * by0 + 30
        y = sr * bx0 + cr * by0 + 20
        r = math.hypot(x, y)
        if r > 760 or r < 38:
            continue
        if x < 14 and y < 62:
            continue
        if x < 34 and y < 30:
            continue
        if abs(river(x, y)) < 62:
            continue
        if math.dist((x, y), (62, 218)) < 62 or math.dist((x, y), (-52, 330)) < 40:
            continue
        nr = 0 if r < 170 else (1 if r < 330 else 2)
        z = gz(x, y)
        if C2.random() < 0.05:
            TREES += [(x + C2.uniform(-22, 22), y + C2.uniform(-16, 16), z) for _ in range(16)]
            continue
        A, B = 50, 38
        h0 = C2.uniform(15, 19)
        if nr == 2:
            for sy in (-1, 1):
                building(
                    *(np.array([cr * 0 - sr * sy * (B / 2 - 6), sr * 0 + cr * sy * (B / 2 - 6)]) + [x, y]),
                    A,
                    12,
                    rot,
                    z,
                    h0 + C2.uniform(-2, 3),
                    2,
                )
                nB += 1
            for sx in (-1, 1):
                building(
                    *(np.array([cr * sx * (A / 2 - 6), sr * sx * (A / 2 - 6)]) + [x, y]),
                    12,
                    B - 24,
                    rot,
                    z,
                    h0 + C2.uniform(-2, 3),
                    2,
                )
                nB += 1
        else:
            for sy in (-1, 1):
                cuts = np.sort(np.r_[0, C2.uniform(0.25, 0.4), C2.uniform(0.6, 0.75), 1]) * A - A / 2
                for a, b in zip(cuts[:-1], cuts[1:]):
                    lx, ly = (a + b) / 2, sy * (B / 2 - 6)
                    building(
                        cr * lx - sr * ly + x, sr * lx + cr * ly + y, b - a, 12, rot, z, h0 + C2.uniform(-2.5, 3.5), nr
                    )
                    nB += 1
            for sx in (-1, 1):
                lx = sx * (A / 2 - 6)
                building(cr * lx + x, sr * lx + y, 12, B - 24, rot, z, h0 + C2.uniform(-2, 3), nr)
                nB += 1
        # lampu jalan
        for k in range(5 if nr < 2 else 2):
            t = C2.uniform(-0.5, 0.5)
            lx, ly = (t * 62, -25) if C2.random() < 0.5 else (-31, t * 50)
            LIGHT.append((cr * lx - sr * ly + x, sr * lx + cr * ly + y, z + 4.2, 0.22 + 0.0007 * r))
# bangunan kiri menurun sesudah tangga
for k, (x, y, z, h, w) in enumerate(
    (
        (-13.5, 31, -6, 17.5, 17),
        (-14.5, 47.5, -8.5, 16, 15),
        (-15.5, 63.5, -11.5, 17, 16),
        (-17, 80, -14, 15, 16),
        (-19, 97, -17, 17, 17),
    )
):
    building(x, y, 11, w, 0.03 * k, z - 6, h + 6, 0)


# opera berkubah
def lathec(prof, c, seg, col, a=(0, 0), el=1.0):
    th = np.arange(seg + 1) * 2 * math.pi / seg
    P = np.array([[(c[0] + r * math.cos(t), c[1] + r * math.sin(t) * el, c[2] + z) for r, z in prof] for t in th])
    I = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    U = np.array([[(t / 6.283 * seg * 0.5 * a[0], z * a[1]) for r, z in prof] for t in th])
    K.add(P, F, (*col, 1 if a[0] else 0, 0.3), U, center=(c[0], c[1], c[2] + prof[0][1]))


CU = (0.17, 0.30, 0.27)
GO = (0.62, 0.40, 0.13)
LS = (0.52, 0.44, 0.34)
o = np.array([62, 218, gz(62, 218)])
building(o[0], o[1], 58, 44, rot, o[2], 24, 0)
building(o[0] - 6, o[1] - 28, 44, 14, rot, o[2], 21, 0)
lathec([(17, 22), (17, 36), (18.2, 36.5), (18.2, 38), (16.4, 38.5)], o, 40, LS, (1, 1 / 16.0))
dome = [(16.2 * math.cos(t) ** 0.85, 38.5 + 17 * math.sin(t)) for t in np.linspace(0, 1.42, 12)]
lathec(dome, o, 40, CU)
for k in range(16):
    a = k * math.pi / 8
    P = np.array([(o[0] + (r + 0.25) * math.cos(a), o[1] + (r + 0.25) * math.sin(a), o[2] + z + 0.2) for r, z in dome])
    t = np.array([-math.sin(a), math.cos(a), 0]) * 0.35
    V = np.stack([P - t, P + t], 1).reshape(-1, 3)
    n = len(P)
    I = np.arange(n * 2).reshape(n, 2)
    F = np.stack([I[:-1, 0], I[1:, 0], I[1:, 1], I[:-1, 1]], -1)
    K.add(V, F, (*GO, 0, 0), center=o + [0, 0, 38])
lathec(
    [(3.4, 54.5), (3.4, 55.2), (2.4, 55.4), (2.4, 60), (3, 60.3), (3, 61), (1.6, 62.6), (0.5, 64), (0.25, 67), (0, 71)],
    o,
    14,
    GO,
)
for sx in (-1, 1):
    for sy in (-1, 1):
        p = o + [*(np.array([[cr, -sr], [sr, cr]]) @ [sx * 25, sy * 18]), 0]
        lathec(
            [(4.2, 22), (4.2, 31), (4.8, 31.4), (4.6, 32), (4, 34.5), (2.6, 37), (0.8, 38.6), (0.3, 42), (0, 43.5)],
            p,
            16,
            CU,
        )
# gereja menara kembar
g = np.array([-52, 330, -33.0])
building(g[0], g[1] + 20, 18, 52, 0, g[2], 24, 0)
for sx in (-1, 1):
    building(g[0] + sx * 9, g[1] - 8, 9, 9, 0, g[2], 44, 1)
    lathec([(4.9, 44.3), (3.4, 54), (1.6, 66), (0.2, 78), (0, 79)], g + [sx * 9, -8, 0], 8, (0.16, 0.18, 0.2))
# menara jam besi-kaca (rancangan sendiri)
m = np.array([176, 250, gz(176, 250)])
building(m[0], m[1], 11, 11, rot, m[2], 46, 0)
lathec(
    [
        (7, 46.6),
        (7, 50),
        (7.6, 50.4),
        (5.6, 55),
        (3.2, 58),
        (3.2, 63),
        (3.8, 63.4),
        (2, 67),
        (0.5, 70),
        (0.15, 77),
        (0, 77.4),
    ],
    m,
    8,
    CU,
)


# jembatan
def bridge(cx, cy, L, w, z, ang, n=5):
    c, s = math.cos(ang), math.sin(ang)
    to = lambda x, y, zz: (cx + c * x - s * y, cy + s * x + c * y, zz)
    xs = np.linspace(-L / 2, L / 2, n * 12 + 1)
    sp = L / n
    u = ((xs + L / 2) % sp) / sp * 2 - 1
    arc = np.where(abs(u) < 0.86, z - 9 + 7.2 * np.sqrt(np.clip(1 - (u / 0.86) ** 2, 0, 1)), z - 9)
    for sg in (-1, 1):
        P = [[to(x, sg * w / 2, a), to(x, sg * w / 2, z + 1)] for x, a in zip(xs, arc)]
        I = np.arange(len(xs) * 2).reshape(-1, 2)
        F = np.stack([I[:-1, 0], I[1:, 0], I[1:, 1], I[:-1, 1]], -1)
        K.add(P, F, (*LS, 0, 0), center=(cx, cy, z - 3))
    K.add(
        [
            to(-L / 2, -w / 2, z + 0.2),
            to(L / 2, -w / 2, z + 0.2),
            to(L / 2, w / 2, z + 0.2),
            to(-L / 2, w / 2, z + 0.2),
        ],
        [[0, 1, 2, 3]],
        (0.2, 0.18, 0.16, 0, 0),
        hint=(0, 0, 1),
    )
    P = [[to(x, -w / 2, a), to(x, w / 2, a)] for x, a in zip(xs, arc)]
    I = np.arange(len(xs) * 2).reshape(-1, 2)
    F = np.stack([I[:-1, 0], I[1:, 0], I[1:, 1], I[:-1, 1]], -1)
    K.add(P, F, (*LS, 0, 0), hint=(0, 0, -1))
    for x in np.linspace(-L / 2, L / 2, 9):
        for sg in (-1, 1):
            LIGHT.append((*to(x, sg * w / 2, z + 3.6), 0.42))


for bxr in (20, 150, 300, -120):
    yr = 300 - 0.55 * bxr + 26 * math.sin(bxr / 90)
    bridge(bxr, yr, 104, 11, -28, math.radians(62), 5)
for x in np.arange(-260, 560, 17.0):
    for sg in (-1, 1):
        y = 300 - 0.55 * x + 26 * math.sin(x / 90) + sg * 52 * 1.14
        LIGHT.append((x, y, -27.5, 0.45))
        TREES.append((x + 8, y + sg * 4, -33))
# tanah + sungai
gr = []
Rr = [30, 60, 110, 190, 300, 450, 700, 1100]
P = [
    [(r * math.cos(t), r * math.sin(t), gz(r * math.cos(t), r * math.sin(t)) if r < 1000 else -33) for r in Rr]
    for t in np.linspace(0, 2 * math.pi, 49)
]
I = np.arange(49 * 8).reshape(49, 8)
F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
K.add(P, F, (0.10, 0.095, 0.09, 0, 0), hint=(0, 0, 1))
RIV = []
X = np.arange(-700, 1000, 14.0)
RIV = np.array(
    [
        [
            (x + o * 0.48 / 1.14, 300 - 0.55 * x + 26 * math.sin(x / 90) + o * 0.88 * 1.14, -32.2)
            for o in (-50, -25, 0, 25, 50)
        ]
        for x in X
    ]
)
# plaza di kaki tangga
K.add(
    [(-9, 22, -4.03), (9, 22, -4.03), (9, 38, -4.03), (-9, 38, -4.03)],
    [[0, 1, 2, 3]],
    (0.2, 0.18, 0.15, 0, 0),
    hint=(0, 0, 1),
)
K.add([(-9, 38, -4.03), (9, 38, -4.03), (9, 38, -30), (-9, 38, -30)], [[0, 1, 2, 3]], (*LS, 0, 0), hint=(0, 1, 0))
K.add([(9, 22, -4.03), (9, 38, -4.03), (9, 38, -30), (9, 22, -30)], [[0, 1, 2, 3]], (*LS, 0, 0), hint=(1, 0, 0))
# bukit jauh
for r0, h0, col in ((1150, 34, (0.10, 0.10, 0.10)), (1700, 75, (0.09, 0.09, 0.10))):
    th = np.linspace(0, 2 * math.pi, 121)
    hh = h0 * (0.55 + 0.3 * np.sin(th * 5 + r0) + 0.2 * np.sin(th * 11 + 1) + 0.1 * np.sin(th * 23))
    P = [
        [(r0 * math.cos(t), r0 * math.sin(t), -33), ((r0 + 90) * math.cos(t), (r0 + 90) * math.sin(t), -33 + max(4, h))]
        for t, h in zip(th, hh)
    ]
    I = np.arange(242).reshape(-1, 2)
    F = np.stack([I[:-1, 0], I[1:, 0], I[1:, 1], I[:-1, 1]], -1)
    K.add(P, F, (*col, 0, 0), center=None, hint=None)
    V = K.V[-1]
    F = K.F[-1] - (K.n - len(V))
    p = V[F]
    nn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    fl = (nn[:, :2] * p.mean(1)[:, :2]).sum(1) > 0
    K.F[-1][fl] = K.F[-1][fl][:, ::-1]


# pohon kota
def blob(c, r, h, col, n=7, m=5):
    th = np.linspace(0, 2 * math.pi, n + 1)
    ph = np.linspace(0.15, math.pi - 0.25, m)
    j = C2.uniform(0.78, 1.2, (n + 1, m))
    j[-1] = j[0]
    P = np.array(
        [
            [
                (
                    c[0] + r * j[a, b] * math.sin(p) * math.cos(t),
                    c[1] + r * j[a, b] * math.sin(p) * math.sin(t),
                    c[2] + h - r * j[a, b] * 1.1 * math.cos(p),
                )
                for b, p in enumerate(ph)
            ]
            for a, t in enumerate(th)
        ]
    )
    I = np.arange((n + 1) * m).reshape(n + 1, m)
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    K.add(P, F, (*col, 0, 0), center=(c[0], c[1], c[2] + h))


for t in TREES:
    blob(
        t,
        C2.uniform(3, 4.6),
        C2.uniform(6, 9),
        [(0.075, 0.085, 0.03), (0.13, 0.085, 0.025), (0.10, 0.06, 0.02), (0.06, 0.08, 0.035)][C2.integers(4)],
    )
# pohon dekat di plaza
TB2 = mat(lin(70, 58, 46), 0.95)
for x, y, z, h in ((7.3, 24, -4, 6.2), (-7.2, 25.5, -4, 6.6), (7.6, 34, -4, 6.8)):
    P = spline(np.array([(x, y, z), (x + 0.12, y, z + 1.8), (x - 0.05, y + 0.1, z + 3.4), (x + 0.1, y, z + 4.6)]), 5)
    tube(misc, P, np.linspace(0.2, 0.09, len(P)), TB2, 8)
    for k in range(9):
        a = k * 2.4
        q = np.array([x + math.cos(a) * 1.7, y + math.sin(a) * 1.7, z + h - 1 + 0.25 * (k % 4)])
        tube(
            misc,
            spline([(x, y, z + 3 + 0.18 * k), ((x + q[0]) / 2, (y + q[1]) / 2, z + 3.9 + 0.15 * k), q], 4),
            0.04,
            TB2,
            5,
        )
        ball(
            q,
            1.25,
            620,
            0.11,
            [lin(176, 118, 40), lin(150, 92, 34), lin(120, 104, 44), lin(190, 140, 52), lin(96, 96, 46)],
            jit=0.8,
            sq=(1, 1, 0.8),
        )
print("kota", nB, sum(len(f) for f in K.F), "lampu", len(LIGHT))
