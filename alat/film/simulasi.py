"""Simulasi kain kecil di numpy: jarak antartitik dijaga (PBD), angin, kaki, dan lantai."""

import numpy as np

TAU = 2 * np.pi


def halus(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Kain:
    """Kisi (baris, kolom). Baris 0 terjepit di badan. `jepit` 1 = ikut badan sepenuhnya."""

    # tarik ke bentuk potongan (atas, bawah) per detik, tangkapan angin, redam, kaku lipat
    SIFAT = {
        "satin": (14.0, 3.2, 2.6, 1.0, 0.30),
        "wol": (16.0, 0.9, 1.5, 1.3, 0.25),
        "syal": (6.0, 0.0, 3.0, 1.0, 0.10),
    }

    def __init__(s, V, jepit, bentuk, jenis, tutup):
        m, n = bentuk
        s.m, s.n, s.tutup = m, n, tutup
        X = np.asarray(V, "f4").reshape(m, n, 3)
        s.w = np.clip(1 - np.asarray(jepit, "f4").reshape(m, n), 0, 1)
        s.w[s.w < 0.02] = 0
        s.atas, s.bawah, s.angin, s.redam, lipat = s.SIFAT[jenis]
        t = np.linspace(0, 1, m)[:, None]
        s.tarik = (s.atas * (1 - halus(t, 0.0, 0.55)) + s.bawah).astype("f4")
        s.B = []

        def ikat(i, j, di, dj, k):
            a = X[i][:, j]
            b = X[(i + di)][:, (j + dj) % n]
            L = np.linalg.norm(a - b, axis=2)
            wa, wb = s.w[i][:, j], s.w[i + di][:, (j + dj) % n]
            q = wa + wb
            ok = q > 0
            f = np.where(ok, k / np.where(ok, q, 1), 0)
            s.B.append((np.ix_(i, j), np.ix_(i + di, (j + dj) % n), L, f * wa, f * wb))

        I, J = np.arange(m), np.arange(n)
        kol = lambda dj: J if tutup else J[: n - dj]
        for r in (0, 1):  # tegak
            ikat(I[r : m - 1 : 2], J, 1, 0, 1.0)
        for r in (0, 1):  # mendatar
            ikat(I, kol(1)[r::2], 0, 1, 0.9)
        for r in (0, 1):  # serong
            ikat(I[r : m - 1 : 2], kol(1), 1, 1, 0.35)
        for r in (0, 1):
            i = I[r : m - 1 : 2]
            j = kol(1)
            a, b = np.ix_(i + 1, j), np.ix_(i, (j + 1) % n)
            L = np.linalg.norm(X[a] - X[b], axis=2)
            q = s.w[a] + s.w[b]
            f = np.where(q > 0, 0.35 / np.where(q > 0, q, 1), 0)
            s.B.append((a, b, L, f * s.w[a], f * s.w[b]))
        for r in (0, 2):  # lipat
            i = I[: m - 2][(I[: m - 2] % 4) // 2 == r // 2]
            ikat(i, J, 2, 0, lipat)
            j = kol(2)
            ikat(I, j[(j % 4) // 2 == r // 2], 0, 2, lipat)
        # panjang terjauh dari jepitan
        s.akar = np.maximum((s.w == 0).sum(0) - 1, 0)
        G = np.cumsum(np.concatenate([np.zeros((1, n)), np.linalg.norm(np.diff(X, axis=0), axis=2)]), 0)
        s.jauh = (G - G[s.akar, J][None]).astype("f4") * 1.012
        s.x = None

    def normal(s, x):
        r = lambda a, k, ax: np.roll(a, k, ax)
        dj = r(x, -1, 1) - r(x, 1, 1)
        if not s.tutup:
            dj[:, 0], dj[:, -1] = x[:, 1] - x[:, 0], x[:, -1] - x[:, -2]
        di = np.empty_like(x)
        di[1:-1] = x[2:] - x[:-2]
        di[0], di[-1] = x[1] - x[0], x[-1] - x[-2]
        q = np.cross(di, dj)
        return q / np.maximum(np.linalg.norm(q, axis=2), 1e-9)[..., None]

    def langkah(s, T0, T1, kaki0, kaki1, angin, t, sub=10, dalam=None, celah=0.008, fps=24):
        """Maju satu frame. T0, T1: bentuk ikut badan di awal dan akhir frame."""
        dt = 1 / fps / sub
        if s.x is None:
            s.x, s.v = T0.copy(), np.zeros_like(T0)
        for k in range(sub):
            a = (k + 1) / sub
            T = T0 + (T1 - T0) * a
            tt = t + a / fps
            n = s.normal(s.x)
            # angin bergelombang di sepanjang ruang
            x = s.x
            g = 1 + 0.45 * np.sin(0.9 * tt) + 0.3 * np.sin(2.1 * tt + 1.3)
            u = angin[None, None] * g - s.v
            u = u + 0.9 * np.stack(
                [
                    np.sin(3.1 * x[..., 0] + 2.3 * x[..., 2] - 4.0 * tt),
                    np.sin(2.7 * x[..., 1] + 3.4 * x[..., 2] - 3.3 * tt + 1),
                    0.4 * np.sin(4.1 * x[..., 0] + 2.0 * x[..., 1] - 5.2 * tt),
                ],
                -1,
            )
            f = n * (u * n).sum(2)[..., None] * s.angin + u * 0.12 * s.angin
            f[..., 2] -= 9.8
            s.v = (s.v + f * dt) * np.exp(-s.redam * dt)
            y = x + s.v * dt
            y += (T - y) * (1 - np.exp(-s.tarik * dt))[..., None]
            y = np.where((s.w == 0)[..., None], T, y + (T - y) * (1 - s.w)[..., None] * 0.5).astype("f4")
            for a_, b_, L, fa, fb in s.B:
                d = y[b_] - y[a_]
                l = np.sqrt((d * d).sum(2)) + 1e-9
                c = d * ((l - L) / l)[..., None]
                y[a_] += c * fa[..., None]
                y[b_] -= c * fb[..., None]
            # tidak boleh lebih panjang dari kainnya
            p = y[s.akar, np.arange(s.n)][None]
            d = y - p
            l = np.sqrt((d * d).sum(2)) + 1e-9
            q = np.where((l > s.jauh) & (s.w > 0), s.jauh / l, 1)
            y = p + d * q[..., None]
            # kaki
            for (p0, q0, r0, r1), (p1, q1, _, _) in zip(kaki0, kaki1):
                p, q = p0 + (p1 - p0) * a, q0 + (q1 - q0) * a
                e = q - p
                h = np.clip(((y - p) @ e) / (e @ e), 0, 1)
                d = y - (p + h[..., None] * e)
                l = np.sqrt((d * d).sum(2)) + 1e-9
                r = r0 + (r1 - r0) * h
                m = (l < r) & (s.w > 0)
                if m.any():  # di tepi didorong lembut, di dalam didorong penuh
                    u = np.clip((r - l) / (0.35 * r), 0, 1)
                    y[m] += (d / l[..., None] * ((r - l) * (0.05 + 0.95 * u * u))[..., None])[m]
            if dalam is not None:  # rok luar selalu di luar rok dalam
                nd = dalam.normal(dalam.x)
                h = ((y - dalam.x) * nd).sum(2)
                y += nd * (np.maximum(celah - h, 0) * (s.w > 0))[..., None]
            lt = y[..., 2] < 0.012
            y[..., 2] = np.maximum(y[..., 2], 0.012)
            s.v = (y - x) / dt
            s.v[lt] *= (0.90, 0.90, 0)
            sp = np.sqrt((s.v**2).sum(2))
            s.v *= np.minimum(1, 6 / np.maximum(sp, 1e-6))[..., None]
            s.x = y.astype("f4")
        return s.x
