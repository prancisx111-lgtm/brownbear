from geo import *
import pickle, sys

stone = G("stone")
misc = G("misc")
slate = G("slate")
glass = G("glass")
emit = G("emit")
floor = G("floor")
city = G("city")
S = mat((0.50, 0.415, 0.31), 0.85)
SD = mat((0.40, 0.33, 0.25), 0.9)
IRON = mat((0.012, 0.013, 0.014), 0.42, 0.6)
GREEN = mat(lin(24, 46, 40), 0.38)
GOLD = mat((0.83, 0.56, 0.22), 0.32, 1.0)
BRASS = mat((0.72, 0.47, 0.20), 0.3, 1.0)
CREAM = mat((0.72, 0.62, 0.46), 0.8)
RED = mat(lin(112, 24, 30), 0.85)
WOOD = mat(lin(92, 52, 28), 0.5)
DWOOD = mat(lin(58, 32, 20), 0.45)
MARB = mat((0.72, 0.70, 0.66), 0.18)
ZINC = mat((0.20, 0.225, 0.25), 0.45, 0.35)
MIRR = mat((0.75, 0.72, 0.66), 0.06, 1.0)
VELV = mat(lin(120, 22, 34), 0.9)
LAMPS = []  # (pos, watt, warna, radius)
W = 3.3
NB = 8
Y0 = -13.0


def arcpath(y0, y1, zb, zs, n=18):
    r = (y1 - y0) / 2
    c = (y0 + y1) / 2
    th = np.linspace(math.pi, 0, n)
    P = (
        [(y0, z) for z in np.linspace(zb, zs, 8)[:-1]]
        + [(c + r * math.cos(t), zs + r * math.sin(t)) for t in th]
        + [(y1, z) for z in np.linspace(zs, zb, 8)[1:]]
    )
    return np.array(P)


def wall(z0, z1, hw, course, ncol=6, depth=0.02, extra=(), y0=0, y1=W, zref=0, g=stone, m=S):
    rows = [(z0, 0.0), (z1, 0.0)]
    k = math.ceil((z0 - zref) / course)
    while zref + k * course < z1 - 0.03:
        z = zref + k * course
        k += 1
        if z < z0 + 0.03:
            continue
        rows += [
            (z - 0.016, 0),
            (z - 0.006, -depth),
            (z + 0.006, -depth),
            (z + 0.016, 0),
            (min(z1, z + course * 0.35), 0),
            (min(z1, z + course * 0.68), 0),
        ]
    rows += [(z, None) for z in extra]
    rows.sort(key=lambda a: a[0])
    zz = [a[0] for a in rows]
    xx = [a[1] for a in rows]
    kn = [(z, x) for z, x in rows if x is not None]
    xx = [x if x is not None else float(np.interp(z, [q[0] for q in kn], [q[1] for q in kn])) for z, x in rows]
    c = (y0 + y1) / 2

    def side(f):
        P = []
        for z, x in zip(zz, xx):
            h = hw(z)
            a, b = f(h)
            P.append([(x, y, z) for y in np.linspace(a, b, ncol)])
        return P

    for f in (lambda h: (y0, c - h), lambda h: (c + h, y1)):
        P = np.array(side(f))
        g.grid(P, m, hint=(1, 0, 0))


def quad(g, P, m, hint=None):
    g.add(P, [[0, 1, 2, 3]], m, hint)


