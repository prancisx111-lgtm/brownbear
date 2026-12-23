"""Awan, kabut, warna, garis hitam, dan judul di atas hasil Blender. argumen: <lebar> <frame,frame,...>"""

import math
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import cv2
import kamera as K
import numpy as np
from jalur import KERJA
from PIL import Image, ImageDraw, ImageFont

LEBAR = int(sys.argv[1])
FRAME = [int(x) for x in sys.argv[2].split(",")]
OUT = KERJA + "film/"
LANGIT = cv2.GaussianBlur(np.load(KERJA + "langit.npy"), (0, 0), 6) * 0.62
EL = math.radians(4)
MATAHARI = np.array([*(K.MAJU * math.cos(EL)), math.sin(EL)])
halus = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ---------- derau 3D yang bisa disambung ----------
N = 128


def derau(pangkat, benih, kmin):
    k = np.fft.fftfreq(N) * N
    kk = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + np.fft.rfftfreq(N)[None, None] ** 2 * N * N)
    s = np.where((kk >= kmin) & (kk < 40), np.maximum(kk, 1) ** pangkat, 0)
    x = np.fft.irfftn(
        np.fft.rfftn(np.random.default_rng(benih).normal(size=(N, N, N))) * s, s=(N, N, N), axes=(0, 1, 2)
    )
    x = (x / x.std()).astype("f4")
    p = np.pad(x, ((0, 0), (0, 1), (0, 1)), "wrap")
    return p.reshape(N * (N + 1), N + 1)


BESAR, RINCI = derau(-2.6, 1, 2), derau(-2.0, 2, 3)


def ambil(T, x, y, z, skala):
    """Contoh trilinear: dua irisan dari atlas, dicampur."""
    x, y, z = (np.mod(q * (N / skala), N).astype("f4") for q in (x, y, z))
    k = np.floor(z)
    f = z - k
    k0, k1 = np.mod(k, N), np.mod(k + 1, N)
    g = lambda k: cv2.remap(T, x, (y + k * (N + 1)).astype("f4"), cv2.INTER_LINEAR)
    return g(k0) * (1 - f) + g(k1) * f


# ---------- awan ----------
def padat(P, t, jauh, murah=False):
    x, y, z = P[..., 0] + t * 3, P[..., 1], P[..., 2]
    b = ambil(BESAR, x, y, z * 1.6, 620)
    puncak = 112 + 15 * b
    if not murah:
        puncak = puncak + 8 * ambil(RINCI, x, y, z, 150) + 2.5 * ambil(RINCI, y, z, x, 41)
    r = np.clip((puncak - z) / 13, 0, 1) * np.clip((z - 86) / 16, 0, 1)
    if jauh < 1:  # setelah kamera tembus, lapisan awan yang jauh menghilang
        r = r * np.maximum(jauh, 1 - halus(P[..., :2] @ K.MAJU, 120, 420))
    return r


