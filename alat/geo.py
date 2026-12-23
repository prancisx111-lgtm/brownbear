# Pembuat geometri dasar (numpy murni). Sumbu: X kanan, Y depan, Z atas.
import numpy as np, math

rng = np.random.default_rng(7)
T = [np.eye(4)]


class at:
    def __init__(s, p=(0, 0, 0), rz=0, sc=1, rx=0, ry=0):
        c, n = math.cos(rz), math.sin(rz)
        R = np.array([[c, -n, 0], [n, c, 0], [0, 0, 1.0]])
        c, n = math.cos(rx), math.sin(rx)
        R = R @ np.array([[1, 0, 0], [0, c, -n], [0, n, c]])
        c, n = math.cos(ry), math.sin(ry)
        R = R @ np.array([[c, 0, n], [0, 1, 0], [-n, 0, c]])
        M = np.eye(4)
        M[:3, :3] = R * sc
        M[:3, 3] = p
        s.M = M

    def __enter__(s):
        T.append(T[-1] @ s.M)

    def __exit__(s, *a):
        T.pop()


class G:
    all = {}

    def __init__(s, name):
        s.name = name
        s.V = []
        s.F = []
        s.A = []
        s.n = 0
        G.all[name] = s

    def add(s, V, F, a, hint=None, center=None):
        V = np.asarray(V, float).reshape(-1, 3)
        F = np.asarray(F, int).reshape(-1, 4)
        if hint is not None or center is not None:
            p = V[F]
            nn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) + np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 0])
            if hint is not None:
                d = (nn * np.asarray(hint, float)).sum()
            else:
                d = (nn * (p.mean(1) - np.asarray(center, float))).sum()
            if d < 0:
                F = F[:, ::-1]
        M = T[-1]
        W = V @ M[:3, :3].T + M[:3, 3]
        a = np.asarray(a, float)
        if a.ndim == 1:
            a = np.tile(a, (len(F), 1))
        s.V.append(W)
        s.F.append(F + s.n)
        s.A.append(a)
        s.n += len(V)

    def grid(s, P, a, hint=None, center=None, close=False):
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        I = np.arange(nu * nv).reshape(nu, nv)
        if close:
            I = np.vstack([I, I[:1]])
        F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
        s.add(P, F, a, hint, center)

    def tris(s):
        V = np.concatenate(s.V)
        F = np.concatenate(s.F)
        return V, F, np.concatenate(s.A)


def lin(*c):  # sRGB hex/0-255 -> linear
    c = np.array(c, float) / 255
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def mat(rgb, rough=0.6, metal=0.0):
    return (*rgb, rough, metal)


def box(g, a, b, m, ch=0, sub=0, skip=""):
    a = np.minimum(a, b).astype(float)
    b = np.maximum(np.asarray(a), b).astype(float)
    c = (a + b) / 2
    ax = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
    for i, j, k in ax:
        for sg, e in ((-1, a), (1, b)):
            tag = "-+"[sg > 0] + "xyz"[i]
            if tag in skip:
                continue
            u = np.linspace(a[j] + ch, b[j] - ch, 2 if not sub else max(2, int(math.ceil((b[j] - a[j]) / sub)) + 1))
            v = np.linspace(a[k] + ch, b[k] - ch, 2 if not sub else max(2, int(math.ceil((b[k] - a[k]) / sub)) + 1))
            P = np.zeros((len(u), len(v), 3))
            P[..., i] = e[i]
            P[..., j] = u[:, None]
            P[..., k] = v[None, :]
            h = [0, 0, 0]
            h[i] = sg
            g.grid(P, m, hint=h)
    if ch:
        for i, j, k in ax:  # rusuk sejajar sumbu i
            for sj in (-1, 1):
                for sk in (-1, 1):
                    ej = b[j] if sj > 0 else a[j]
                    ek = b[k] if sk > 0 else a[k]
                    n = 2 if not sub else max(2, int(math.ceil((b[i] - a[i]) / sub)) + 1)
                    t = np.linspace(a[i] + ch, b[i] - ch, n)
                    P = np.zeros((n, 2, 3))
                    P[..., i] = t[:, None]
                    P[:, 0, j] = ej
                    P[:, 0, k] = ek - sk * ch
                    P[:, 1, j] = ej - sj * ch
                    P[:, 1, k] = ek
                    h = [0, 0, 0]
                    h[j] = sj
                    h[k] = sk
                    g.grid(P, m, hint=h)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    e = np.array([b[0] if sx > 0 else a[0], b[1] if sy > 0 else a[1], b[2] if sz > 0 else a[2]])
                    sg = np.array([sx, sy, sz])
                    p = [e - sg * ch * np.array(q) for q in ((0, 1, 1), (1, 0, 1), (1, 1, 0))]
                    g.add(p, [[0, 1, 2, 2]], m, hint=sg)


