from adegan import *

PROPS = []


def q3(P):
    return np.array(P, float)


# ---------- fasad ----------
R = np.random.default_rng(11)


def lits(k):
    return [(R.uniform(1.3, 2.4) if R.random() < p else 0) for p in (0.6, 0.42, 0.35, 0.3)]


with at((-6, Y0, 0)):
    for i in range(NB):
        with at((0, i * W, 0)):
            bay(i, 2 <= i <= 5, lits(i))
    box(stone, (0, NB * W - 0.24, 0), (0.14, NB * W + 0.02, 0.42), SD, 0.015, 0.25, "-x")
    box(stone, (0, NB * W - 0.2, 0.42), (0.11, NB * W + 0.01, 4.2), S, 0.02, 0.3, "-x")
    awning(2 * W + 0.12, 6 * W - 0.12)
    box(misc, (0.0, 2 * W + 0.25, 4.18), (0.17, 6 * W - 0.25, 4.56), GREEN, 0.02, 0.5)
    for z in (4.2, 4.54):
        beam(misc, (0.175, 2 * W + 0.3, z), (0.175, 6 * W - 0.3, z), (0, 0, 1), 0.012, 0.012, GOLD)
    # dinding samping (menghadap +Y)
    L = NB * W
    with at((0, L, 0), rz=math.pi / 2):
        wall(0, 15.0, lambda z: 0, 0.46, 8, 0.015, y0=0, y1=9)
        mould(stone, [(0, 15.0), (0.07, 15.0), (0.07, 15.3), (0.4, 15.56), (0.52, 15.8), (0, 15.84)], 0, 9, S, 1, False)
        mould(stone, [(0, 4.55), (0.13, 4.86), (0.3, 5.0), (0.3, 5.14), (0, 5.15)], 0, 9, S, 1, False)
        slate.grid(
            [[(0.0 - 1.2 * t, y, 15.84 + 3.3 * t) for y in np.linspace(1.4 * t, 9, 5)] for t in np.linspace(0, 1, 4)],
            mat((0.055, 0.06, 0.07), 0.55),
            hint=(1, 0, 0.4),
        )
with at((7.2, Y0, 0), rz=math.pi / 2):
    for i in range(4):
        with at((0, i * W, 0)):
            bay(i + 1, False, lits(i), i in (1, 2, 3))


# ---------- interior ----------
def globe(c, r, e=(9, 4.6, 1.7)):
    lathe(emit, [(r * math.sin(t) + 1e-4, -r * math.cos(t)) for t in np.linspace(0, math.pi, 7)], c, (*e, 1, 0), 10)


