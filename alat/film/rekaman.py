"""Rekaman gerak manusia Microsoft Rocketbox (MIT) dipindah ke rangka MPFB, termasuk jari dan mata.

Rangka Rocketbox (Biped): sumbu x = sepanjang tulang, z = engsel. Tiap tulang tujuan diberi bingkai yang sama
dari letak sendinya, lalu bingkai itu mengikuti rekaman.
"""

import os

import bpy
import numpy as np
from jalur import KERJA

RB = os.environ.get("RB", KERJA + "rb/")
SISI = {"L": "L", "R": "R"}


def satuan(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def bingkai(x, y):
    """Tiga sumbu tegak lurus: x tetap, y dibuat tegak lurus x."""
    x = satuan(np.asarray(x, float))
    y = np.asarray(y, float)
    y = satuan(y - (y * x).sum(-1, keepdims=True) * x)
    return np.stack([x, y, np.cross(x, y)], -1)


def baca(klip):
    """{tulang: larik (bingkai, 4, 4)} dalam meter; hasilnya disimpan."""
    f = RB + klip + ".npz"
    if not os.path.exists(f):
        lama = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=RB + klip + ".max.fbx")
        baru = [o for o in bpy.data.objects if o not in lama]
        a = [o for o in baru if o.type == "ARMATURE"][0]
        s = bpy.context.scene
        n = int(a.animation_data.action.frame_range[1])
        B = [b for b in a.pose.bones if b.name.startswith("Bip01") and "Nub" not in b.name]
        M = np.empty((n, len(B), 4, 4))
        for t in range(n):
            s.frame_set(t + 1)
            M[t] = [a.matrix_world @ b.matrix for b in B]
        np.savez_compressed(f, M=M, nama=[b.name[6:] for b in B])
        for o in baru:
            bpy.data.objects.remove(o)
    z = np.load(f)
    return {n: z["M"][:, i] for i, n in enumerate(z["nama"])}


def putar(M):
    """Bagian putaran saja, tanpa skala."""
    return satuan(np.swapaxes(M[..., :3, :3], -1, -2)).swapaxes(-1, -2)


def kuat(R):
    """Matriks putaran ke kuaternion (w, x, y, z), tanda dibuat bersambung."""
    from mathutils import Matrix

    q = np.array([Matrix(m).to_quaternion() for m in R])
    for i in range(1, len(q)):
        if (q[i] * q[i - 1]).sum() < 0:
            q[i] = -q[i]
    return q


def dari_q(q):
    w, x, y, z = np.moveaxis(satuan(q), -1, 0)
    r = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)]
    r += [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)]
    r += [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]
    return np.stack(r, -1).reshape(*w.shape, 3, 3)


def campur(A, B, k):
    """Putaran di antara A dan B."""
    a, b = kuat(A), kuat(B)
    k = np.asarray(k, float)
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    return dari_q(a * (1 - k) + b * k)


def halus(x, s):
    """Rata-rata berbobot Gauss sepanjang waktu."""
    if s <= 0:
        return x
    n = int(3 * s) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    k /= k.sum()
    p = np.concatenate([np.repeat(x[:1], n, 0), x, np.repeat(x[-1:], n, 0)])
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, p)