def awan(p, D, jarak, t, acak):
    """Cahaya dan tembus pandang lapisan awan sepanjang tiap sinar."""
    jauh = float(1 - halus(t, 3.2, 5.0))
    dz = np.where(np.abs(D[..., 2]) < 1e-4, 1e-4, D[..., 2])
    ta, tb = (86 - p[2]) / dz, (168 - p[2]) / dz
    t0 = np.maximum(np.minimum(ta, tb), 0)
    t1 = np.minimum(np.minimum(np.maximum(ta, tb), jarak), 5200)
    L, T = np.zeros(D.shape, "f4"), np.ones(D.shape[:2], "f4")
    if t > 12 or not (t1 > t0).any():
        return L, T
    n = 60
    mu = D @ MATAHARI
    fase = 0.35 + 1.5 * np.clip(mu, 0, 1) ** 6 + 2.2 * np.clip(mu, 0, 1) ** 60
    terang, redup = np.array([2.3, 1.05, 0.55], "f4"), np.array([0.2, 0.17, 0.27], "f4")
    lebar = np.maximum(t1 - t0, 0)
    u0 = 0.0
    for i in range(n):
        u1 = ((i + 1) / n) ** 2.0
        s = t0 + lebar * (u0 + (u1 - u0) * acak)
        ds = lebar * (u1 - u0)
        u0 = u1
        P = p + D * s[..., None]
        r = padat(P, t, jauh)
        if r.max() <= 0:
            continue
        gelap = padat(P + MATAHARI * 14, t, jauh, True) * 14 + padat(P + MATAHARI * 42, t, jauh, True) * 30
        atas = np.clip((P[..., 2] - 86) / 50, 0, 1)
        a = 1 - np.exp(-r * ds * 0.055)
        w = (np.exp(-gelap * 0.05) * fase)[..., None] * terang + (0.45 + 0.75 * atas)[..., None] * redup
        # awan jauh larut ke warna cakrawala
        h = np.exp(-s / 3200)[..., None]
        L += (T * a)[..., None] * (w * h + CAKRAWALA * (1 - h))
        T *= 1 - a
    return L, T


# ---------- nada film (AgX ringkas): sorotan memutar ke putih, bukan ke kuning neon ----------
MASUK = np.array(
    [[0.842479, 0.0784336, 0.0792237], [0.0423303, 0.878469, 0.0791661], [0.0423757, 0.0784336, 0.879142]], "f4"
)
KELUAR = np.linalg.inv(MASUK)


def nada(W):
    x = np.clip((np.log2(np.maximum(W @ MASUK.T, 1e-9)) + 12.47393) / 16.5, 0, 1)
    x2 = x * x
    x4 = x2 * x2
    x = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
    # lebih pekat dan kontras
    g = (x @ np.array([0.2126, 0.7152, 0.0722], "f4"))[..., None]
    x = np.clip(g + (x - g) * 1.38, 0, 1) ** 1.28
    return np.clip(x @ KELUAR.T, 0, 1)