def interior(L, D, fancy):
    x0, x1 = -0.45, -0.45 - D
    n = int(L / 0.6)
    m = int(D / 0.6)
    yy = np.linspace(0, L, n + 1)
    xx = np.linspace(x0, x1, m + 1)
    TL = (mat((0.55, 0.5, 0.42), 0.15), mat((0.03, 0.028, 0.03), 0.12))
    for i in range(n):
        for j in range(m):
            quad(
                misc,
                [
                    (xx[j], yy[i], 0.012),
                    (xx[j], yy[i + 1], 0.012),
                    (xx[j + 1], yy[i + 1], 0.012),
                    (xx[j + 1], yy[i], 0.012),
                ],
                TL[(i + j) % 2],
                (0, 0, 1),
            )
    P = np.array([[(x, y, 4.5) for x in np.linspace(x0, x1, 8)] for y in np.linspace(0, L, n)])
    misc.grid(P, mat((0.62, 0.55, 0.42), 0.9), hint=(0, 0, -1))
    w = mat((0.50, 0.36, 0.2), 0.7)
    P = np.array([[(x1, y, z) for z in np.linspace(1, 4.5, 10)] for y in np.linspace(0, L, n)])
    misc.grid(P, w, hint=(1, 0, 0))
    P = np.array([[(x1 + 0.03, y, z) for z in np.linspace(0, 1, 4)] for y in np.linspace(0, L, n)])
    misc.grid(P, DWOOD, hint=(1, 0, 0))
    for y, h in ((0, 1), (L, -1)):
        P = np.array([[(x, y, z) for z in np.linspace(0, 4.5, 10)] for x in np.linspace(x0, x1, 8)])
        misc.grid(P, w, hint=(0, h, 0))
    P = np.array([[(x0 + 0.0, y, z) for z in np.linspace(3.9, 4.5, 3)] for y in np.linspace(0, L, n)])
    misc.grid(P, w, hint=(-1, 0, 0))
    beam(misc, (x1 + 0.05, 0, 1.02), (x1 + 0.05, L, 1.02), (0, 0, 1), 0.08, 0.06, DWOOD, 0.6)
    beam(misc, (x1 + 0.06, 0, 4.3), (x1 + 0.06, L, 4.3), (0, 0, 1), 0.14, 0.2, GOLD if fancy else CREAM, 0.6)
    for k in range(int(L / W)):
        c = (k + 0.5) * W
        q = arcpath(c - 1.0, c + 1.0, 1.2, 2.6, 12)
        with at((x1 + 0.02, 0, 0)):
            misc.add(
                [(0.02, y, z) for y, z in q] + [(0.02, c, 1.9)],
                [[j, j + 1, len(q), len(q)] for j in range(len(q) - 1)] + [[len(q) - 1, 0, len(q), len(q)]],
                MIRR,
                (1, 0, 0),
            )
            sweep2(misc, q, [(0, 0.02), (0, 0.07), (0.05, 0.09), (0.09, 0.05), (0.1, 0.0)], GOLD)
        # lampu gantung
        cx = -0.45 - D * 0.45
        tube(misc, [(cx, c, 4.5), (cx, c, 3.55)], 0.015, BRASS, 5)
        t = np.linspace(0, 2 * math.pi, 17)[:-1]
        tube(misc, np.stack([cx + 0.42 * np.cos(t), c + 0.42 * np.sin(t), 0 * t + 3.5], 1), 0.018, BRASS, 5, True)
        lathe(misc, [(0, -0.2), (0.05, -0.14), (0.09, -0.05), (0.04, 0.04), (0.02, 0.14)], (cx, c, 3.52), BRASS, 10)
        for a in range(6):
            a *= math.pi / 3
            p = np.array([cx + 0.42 * math.cos(a), c + 0.42 * math.sin(a)])
            tube(
                misc,
                [(cx, c, 3.42), (*(p * 0.5 + np.array([cx, c]) * 0.5), 3.36), (*p, 3.5)],
                0.01,
                BRASS,
                4,
                caps=False,
            )
            globe((*p, 3.62), 0.085)
        LAMPS.append((tuple(world((cx, c, 3.35))), 95, (1, 0.62, 0.32), 0.35))
    if fancy:
        a, b = 2.2 * W, 5.8 * W
        xb = x1 + 1.5
        box(misc, (xb - 0.55, a, 0), (xb, b, 1.05), DWOOD, 0.02, 0.5)
        box(misc, (xb - 0.62, a - 0.06, 1.05), (xb + 0.08, b + 0.06, 1.11), MARB, 0.012, 0.5)
        for k in range(14):
            y = a + (k + 0.5) * (b - a) / 14
            box(misc, (xb, y - 0.33, 0.16), (xb + 0.025, y + 0.33, 0.9), WOOD, 0.02)
        tube(misc, [(xb + 0.14, a, 0.2), (xb + 0.14, b, 0.2)], 0.022, BRASS, 6)
        for z in (1.35, 1.75, 2.15):
            box(misc, (x1 + 0.05, a + 0.3, z - 0.03), (x1 + 0.32, b - 0.3, z), DWOOD)
            for k in range(46):
                y = a + 0.42 + k * (b - a - 0.8) / 46 + R.uniform(-0.02, 0.02)
                col = [lin(20, 60, 34), lin(90, 40, 16), lin(150, 110, 40), lin(60, 16, 20), lin(170, 170, 150)][
                    R.integers(5)
                ]
                h = R.uniform(0.24, 0.31)
                lathe(
                    misc,
                    [(0.036, 0), (0.037, h * 0.6), (0.014, h * 0.76), (0.013, h), (0, h)],
                    (x1 + 0.2, y, z),
                    mat(col, 0.12),
                    6,
                )
        for k in range(5):
            y = a + 0.8 + k * 2.6
            lathe(
                misc,
                [(0.0, 0), (0.09, 0.0), (0.05, 0.05), (0.03, 0.3), (0.06, 0.34), (0.0, 0.36)],
                (xb - 0.25, y, 1.11),
                BRASS,
                10,
            )
            globe((xb - 0.25, y, 1.57), 0.1, (8, 4.2, 1.7))


