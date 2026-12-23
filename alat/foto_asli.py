"""Foto asli (CC0 / domain publik, Wikimedia Commons dan ambientCG) -> tekstur kelopak, mawar, bir, dan label.

Terpisah dari hitung cahaya: selesai dalam hitungan detik. Pakai: python3 alat/foto_asli.py
"""

import io
import os
import time
import urllib.request
import zipfile

import cv2
import numpy as np
from jalur import AKAR, KERJA

D = KERJA + "foto/"
O = os.environ.get("KELUAR", AKAR + "/public/tempat/hiasan") + "/"
F = "https://commons.wikimedia.org/wiki/Special:FilePath/"
FOTO = {
    "busa": "Beer_in_glass_close_up.jpg",
    "atas": "Espuma_847.jpg",
    "gelas": "A_pint_of_Extra_Bitter.jpg",
    "k1": "2014-365-230_Tears_of_Roses_(14779872758).jpg",
    "k2": "2016-366-266_Petals_Down_(29833734016).jpg",
    "k3": "2015-365-101_Fallen_Cloak_(16910466977).jpg",
    "k4": "2015-365-150_Darkness_Approacheth_(17670072514).jpg",
    "m1": "Blooming_Rose.jpg",
    "m2": "White_Blanket_(Unsplash).jpg",
    "poster": "BIERES_DE_LA_MEUSE_BRASSERIES_A_SEVRES_S_%26_O._%26_BAR-LE-DUC._AFF1393.jpg",
}
LEBAR = {"busa": 0, "atas": 0}


def ambil(n):
    p = D + n + ".jpg"
    if not os.path.exists(p):
        os.makedirs(D, exist_ok=True)
        q = urllib.request.Request(
            F + FOTO[n] + ("" if n in LEBAR else "?width=1280"), headers={"User-Agent": "brownbear-game/0.1"}
        )
        b = urllib.request.urlopen(q, timeout=90).read()
        open(p, "wb").write(b)
        time.sleep(1)
    return cv2.imread(p)