# ---------- judul ----------
def judul(w, h):
    im = Image.new("L", (w, h))
    g = ImageDraw.Draw(im)
    besar, kecil = (ImageFont.truetype(KERJA + "Italiana-Regular.ttf", round(h * q)) for q in (0.2, 0.075))

    def tulis(s, f, y, jarak):
        x = (w - sum(f.getlength(c) + jarak for c in s) + jarak) / 2
        for c in s:
            g.text((x, y), c, 255, f)
            x += f.getlength(c) + jarak

    tulis("BROWNBEAR", besar, h * 0.085, h * 0.05)
    tulis("GODFATHER", kecil, h * 0.318, h * 0.06)
    for k in (-1, 1):
        g.line([(w / 2 + k * h * 0.5, h * 0.362), (w / 2 + k * h * 0.8, h * 0.362)], 255, max(1, h // 300))
    return np.asarray(im, "f4")[..., None] / 255


p_, d_, at_, fov_ = K.jalur()
J = None
for f in FRAME:
    t = f / K.FPS
    q = np.load(OUT + f"m_{f:04d}.npz")
    W, Z = q["w"].astype("f4"), np.minimum(q["z"], 1e6)
    h0, w0 = Z.shape
    ka = np.cross(d_[f], at_[f])
    tx = math.tan(fov_[f] / 2)

    def sinar(w, h):
        x, y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h * 2)
        D = d_[f] + ka * (x * tx)[..., None] + at_[f] * (y * tx * h / w)[..., None]
        m = np.linalg.norm(D, axis=-1)
        return (D / m[..., None]).astype("f4"), m.astype("f4")

    D, m = sinar(w0, h0)
    jarak = Z * m
    az = np.degrees(np.arctan2(D[..., 0], D[..., 1]))
    kolom = np.clip((az + 180) / 360 * LANGIT.shape[1], 0, LANGIT.shape[1] - 1).astype("i4")
    CAK = LANGIT[int((0.5 - 2.5 / 180) * LANGIT.shape[0]), kolom] * np.array([0.62, 0.47, 0.46], "f4")
    # kabut tipis yang menebal di permukaan laut
    H, z0 = 26.0, p_[f, 2] + 33
    dz = np.where(np.abs(D[..., 2]) < 1e-5, 1e-5, D[..., 2])
    s = np.minimum(jarak, 30000)
    tebal = np.exp(-z0 / H) * H * (1 - np.exp(-np.clip(s * dz / H, -50, 50))) / dz
    kabut = 1 - np.exp(-(tebal * 0.0011 + s * 0.00016))
    kabut = np.where(jarak > 5e5, kabut * 0.35, kabut)[..., None]
    W = W * (1 - kabut) + CAK * kabut
    if t < 12:
        w1, h1 = w0 // 2, h0 // 2
        D1, _ = sinar(w1, h1)
        CAKRAWALA = cv2.resize(CAK, (w1, h1), interpolation=cv2.INTER_AREA)
        acak = np.random.default_rng(f).uniform(0, 1, (h1, w1)).astype("f4")
        L, T = awan(p_[f].astype("f4"), D1, cv2.resize(jarak, (w1, h1), interpolation=cv2.INTER_AREA), t, acak)
        L, T = (cv2.resize(cv2.GaussianBlur(q, (0, 0), 0.8), (w0, h0), interpolation=cv2.INTER_CUBIC) for q in (L, T))
        W = W * np.clip(T, 0, 1)[..., None] + np.maximum(L, 0)

    # ---------- warna ----------
    W = np.nan_to_num(W, nan=0, posinf=50)
    W = cv2.resize(W, (LEBAR, round(LEBAR / 2.39 / 2) * 2), interpolation=cv2.INTER_CUBIC).clip(0, 60)
    h, w = W.shape[:2]
    W *= np.interp(t, [0, 4, 8, 12, 16, 19], [0.62, 0.6, 0.42, 0.34, 0.17, 0.125])
    W *= np.array([1.06, 0.86, 0.9], "f4")
    sinari = np.maximum(W - 0.8, 0)
    for sg, k in ((0.004, 0.14), (0.016, 0.07), (0.06, 0.04)):
        W += cv2.GaussianBlur(sinari, (0, 0), sg * w) * k
    W = nada(W)
    g = W.mean(-1, keepdims=True)
    W = W + (1 - g) ** 2 * np.array([-0.012, 0.004, 0.022]) + g**2 * np.array([0.018, 0.002, -0.025])
    y, x = np.mgrid[0:h, 0:w]
    W *= (1 - 0.34 * (((x / w - 0.5) * 1.9) ** 2 + ((y / h - 0.5) * 1.5) ** 2) ** 1.3)[..., None]
    a = float(halus(t, 18.6, 20.0))
    if a > 0:
        J = judul(w, h) if J is None else J
        W = W * (1 - J * a) + np.array([1, 0.97, 0.91]) * J * a
        redup = cv2.GaussianBlur(J, (0, 0), 0.012 * w)[..., None]
        W = np.where(J > 0.02, W, W * (1 - 0.4 * redup * a))
    W += np.random.default_rng(f + 9).normal(0, 0.006, (h, w, 1))
    W *= float(halus(t, 0, 1.0))
    # garis hitam atas dan bawah, bingkai 16:9; di awal membuka dari tengah
    tinggi = round(LEBAR * 9 / 16 / 2) * 2
    buka = round(h / 2 * float(halus(t, 0.1, 1.5)))
    hasil = np.zeros((tinggi, w, 3), "u1")
    o = (tinggi - h) // 2
    hasil[o : o + h] = (W.clip(0, 1) * 255 + 0.5).astype("u1")
    hasil[: tinggi // 2 - buka] = 0
    hasil[tinggi // 2 + buka :] = 0
    Image.fromarray(hasil).save(OUT + f"f_{f:04d}.png")