def scroll(c, r0, r1, a0, a1, n=16):  # spiral di bidang YZ
    t = np.linspace(0, 1, n)
    a = a0 + (a1 - a0) * t
    r = r0 + (r1 - r0) * t
    return np.stack([np.zeros(n), c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def railing(y0, y1, z, h, d, m=IRON, step=0.33):
    beam(misc, (d, y0, z + h), (d, y1, z + h), (0, 0, 1), 0.05, 0.035, m)
    beam(misc, (d, y0, z + 0.06), (d, y1, z + 0.06), (0, 0, 1), 0.03, 0.02, m)
    beam(misc, (d, y0, z + h - 0.13), (d, y1, z + h - 0.13), (0, 0, 1), 0.02, 0.016, m)
    n = max(1, round((y1 - y0) / step))
    s = (y1 - y0) / n
    with at((d, 0, 0)):
        for i in range(n + 1):
            beam(misc, (0, y0 + i * s, z), (0, y0 + i * s, z + h), (1, 0, 0), 0.018, 0.018, m)
        H = h - 0.13
        for i in range(n):
            c = y0 + (i + 0.5) * s
            for sg in (-1, 1):
                a = scroll(
                    (c + sg * s * 0.24, z + 0.06 + H * 0.26),
                    0.012,
                    s * 0.21,
                    sg * 0 + math.pi / 2,
                    math.pi / 2 + sg * 2.3 * math.pi,
                    11,
                )
                b = scroll(
                    (c + sg * s * 0.24, z + H - 0.0 - H * 0.22),
                    0.012,
                    s * 0.21,
                    -math.pi / 2,
                    -math.pi / 2 - sg * 2.3 * math.pi,
                    11,
                )
                tube(misc, a, 0.0075, m, 3, caps=False)
                tube(misc, b, 0.0075, m, 3, caps=False)
            tube(misc, [(0, c, z + 0.06), (0, c, z + H)], 0.008, m, 3, caps=False)
            for j in range(9):
                pass
            lathe(misc, [(0, -0.03), (0.022, 0), (0, 0.03)], (0, c, z + 0.06 + H * 0.5), GOLD if False else m, 6)


def console(y, z, w, h, d, m=S):
    t = np.linspace(0, 1, 14)
    f = d * (0.18 + 0.82 * np.clip(t, 0, 1) ** 1.6) + 0.03 * np.sin(t * math.pi * 2)
    zz = z - h + h * t
    F = np.stack([f, zz], 1)
    for yy, sg in ((y - w / 2, -1), (y + w / 2, 1)):
        stone.grid(
            np.stack([np.stack([0 * f, 0 * f + yy, zz], 1), np.stack([f, 0 * f + yy, zz], 1)], 1), m, hint=(0, sg, 0)
        )
    stone.grid(
        np.stack([np.stack([f, 0 * f + y - w / 2, zz], 1), np.stack([f, 0 * f + y + w / 2, zz], 1)], 1),
        m,
        hint=(1, 0, 0),
    )
    box(stone, (0, y - w / 2 - 0.02, z - 0.05), (d + 0.03, y + w / 2 + 0.02, z), m)


def curtainwin(y0, y1, z0, z1, lit, kind="rect", door=False):
    """jendela: ambang, kusen, kaca, tirai"""
    d = -0.24
    path = np.array([(y0, z0), (y0, z1), (y1, z1), (y1, z0)])
    for a, b, h in (
        ((y0, z0), (y0, z1), (0, 1, 0)),
        ((y0, z1), (y1, z1), (0, 0, -1)),
        ((y1, z1), (y1, z0), (0, -1, 0)),
        ((y1, z0), (y0, z0), (0, 0, 1)),
    ):
        P = np.array(
            [
                [(x, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for x in (0, -0.12, -0.3)]
                for t in np.linspace(0, 1, 6)
            ]
        )
        stone.grid(P, S, hint=h)
    fr = mat(lin(196, 188, 170), 0.5)
    sweep2(misc, path, [(0, 0), (-0.07, 0), (-0.07, -0.05)], fr, d, flip=False)
    c = (y0 + y1) / 2
    zt = z1 - 0.55
    beam(misc, (d + 0.0, c, z0), (d + 0.0, c, z1), (1, 0, 0), 0.07, 0.05, fr)
    beam(misc, (d, y0, zt), (d, y1, zt), (1, 0, 0), 0.06, 0.06, fr)
    for yy in ((y0 + c) / 2, (y1 + c) / 2):
        pass
    for zz in np.linspace(z0, zt, 4)[1:-1]:
        beam(misc, (d - 0.01, y0, zz), (d - 0.01, y1, zz), (1, 0, 0), 0.028, 0.03, fr)
    quad(misc, [(d, y0, z0), (d, y1, z0), (d, y1, z0 + 0.28), (d, y0, z0 + 0.28)], fr, (1, 0, 0))
    quad(
        glass,
        [(d - 0.015, y0, z0), (d - 0.015, y1, z0), (d - 0.015, y1, z1), (d - 0.015, y0, z1)],
        mat((0.02, 0.02, 0.02)),
        (1, 0, 0),
    )
    ny = 25
    yy = np.linspace(y0 - 0.02, y1 + 0.02, ny)
    u = (yy - c) / (y1 - y0) * 2
    if lit > 0:
        base = np.array([1.0, 0.56, 0.22]) * lit
        for i in range(ny - 1):
            um = (u[i] + u[i + 1]) / 2
            op = abs(um) < 0.30
            k = 1.5 if op else (0.55 + 0.32 * math.cos(i * 2.4))
            for z_0, z_1, q in (
                (z0, z0 + (z1 - z0) * 0.4, 0.62),
                (z0 + (z1 - z0) * 0.4, z0 + (z1 - z0) * 0.75, 0.95),
                (z0 + (z1 - z0) * 0.75, z1, 1.15),
            ):
                quad(
                    emit,
                    [(-0.42, yy[i], z_0), (-0.42, yy[i + 1], z_0), (-0.42, yy[i + 1], z_1), (-0.42, yy[i], z_1)],
                    (*(base * k * q), 1, 0),
                    (1, 0, 0),
                )
    else:
        x = -0.36 + 0.03 * np.cos(np.arange(ny) * 2.2)
        for lo, hi in ((0, 8), (16, ny - 1)):
            P = np.array([[(x[i], yy[i], z) for i in range(lo, hi + 1)] for z in np.linspace(z0, z1, 5)])
            misc.grid(P, mat((0.42, 0.36, 0.28), 0.95), hint=(1, 0, 0))
        quad(
            misc,
            [(-0.6, y0, z0), (-0.6, y1, z0), (-0.6, y1, z1), (-0.6, y0, z1)],
            mat((0.012, 0.011, 0.012), 0.9),
            (1, 0, 0),
        )


def surround(y0, y1, z0, z1, w=0.17, d=0.06):
    sweep2(
        stone,
        [(y0, z0), (y0, z1), (y1, z1), (y1, z0)],
        [
            (0, 0),
            (0, d * 0.7),
            (w * 0.25, d * 0.7),
            (w * 0.32, d),
            (w * 0.8, d),
            (w, d * 1.5),
            (w * 1.08, d * 1.5),
            (w * 1.1, 0),
        ],
        S,
        0,
        sub=0.5,
    )


def pediment(y0, y1, z, kind):
    c = (y0 + y1) / 2
    h = (y1 - y0) * 0.2
    mould(
        stone,
        [
            (0, z - 0.16),
            (0.05, z - 0.16),
            (0.06, z - 0.08),
            (0.14, z - 0.05),
            (0.2, z - 0.02),
            (0.2, z + 0.03),
            (0, z + 0.04),
        ],
        y0 - 0.1,
        y1 + 0.1,
        S,
        0.4,
    )
    if kind == 0:
        P = np.array([(y0 - 0.1, z + 0.03), (c, z + h + 0.05), (y1 + 0.1, z + 0.03)])
    else:
        t = np.linspace(-1, 1, 11)
        P = np.stack([c + t * (y1 - y0 + 0.2) / 2, z + 0.03 + (h + 0.0) * (1 - t * t)], 1)
    sweep2(stone, P, [(-0.02, 0), (-0.02, 0.1), (0.03, 0.12), (0.06, 0.2), (0.11, 0.21), (0.12, 0)], S, 0, sub=0.35)
    n = len(P)
    stone.add(
        np.vstack([[0.045, a, b] for a, b in P] + [[0.045, c, z + 0.02]]),
        [[i, i + 1, n, n] for i in range(n - 1)],
        SD,
        hint=(1, 0, 0),
    )


def bay(i, cafe, lits, balcony=True):
    c = W / 2
    r = 1.12
    zs = 2.75
    zc = zs + r
    hw = lambda z: r if z <= zs else (math.sqrt(max(0, r * r - (z - zs) ** 2)) if z < zc else 0)
    th = np.linspace(0, math.pi / 2, 11)
    ex = [zs + r * math.sin(t) for t in th]
    wall(0.32, 4.55, hw, 0.46, 6, 0.03, ex, zref=0.32)
    # sokel
    for a, b in ((0, c - r), (c + r, W)):
        mould(stone, [(0, 0), (0.07, 0), (0.07, 0.26), (0.03, 0.31), (0, 0.33)], a, b, SD, 0.3)
    p = arcpath(c - r, c + r, 0, zs)
    P = np.array([[(x, y, z) for x in (0, -0.14, -0.3, -0.44)] for y, z in p])
    V = P.reshape(-1, 3)
    I = np.arange(len(p) * 4).reshape(-1, 4)
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    stone.add(V, F, S, center=(-0.2, c, 1.9))
    a = p[7 - 0 : -7] if False else p[7 : len(p) - 7]
    sweep2(
        stone,
        a,
        [(0, 0), (0, 0.05), (0.05, 0.065), (0.07, 0.045), (0.17, 0.05), (0.19, 0.085), (0.25, 0.085), (0.26, 0)],
        S,
    )
    for y in (c - r, c + r):
        s = -1 if y < c else 1
        box(stone, (0, min(y, y + s * 0.28), zs - 0.16), (0.1, max(y, y + s * 0.28), zs), S, 0.012)
    # batu kunci
    k = [(c - 0.12, zc - 0.02), (c + 0.12, zc - 0.02), (c + 0.18, zc + 0.42), (c - 0.18, zc + 0.42)]
    stone.add([(0.13, *q) for q in k], [[0, 1, 2, 3]], S, (1, 0, 0))
    for q0, q1 in zip(k, k[1:] + k[:1]):
        stone.add([(0, *q0), (0, *q1), (0.13, *q1), (0.13, *q0)], [[0, 1, 2, 3]], S, center=(0, c, zc + 0.2))
    # pilaster
    box(stone, (0, -0.24, 0), (0.14, 0.24, 0.42), SD, 0.015, 0.25, "-x")
    box(stone, (0, -0.2, 0.42), (0.11, 0.2, 4.2), S, 0.02, 0.3, "-x")
    mould(
        stone,
        [(0.11, 4.12), (0.14, 4.14), (0.14, 4.2), (0.17, 4.25), (0.22, 4.36), (0.22, 4.44), (0, 4.44)],
        -0.25,
        0.25,
        S,
        0.25,
    )
    # entablatur + konsol + balkon
    mould(
        stone,
        [(0, 4.55), (0.06, 4.55), (0.06, 4.7), (0.1, 4.74), (0.13, 4.86), (0.13, 4.9), (0.0, 4.9)],
        0,
        W,
        S,
        0.4,
        False,
    )
    for j in range(10):
        box(stone, (0.05, (j + 0.25) * W / 10, 4.76), (0.17, (j + 0.75) * W / 10, 4.86), S, 0, 0, "-x")
    B = 0.95 if balcony else 0.42
    mould(
        stone,
        [(0, 4.9), (B - 0.12, 4.93), (B - 0.1, 4.99), (B - 0.03, 5.02), (B, 5.08), (B, 5.14), (0, 5.15)],
        0,
        W,
        S,
        0.3,
        False,
    )
    if balcony:
        for y in (c - r - 0.18, c + r + 0.18):
            console(y, 4.92, 0.17, 0.52, 0.72)
        railing(0, W, 5.15, 0.95, B - 0.09)
    wood = GREEN
    d = -0.33
    q = arcpath(c - r, c + r, 0.0, zs)
    sweep2(misc, q, [(0, -0.05), (0, 0.05), (-0.1, 0.05), (-0.12, 0.03), (-0.12, -0.05)], wood, d)
    beam(misc, (d, c - r, zs - 0.02), (d, c + r, zs - 0.02), (1, 0, 0), 0.13, 0.13, wood)
    for t in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        beam(
            misc,
            (d, c + 0.42 * math.cos(t), zs + 0.42 * math.sin(t)),
            (d, c + r * math.cos(t), zs + r * math.sin(t)),
            (1, 0, 0),
            0.05,
            0.05,
            wood,
        )
    t = np.linspace(0, math.pi, 13)
    sweep2(
        misc,
        np.stack([c + 0.42 * np.cos(t), zs + 0.42 * np.sin(t)], 1),
        [(-0.025, -0.025), (-0.025, 0.025), (0.025, 0.025), (0.025, -0.025)],
        wood,
        d,
    )
    for y in (c - 0.055, c + 0.055, c - r + 0.11, c + r - 0.11):
        beam(misc, (d, y, 0), (d, y, zs), (1, 0, 0), 0.1, 0.07, wood)
    for y0, y1 in ((c - r + 0.1, c - 0.08), (c + 0.08, c + r - 0.1)):
        box(misc, (d - 0.03, y0, 0), (d + 0.02, y1, 0.78), wood)
        box(misc, (d + 0.02, y0 + 0.13, 0.16), (d + 0.045, y1 - 0.13, 0.64), wood, 0.015)
        for z in (0.8, 1.75):
            beam(misc, (d, y0, z), (d, y1, z), (1, 0, 0), 0.05, 0.05, wood)
    for s in (-1, 1):
        tube(
            misc,
            [
                (d + 0.04, c + s * 0.1, 0.95),
                (d + 0.1, c + s * 0.1, 0.98),
                (d + 0.1, c + s * 0.1, 1.3),
                (d + 0.04, c + s * 0.1, 1.33),
            ],
            0.012,
            BRASS,
            6,
        )
    glass.add(
        [(d, y, z) for y, z in q] + [(d, c, 1.4)],
        [[j, j + 1, len(q), len(q)] for j in range(len(q) - 1)] + [[len(q) - 1, 0, len(q), len(q)]],
        mat((0.02, 0.02, 0.02)),
        (1, 0, 0),
    )
    # lantai atas
    for lv, (a, b, h0, h1) in enumerate(
        ((5.15, 8.95, 5.2, 8.05), (8.95, 12.2, 9.55, 11.7), (12.2, 15.0, 12.75, 14.55))
    ):
        w = 0.62 if lv < 2 else 0.58
        wall(
            a,
            b,
            lambda z, w=w, h0=h0, h1=h1: w if h0 - 1e-6 <= z <= h1 + 1e-6 else 0,
            0.44,
            4,
            0.012,
            (h0 - 1e-4, h0, h1, h1 + 1e-4),
            zref=5.15,
        )
        curtainwin(c - w, c + w, h0, h1, lits[lv])
        surround(c - w, c + w, h0, h1, 0.18 if lv < 2 else 0.14)
        if lv == 0:
            pediment(c - w - 0.22, c + w + 0.22, h1 + 0.42, i % 2)
        else:
            mould(
                stone,
                [(0, h1 + 0.22), (0.08, h1 + 0.24), (0.13, h1 + 0.32), (0.13, h1 + 0.37), (0, h1 + 0.38)],
                c - w - 0.2,
                c + w + 0.2,
                S,
                0.4,
            )
            box(stone, (0, c - w - 0.2, h0 - 0.12), (0.2, c + w + 0.2, h0), S, 0.015, 0, "-x")
            railing(c - w - 0.1, c + w + 0.1, h0, 0.62, 0.15, step=0.36)
        if lv == 1:
            mould(stone, [(0, 8.95), (0.08, 8.97), (0.11, 9.05), (0.11, 9.1), (0, 9.12)], 0, W, S, 0.6, False)
        if lv == 2:
            mould(stone, [(0, 12.2), (0.06, 12.21), (0.08, 12.28), (0, 12.31)], 0, W, S, 0.6, False)
    mould(
        stone,
        [
            (0, 15.0),
            (0.07, 15.0),
            (0.07, 15.3),
            (0.12, 15.34),
            (0.16, 15.5),
            (0.4, 15.56),
            (0.42, 15.66),
            (0.5, 15.72),
            (0.52, 15.8),
            (0, 15.84),
        ],
        0,
        W,
        S,
        0.5,
        False,
    )
    for j in range(8):
        box(stone, (0.1, (j + 0.28) * W / 8, 15.36), (0.38, (j + 0.72) * W / 8, 15.54), S, 0, 0, "-x")
    # mansard
    n = 5
    P = np.array(
        [
            [(0.1 - 1.5 * t - 0.25 * math.sin(t * math.pi), y, 15.84 + 3.3 * t) for y in np.linspace(0, W, 5)]
            for t in np.linspace(0, 1, n)
        ]
    )
    slate.grid(P, mat((0.055, 0.06, 0.07), 0.55), hint=(1, 0, 0.4))
    lathe_y = lambda *a: None
    box(misc, (-1.55, 0, 19.08), (-1.3, W, 19.25), ZINC)
    quad(
        slate, [(-1.4, 0, 19.2), (-1.4, W, 19.2), (-6, W, 20.4), (-6, 0, 20.4)], mat((0.16, 0.18, 0.2), 0.5), (0, 0, 1)
    )
    # dormer
    y0, y1 = c - 0.5, c + 0.5
    box(stone, (-1.0, y0 - 0.14, 15.9), (0.02, y0, 17.7), S)
    box(stone, (-1.0, y1, 15.9), (0.02, y1 + 0.14, 17.7), S)
    box(stone, (-1.2, y0 - 0.2, 17.7), (0.09, y1 + 0.2, 17.85), S)
    t = np.linspace(0, math.pi, 9)
    P = np.array([[(x, c + 0.7 * math.cos(a), 17.85 + 0.42 * math.sin(a)) for x in (0.06, -1.5)] for a in t])
    misc.grid(P, ZINC, center=(-0.7, c, 17.8))
    stone.add(
        [(0.05, c + 0.68 * math.cos(a), 17.85 + 0.4 * math.sin(a)) for a in t] + [(0.05, c, 17.85)],
        [[j, j + 1, 9, 9] for j in range(8)],
        S,
        (1, 0, 0),
    )
    if lits[3] > 0:
        quad(
            emit,
            [(-0.1, y0, 15.95), (-0.1, y1, 15.95), (-0.1, y1, 17.7), (-0.1, y0, 17.7)],
            (lits[3], lits[3] * 0.55, lits[3] * 0.2, 1, 0),
            (1, 0, 0),
        )
    else:
        quad(
            misc,
            [(-0.1, y0, 15.95), (-0.1, y1, 15.95), (-0.1, y1, 17.7), (-0.1, y0, 17.7)],
            mat((0.02, 0.022, 0.028), 0.2),
            (1, 0, 0),
        )
    beam(misc, (-0.06, c, 15.95), (-0.06, c, 17.7), (1, 0, 0), 0.06, 0.05, CREAM)
    beam(misc, (-0.06, y0, 16.9), (-0.06, y1, 16.9), (1, 0, 0), 0.05, 0.05, CREAM)


def awning(y0, y1, z1=4.12, z0=3.18, d=1.75):
    n = int(round((y1 - y0) / 0.22))
    yy = np.linspace(y0, y1, n + 1)
    for i in range(n):
        m = RED if i % 2 == 0 else CREAM
        P = np.array(
            [
                [(0.12 + (d - 0.12) * t, y, z1 + (z0 - z1) * t - 0.05 * math.sin(t * math.pi)) for y in yy[i : i + 2]]
                for t in np.linspace(0, 1, 7)
            ]
        )
        misc.grid(P, m, hint=(0.5, 0, 1))
        misc.grid(P - [0, 0, 0.012], mat(tuple(np.array(m[:3]) * 0.8), 0.95), hint=(-0.5, 0, -1))
        a = np.linspace(yy[i], yy[i + 1], 7)
        b = np.sqrt(np.clip(1 - ((a - (yy[i] + yy[i + 1]) / 2) / (0.11)) ** 2, 0, 1)) * 0.07
        P = np.array([[(d, y, z0), (d + 0.01, y, z0 - 0.17 - k)] for y, k in zip(a, b)])
        misc.grid(P, m, hint=(1, 0, 0))
        misc.grid(P - [0.012, 0, 0], m, hint=(-1, 0, 0))
    tube(misc, [(d - 0.02, y0, z0), (d - 0.02, y1, z0)], 0.02, IRON, 6)
    for y in (y0 + 0.03, y1 - 0.03):
        tube(misc, [(0.1, y, 2.75), (d - 0.03, y, z0)], 0.014, IRON, 6)
    for y in (y0, y1):
        misc.add([(0.12, y, z1), (d, y, z0), (0.12, y, z0)], [[0, 1, 2, 2]], RED, (0, 1, 0))
        misc.add([(0.12, y, z1), (d, y, z0), (0.12, y, z0)], [[0, 1, 2, 2]], RED, (0, -1, 0))