def simpan(n, im, mutu=86):
    os.makedirs(O, exist_ok=True)
    cv2.imwrite(O + n + ".webp", im, [cv2.IMWRITE_WEBP_QUALITY, mutu])
    print(n, im.shape, os.path.getsize(O + n + ".webp") // 1024, "KB")


def potong(im, kotak, inti, putar, sisi, rapat=0.94):
    """Potong benda dari foto: kotak luar, elips yang pasti benda, lalu diputar supaya pangkal di bawah."""
    m = np.full(im.shape[:2], cv2.GC_BGD, np.uint8)
    x0, y0, x1, y1 = kotak
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(int)
    m[y0:y1, x0:x1] = np.where(lab[y0:y1, x0:x1, 1] > 150, cv2.GC_PR_FGD, cv2.GC_PR_BGD)
    for (cx, cy), (rx, ry), a in inti:
        cv2.ellipse(m, (cx, cy), (rx, ry), a, 0, 360, cv2.GC_FGD, -1)
    cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    a = ((m == 1) | (m == 3)).astype(np.uint8)
    _, l, s, _ = cv2.connectedComponentsWithStats(a)
    a = (l == 1 + s[1:, 4].argmax()).astype(np.uint8)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    k, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    a = cv2.drawContours(np.zeros_like(a), k, -1, 255, -1)
    a = cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3), np.uint8)), (0, 0), 1.6)
    # warna benda dilebarkan keluar tepi supaya tidak ada garis gelap
    dalam = (a > 200).astype(np.uint8)
    isi = im.copy()
    _, ix = cv2.distanceTransformWithLabels(1 - dalam, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(dalam)
    tabel = np.zeros((ix.max() + 1, 2), int)
    tabel[ix[ys, xs]] = np.stack([ys, xs], 1)
    q = tabel[ix]
    isi = im[q[..., 0], q[..., 1]]
    h, w = a.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), putar, 1)
    c = np.abs(M[:, :2]) @ [w, h]
    M[:, 2] += c / 2 - [w / 2, h / 2]
    z = tuple(int(v) for v in c)
    a = cv2.warpAffine(a, M, z)
    isi = cv2.warpAffine(isi, M, z, borderMode=cv2.BORDER_REPLICATE)
    ys, xs = np.nonzero(a > 127)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    r = max(np.ptp(xs), np.ptp(ys)) / 2 / rapat
    M = np.float32([[sisi / 2 / r, 0, sisi / 2 - cx * sisi / 2 / r], [0, sisi / 2 / r, sisi / 2 - cy * sisi / 2 / r]])
    f = cv2.INTER_AREA
    # area-average manual: kecilkan bertahap supaya tajam tanpa bergerigi
    s = max(1, int(r * 2 / sisi))
    if s > 1:
        a = cv2.resize(a, None, fx=1 / s, fy=1 / s, interpolation=f)
        isi = cv2.resize(isi, None, fx=1 / s, fy=1 / s, interpolation=f)
        M[:, :2] *= s
    a = cv2.warpAffine(a, M, (sisi, sisi), flags=cv2.INTER_CUBIC)
    isi = cv2.warpAffine(isi, M, (sisi, sisi), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return np.dstack([isi, a])


def daun(sisi):
    """Dua daun hijau dari ambientCG LeafSet024, tangkai di bawah."""
    if not os.path.exists(D + "daun_a.jpg"):
        q = urllib.request.Request(
            "https://ambientcg.com/get?file=LeafSet024_1K-JPG.zip", headers={"User-Agent": "brownbear-game/0.1"}
        )
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(q, timeout=120).read()))
        for a, b in (("Color", "daun"), ("Opacity", "daun_a")):
            open(D + b + ".jpg", "wb").write(z.read(f"LeafSet024_1K-JPG_{a}.jpg"))
    c, a = cv2.imread(D + "daun.jpg"), cv2.imread(D + "daun_a.jpg", 0)
    _, l, s, _ = cv2.connectedComponentsWithStats((a > 127).astype(np.uint8))
    u = sorted((k for k in range(1, len(s)) if s[k, 4] > 2000), key=lambda k: (s[k, 1] // 150, s[k, 0]))
    o = []
    for k in (u[0], u[4]):
        x, y, w, h = s[k, :4]
        r = int(max(w, h) / 2 / 0.94)
        cx, cy = x + w // 2, y + h // 2
        b = [max(cy - r, 0), cy + r, max(cx - r, 0), cx + r]
        q = np.dstack([c, np.where(l == k, a, 0)])[b[0] : b[1], b[2] : b[3]]
        o.append(cv2.resize(q, (sisi, sisi), interpolation=cv2.INTER_AREA))
    return o


def bunga():
    A = np.zeros((1024, 1024, 4), np.uint8)
    k1, k2, k3, k4, m1, m2 = (ambil(n) for n in ("k1", "k2", "k3", "k4", "m1", "m2"))
    P = [
        (k1, (230, 130, 650, 730), [((425, 480), (110, 170), -12)], 170),
        (k2, (220, 160, 600, 580), [((395, 370), (110, 130), -25)], -38),
        (k2, (730, 160, 1110, 600), [((905, 380), (100, 140), 15)], 15),
        (k4, (530, 90, 1090, 780), [((800, 400), (150, 210), 0)], 185),
        (k3, (740, 330, 1210, 660), [((960, 500), (150, 60), 38)], 118),
        (k3, (490, 330, 770, 830), [((640, 600), (75, 150), 8)], 172),
    ]
    for i, (im, k, inti, r) in enumerate(P):
        A[(i // 4) * 256 : (i // 4) * 256 + 256, (i % 4) * 256 : (i % 4) * 256 + 256] = potong(im, k, inti, r, 256)
    A[256:512, 512:768], A[256:512, 768:] = daun(256)
    A[512:, :512] = potong(m1, (300, 50, 1110, 900), [((690, 520), (230, 230), 0)], 0, 512, 0.98)
    A[512:, 512:] = potong(m2, (170, 10, 1110, 890), [((640, 460), (330, 320), 0)], 0, 512, 0.98)
    simpan("bunga", A, 88)


def rata(im, s):
    """Hilangkan cahaya foto: bagi dengan versi buramnya, supaya terang-gelap datang dari game."""
    f = im.astype(np.float32) + 1
    b = cv2.GaussianBlur(f, (0, 0), s)
    return f / b


def bir():
    b = ambil("busa")
    # busa dari samping: tepi atas sampai garis temu dengan bir, dibuat menyambung ke kiri-kanan
    x = np.arange(0, 1010)
    atas = np.interp(x, [0, 200, 500, 900, 1010], [378, 388, 372, 376, 372])
    bawah = np.interp(x, [0, 250, 700, 1010], [690, 708, 716, 706])
    t = np.linspace(-0.02, 1.03, 256)[:, None]
    mx = np.tile(x.astype(np.float32), (256, 1))
    s = cv2.remap(b, mx, (atas + (bawah - atas) * t).astype(np.float32), cv2.INTER_CUBIC)
    n = rata(s, 60)
    n[:, :] = n / n.mean((0, 1)) * 0.72
    warna = cv2.GaussianBlur(s, (0, 0), 6).astype(np.float32) / 255  # garis bawah tetap kuning tua
    k = np.clip((t - 0.86) / 0.1, 0, 1)[..., None]
    s = n * (1 - k) + (n * 1.1 * warna / warna[200:, :].mean((0, 1)) * [0.10, 0.36, 0.74]) * k
    w, L = 850, 160
    f = np.linspace(0, 1, L)[None, :, None]
    s[:, :L] = s[:, :L] * f + s[:, w : w + L] * (1 - f)
    s = np.clip(s[:, :w] * 255, 0, 255).astype(np.uint8)
    simpan("busa", cv2.resize(s, (512, 256), interpolation=cv2.INTER_AREA), 84)

    # permukaan bir dari atas: foto seperempat lingkaran dibuka lalu ditutup jadi lingkaran penuh
    a = ambil("atas")
    P = np.array([(0, 190), (500, 20), (880, 95), (1100, 250), (1280, 500), (1360, 717)], float)
    A = np.hstack([2 * P, np.ones((len(P), 1))])
    c = np.linalg.lstsq(A, (P**2).sum(1), rcond=None)[0]
    R = np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2) - 6
    S = 512
    y, x = (np.mgrid[:S, :S] + 0.5) / S * 2 - 1
    r, q = np.hypot(x, y), np.degrees(np.arctan2(y, x)) % 360

    def baca(q):
        g = np.radians(q)
        X, Y = c[0] + R * r * np.cos(g), c[1] - R * r * np.sin(g)
        im = cv2.remap(a, X.astype("f4"), Y.astype("f4"), cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        return im.astype(np.float32), np.clip((a.shape[0] - 12 - Y) / 70, 0, 1)

    # empat potong 90 derajat bercermin; tepi busa digoyang sedikit supaya tidak terlihat berulang
    z = np.abs((q % 180) - 90) / 90 * 84 + 39
    r = np.minimum(r, 0.985)
    r = r * (1 + 0.05 * np.sin(np.radians(q) * 3 + 1) * (1 - r))
    im, k = baca(z)
    k = k * np.clip((r - 0.36) / 0.12, 0, 1)
    dasar = np.array([4, 92, 168], np.float32)
    simpan("permukaan", np.clip(im * k[..., None] + dasar * (1 - k[..., None]), 0, 255).astype(np.uint8), 84)

    # embun di kaca: bintik terang dari foto gelas asli
    g = cv2.cvtColor(ambil("gelas"), cv2.COLOR_BGR2GRAY).astype(np.float32)
    s = g.shape[1] / 1181
    x0, x1, y0, y1 = (int(v * s) for v in (470, 800, 500, 1010))
    g = g[y0:y1, x0:x1]
    g = g - cv2.GaussianBlur(g, (0, 0), 14 * s)
    g = np.clip((g - 7) * 5.5, 0, 255)
    L = int(g.shape[1] * 0.18)
    f = np.linspace(0, 1, L)[None]
    g[:, :L] = np.maximum(g[:, :L] * f, g[:, -L:] * (1 - f))
    g = g[:, :-L]
    simpan("embun", cv2.resize(g.astype(np.uint8), (256, 512), interpolation=cv2.INTER_AREA), 80)


def label():
    p = ambil("poster")
    h, w = p.shape[:2]
    p = p[int(h * 0.012) : int(h * 0.988), int(w * 0.02) : int(w * 0.98)]
    A = np.full((768, 1024, 3), (178, 212, 226), np.uint8)
    A[14:754, 14:498] = cv2.resize(p, (484, 740), interpolation=cv2.INTER_AREA)
    cv2.rectangle(A, (7, 7), (504, 760), (52, 118, 160), 3)
    # tatakan gelas: potongan bulat dari poster yang sama
    h, w = p.shape[:2]
    q = p[int(h * 0.30) : int(h * 0.30) + int(w * 0.62), int(w * 0.36) : int(w * 0.98)]
    q = cv2.resize(q, (512, 512), interpolation=cv2.INTER_AREA)
    y, x = np.mgrid[:512, :512] - 255.5
    r = np.hypot(x, y)[..., None]
    q = np.where(r < 205, q, np.where(r < 217, np.array([34, 40, 150]), np.array([186, 214, 226])))
    A[:512, 512:] = q
    simpan("label", A, 82)


if __name__ == "__main__":
    bunga()
    bir()
    label()
