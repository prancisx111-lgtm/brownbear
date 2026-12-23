"""Jalur kamera film pembuka. a = maju ke arah matahari dan laut, b = ke kanan, z = tinggi."""

import math

import numpy as np

FPS, DETIK = 24, 22
JUMLAH = FPS * DETIK
AZ = math.radians(28)
MAJU, KANAN = np.array([math.sin(AZ), math.cos(AZ)]), np.array([math.cos(AZ), -math.sin(AZ)])
DEK = -30.8  # tinggi lantai dermaga
POS = (526.0, -40.0)  # tempat empat tokoh berdiri


def dunia(a, b, z):
    a, b, z = np.broadcast_arrays(np.asarray(a, float), b, z)
    return np.stack([a * MAJU[0] + b * KANAN[0], a * MAJU[1] + b * KANAN[1], z], -1)


# detik, posisi kamera (a, b, z), titik pandang (a, b, z), sudut lensa
KUNCI = [
    (0.0, (-300, 110, 196), (400, 40, 150), 60),
    (3.0, (-100, 78, 150), (260, 6, 52), 62),
    (5.2, (52, 42, 88), (270, -20, 0), 64),
    (7.2, (148, 6, 48), (330, -10, -8), 66),
    (8.9, (222, -14, 25), (400, 20, -14), 66),
    (10.6, (300, 8, 11), (460, -25, -18), 64),
    (12.4, (388, -18, 6), (525, -48, -31), 60),
    (14.2, (458, -60, -14), (528, -42, -30.5), 54),
    (15.9, (497, -55, -28.0), (527, -40.5, -29.5), 48),
    (17.6, (512.5, -47.2, -29.2), (527, -39.9, -29.3), 45),
    (19.4, (516.2, -42.2, -29.45), (530, -39.8, -28.75), 43),
    (22.0, (517.0, -40.6, -29.5), (531, -39.9, -28.6), 42),
]


def _mulus(x, Y, q):
    """Lengkung kubik lewat semua kunci (C2), ujung akhir melambat sampai hampir berhenti."""
    n = len(x)
    h = np.diff(x)
    A, r = np.zeros((n, n)), np.zeros((n, Y.shape[1]))
    A[0, 0] = 1
    for i in range(1, n - 1):
        A[i, i - 1 : i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((Y[i + 1] - Y[i]) / h[i] - (Y[i] - Y[i - 1]) / h[i - 1])
    A[-1, -2:] = h[-1], 2 * h[-1]
    r[-1] = 6 * (0.15 * (Y[-1] - Y[-2]) / h[-1] - (Y[-1] - Y[-2]) / h[-1])
    M = np.linalg.solve(A, r)
    i = np.clip(np.searchsorted(x, q, "right") - 1, 0, n - 2)
    a, b = (x[i + 1] - q)[:, None], (q - x[i])[:, None]
    H = h[i][:, None]
    return (
        (M[i] * a**3 + M[i + 1] * b**3) / (6 * H)
        + (Y[i] / H - M[i] * H / 6) * a
        + (Y[i + 1] / H - M[i + 1] * H / 6) * b
    )


def jalur():
    """Posisi, arah depan, arah atas, dan sudut lensa mendatar (radian) tiap frame."""
    x = np.array([k[0] for k in KUNCI])
    Y = np.array([[*dunia(*k[1]), *dunia(*k[2]), k[3]] for k in KUNCI])
    q = np.arange(JUMLAH) / FPS
    S = _mulus(x, Y, q)
    p, d = S[:, :3], S[:, 3:6] - S[:, :3]
    d /= np.linalg.norm(d, axis=1)[:, None]
    # miring saat berbelok, seperti burung
    v = np.gradient(p, 1 / FPS, axis=0)
    w = np.gradient(v, 1 / FPS, axis=0)
    ka = np.cross(d, [0, 0, 1.0])
    ka /= np.linalg.norm(ka, axis=1)[:, None]
    m = np.clip((w * ka).sum(1) / 9.8 * 0.27, -0.21, 0.21)
    g = np.exp(-(np.linspace(-2.5, 2.5, 41) ** 2) / 2)
    m = np.convolve(np.pad(m, 20, "edge"), g / g.sum(), "valid")
    at = np.cross(ka, d)
    at = at * np.cos(m)[:, None] + ka * np.sin(m)[:, None]
    return p, d, at, np.radians(S[:, 6])