def rencana(r):
    """{tulang tujuan: (tulang asal, bingkai diam)}, plus tulang campuran."""
    H = {b.name: np.array(b.head_local) for b in r.data.bones}
    T = {b.name: np.array(b.tail_local) for b in r.data.bones}
    atas, depan, bawah, kanan = np.eye(3)[2], -np.eye(3)[1], -np.eye(3)[2], np.eye(3)[0]
    P = {"root": ("Pelvis", bingkai(atas, depan)), "spine05": ("Spine", bingkai(atas, depan))}
    P["spine03"] = ("Spine1", bingkai(atas, depan))
    P["spine02"] = P["spine01"] = ("Spine2", bingkai(atas, depan))
    for n in ("neck01", "neck02"):
        P[n] = ("Neck", bingkai(H["head"] - H["neck01"], depan))
    P["head"] = ("Head", bingkai(atas, depan))
    for s in "LR":
        g = lambda n, s=s: H[f"{n}.{s}"]
        bahu, siku, tangan = g("upperarm01"), g("lowerarm01"), g("wrist")
        P[f"clavicle.{s}"] = P[f"shoulder01.{s}"] = (f"{s} Clavicle", bingkai(bahu - g("clavicle"), -depan))
        a, b = siku - bahu, tangan - siku
        A = bingkai(a, -(b - (b @ satuan(a)) * satuan(a)))  # y = sisi luar siku
        P[f"upperarm02.{s}"] = (f"{s} UpperArm", A)
        P[f"lowerarm01.{s}"] = (f"{s} Forearm", bingkai(b, np.cross(A[:, 2], b)))
        jari = g("finger3-1") - tangan
        lekuk = T[f"finger3-3.{s}"] - g("finger3-1")
        lebar = g("finger5-1") - g("finger2-1")
        telapak = np.cross(lebar, jari)
        telapak *= np.sign(telapak @ lekuk)
        F = bingkai(jari, telapak)
        P[f"wrist.{s}"] = (f"{s} Hand", F)
        for k in range(1, 5):
            P[f"metacarpal{k}.{s}"] = P[f"wrist.{s}"]
        for k in range(1, 6):
            for j in range(1, 4):
                n = f"finger{k}-{j}.{s}"
                asal = f"{s} Finger{k - 1}" + ("" if j == 1 else str(j - 1))
                arah = T[n] - H[n]
                if k == 1:
                    d1 = T[f"finger1-1.{s}"] - H[f"finger1-1.{s}"]
                    d3 = T[f"finger1-3.{s}"] - H[f"finger1-3.{s}"]
                    y = np.cross(np.cross(d1, d3), arah)
                else:
                    y = np.cross(F[:, 2], arah)
                P[n] = (asal, bingkai(arah, y))
        pinggul, lutut, kaki = g("upperleg01"), g("lowerleg01"), g("foot")
        P[f"upperleg02.{s}"] = (f"{s} Thigh", bingkai(lutut - pinggul, depan))
        P[f"lowerleg01.{s}"] = P[f"lowerleg02.{s}"] = (f"{s} Calf", bingkai(kaki - lutut, depan))
        P[f"foot.{s}"] = (f"{s} Foot", bingkai(bawah, depan))
    return P, kanan