def world(p):
    return (T[-1] @ np.array([*p, 1.0]))[:3]


with at((-6, Y0, 0)):
    interior(NB * W, 5.4, True)
with at((7.2, Y0, 0), rz=math.pi / 2):
    interior(4 * W, 3.4, False)
# ---------- lantai & balustrade ----------
FX0, FX1, FY0, FY1 = -6.5, 7.0, -13.5, 15.1
floor.add(
    [(FX0, FY0, 0), (FX1, FY0, 0), (FX1, FY1, 0), (FX0, FY1, 0)],
    [[0, 1, 2, 3]],
    mat((0.17, 0.15, 0.13), 0.5),
    (0, 0, 1),
)
BAL = [
    (0.075, 0),
    (0.078, 0.045),
    (0.05, 0.065),
    (0.043, 0.1),
    (0.075, 0.17),
    (0.092, 0.24),
    (0.082, 0.31),
    (0.055, 0.4),
    (0.04, 0.47),
    (0.045, 0.5),
    (0.066, 0.52),
    (0.066, 0.565),
]


def balus(a, b):
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    an = math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2
    with at((*a, 0), rz=an):
        box(stone, (-0.19, 0, 0), (0.19, L, 0.2), S, 0.02, 0.3)
        n = round(L / 0.235)
        for i in range(n):
            lathe(stone, BAL, (0, (i + 0.5) * L / n, 0.2), S, 10)
        box(stone, (-0.15, 0, 0.765), (0.15, L, 0.81), S, 0, 0.3)
        box(stone, (-0.2, 0, 0.81), (0.2, L, 0.93), S, 0.025, 0.3)


def pedestal(p, h=0.93, w=0.5):
    with at((*p, 0)):
        box(stone, (-w / 2 - 0.05, -w / 2 - 0.05, 0), (w / 2 + 0.05, w / 2 + 0.05, 0.22), S, 0.025, 0.2)
        box(stone, (-w / 2, -w / 2, 0.22), (w / 2, w / 2, h - 0.12), S, 0.015, 0.2)
        box(stone, (-w / 2 - 0.03, -w / 2 - 0.03, h - 0.15), (w / 2 + 0.03, w / 2 + 0.03, h - 0.1), S, 0.01, 0.2)
        box(stone, (-w / 2 - 0.08, -w / 2 - 0.08, h - 0.1), (w / 2 + 0.08, w / 2 + 0.08, h + 0.05), S, 0.03, 0.2)


BX = 6.6
ys = [-12.6 + 2.8 * k for k in range(10)] + [14.7]
for a, b in zip(ys[:-1], ys[1:]):
    balus((BX, a + 0.25), (BX, b - 0.25))
for y in ys[:-1]:
    pedestal((BX, y))
xs = [6.6, 3.9, 1.2]
balus((BX - 0.5, 14.7), (3.9 + 0.25, 14.7))
balus((3.9 - 0.25, 14.7), (1.2 + 0.25, 14.7))
pedestal((3.9, 14.7))
pedestal((1.2, 14.7), 1.15, 0.6)
pedestal((-4.9, 14.7), 1.15, 0.6)
balus((-5.2, 14.7), (-6.4, 14.7))
pedestal((BX - 0.1, 14.6), 1.45, 1.0)
PROPS.append(("horse_statue_01", (BX - 0.1, 14.6, 1.5), math.radians(200), 1.75 / 1.0, "h"))
with at((BX + 0.12, 0, 0)):
    stone.grid([[(0, y, z) for z in np.linspace(-16, 0, 8)] for y in np.linspace(-14, 15.1, 12)], S, hint=(1, 0, 0))
stone.grid([[(x, 15.1, z) for z in np.linspace(-16, 0, 8)] for x in np.linspace(1.2, 6.72, 6)], S, hint=(0, 1, 0))
# ---------- tangga ----------
NS = 26
for i in range(NS):
    y = 15.1 + i * 0.34
    z = -(i + 1) * 0.155
    stone.grid([[(x, y + t, z) for t in (0, 0.17, 0.34)] for x in np.linspace(-4.9, 1.2, 14)], S, hint=(0, 0, 1))
    stone.grid([[(x, y, z + t) for t in (0, 0.155)] for x in np.linspace(-4.9, 1.2, 14)], SD, hint=(0, 1, 0))
