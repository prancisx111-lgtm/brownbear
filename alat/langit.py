import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import cv2, numpy as np, math

AZ = math.radians(28)


def cek(id):
    I = cv2.imread(KERJA + f"hdri/{id}_4k.hdr", cv2.IMREAD_UNCHANGED)[..., ::-1]
    I = cv2.resize(I, (2048, 1024), interpolation=cv2.INTER_AREA)
    return I


def putar(I, u0):  # sun di kolom az 28 derajat; keluaran: kolom 0 = az -180 (kompas dari +Y searah jarum jam ke +X)
    h, w = I.shape[:2]
    # u blender naik searah jarum jam? u=-phi/2pi, phi=90-az -> u=(az-90)/360 : naik bila az naik
    s = int(round((u0 - ((28 + 180) / 360)) * w))
    return np.roll(I, -s, 1)


if __name__ == "__main__":
    out = []
    for id, u in (
        ("belfast_sunset_puresky", 0.605),
        ("citrus_orchard_road_puresky", 0.58),
        ("industrial_sunset_02_puresky", 0.6),
    ):
        J = putar(cek(id), u)
        J = J[380:560, 512:1792]  # el +23..-8; az -90..135
        J = J / np.percentile(J.mean(-1), 70) * 0.55
        J = J / (1 + J * 0.6)
        out.append((np.clip(J, 0, 1) ** (1 / 2.2) * 255).astype("u1"))
    cv2.imwrite(KERJA + "sky2.jpg", np.vstack(out)[..., ::-1])
    J = putar(cek("belfast_sunset_puresky"), 0.605)
    h, w = J.shape[:2]
    # kolom 0 = az -180. Blender: u=(az-90)/360 -> az=-180 di u=.75
    el = (0.5 - (np.arange(h) + 0.5) / h) * 180
    L = J.mean(-1)
    print("mean atas", J[: h // 2].mean((0, 1)), "maks", J.max(), "pct", np.percentile(L[: h // 2], [5, 50, 95]))
    lo = el < -1
    J[lo] = J[lo] * np.array([0.25, 0.22, 0.25])  # bawah cakrawala gelap (tertutup kota)
    np.save(KERJA + "langit.npy", J.astype("f4"))
    cv2.imwrite(KERJA + "langit_bl.hdr", np.roll(J, int(0.75 * w), 1)[..., ::-1].astype("f4"))