def pindah(r, klip, awal=0, akhir=None, tunduk=-11.0):
    """Putaran dunia tiap tulang tujuan dan letak pinggul. tunduk = koreksi kepala (derajat, + menunduk)."""
    S = {n: m[awal:akhir] for n, m in baca(klip).items()}
    n = len(S["Pelvis"])
    P, _ = rencana(r)
    D = {b.name: np.array(b.matrix_local)[:3, :3] for b in r.data.bones}
    R = {}
    for t, (asal, F) in P.items():
        R[t] = putar(S[asal]) @ F.T @ D[t]

    def antara(a, b, t, k):  # sama dengan a menuju b, dilihat dari bingkai diam masing-masing
        A, B = R[a] @ D[a].T, R[b] @ D[b].T
        R[t] = campur(A, B, k) @ D[t]

    antara("spine05", "spine03", "spine04", 0.5)
    antara("spine03", "spine02", "spine02", 0.5)
    antara("neck02", "head", "neck03", 0.5)
    if tunduk:
        c, s = np.cos(np.radians(tunduk)), np.sin(np.radians(tunduk))
        K = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        R["head"] = R["head"] @ D["head"].T @ K @ D["head"]
    for s in "LR":
        antara(f"shoulder01.{s}", f"upperarm02.{s}", f"upperarm01.{s}", 0.5)
        R[f"upperarm01.{s}"] = searah(R[f"upperarm01.{s}"], R[f"upperarm02.{s}"], D, f"upperarm0?.{s}")
        antara(f"lowerarm01.{s}", f"wrist.{s}", f"lowerarm02.{s}", 0.5)
        R[f"lowerarm02.{s}"] = searah(R[f"lowerarm02.{s}"], R[f"lowerarm01.{s}"], D, f"lowerarm0?.{s}", balik=True)
        antara("root", f"upperleg02.{s}", f"upperleg01.{s}", 0.5)
        R[f"upperleg01.{s}"] = searah(R[f"upperleg01.{s}"], R[f"upperleg02.{s}"], D, f"upperleg0?.{s}")
        # mata: lirikan terhadap kepala
        e = np.swapaxes(putar(S["Head"]), 1, 2) @ putar(S[f"{s}Eye"])
        tengah = dari_q(kuat(e).mean(0))
        lirik = e @ tengah.T  # dalam bingkai kepala asal
        F = P["head"][1]
        R[f"eye.{s}"] = (R["head"] @ D["head"].T) @ (F @ lirik @ F.T) @ D[f"eye.{s}"]
    H = {b.name: np.array(b.head_local) for b in r.data.bones}
    pjg = lambda a: sum(np.linalg.norm(H[a[i + 1]] - H[a[i]]) for i in range(len(a) - 1))
    kaki_t = pjg(["upperleg01.L", "lowerleg01.L", "foot.L"])
    q = {k: m[:, :3, 3] for k, m in S.items()}
    kaki_s = np.mean(
        np.linalg.norm(q["L Thigh"] - q["L Calf"], axis=1) + np.linalg.norm(q["L Calf"] - q["L Foot"], axis=1)
    )
    k = kaki_t / kaki_s
    lantai = min(np.percentile(q["L Foot"][:, 2], 5), np.percentile(q["R Foot"][:, 2], 5))
    ke = lambda p: np.stack([p[:, 0] * k, p[:, 1] * k, H["foot.L"][2] + (p[:, 2] - lantai) * k], 1)
    pinggul = ke((q["L Thigh"] + q["R Thigh"]) / 2)
    tumit = {s: ke(q[f"{s} Foot"]) for s in "LR"}
    return dict(R=R, pinggul=pinggul, tumit=tumit, n=n, skala=k)


def searah(A, B, D, pola, balik=False):
    """Puntiran dari A, arah tulang dari B: dua potong tulang lurus tetapi puntirannya bertahap."""
    a, b = pola.replace("?", "2" if balik else "1"), pola.replace("?", "1" if balik else "2")
    X, Y = A @ D[a].T, B @ D[b].T
    arah = D[a][:, 1]
    u, v = X @ arah, Y @ arah
    Q = luruskan(satuan(u), satuan(v))
    return Q @ X @ D[a]


def dunia(r, G):
    """Letak dan arah semua tulang di dunia pada tiap bingkai."""
    ur = []

    def turun(b):
        ur.append(b)
        for c in b.children:
            turun(c)

    for b in r.data.bones:
        if not b.parent:
            turun(b)
    D = {b.name: np.array(b.matrix_local) for b in ur}
    n, R = G["n"], G["R"]
    W = {}
    for b in ur:
        rel = np.linalg.inv(D[b.parent.name]) @ D[b.name] if b.parent else D[b.name]
        dasar = (W[b.parent.name] @ rel) if b.parent else np.repeat(rel[None], n, 0)
        M = dasar.copy()
        if b.name in R:
            M[:, :3, :3] = R[b.name]
        if not b.parent:
            tengah = (D["upperleg01.L"][:3, 3] + D["upperleg01.R"][:3, 3]) / 2 - D[b.name][:3, 3]
            M[:, :3, 3] = G["pinggul"] - np.einsum("nij,j->ni", M[:, :3, :3] @ D[b.name][:3, :3].T, tengah)
        W[b.name] = M
    return W, ur, D