for x in (-4.9, 1.2):
    P = np.array(
        [
            [
                (x + dx, 15.1 + t * NS * 0.34, 0.35 - t * NS * 0.155 + dz)
                for dx, dz in ((-0.18, -3), (-0.18, 0), (0.18, 0), (0.18, -3))
            ]
            for t in np.linspace(0, 1, 16)
        ]
    )
    stone.grid(P, S, center=(x, 19, -4))
# ---------- pot bunga ----------
URN = [
    (0.0, 0),
    (0.13, 0),
    (0.14, 0.04),
    (0.07, 0.07),
    (0.05, 0.13),
    (0.075, 0.17),
    (0.17, 0.24),
    (0.23, 0.34),
    (0.235, 0.42),
    (0.2, 0.47),
    (0.21, 0.5),
    (0.27, 0.53),
    (0.275, 0.56),
    (0.24, 0.57),
    (0.2, 0.5),
]
LG = [lin(52, 74, 34), lin(38, 60, 30), lin(70, 88, 40), lin(30, 48, 28), lin(86, 98, 48)]


def leaf(C, N, s, cols, asp=0.55, rough=0.55):
    n = len(C)
    N = N / (np.linalg.norm(N, axis=1)[:, None] + 1e-9)
    a = rng.normal(size=(n, 3))
    u = np.cross(N, a)
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(N, u)
    s = np.broadcast_to(np.asarray(s, float), (n,))[:, None]
    V = np.stack([C - u * s, C + v * s * asp + N * s * 0.18, C + u * s, C - v * s * asp + N * s * 0.18], 1).reshape(
        -1, 3
    )
    F = np.arange(n * 4).reshape(n, 4)[:, ::-1]
    c = np.array(cols)[rng.integers(len(cols), size=n)] * rng.uniform(0.75, 1.25, (n, 1))
    misc.add(V, F, np.hstack([c, np.full((n, 1), rough), np.zeros((n, 1))]))


def ball(c, r, n, s, cols=LG, sq=(1, 1, 1), jit=0.25, up=0.3):
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    rr = r * (1 - jit * rng.random(n) ** 1.5)[:, None]
    C = np.asarray(c) + d * rr * np.asarray(sq)
    leaf(C, d + rng.normal(size=(n, 3)) * 0.45 + [0, 0, up], s * rng.uniform(0.7, 1.3, n), cols)


FLW = [
    [lin(196, 40, 52), lin(168, 24, 40), lin(214, 72, 80)],
    [lin(224, 150, 170), lin(236, 196, 204), lin(200, 110, 140)],
    [lin(236, 226, 206), lin(224, 206, 170)],
]


def flowers(c, r, n, cols, sq=(1, 1, 0.7)):
    d = rng.normal(size=(n, 3))
    d[:, 2] = abs(d[:, 2]) * 0.8 + 0.1
    d /= np.linalg.norm(d, axis=1)[:, None]
    for k in range(3):
        leaf(
            np.asarray(c) + d * r * np.asarray(sq) * 1.03 + rng.normal(size=(n, 3)) * 0.012,
            d + rng.normal(size=(n, 3)) * 0.6,
            0.028,
            cols,
            0.9,
            0.7,
        )


for k, y in enumerate(ys[:-1]):
    if k % 2 == 1 or k == 0:
        lathe(stone, URN, (BX, y, 0.98), S, 20)
        ball((BX, y, 1.68), 0.27, 620, 0.038, sq=(1, 1, 0.75))
        flowers((BX, y, 1.7), 0.29, 70, FLW[k % 3])
for x in (1.2, -4.9):
    lathe(stone, [(a * 1.35, b * 1.35) for a, b in URN], (x, 14.7, 1.2), S, 22)
    ball((x, 14.7, 2.12), 0.36, 950, 0.042)
    flowers((x, 14.7, 2.15), 0.38, 120, FLW[1])


