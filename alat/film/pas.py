"""Bentuk pakaian hasil TripoSG dipaskan ke tubuh: skala, pose, bobot tulang, lalu dibuka ke pose dasar.

Tubuh ditekuk supaya sama dengan pose pakaian, bobot tulang diambil dari kulit terdekat, lalu pakaian
dikembalikan ke pose dasar tubuh. Setelah itu pakaian bergerak dengan rangka yang sama."""

import numpy as np
import trimesh
from scipy import sparse
from scipy.spatial import cKDTree


class Tubuh:
    def __init__(self, f):
        d = np.load(f)
        self.P, self.W, self.F, self.body = d["P"].astype(float), d["W"].astype(float), d["F"], d["body"]
        self.nama = [str(x) for x in d["B"]]
        self.kepala, self.ujung, self.induk = d["H"].astype(float), d["T"].astype(float), d["I"]
        self.X = np.tile(np.eye(4), (len(self.nama), 1, 1))  # gerak tiap tulang dari pose dasar

    def i(self, n):
        return self.nama.index(n)

    def titik(self, n, p=None):
        """Letak pangkal tulang sesudah ditekuk."""
        i = self.i(n)
        p = self.kepala[i] if p is None else p
        return self.X[i, :3, :3] @ p + self.X[i, :3, 3]

    def turunan(self, i):
        o = [i]
        for k in range(i + 1, len(self.nama)):
            if self.induk[k] in o:
                o.append(k)
        return o

    def putar(self, n, R, pusat=None):
        """Putar tulang n dan semua turunannya mengelilingi pangkalnya."""
        c = self.titik(n) if pusat is None else pusat
        A = np.eye(4)
        A[:3, :3], A[:3, 3] = R, c - R @ c
        for k in self.turunan(self.i(n)):
            self.X[k] = A @ self.X[k]

    def arah(self, n, sampai, tuju):
        """Putar tulang n supaya pangkal tulang `sampai` mengarah ke titik tuju."""
        a = self.titik(sampai) - self.titik(n)
        b = np.asarray(tuju, float) - self.titik(n)
        self.putar(n, antar(a, b))

    def geser(self, n, d):
        A = np.eye(4)
        A[:3, 3] = d
        for k in self.turunan(self.i(n)):
            self.X[k] = A @ self.X[k]

    def kulit(self):
        M = (self.W / np.maximum(self.W.sum(1, keepdims=True), 1e-6) @ self.X.reshape(-1, 16)).reshape(-1, 4, 4)
        return np.einsum("vij,vj->vi", M[:, :3, :3], self.P) + M[:, :3, 3]