def terapkan(r, G, awal=1, langkah=1.0):
    """Tulis gerak ke rangka sebagai kunci animasi. Kaki dikunci ke lantai dengan IK dua ruas."""
    n, R = G["n"], G["R"]
    dunia_kaki(r, G, {b.name: np.array(b.matrix_local) for b in r.data.bones})
    W, ur, D = dunia(r, G)
    act = bpy.data.actions.new("gerak")
    r.animation_data_create()
    r.animation_data.action = act
    fr = awal + np.arange(n) / langkah
    for b in ur:
        if b.name not in R and b.parent:
            continue
        pb = r.pose.bones[b.name]
        pb.rotation_mode = "QUATERNION"
        rel = np.linalg.inv(D[b.parent.name]) @ D[b.name] if b.parent else D[b.name]
        dasar = (W[b.parent.name] @ rel) if b.parent else np.repeat(rel[None], n, 0)
        L = np.linalg.inv(dasar) @ W[b.name]
        isi = [("rotation_quaternion", kuat(L[:, :3, :3]))]
        if not b.parent:
            isi.append(("location", L[:, :3, 3]))
        for jalan, v in isi:
            for i in range(v.shape[1]):
                fc = act.fcurves.new(f'pose.bones["{b.name}"].{jalan}', index=i, action_group=b.name)
                fc.keyframe_points.add(n)
                fc.keyframe_points.foreach_set("co", np.stack([fr, v[:, i]], 1).ravel().astype("f4"))
                fc.update()
    r.animation_data.action_slot = act.slots[0]
    return W


def dunia_kaki(r, G, D):
    """Sesuaikan paha dan betis supaya pergelangan kaki tepat di tempat rekaman (kaki tidak meluncur)."""
    R = G["R"]
    tengah = (D["upperleg01.L"][:3, 3] + D["upperleg01.R"][:3, 3]) / 2
    for s in "LR":
        p0, p1, p2 = (D[f"{n}.{s}"][:3, 3] for n in ("upperleg01", "lowerleg01", "foot"))
        l1, l2 = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1)
        A = G["pinggul"] + np.einsum("nij,j->ni", R["root"] @ D["root"][:3, :3].T, p0 - tengah)
        C = G["tumit"][s]
        d = C - A
        L = np.minimum(np.linalg.norm(d, axis=1), (l1 + l2) * 0.9995)
        d = satuan(d)
        n2, n1 = f"upperleg02.{s}", f"lowerleg01.{s}"
        Q1, Q2 = R[n2] @ D[n2][:3, :3].T, R[n1] @ D[n1][:3, :3].T
        arah1 = Q1 @ (p1 - p0)
        lutut = arah1 - (arah1 * d).sum(1, keepdims=True) * d
        depan = Q1 @ np.array([0, -1.0, 0])
        depan = depan - (depan * d).sum(1, keepdims=True) * d
        lutut = satuan(lutut * 8 + depan * 0.3)
        c = np.clip((l1**2 + L**2 - l2**2) / (2 * l1 * L), -1, 1)[:, None]
        B = A + d * l1 * c + lutut * l1 * np.sqrt(1 - c**2)
        ujung = A + d * L[:, None]
        for nama, u, v in ((n2, arah1, B - A), (f"upperleg01.{s}", None, B - A), (n1, Q2 @ (p2 - p1), ujung - B)):
            if u is None:
                u = arah1
            K = luruskan(satuan(u), satuan(v))
            R[nama] = K @ R[nama]
            if nama == n1:
                R[f"lowerleg02.{s}"] = K @ R[f"lowerleg02.{s}"]


def luruskan(u, v):
    """Putaran terkecil dari arah u ke v."""
    s = np.cross(u, v)
    c = (u * v).sum(-1)
    K = np.zeros((len(u), 3, 3))
    K[:, 2, 1], K[:, 0, 2], K[:, 1, 0] = s[:, 0], s[:, 1], s[:, 2]
    K[:, 1, 2], K[:, 2, 0], K[:, 0, 1] = -s[:, 0], -s[:, 1], -s[:, 2]
    return np.eye(3) + K + K @ K / (1 + c)[:, None, None]


def putar_sumbu(sumbu, derajat):
    from mathutils import Matrix, Vector

    return np.array(Matrix.Rotation(np.radians(derajat), 3, Vector(sumbu)))