def versailles(x, y, h=0.9, cone=False):
    with at((x, y, 0)):
        w = 0.26
        m = mat(lin(34, 58, 48), 0.45)
        box(misc, (-w, -w, 0.09), (w, w, 0.56), m, 0, 0.15)
        for sx in (-1, 1):
            for sy in (-1, 1):
                box(misc, (sx * w - 0.035, sy * w - 0.035, 0), (sx * w + 0.035, sy * w + 0.035, 0.62), m, 0.006)
                lathe(
                    misc,
                    [(0, 0), (0.03, 0.02), (0.038, 0.045), (0.028, 0.075), (0, 0.09)],
                    (sx * w, sy * w, 0.62),
                    m,
                    8,
                )
        for z in (0.12, 0.52):
            for s in (-1, 1):
                box(misc, (-w, s * (w + 0.012) - 0.014, z - 0.03), (w, s * (w + 0.012) + 0.014, z + 0.03), m)
                box(misc, (s * (w + 0.012) - 0.014, -w, z - 0.03), (s * (w + 0.012) + 0.014, w, z + 0.03), m)
        quad(
            misc,
            [(-w, -w, 0.57), (w, -w, 0.57), (w, w, 0.57), (-w, w, 0.57)],
            mat((0.03, 0.02, 0.015), 0.95),
            (0, 0, 1),
        )
        if cone:
            lathe(
                misc,
                [(0, 0.58), (0.29, 0.62), (0.3, 0.7), (0.16, 1.25), (0.03, 1.78), (0, 1.8)],
                (0, 0, 0),
                mat((0.008, 0.012, 0.005), 0.95),
                12,
            )
            n = 3600
            t = 1 - (1 - rng.random(n) * 0.985) ** 0.6
            a = rng.random(n) * 6.283
            r = 0.34 * (1 - t) + 0.02
            C = np.stack([r * np.cos(a), r * np.sin(a), 0.62 + 1.25 * t], 1)
            leaf(
                C,
                np.stack([np.cos(a), np.sin(a), 0 * a + 0.35], 1) + rng.normal(size=(n, 3)) * 0.4,
                0.021 * rng.uniform(0.75, 1.3, n),
                LG,
            )
        else:
            tube(misc, [(0, 0, 0.56), (0.01, 0.0, 0.95)], 0.025, mat(lin(70, 56, 40), 0.9), 6)
            lathe(
                misc,
                [(0.29 * math.sin(q) + 1e-3, 1.22 - 0.29 * math.cos(q)) for q in np.linspace(0, math.pi, 8)],
                (0, 0, 0),
                mat((0.008, 0.012, 0.005), 0.95),
                12,
            )
            ball((0, 0, 1.22), 0.36, 2900, 0.022, jit=0.12)


for y, c in ((-9.9, 1), (-5.95, 0), (-1.6, 1), (4.2, 1), (6.9, 0), (10.6, 1)):
    versailles(-2.1 if -6 < y < 7 else -5.0, y, cone=bool(c))


# wisteria di balkon petak 6-8 dan sudut
def wisteria(x0, y0, y1, z, n, ax="y"):
    C = []
    N = []
    col = [lin(150, 120, 190), lin(176, 148, 208), lin(128, 98, 172), lin(196, 176, 220)]
    for i in range(n):
        y = rng.uniform(y0, y1)
        d = x0 + rng.uniform(0.25, 1.05)
        L = rng.uniform(0.22, 0.62)
        zz = z + rng.uniform(-0.12, 0.12)
        k = int(L * 95)
        t = rng.random(k)
        a = rng.random(k) * 6.283
        r = 0.055 * (1 - t) ** 0.7 + 0.008
        C.append(np.stack([d + r * np.cos(a), y + r * np.sin(a), zz - t * L], 1))
        N.append(np.stack([np.cos(a), np.sin(a), -0.2 + 0 * a], 1))
    C = np.concatenate(C)
    N = np.concatenate(N)
    leaf(C, N + rng.normal(size=N.shape) * 0.4, 0.019, col, 0.95, 0.7)
    m = n * 26
    yy = rng.uniform(y0, y1, m)
    P = np.stack([x0 + rng.uniform(0.1, 1.12, m), yy, z + rng.normal(size=m) * 0.13 + 0.08 + 0.1 * np.sin(yy * 3)], 1)
    leaf(P, rng.normal(size=(m, 3)) * 0.6 + [0.5, 0, 0.6], 0.055, LG, 0.42)
    for k in range(5):
        yy = np.linspace(y0, y1, 24)
        tube(
            misc,
            np.stack([x0 + 0.5 + 0.35 * np.sin(yy * 1.7 + k * 1.3), yy, z + 0.02 + 0.08 * np.sin(yy * 2.3 + k)], 1),
            0.016,
            mat(lin(74, 60, 46), 0.9),
            5,
        )