def antar(a, b):
    """Putaran terpendek dari arah a ke arah b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def buka(f):
    """PLY TripoSG (y ke atas) menjadi z ke atas, tanpa serpihan kecil."""
    m = trimesh.load(f, process=False)
    lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(m.faces))
    n = np.bincount(lab)
    m.update_faces(n[lab] > max(200, n.max() * 0.002))
    m.remove_unreferenced_vertices()
    v = np.asarray(m.vertices)
    V = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    return V, np.asarray(m.faces)


def tetangga(n, F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    return sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def bobot(t, V, F, pakai, halus=40, k=6):
    """Bobot tulang dari kulit terdekat, dihaluskan di sepanjang kain. pakai = tulang yang boleh ikut."""
    S = t.kulit()
    boleh = np.array([any(n.startswith(p) for p in pakai) for n in t.nama])
    ada = t.body & ((t.W * boleh).sum(1) > 0.5)
    guna = np.nonzero(boleh & (t.W[ada].max(0) > 1e-3))[0]
    S, W = S[ada], t.W[ada][:, guna].astype("f4")
    W /= W.sum(1, keepdims=True)
    d, j = cKDTree(S).query(V, k=k)
    b = 1 / (d + 0.004) ** 2
    b /= b.sum(1, keepdims=True)
    w = sum(b[:, [i]].astype("f4") * W[j[:, i]] for i in range(k))
    A = tetangga(len(V), F).astype("f4")
    for _ in range(halus):
        w = 0.4 * w + 0.6 * (A @ w)
    return w / w.sum(1, keepdims=True), guna


def ke_dasar(t, V, w):
    """Kebalikan dari menekuk: titik kain pada pose dasar tubuh."""
    w, guna = w
    M = (w @ t.X[guna].reshape(-1, 16)).reshape(-1, 4, 4)
    return np.einsum("vij,vj->vi", np.linalg.inv(M[:, :3, :3]), V - M[:, :3, 3])


def irisan(V, z, tebal=0.012):
    return V[np.abs(V[:, 2] - z) < tebal]


def _siluet(S, dz=0.02):
    """Median dan rentang x,y tiap potongan tinggi z (dari permukaan S)."""
    zs = np.arange(S[:, 2].min(), S[:, 2].max(), dz)
    o = np.zeros((len(zs), 5))
    o[:, 0] = zs
    for i, z in enumerate(zs):
        q = S[np.abs(S[:, 2] - z) < dz * 1.5]
        if len(q) > 50:
            o[i, 1] = np.median(q[:, 0])
            o[i, 2] = q[:, 0].max() - q[:, 0].min()
            # simpan y-min/y-maks sungguhan (median±setengah-span salah saat
            # irisan ikut memuat lengan/tangan yang menjulur ke depan)
            o[i, 3] = q[:, 1].min()
            o[i, 4] = q[:, 1].max()
    for i in range(1, len(o)):
        if not o[i, 2]:
            o[i] = o[i - 1]
    return o


def _ambil(G, z):
    i = int(np.argmin(np.abs(G[:, 0] - z)))
    return G[max(0, i - 2):i + 3].mean(0)


def jas(t, f, atas=1.58, z0=0.60, depan=0.98, belakang=0.62, simpan_dbg=None):
    """Jas dipaskan ke batang tubuh: tinggi dipetakan lewat titik anatomi, lalu tiap
    potongan dilebarkan mengikuti siluet tubuh.

    Jangkar tinggi (mentah -> tubuh): dasar ekor 0.60, hem depan 1.00, bahu 1.44,
    kerah 1.58. Hem depan alami ~1.00 (depan 0.98 hanya pengaman), ekor belakang
    dibawa sampai bawahnya. Lalu didorong keluar 12 mm supaya menutupi baju."""
    V, F = buka(f)
    z = V[:, 2].copy()
    zn, zx = z.min(), z.max()
    # hem depan: titik terendah panel depan-tengah (muka = y<0 setelah buka)
    mdp = (V[:, 1] < -0.02) & (np.abs(V[:, 0]) < 0.15)
    hem = float(V[mdp, 2].min()) if mdp.any() else zn + 0.45 * (zx - zn)
    if hem < zn + 0.25 * (zx - zn):
        hem = zn + 0.45 * (zx - zn)  # jaring pengaman kalau ketemu dasar/penutup
    # bahu: dari atas, potongan pertama yang lebarnya melebar (bahu >> kerah)
    bahu = None
    for yy in np.arange(zx, hem, -0.01):
        s = V[np.abs(z - yy) < 0.015]
        if len(s) > 50 and (s[:, 0].max() - s[:, 0].min()) > 0.40:
            bahu = float(yy)
            break
    if bahu is None or bahu <= hem:
        bahu = hem + 0.80 * (zx - hem)

    # Medan lengan: 1 = jelas tabung lengan (ypb depan, |x| lebar), 0 = jelas bukan
    # (ekor, panel, punggung), sisanya diharmonikan lewat tepi — peralihan mulus,
    # tanpa langkah yang merobek permukaan. Dipakai karena tubuh model tak punya
    # lengan di bawah z=1.0, jadi lengan perlu peta tinggi sendiri.
    ypb = V[:, 1]
    s = np.full(len(V), np.nan)
    s[(ypb > 0.14) | (ypb <= -0.16) | (z >= 0.75) | ((np.abs(V[:, 0]) <= 0.19) & (ypb <= 0.14))] = 0.0
    s[(ypb < 0.06) & (np.abs(V[:, 0]) > 0.22) & (z < 0.75)] = 1.0
    E2 = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    fix = ~np.isnan(s)
    val = np.where(fix, s, 0.0)
    for _ in range(120):
        tot = np.bincount(E2[:, 0], weights=val[E2[:, 1]], minlength=len(V)) + np.bincount(E2[:, 1], weights=val[E2[:, 0]], minlength=len(V))
        deg = np.bincount(E2[:, 0], minlength=len(V)) + np.bincount(E2[:, 1], minlength=len(V))
        val = np.where(fix, s, tot / np.maximum(deg, 1))
    s = np.where(np.isnan(val), 0.0, val)
    cuff = float(z[s > 0.5].min()) if (s > 0.5).any() else zn + 0.30 * (zx - zn)
    w_bad = np.interp(z, [zn, hem, bahu, zx], [z0, 1.00, 1.44, atas])
    w_leng = np.interp(z, [cuff, 0.81], [1.02, 1.44])
    w = w_bad + s * (w_leng - w_bad)

    S = t.kulit()
    Bd = _siluet(S)
    Cd = _siluet(V)
    # jaring kolom (z,x) -> rentang y: tubuh & jas, supaya ekor tertambat di punggung
    dz, dx = 0.02, 0.03

    def jaring(zz, xx, yy, za, xa):
        lo = np.full(len(za) * len(xa), np.inf)
        hi = np.full(len(za) * len(xa), -np.inf)
        iz = np.clip(np.round((zz - za[0]) / dz).astype(int), 0, len(za) - 1)
        ix = np.clip(np.round((xx - xa[0]) / dx).astype(int), 0, len(xa) - 1)
        f = iz * len(xa) + ix
        np.minimum.at(lo, f, yy)
        np.maximum.at(hi, f, yy)
        lo[lo == np.inf] = np.nan
        hi[hi == -np.inf] = np.nan
        return lo.reshape(len(za), len(xa)), hi.reshape(len(za), len(xa))

    zaB = np.arange(0.50, 1.70, dz)
    zaC = np.arange(zn - 0.03, zx + 0.03, dz)
    xa = np.arange(-0.78, 0.781, dx)
    Blo, Bhi = jaring(S[:, 2], S[:, 0], S[:, 1], zaB, xa)
    Clo, Chi = jaring(V[:, 2], V[:, 0], V[:, 1], zaC, xa)

    def isi_grid(g, za_):
        # isi sel kosong supaya rentang y bisa disampel bilinear halus
        # (sampel sel terdekat membuat lipatan berkerut seperti kaleng)
        from scipy.interpolate import griddata
        gz, gx = np.meshgrid(za_, xa, indexing="ij")
        m = np.isfinite(g)
        if m.sum() < 8:
            return g
        pts = np.stack([gz[m], gx[m]], 1)
        val = g[m]
        q = np.stack([gz.ravel(), gx.ravel()], 1)
        lin = griddata(pts, val, q, method="linear")
        out = np.where(np.isfinite(lin), lin, griddata(pts, val, q, method="nearest"))
        return out.reshape(g.shape)

    def perluas(lo, hi):
        # sel tubuh jarang (permukaan hanya memotong sel tepi) -> perlebar 3x3 supaya
        # rentang y tiap sel mewakili kedalaman bagian, bukan serpihan tunggal
        from scipy.ndimage import maximum_filter, minimum_filter
        lo2 = minimum_filter(np.nan_to_num(lo, nan=9.0), size=3)
        hi2 = maximum_filter(np.nan_to_num(hi, nan=-9.0), size=3)
        mati = hi2 < lo2
        lo2[mati] = np.nan
        hi2[mati] = np.nan
        return lo2, hi2

    Clo, Chi = isi_grid(Clo, zaC), isi_grid(Chi, zaC)
    Blo, Bhi = isi_grid(Blo, zaB), isi_grid(Bhi, zaB)
    Clo, Chi = perluas(Clo, Chi)
    Blo, Bhi = perluas(Blo, Bhi)
    # pastikan tetap berhingga setelah perluas (interpolasi bilinear butuh angka)
    Clo = np.where(np.isfinite(Clo), Clo, isi_grid(Clo, zaC))
    Chi = np.where(np.isfinite(Chi), Chi, isi_grid(Chi, zaC))
    Blo = np.where(np.isfinite(Blo), Blo, isi_grid(Blo, zaB))
    Bhi = np.where(np.isfinite(Bhi), Bhi, isi_grid(Bhi, zaB))
    rowB = [np.nonzero(np.isfinite(Blo[r]))[0] for r in range(len(zaB))]
    rowC = [np.nonzero(np.isfinite(Clo[r]))[0] for r in range(len(zaC))]
    okB = np.array([r for r in range(len(zaB)) if len(rowB[r])])
    okC = np.array([r for r in range(len(zaC)) if len(rowC[r])])

    def kolom(lo, hi, rows, ok, za_, zq, xq):
        # sampel bilinear halus pada grid rentang-y (bukan sel terdekat)
        iz = int(np.clip(np.searchsorted(za_, zq), 1, len(za_) - 1))
        z0, z1 = iz - 1, iz
        # bobot diklip ke [0,1]: di luar rentang grid jangan diekstrapolasi
        # (ekstrapolasi membuat nilai liar seperti y=-0.54 yang merobek kain)
        tz = min(max((zq - za_[z0]) / max(float(za_[z1] - za_[z0]), 1e-9), 0.0), 1.0)
        ix = int(np.clip(np.searchsorted(xa, xq), 1, len(xa) - 1))
        x0, x1 = ix - 1, ix
        tx = min(max((xq - xa[x0]) / max(float(xa[x1] - xa[x0]), 1e-9), 0.0), 1.0)

        def s(g):
            return (g[z0, x0] * (1 - tz) * (1 - tx) + g[z0, x1] * (1 - tz) * tx
                    + g[z1, x0] * tz * (1 - tx) + g[z1, x1] * tz * tx)

        return s(lo), s(hi)

    y_asli = V[:, 1].copy()
    x_asli = V[:, 0].copy()
    aturan = np.zeros(len(V), np.int8)  # DEBUG: 1=belakang,2=depan,3=bungkus
    dbg_hi = np.full(len(V), np.nan)  # DEBUG
    dbg_lo = np.full(len(V), np.nan)  # DEBUG
    dbg_clo = np.full(len(V), np.nan)  # DEBUG
    dbg_chi = np.full(len(V), np.nan)  # DEBUG
    dbg_yb = np.full(len(V), np.nan)  # DEBUG
    dbg_xb = np.full(len(V), np.nan)  # DEBUG
    dbg_w = np.full(len(V), np.nan)  # DEBUG
    dbg_z0 = np.full(len(V), np.nan)  # DEBUG
    for i in range(len(V)):
        x0, y0, z0v = V[i]
        bh = _ambil(Bd, w[i])
        ch = _ambil(Cd, z0v)
        xb = bh[1] + (x0 - ch[1]) * (bh[2] / max(ch[2], 1e-3))
        cc = kolom(Clo, Chi, rowC, okC, zaC, z0v, x0)
        bb = kolom(Blo, Bhi, rowB, okB, zaB, w[i], xb)
        if cc is None:
            cc = (ch[3], ch[4])
        if bb is None:
            bb = (bh[3], bh[4])
        clo, chi = cc
        blo, bhi = bb
        if not (chi > clo):
            chi = clo + 0.004
        if not (bhi > blo) or bhi < 0:
            # sel tubuh rusak (mis. hanya memuat sisi depan sehingga y-maks<0)
            # -> pinjam kolom sehat arah tengah tubuh, bukan statistik irisan
            bb2 = kolom(Blo, Bhi, rowB, okB, zaB, w[i], xb * 0.5)
            if bb2 is not None and bb2[1] > bb2[0] and bb2[1] > 0:
                blo, bhi = bb2
            else:
                blo, bhi = bh[3], bh[4]
                if not (bhi > blo):
                    bhi = blo + 0.004
        y0 = min(max(y0, clo), chi)  # kunci ke rentang kolom (bin kosong -> tetangga terdekat)
        dbg_hi[i] = bhi
        dbg_lo[i] = blo
        dbg_clo[i] = clo
        # tiga aturan (belakang/depan/membungkus) diblend halus supaya tidak ada
        # jahitan robek di batas kolom, lalu dibatasi agar tak terlempar jauh
        def _hal(t):
            t = min(max(t, 0.0), 1.0)
            return t * t * (3 - 2 * t)
        yb_w = blo + (y0 - clo) * (bhi - blo) / max(chi - clo, 1e-4)
        yb_b = bhi + (y0 - clo)
        yb_d = blo + (y0 - chi)
        a = _hal(clo / 0.05)            # makin positif clo -> kolom belakang-saja
        b = _hal(-chi / 0.05)           # makin negatif chi -> kolom depan-saja
        yb = (1 - a) * yb_w + a * yb_b
        yb = (1 - b) * yb + b * yb_d
        yb = min(max(yb, blo - 0.03), bhi + 0.14)
        aturan[i] = 1 if a > 0.5 else (2 if b > 0.5 else 3)
        dbg_chi[i] = chi
        dbg_yb[i] = yb
        dbg_xb[i] = xb
        dbg_w[i] = w[i]
        dbg_z0[i] = z0v
        V[i, 0] = xb
        V[i, 1] = yb
    V[:, 2] = w
    # geser menjauhi tubuh: arah normal kulit yang dihaluskan (normal kain bisa
    # melintang sehingga offset tidak membersihkan permukaan; paket tubuh lama
    # juga sedikit beda dari badan segar) -> 18 mm radial, medan halus anti-kerut
    skin_m = trimesh.Trimesh(vertices=S, faces=t.F, process=False)
    vn = skin_m.vertex_normals
    cp, dist, fid = trimesh.proximity.closest_point(skin_m, V)
    nrm = vn[skin_m.faces[fid]].mean(axis=1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    V += nrm * 0.018
    simpan = (V[:, 2] >= depan) | ((y_asli > 0.02) & (V[:, 2] >= belakang))
    # DEBUG: bocoran depan (z<0.98 & y<0)
    lb = (V[:, 2] < 0.98) & (V[:, 1] < -0.03)
    if lb.sum():
        print("DEBUG bocoran:", int(lb.sum()),
              "aturan", {k: int((aturan[lb] == k).sum()) for k in (1, 2, 3)},
              "raw z", np.round([z[lb].min(), z[lb].max()], 2),
              "x_asli", np.round([np.abs(x_asli[lb]).min(), np.abs(x_asli[lb]).max()], 2),
              "y_asli", np.round([y_asli[lb].min(), y_asli[lb].max()], 2),
              "s_lengan", np.round([s[lb].min(), s[lb].max()], 2))
        for k in (1, 3):
            q = lb & (aturan == k)
            if q.sum():
                print(f"  aturan{k}: n={int(q.sum())} yb=[{V[q,1].min():+.3f},{V[q,1].max():+.3f}]",
                      "y_asli", np.round([y_asli[q].min(), y_asli[q].max()], 2),
                      "rawz", np.round([z[q].min(), z[q].max()], 2),
                      "|x|", np.round([np.abs(x_asli[q]).min(), np.abs(x_asli[q]).max()], 2),
                      "bhi", np.round([np.nanmin(dbg_hi[q]), np.nanmax(dbg_hi[q])], 3),
                      "clo", np.round([np.nanmin(dbg_clo[q]), np.nanmax(dbg_clo[q])], 3))
    m = np.zeros(len(V), bool)
    m[simpan] = True
    F = F[m[F].all(1)]
    kp = np.zeros(len(V), int)
    kp[m] = np.arange(m.sum())
    V, F = V[m], kp[F]
    print("jas: titik", len(V), "muka", len(F))
    w = bobot(t, V, F, ("root", "spine", "pelvis", "torso", "chest", "neck", "head", "clavicle", "shoulder", "upperarm", "lowerarm"))
    if simpan_dbg:
        np.savez_compressed(simpan_dbg, yb=dbg_yb, blo=dbg_lo, bhi=dbg_hi,
                            clo=dbg_clo, chi=dbg_chi, aturan=aturan, w=dbg_w,
                            xb=dbg_xb, z0=dbg_z0)
    return V, F, w


def celana(t, f):
    V, F = buka(f)
    V[:, 2] -= V[:, 2].min()
    # selangkangan: irisan tertinggi yang masih terbelah dua di sekitar tengah
    tengah = np.median(irisan(V, 1.45)[:, 0])
    tengah = (irisan(V, 1.45)[:, 0].min() + irisan(V, 1.45)[:, 0].max()) / 2
    belah = 1.0
    for z in np.arange(1.0, 1.5, 0.01):
        q = irisan(V, z, 0.006)
        if (np.abs(q[:, 0] - tengah) < 0.05).any():
            x = np.sort(q[:, 0])
            if np.diff(x[(x > tengah - 0.15) & (x < tengah + 0.15)]).max() < 0.02:
                belah = z
                break
    print("celana: tengah", round(tengah, 3), "selangkangan", round(belah, 3), "tinggi", round(V[:, 2].max(), 3))
    q = irisan(V, belah + 0.2)
    ym = (q[:, 1].min() + q[:, 1].max()) / 2
    lebar = 0.405 / (q[:, 0].max() - q[:, 0].min())
    zt = 0.885
    V[:, 0] = (V[:, 0] - tengah) * lebar
    V[:, 1] = (V[:, 1] - ym) * lebar - 0.022
    V[:, 2] = np.where(V[:, 2] < belah, V[:, 2] / belah * zt, zt + (V[:, 2] - belah) * 0.56)
    for s, sisi in (("L", 1), ("R", -1)):

        def poros(z):
            q = irisan(V, z)
            q = q[q[:, 0] * sisi > 0]
            return np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2, z])

        lutut, kaki = poros(0.50), poros(0.14)
        t.arah(f"upperleg01.{s}", f"lowerleg01.{s}", lutut + [0, -0.008, 0.02])
        t.arah(f"lowerleg01.{s}", f"foot.{s}", [kaki[0], kaki[1] + 0.012, 0.085])
        sep = V[(V[:, 2] < 0.05) & (V[:, 0] * sisi > 0)]
        c = sep.mean(0)
        u = np.linalg.svd(sep[:, :2] - c[:2], full_matrices=False)[2][0]
        u = u if u[1] < 0 else -u
        a = t.titik(f"toe1-1.{s}") - t.titik(f"foot.{s}")
        a[2] = 0
        t.putar(f"foot.{s}", antar(a, np.array([u[0], u[1], 0])))
        print(s, "lutut", lutut.round(3), "mata kaki", kaki.round(3), "arah sepatu", u.round(2))
    w = bobot(t, V, F, ("root", "spine", "pelvis", "upperleg", "lowerleg", "foot", "toe"))
    return V, F, w


def simpan(f, t, V, F, w):
    """Simpan pakaian: titik saat difoto, titik pose dasar, muka, bobot, nama tulang."""
    R = ke_dasar(t, V, w)
    w, guna = w
    np.savez_compressed(f, foto=V.astype("f4"), P=R.astype("f4"), F=F.astype("i4"), W=w.astype("f4"), B=np.array(t.nama)[guna])
    return R


def licinkan(V, F, kali=8):
    """Hilangkan riak kisi tanpa mengecilkan bentuk (Taubin).

    Titik di tepi batas (loop terbuka) dijepit, supaya kerah/lengan tidak
    menyusut yang membuat bahu telanjang.
    """
    A = tetangga(len(V), F)
    V = V.copy()
    V0 = V.copy()
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    uq, cnt = np.unique(E, axis=0, return_counts=True)
    tepi = np.zeros(len(V), bool)
    tepi[uq[cnt == 1]] = True
    for _ in range(kali):
        V += 0.5 * (A @ V - V)
        V[tepi] = V0[tepi]
        V -= 0.53 * (A @ V - V)
        V[tepi] = V0[tepi]
    return V


def arah_titik(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        for j in range(3):
            N[:, j] += np.bincount(F[:, i], n[:, j], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def terlihat(V, F, sudut, zc, H, px=700, tebal=0.012):
    """Titik yang tidak terhalang dari kamera lurus pada sudut itu (0 = depan)."""
    a = np.radians(sudut - 90)
    kam, kanan = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
    S = np.concatenate([V, V[F].mean(1)])
    u, z, d = S @ kanan, S[:, 2], S @ kam
    i = np.clip(((u / H + 0.5) * px).astype(int), 0, px - 1) * px + np.clip(((z - zc) / H + 0.5) * px, 0, px - 1).astype(int)
    m = np.full(px * px, -9.0)
    np.maximum.at(m, i, d)
    return d[: len(V)] > m[i[: len(V)]] - tebal, kam


def foto(V, F, gambar, zc, H, mulai=0.25, penuh=0.65):
    """Koordinat gambar, bobot, dan warna di tiap titik untuk foto {sudut: berkas}."""
    import cv2

    N = arah_titik(V, F)
    A = tetangga(len(V), F)
    o = {}
    for sudut, f in gambar.items():
        g = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB)
        h, l = g.shape[:2]
        lihat, kam = terlihat(V, F, sudut, zc, H)
        kanan = np.array([-kam[1], kam[0], 0])
        uv = np.stack([0.5 + V @ kanan / (H * l / h), 0.5 + (V[:, 2] - zc) / H], 1)
        w = np.clip((N @ kam - mulai) / (penuh - mulai), 0, 1) * lihat
        for _ in range(6):
            w = np.minimum(w, 0.5 * w + 0.5 * (A @ w))
        x = np.clip(uv[:, 0] * l, 0, l - 1).astype(int)
        y = np.clip((1 - uv[:, 1]) * h, 0, h - 1).astype(int)
        o[sudut] = (uv, w, g[y, x].astype(float))
    return o