def lengan(r, G, sisi, pergelangan, jari, telapak, siku, campur_k=1.0, tekuk=None):
    """Lengan mengejar letak pergelangan. jari, telapak = arah jari dan arah telapak tangan di dunia.

    pergelangan, jari, telapak: (n, 3) atau (3,). siku = arah siku. tekuk = {(jari, ruas): derajat}.
    campur_k = 0..1 per bingkai: 0 memakai rekaman, 1 memakai sasaran."""
    n, R = G["n"], G["R"]
    dunia_kaki(r, G, {b.name: np.array(b.matrix_local) for b in r.data.bones})
    W, _, D = dunia(r, G)
    P, _ = rencana(r)
    H = {k: v[:3, 3] for k, v in D.items()}
    g = lambda k: f"{k}.{sisi}"
    k = np.broadcast_to(np.asarray(campur_k, float), (n,))[:, None, None]
    C = np.broadcast_to(np.asarray(pergelangan, float), (n, 3))
    A = W[g("upperarm01")][:, :3, 3]
    C = W[g("wrist")][:, :3, 3] * (1 - k[:, 0]) + C * k[:, 0]
    l1 = np.linalg.norm(H[g("lowerarm01")] - H[g("upperarm01")])
    l2 = np.linalg.norm(H[g("wrist")] - H[g("lowerarm01")])
    d = C - A
    L = np.clip(np.linalg.norm(d, axis=1), abs(l1 - l2) + 0.01, (l1 + l2) * 0.998)
    d = satuan(d)
    p = W[g("lowerarm01")][:, :3, 3] - A
    p = satuan(p - (p * d).sum(1, keepdims=True) * d) * (1 - k[:, 0])
    q = np.broadcast_to(np.asarray(siku, float), (n, 3))
    q = q - (q * d).sum(1, keepdims=True) * d
    p = satuan(p + satuan(q) * k[:, 0])
    c = np.clip((l1**2 + L**2 - l2**2) / (2 * l1 * L), -1, 1)[:, None]
    B = A + d * l1 * c + p * l1 * np.sqrt(1 - c**2)
    E = A + d * L[:, None]
    a, b = B - A, E - B
    FA = bingkai(a, -(b - (b * satuan(a)).sum(1, keepdims=True) * satuan(a)))
    FB = bingkai(b, np.cross(FA[:, :, 2], b))
    FT = bingkai(np.broadcast_to(np.asarray(jari, float), (n, 3)), np.broadcast_to(np.asarray(telapak, float), (n, 3)))
    k1 = k[:, 0]
    pakai = lambda t, F: F @ P[t][1].T @ D[t][:3, :3]
    lama = {t: R[t].copy() for t in R if t.endswith("." + sisi)}
    baru = {g("upperarm02"): pakai(g("upperarm02"), FA), g("lowerarm01"): pakai(g("lowerarm01"), FB)}
    baru[g("wrist")] = pakai(g("wrist"), FT)
    Dr = {t: m[:3, :3] for t, m in D.items()}
    baru[g("upperarm01")] = FA @ P[g("upperarm02")][1].T @ Dr[g("upperarm01")]
    Q = campur(baru[g("lowerarm01")] @ Dr[g("lowerarm01")].T, baru[g("wrist")] @ Dr[g("wrist")].T, 0.5)
    baru[g("lowerarm02")] = searah(Q @ Dr[g("lowerarm02")], baru[g("lowerarm01")], Dr, f"lowerarm0?.{sisi}", balik=True)
    F = P[g("wrist")][1]
    T = baru[g("wrist")] @ Dr[g("wrist")].T
    for j in range(1, 5):
        baru[g(f"metacarpal{j}")] = T @ Dr[g(f"metacarpal{j}")]
    for j in range(1, 6):
        jumlah = 0
        # jari dirapatkan ke arah jari tengah
        u = F.T @ satuan(P[g(f"finger{j}-1")][1][:, 0])
        S = putar_sumbu(F[:, 1], np.degrees(np.arctan2(u[2], u[0])) * 0.75) if j > 1 else np.eye(3)
        for m in range(1, 4):
            t = g(f"finger{j}-{m}")
            jumlah += (tekuk or {}).get((j, m), 0)
            sumbu = F[:, 2] if j > 1 else np.cross(F[:, 1], F[:, 0]) * 0.4 + F[:, 0]
            baru[t] = T @ putar_sumbu(satuan(sumbu), jumlah) @ S @ Dr[t]
    for t, v in baru.items():
        R[t] = campur(lama[t], v, k1) if t in lama and (k < 1).any() else v
    return E