with at((-6, Y0, 0)):
    wisteria(0, 6.05 * W, 7.95 * W, 5.02, 170)
    trunk = [
        (0.3, 6.03 * W, 0),
        (0.26, 6.0 * W, 1.2),
        (0.33, 6.05 * W, 2.4),
        (0.28, 5.99 * W, 3.6),
        (0.5, 6.1 * W, 4.9),
    ]
    for k in range(3):
        tube(
            misc,
            spline(np.array(trunk) + rng.normal(size=(5, 3)) * 0.035, 6),
            0.032 - 0.006 * k,
            mat(lin(82, 66, 50), 0.95),
            6,
        )
    wisteria(0, 0.1 * W, 1.7 * W, 5.02, 120)
# kotak bunga balkon
with at((-6, Y0, 0)):
    for i in range(2, 6):
        for a in (0.5, 2.8 - 0.9 + 0.3):
            y = i * W + a + 0.35
            box(misc, (0.87, y - 0.5, 5.2), (1.07, y + 0.5, 5.38), mat(lin(120, 58, 36), 0.9), 0.01)
            ball((0.97, y, 5.45), 0.2, 300, 0.045, sq=(0.8, 2.5, 0.8))
            flowers((0.97, y, 5.46), 0.21, 90, FLW[(i) % 3], sq=(0.9, 2.5, 0.9))
# ---------- meja & kursi ----------
STR = mat(lin(176, 138, 84), 0.75)


def chair(x, y, a):
    with at((x, y, 0), rz=a):
        t = np.linspace(0, 2 * math.pi, 21)[:-1]
        tube(misc, np.stack([0.2 * np.cos(t), 0.2 * np.sin(t), 0 * t + 0.455], 1), 0.019, WOOD, 6, True)
        lathe(misc, [(0.19, 0.458), (0.0, 0.452)], (0, 0, 0), STR, 12)
        lathe(misc, [(0, 0.445), (0.19, 0.445)], (0, 0, 0), STR, 12)
        P = [
            (-0.18, -0.24, 0),
            (-0.165, -0.2, 0.25),
            (-0.16, -0.175, 0.46),
            (-0.175, -0.215, 0.68),
            (-0.13, -0.265, 0.85),
            (0, -0.285, 0.91),
        ]
        P = P + [(-a_, b, c) for a_, b, c in P[-2::-1]]
        tube(misc, spline(P, 4), 0.0155, WOOD, 6)
        P = [(-0.1, -0.165, 0.46), (-0.115, -0.2, 0.62), (-0.075, -0.245, 0.77), (0, -0.26, 0.81)]
        P = P + [(-a_, b, c) for a_, b, c in P[-2::-1]]
        tube(misc, spline(P, 4), 0.011, WOOD, 5)
        for s in (-1, 1):
            tube(
                misc,
                spline([(s * 0.13, 0.13, 0.45), (s * 0.155, 0.16, 0.2), (s * 0.175, 0.185, 0)], 3),
                [0.019] * 3 + [0.017] * 2 + [0.014] * 2,
                WOOD,
                6,
            )
        tube(misc, np.stack([0.165 * np.cos(t), 0.165 * np.sin(t) - 0.01, 0 * t + 0.23], 1), 0.009, WOOD, 5, True)


def table(x, y, r=0.34):
    with at((x, y, 0)):
        lathe(
            misc,
            [(0, 0.73), (r - 0.012, 0.73), (r, 0.722), (r, 0.708), (r - 0.01, 0.7), (0, 0.698)][::-1],
            (0, 0, 0),
            MARB,
            28,
        )
        lathe(
            misc, [(r - 0.004, 0.695), (r + 0.008, 0.698), (r + 0.008, 0.726), (r - 0.002, 0.731)], (0, 0, 0), BRASS, 28
        )
        lathe(
            misc,
            [
                (0.0, 0.03),
                (0.06, 0.04),
                (0.035, 0.09),
                (0.028, 0.2),
                (0.04, 0.26),
                (0.026, 0.32),
                (0.024, 0.6),
                (0.05, 0.67),
                (0.12, 0.697),
            ],
            (0, 0, 0),
            IRON,
            10,
        )
        for k in range(3):
            a = k * 2.094 + 0.4
            d = np.array([math.cos(a), math.sin(a), 0])
            tube(
                misc,
                spline(
                    [
                        d * 0.02 + [0, 0, 0.12],
                        d * 0.12 + [0, 0, 0.13],
                        d * 0.24 + [0, 0, 0.05],
                        d * 0.3 + [0, 0, 0.015],
                    ],
                    4,
                ),
                0.016,
                IRON,
                6,
            )