def lathe(g, prof, c, m, seg=16, phase=0, mod=None):
    p = np.asarray(prof, float)
    th = np.arange(seg) * 2 * math.pi / seg + phase
    r = p[:, 0][None, :] * np.ones((seg, 1))
    if mod is not None:
        r = r * (1 + mod[None, :] * np.cos(th * (seg // 4))[:, None])
    P = np.stack(
        [c[0] + r * np.cos(th)[:, None], c[1] + r * np.sin(th)[:, None], np.tile(c[2] + p[:, 1], (seg, 1))], -1
    )
    g.grid(P, m, close=True)


def spline(P, n, closed=False):
    P = np.asarray(P, float)
    N = len(P)
    out = []
    S = N if closed else N - 1
    for i in range(S):
        if closed:
            a, b, c, d = P[(i - 1) % N], P[i], P[(i + 1) % N], P[(i + 2) % N]
        else:
            b, c = P[i], P[i + 1]
            a = P[i - 1] if i > 0 else 2 * b - c
            d = P[i + 2] if i + 2 < N else 2 * c - b
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(
                0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t**3)
            )
    if not closed:
        out.append(P[-1])
    return np.array(out)


def tube(g, path, r, m, seg=6, closed=False, caps=True):
    p = np.asarray(path, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    u = np.cross(t[0], [0, 0, 1.0])
    u = u if np.linalg.norm(u) > 1e-3 else np.cross(t[0], [0, 1.0, 0])
    u /= np.linalg.norm(u)
    th = np.arange(seg) * 2 * math.pi / seg
    P = np.zeros((n, seg, 3))
    for i in range(n):
        u = u - t[i] * u.dot(t[i])
        u /= np.linalg.norm(u)
        w = np.cross(t[i], u)
        P[i] = p[i] + r[i] * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * w)
    I = np.arange(n * seg).reshape(n, seg)
    I = np.hstack([I, I[:, :1]])
    if closed:
        I = np.vstack([I, I[:1]])
    F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)
    a = P.reshape(-1, 3)
    q = a[F[0]]
    nn = np.cross(q[1] - q[0], q[2] - q[0])
    if nn.dot(q.mean(0) - (p[0] + p[1]) / 2) < 0:
        F = F[:, ::-1]
    g.add(a, F, m)
    if caps and not closed:
        for i, s in ((0, -1), (n - 1, 1)):
            g.add(np.vstack([P[i], p[i]]), [[k, (k + 1) % seg, seg, seg] for k in range(seg)], m, hint=t[i] * s)


def beam(g, p0, p1, up, w, h, m, sub=0):
    p0, p1, up = (np.asarray(q, float) for q in (p0, p1, up))
    d = p1 - p0
    L = np.linalg.norm(d)
    d /= L
    up = up - d * up.dot(d)
    up /= np.linalg.norm(up)
    s = np.cross(d, up)
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    n = 2 if not sub else max(2, int(L / sub) + 2)
    t = np.linspace(0, L, n)
    P = np.array([[p0 + d * q + s * a * w / 2 + up * b * h / 2 for a, b in c + c[:1]] for q in t])
    ctr = (p0 + p1) / 2
    for k in range(4):
        g.grid(P[:, k : k + 2], m, center=ctr)
    g.add(P[0, :4], [[0, 1, 2, 3]], m, hint=-d)
    g.add(P[-1, :4], [[0, 1, 2, 3]], m, hint=d)


def sweep2(g, path, prof, m, d0=0, closed=False, flip=False, sub=0):
    """path (y,z) di bidang fasad; prof (s,d): s menjauhi bukaan, d keluar dinding."""
    p = np.asarray(path, float)
    if sub:
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            k = max(1, int(math.ceil(np.linalg.norm(b - a) / sub)))
            q += [a + (b - a) * i / k for i in range(1, k + 1)]
        p = np.array(q)
    n = len(p)
    t = np.zeros_like(p)
    N = np.zeros_like(p)
    K = np.ones(n)
    seg = np.diff(p, axis=0)
    seg /= np.linalg.norm(seg, axis=1)[:, None] + 1e-12
    for i in range(n):
        a = seg[i - 1] if i > 0 else seg[0]
        b = seg[i] if i < n - 1 else seg[-1]
        na = np.array([-a[1], a[0]])
        nb = np.array([-b[1], b[0]])
        k = na + nb
        k /= np.linalg.norm(k) + 1e-12
        N[i] = k
        K[i] = 1 / max(0.35, k.dot(na))
    if flip:
        N = -N
    prof = np.asarray(prof, float)
    P = np.zeros((n, len(prof), 3))
    P[..., 0] = d0 + prof[:, 1]
    yz = p[:, None] + N[:, None] * K[:, None, None] * prof[None, :, :1]
    P[..., 1:] = yz
    I = np.arange(n * len(prof)).reshape(n, len(prof))
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    V = P.reshape(-1, 3)
    q = V[F]
    nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) + np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 0])
    if nn[:, 0].sum() < 0:
        F = F[:, ::-1]
    g.add(V, F, m)


def mould(g, prof, y0, y1, m, sub=0.45, caps=True):
    """prof (d,z) dari bawah ke atas, diekstrusi sepanjang Y"""
    p = np.asarray(prof, float)
    n = max(2, int(math.ceil(abs(y1 - y0) / sub)) + 1)
    y = np.linspace(y0, y1, n)
    P = np.zeros((n, len(p), 3))
    P[..., 0] = p[:, 0]
    P[..., 1] = y[:, None]
    P[..., 2] = p[:, 1]
    F = []
    g.grid(P, m)
    # orientasi: arah keluar
    V = g.V[-1]
    f = g.F[-1]
    o = f - (g.n - len(V))
    q = V[o]
    nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    R = T[-1][:3, :3] @ np.array([1, 0, 0.0])
    if (nn @ R).sum() < 0:
        g.F[-1] = f[:, ::-1]
    if caps:
        zc = p[:, 1]
        ctr = np.array([[0, 0, 0.0]])
        for yy, s in ((y0, -1), (y1, 1)):
            back = np.stack([np.minimum(0, p[:, 0]) * 0, np.full(len(p), yy), p[:, 1]], 1)
            front = np.stack([p[:, 0], np.full(len(p), yy), p[:, 1]], 1)
            g.grid(np.stack([back, front], 1), m, hint=(0, s * np.sign(y1 - y0), 0))
