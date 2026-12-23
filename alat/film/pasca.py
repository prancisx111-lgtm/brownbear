"""Awan, kabut, warna, garis hitam, dan judul di atas hasil Blender. argumen: <lebar> <frame,frame,...>"""

import math
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import cv2
import kamera as K
import numpy as np
import panggung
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
    jauh = 1.0
    dz = np.where(np.abs(D[..., 2]) < 1e-4, 1e-4, D[..., 2])
    ta, tb = (86 - p[2]) / dz, (168 - p[2]) / dz
    t0 = np.maximum(np.minimum(ta, tb), 0)
    t1 = np.minimum(np.minimum(np.maximum(ta, tb), jarak), 5200)
    L, T = np.zeros(D.shape, "f4"), np.ones(D.shape[:2], "f4")
    if not (t1 > t0).any():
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
    besar, kecil = (ImageFont.truetype(KERJA + "Italiana-Regular.ttf", round(h * q)) for q in (0.185, 0.070))

    def tulis(s, f, y, jarak):
        x = (w - sum(f.getlength(c) + jarak for c in s) + jarak) / 2
        for c in s:
            g.text((x, y), c, 255, f)
            x += f.getlength(c) + jarak

    tulis("BROWNBEAR", besar, h * 0.060, h * 0.05)
    tulis("GODFATHER", kecil, h * 0.282, h * 0.06)
    for k in (-1, 1):
        g.line([(w / 2 + k * h * 0.5, h * 0.323), (w / 2 + k * h * 0.8, h * 0.323)], 255, max(1, h // 300))
    return np.asarray(im, "f4")[..., None] / 255


# ---------- butir cahaya: debu emas, bara, dan bokeh ----------
def butir(W, Z, p, d, at, fov, t, q, h, w):
    """Titik cahaya melayang di sekitar kamera, tertutup benda di depannya."""
    kota = q.get("kota")
    n, L, ukur = (2600, 70.0, 0.035) if kota else (2400, 9.0, 0.0042)
    g = np.random.default_rng(77)
    r, a = g.uniform(size=(n, 3)), g.uniform(size=(n, 5))
    v = (K.KANAN * 1.3 - K.MAJU * 0.55) * (3 if kota else 0.55)
    v = np.array([*v, 0.10 if not kota else -0.3])
    x = r * L + v * t * (0.6 + 0.8 * a[:, :1])
    x += (0.25 if not kota else 1.5) * np.stack(
        [np.sin(0.8 * t + 9 * a[:, 1]), np.cos(0.7 * t + 9 * a[:, 2]), np.sin(1.1 * t + 9 * a[:, 3])], 1
    )
    c = p + d * L * 0.5
    x = (x - c + L / 2) % L - L / 2 + c  # kotak berulang yang ikut kamera
    ka = np.cross(d, at)
    e = x - p
    z = e @ d
    f = 0.5 * w / math.tan(fov / 2)
    ok = z > (0.35 if not kota else 2.5)
    e, z, a = e[ok], z[ok], a[ok]
    u, y = w / 2 + (e @ ka) / z * f, h / 2 - (e @ at) / z * f
    fk = q.get("jarak_fokus", 30.0 if kota else 5.0)
    kabur = np.abs(1 / z - 1 / fk) * f * (0.010 if not kota else 0.012)
    jr = ukur * (0.5 + a[:, 0] ** 2 * 1.4) * f / z
    R = np.sqrt(jr**2 + kabur**2 + 0.55**2)
    m = (u > -20) & (u < w + 20) & (y > -20) & (y < h + 20)
    kelip = 0.55 + 0.45 * np.sin(t * (2 + 5 * a[:, 3]) + 30 * a[:, 4])
    terang = (
        q["terang"] ** -1
        * 1.7
        * kelip
        * np.clip((jr / R) ** 2 * 3.2, 0, 1)
        * np.clip(z / (1.2 if not kota else 6), 0, 1)
        * np.clip((L * 0.95 - z) / (L * 0.3), 0, 1)
    )
    terang *= np.clip(2 - R / (0.0062 * w), 0, 1)  # yang terlalu dekat lensa jadi noda di wajah
    warna = np.array([1.0, 0.50, 0.17]) * (1 - a[:, 1:2]) + np.array([1.0, 0.72, 0.40]) * a[:, 1:2]
    O = np.zeros_like(W)
    for i in np.nonzero(m)[0]:
        rr = R[i]
        b = int(min(rr * 1.6, 26)) + 2
        x0, y0 = int(u[i]) - b, int(y[i]) - b
        x1, y1 = x0 + 2 * b + 1, y0 + 2 * b + 1
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        if xa >= xb or ya >= yb:
            continue
        yy, xx = np.ogrid[ya:yb, xa:xb]
        dd = np.sqrt((xx + 0.5 - u[i]) ** 2 + (yy + 0.5 - y[i]) ** 2) / rr
        k = np.clip((1.12 - dd) * 3.5, 0, 1) * (0.55 + 0.45 * np.minimum(dd, 1) ** 2) if rr > 2.6 else np.exp(-dd * dd)
        k = k * (Z[ya:yb, xa:xb] > z[i])
        O[ya:yb, xa:xb] += (k * terang[i])[..., None] * warna[i]
    return W + O


def sorot(W, langit, d, at, fov, h, w, kuat):
    """Berkas cahaya dari matahari yang tertutup benda di depannya."""
    z = d @ MATAHARI
    if z < 0.25:
        return W
    ka = np.cross(d, at)
    f = 0.5 * w / math.tan(fov / 2)
    sx, sy = w / 2 + (MATAHARI @ ka) / z * f, h / 2 - (MATAHARI @ at) / z * f
    k = 4
    w1, h1 = w // k, h // k
    yy, xx = np.mgrid[0:h1, 0:w1].astype("f4")
    sx, sy = np.float32(sx / k), np.float32(sy / k)
    langit = cv2.resize(langit, (w1, h1), interpolation=cv2.INTER_AREA)
    s = np.exp(-(((xx - sx) ** 2 + ((yy - sy) * 1.3) ** 2) / (0.20 * w1) ** 2)) * langit
    M = cv2.resize(np.minimum(W, 12), (w1, h1), interpolation=cv2.INTER_AREA) * s[..., None]
    n = 28
    A = np.zeros_like(M)
    for i in range(n):
        q = 1 - 0.75 * i / n
        A += (
            cv2.remap(
                M,
                (sx + (xx - sx) * q).astype("f4"),
                (sy + (yy - sy) * q).astype("f4"),
                cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
            * 0.955**i
        )
    A = cv2.GaussianBlur(A / n, (0, 0), 1.5)
    tepi = np.clip(1.5 - max(abs(sx / w1 - 0.5), abs(sy / h1 - 0.5)), 0, 1)
    return W + cv2.resize(A, (w, h), interpolation=cv2.INTER_CUBIC) * kuat * tepi


J, jl, q_ = None, None, None
KAB = {"awan": 1.0, "kota": 0.4, "ujung": 0.7}
SOROT = {"awan": 0.35, "kota": 0.16, "ujung": 0.22}
for f in FRAME:
    q, i = panggung.potong(f)
    if q is not q_:
        q_, jl = q, panggung.jalur(q)
    t, T_ = i / K.FPS, f / K.FPS
    p, d, at, fov = (x[i + 1] for x in jl)
    B = np.load(OUT + f"m_{f:04d}.npz")
    W, Z = B["w"].astype("f4"), np.minimum(B["z"], 1e6)
    h0, w0 = Z.shape
    ka, tx = np.cross(d, at), math.tan(fov / 2)

    def sinar(w, h):
        x, y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h * 2)
        D = d + ka * (x * tx)[..., None] + at * (y * tx * h / w)[..., None]
        m = np.linalg.norm(D, axis=-1)
        return (D / m[..., None]).astype("f4"), m.astype("f4")

    D, m = sinar(w0, h0)
    # J_ = bagian titik yang melihat latar (> 30 m). Di tepi benda dekat yang buram, jarak latar diambil dari tetangganya.
    dekat = not q.get("kota")
    J_ = cv2.GaussianBlur(B["j"].astype("f4"), (0, 0), (1.0 if dekat else 0.5) * w0 / 1280 + 0.2)[..., None]
    ZL = Z.astype("f4")
    inti = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(w0 * 0.006) + 1,) * 2)
    for _ in range(3):
        ZL = np.where(ZL < 30, cv2.dilate(ZL, inti), ZL)
    jarak = ZL * m
    az = np.degrees(np.arctan2(D[..., 0], D[..., 1]))
    kolom = np.clip((az + 180) / 360 * LANGIT.shape[1], 0, LANGIT.shape[1] - 1).astype("i4")
    CAK = LANGIT[int((0.5 - 2.5 / 180) * LANGIT.shape[0]), kolom] * np.array([0.62, 0.47, 0.46], "f4")
    # kabut tipis yang menebal di permukaan laut dan bergerak dibawa angin
    H, z0 = 26.0, p[2] + 33
    dz = np.where(np.abs(D[..., 2]) < 1e-5, 1e-5, D[..., 2])
    s = np.clip(jarak - 30, 0, 30000)
    tebal = np.exp(-z0 / H) * H * (1 - np.exp(-np.clip(s * dz / H, -50, 50))) / dz
    P = p + D * np.minimum(s, 260)[..., None] * 0.6
    gel = (
        1
        + 0.45 * ambil(BESAR, P[..., 0] + 5 * T_, P[..., 1] - 3 * T_, P[..., 2] * 2.5, 170)
        + 0.25 * ambil(RINCI, P[..., 0] + 6 * T_, P[..., 1], P[..., 2] * 2, 60)
    )
    kab = KAB.get(q["nama"], 3.0)
    kabut = 1 - np.exp(-(tebal * 0.0011 * np.clip(gel, 0.15, 2.4) * kab + s * 0.00016))
    kabut = np.where(jarak > 5e5, kabut * 0.35, kabut)
    kabut = (
        cv2.GaussianBlur(kabut.astype("f4"), (0, 0), w0 * (0.006 if dekat and q["nama"] != "ujung" else 0.0007))[
            ..., None
        ]
        * J_
    )
    W = W * (1 - kabut) + CAK * kabut
    if q["nama"] == "awan":
        w1, h1 = w0 // 2, h0 // 2
        D1, _ = sinar(w1, h1)
        CAKRAWALA = cv2.resize(CAK, (w1, h1), interpolation=cv2.INTER_AREA)
        acak = np.random.default_rng(f).uniform(0, 1, (h1, w1)).astype("f4")
        L, T = awan(p.astype("f4"), D1, cv2.resize(jarak, (w1, h1), interpolation=cv2.INTER_AREA), t, acak)
        L, T = (cv2.resize(cv2.GaussianBlur(x, (0, 0), 0.8), (w0, h0), interpolation=cv2.INTER_CUBIC) for x in (L, T))
        W = W * (1 - J_ * (1 - np.clip(T, 0, 1)[..., None])) + np.maximum(L, 0) * J_
    # menembus awan: gambar pertama larut ke putih keemasan, gambar kedua muncul darinya
    tutup = (
        float(halus(t, q["lama"] - 1.3, q["lama"]))
        if q["nama"] == "awan"
        else float(1 - halus(t, 0, 1.7))
        if q["nama"] == "kota"
        else 0
    )
    if tutup > 0:
        x = ambil(BESAR, D[..., 0] * 30 + 5 * T_, D[..., 1] * 30, D[..., 2] * 45 + 9 * T_, 90) + 0.4 * ambil(
            RINCI, D[..., 0] * 40 + 9 * T_, D[..., 1] * 40, D[..., 2] * 60 + 14 * T_, 70
        )
        x = 1 + 0.22 * np.clip(cv2.GaussianBlur(x.astype("f4"), (0, 0), w0 * 0.006), -1.2, 1.2)
        k = np.clip(tutup * 1.7 - 0.7 * np.clip(x, 0, 1.6) * (1 - tutup), 0, 1)[..., None]
        W = W * (1 - k) + np.array([5.6, 3.7, 2.5], "f4") * k * x[..., None]

    # ---------- warna ----------
    W = np.nan_to_num(W, nan=0, posinf=50)
    h, w = round(LEBAR / 2.39 / 2) * 2, LEBAR
    W = cv2.resize(W, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 60)
    Zb = cv2.resize(cv2.medianBlur(Z.astype("f4"), 5), (w, h), interpolation=cv2.INTER_NEAREST)
    latar = lambda batas: cv2.resize(
        cv2.GaussianBlur((jarak > batas).astype("f4"), (0, 0), 0.8) * J_[..., 0], (w, h), interpolation=cv2.INTER_LINEAR
    )
    W = sorot(W, latar(3000), d, at, fov, h, w, SOROT.get(q["nama"], 0))
    W = butir(W, Zb, p, d, at, fov, T_, q, h, w)
    if q["nama"] == "ujung":  # langit dan laut jauh diredam, seperti filter bergradasi di lensa
        W *= (1 - 0.45 * latar(300))[..., None]
    W *= q["terang"]
    W *= (
        np.array([1.04, 0.88, 0.94], "f4")
        if q.get("kota") or q["nama"] == "ujung"
        else np.array([1.07, 0.90, 0.84], "f4")
    )
    sinari = np.maximum(W - 0.8, 0)
    for sg, k in ((0.004, 0.14), (0.016, 0.07), (0.06, 0.04)):
        W += cv2.GaussianBlur(sinari, (0, 0), sg * w) * k
    W = nada(W)
    W = np.clip((W - 0.055) / 0.945, 0, 1)
    W = W * (1 - 0.35) + (W * W * (3 - 2 * W)) * 0.35  # kontras film
    g = W.mean(-1, keepdims=True)
    W = W + (1 - g) ** 2 * np.array([-0.012, 0.004, 0.022]) + g**2 * np.array([0.018, 0.002, -0.025])
    y, x = np.mgrid[0:h, 0:w]
    W *= (1 - 0.34 * (((x / w - 0.5) * 1.9) ** 2 + ((y / h - 0.5) * 1.5) ** 2) ** 1.3)[..., None]
    a = float(halus(t, *q["judul"])) if "judul" in q else 0
    if a > 0:
        J = judul(w, h) if J is None else J
        redup = cv2.GaussianBlur(J, (0, 0), 0.02 * w)[..., None]
        W = W * (1 - 0.5 * np.clip(redup * 1.6, 0, 1) * a)
        W = W * (1 - J * a) + np.array([1, 0.97, 0.91]) * J * a
    W += np.random.default_rng(f + 9).normal(0, 0.006, (h, w, 1))
    W *= float(halus(T_, 0, 1.0))
    # potongan dekat masuk dan keluar lewat gelap sekejap
    if not q.get("kota"):
        W *= float(halus(t, -0.04, 0.22))
    if q["nama"] not in ("awan", "ujung"):
        W *= float(1 - halus(t, q["lama"] - 0.20, q["lama"] + 0.02))
    # garis hitam atas dan bawah, bingkai 16:9; di awal membuka dari tengah
    tinggi = round(LEBAR * 9 / 16 / 2) * 2
    buka = round(h / 2 * float(halus(T_, 0.1, 1.5)))
    hasil = np.zeros((tinggi, w, 3), "u1")
    o = (tinggi - h) // 2
    hasil[o : o + h] = (W.clip(0, 1) * 255 + 0.5).astype("u1")
    hasil[: tinggi // 2 - buka] = 0
    hasil[tinggi // 2 + buka :] = 0
    Image.fromarray(hasil).save(OUT + f"f_{f:04d}.png")