def cup(x, y, z=0.73):
    c = mat((0.78, 0.75, 0.7), 0.12)
    lathe(misc, [(0, 0.0), (0.04, 0.004), (0.075, 0.014), (0.076, 0.017), (0.03, 0.009)], (x, y, z), c, 14)
    lathe(
        misc, [(0.02, 0.01), (0.036, 0.03), (0.042, 0.062), (0.039, 0.063), (0.03, 0.03), (0, 0.02)], (x, y, z), c, 12
    )
    lathe(misc, [(0.0, 0.052), (0.039, 0.052)][::-1], (x, y, z), mat(lin(50, 28, 16), 0.1), 12)


def wine(x, y, z=0.73, full=True):
    g = mat((0.02, 0.02, 0.02))
    lathe(
        glass,
        [
            (0.0, 0.002),
            (0.034, 0.003),
            (0.005, 0.01),
            (0.004, 0.085),
            (0.02, 0.1),
            (0.036, 0.13),
            (0.036, 0.165),
            (0.029, 0.2),
        ],
        (x, y, z),
        g,
        12,
    )
    if full:
        lathe(
            misc,
            [(0.004, 0.092), (0.02, 0.103), (0.034, 0.13), (0.035, 0.145), (0, 0.145)],
            (x, y, z),
            mat(lin(92, 10, 24), 0.08),
            10,
        )


def candle(x, y, z=0.73):
    lathe(
        misc,
        [(0, 0), (0.045, 0.0), (0.045, 0.012), (0.016, 0.02), (0.013, 0.07), (0.022, 0.085), (0.022, 0.095)],
        (x, y, z),
        BRASS,
        12,
    )
    lathe(misc, [(0.011, 0.09), (0.011, 0.2), (0, 0.2)], (x, y, z), CREAM, 8)
    lathe(emit, [(0.001, 0.2), (0.007, 0.215), (0.0055, 0.23), (0, 0.25)], (x, y, z), (26, 12, 3.4, 1, 0), 6)
    LAMPS.append(((x, y, z + 0.3), 2.6, (1, 0.55, 0.22), 0.03))


TB = [
    (-3.4, -10.9, 0.3),
    (-4.55, -7.7, 1.2),
    (-3.1, -6.6, 0.2),
    (-4.5, -3.9, 0.9),
    (-3.15, -2.7, 2.0),
    (-4.55, 0.1, 0.2),
    (-3.2, 1.5, 1.3),
    (-4.45, 4.1, 0.5),
    (-3.1, 5.4, 2.2),
    (-4.6, 8.6, 0.4),
    (4.75, -8.4, 1.57),
    (4.8, -3.2, 1.2),
    (4.7, 4.6, 1.7),
]
for k, (x, y, a) in enumerate(TB):
    table(x, y)
    for s in (0, 1):
        b = a + s * math.pi + R.uniform(-0.35, 0.35)
        r = 0.56 + R.uniform(0, 0.14)
        cx, cy = x + r * math.cos(b), y + r * math.sin(b)
        chair(cx, cy, b + math.pi / 2 + R.uniform(-0.3, 0.3) if True else 0)
    if k % 4 != 1:
        candle(x + R.uniform(-0.06, 0.06), y + R.uniform(-0.06, 0.06))
    j = k % 4
    if j == 0:
        cup(x - 0.17, y + 0.1)
        cup(x + 0.16, y - 0.12)
    if j == 1:
        PROPS.append(("tea_set_01", (x, y, 0.73), a, 1, "raw"))
    if j == 2:
        wine(x - 0.15, y + 0.12)
        wine(x + 0.14, y - 0.1, full=False)
        PROPS.append(("wine_bottles_01:" + str(k % 3), (x + 0.03, y + 0.2, 0.73), a, 1, "raw"))
    if j == 3:
        cup(x + 0.15, y + 0.12)
        wine(x - 0.12, y - 0.14)
PROPS.append(("standing_chalkboard_01", (-1.75, 7.75, 0), math.radians(200), 1, "raw"))
PROPS.append(("potted_plant_01", (-5.45, 3.0, 0), 1, 1.35, "raw"))
PROPS.append(("potted_plant_02", (-5.35, -3.3, 0), 2, 1.1, "raw"))
PROPS.append(("potted_plant_02", (5.9, 12.0, 0), 2, 1.2, "raw"))
# ---------- tiang lampu & lampu dinding ----------
LP = [(5.75, -7.0), (5.75, 1.4), (5.75, 9.8), (0.75, 13.7), (-5.3, 13.7), (-0.6, -11.6)]
for x, y in LP:
    PROPS.append(("street_lamp_01", (x, y, 0), 0, 1, "raw"))
for i in (0, 1, 2, 6, 7, 8):
    PROPS.append(("street_lamp_02", (-5.87, Y0 + i * W, 2.35), 0, 1, "wall"))
for i in (1, 2, 3):
    PROPS.append(("street_lamp_02", (7.2 - i * W, Y0 + 0.13, 2.35), math.pi / 2, 1, "wall"))
# untaian bohlam
BULB = []


def festoon(a, b, sag=0.75, step=0.62):
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    n = max(3, int(L / step))
    t = np.linspace(0, 1, n * 3 + 1)
    P = a + (b - a) * t[:, None]
    P[:, 2] -= sag * 4 * t * (1 - t)
    tube(misc, P, 0.007, IRON, 4, caps=False)
    for i in range(1, n):
        p = P[i * 3]
        BULB.append(tuple(p - [0, 0, 0.09]))
        lathe(misc, [(0.0, 0.0), (0.014, 0.0), (0.016, -0.045), (0.0, -0.045)][::-1], p, IRON, 6)
        r = 0.03
        lathe(
            emit,
            [
                (r * math.sin(q) * (1 if q < 1.6 else 0.92), -r * 1.25 * math.cos(q))
                for q in np.linspace(0.02, math.pi - 0.3, 6)
            ],
            p + [0, 0, -0.085],
            (15, 8.2, 2.9, 1, 0),
            8,
        )
        if i % 3 == 1:
            LAMPS.append((tuple(p - [0, 0, 0.12]), 7.5, (1, 0.6, 0.28), 0.04))


FZ = 4.35
for a, b in (
    ((-5.75, -7.0, 4.7), (5.75, -7.0, 4.0)),
    ((-5.75, -6.4, 4.7), (5.75, 1.4, 4.0)),
    ((-5.75, 1.4, 4.7), (5.75, 1.4, 4.0)),
    ((-5.75, 9.6, 4.8), (5.75, 1.4, 4.0)),
    ((-5.75, 9.8, 4.8), (5.75, 9.8, 4.0)),
    ((5.75, 9.8, 4.0), (0.75, 13.7, 4.0)),
    ((-5.3, 13.7, 4.0), (0.75, 13.7, 4.0)),
    ((5.75, -7, 4.0), (-0.6, -11.6, 4.0)),
):
    festoon(a, b)
# kelopak & daun gugur
n = 1500
x = rng.uniform(-5.8, 6.3, n)
y = rng.uniform(-12.6, 14.4, n)
w = (
    np.exp(-(((x - 6.2) / 1.1) ** 2))
    + np.exp(-(((x + 5.6) / 0.9) ** 2))
    + 0.16
    + 0.9 * np.exp(-(((x + 5) / 1.3) ** 2) - ((y - 9) / 4) ** 2)
)
k = rng.random(n) < w
C = np.stack([x, y, 0 * x + 0.012], 1)[k]
leaf(
    C,
    rng.normal(size=C.shape) * 0.28 + [0, 0, 1],
    rng.uniform(0.018, 0.05, len(C)),
    [
        lin(150, 120, 190),
        lin(176, 148, 208),
        lin(170, 110, 44),
        lin(196, 150, 60),
        lin(120, 66, 34),
        lin(196, 176, 220),
    ],
    0.6,
    0.6,
)
