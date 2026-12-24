"""Gambar acuan menjadi bentuk 3D dengan TripoSG (lisensi MIT), cukup dengan CPU.

python bentuk3d.py <folder TripoSG> <folder bobot> <gambar.png> <benih> <langkah> <hasil>
Hasil: <hasil>.npz (kode bentuk) dan <hasil>.ply. Kalau <hasil>.npz sudah ada, langsung diurai.
"""

import os
import sys
import time
import types

import numpy as np
import torch
import trimesh
from PIL import Image
from skimage import measure

repo, bobot, gambar, benih, langkah, hasil = sys.argv[1:7]
sys.path.insert(0, repo)
sys.modules["diso"] = types.SimpleNamespace(DiffDMC=None)  # khusus GPU, tidak dipakai di sini
from triposg.pipelines import pipeline_triposg as P

torch.set_grad_enabled(False)
SISI = 1.005


def urai(vae, kode, dalam=9, kasar=7):
    """Permukaan dari kode bentuk: kisi kasar dulu, lalu hanya diperhalus di dekat permukaan.

    Kain tipis bisa terselip di antara titik kisi tanpa berganti tanda, jadi titik yang nilainya
    kecil dibanding perubahan di sekitarnya juga ikut diperhalus."""

    def tanya(ijk, n):
        q = torch.from_numpy(ijk.astype(np.float32) / n * 2 * SISI - SISI)
        return vae._decode(kode, q[None], num_chunks=20000).sample[0, :, 0]

    maks = torch.nn.functional.max_pool3d
    n = 2**kasar
    kisi = np.stack(np.meshgrid(*[np.arange(n + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    v = tanya(kisi, n).reshape((n + 1,) * 3).float()
    print("kisi", n, "nilai", v.min().item(), v.max().item(), round(time.time() - mulai), flush=True)
    while n < 2**dalam:
        x = v[None, None]
        atas, bawah = maks(x, 3, 1, 1), -maks(-x, 3, 1, 1)
        dekat = ((x.abs() <= 1.3 * (atas - bawah)) & (atas - bawah > 1e-4)).float()
        n *= 2
        v = torch.nn.functional.interpolate(x, size=(n + 1,) * 3, mode="trilinear", align_corners=True)[0, 0]
        dekat = torch.nn.functional.interpolate(dekat, size=(n + 1,) * 3, mode="nearest")
        dekat = torch.nonzero(maks(dekat, 3, 1, 1)[0, 0]).numpy()
        v[tuple(torch.from_numpy(dekat).T)] = tanya(dekat, n)
        print("kisi", n, "titik", len(dekat), round(time.time() - mulai), flush=True)
    p, f, _, _ = measure.marching_cubes(v.numpy(), 0.0)
    return trimesh.Trimesh(p / n * 2 * SISI - SISI, f[:, ::-1])


mulai = time.time()
pipa = P.TripoSGPipeline.from_pretrained(bobot, torch_dtype=torch.float32)
simpan = {}


def tangkap(kode, *_, **__):
    simpan["kode"] = kode
    return []


if os.path.exists(hasil + ".npz"):
    simpan["kode"] = torch.from_numpy(np.load(hasil + ".npz")["kode"])
else:
    P.flash_extract_geometry = tangkap
    pipa(
        image=Image.open(gambar).convert("RGB"),
        generator=torch.Generator().manual_seed(int(benih)),
        num_inference_steps=int(langkah),
        callback_on_step_end=lambda _p, i, _t, k: print("langkah", i, round(time.time() - mulai), flush=True) or k,
    )
    np.savez_compressed(hasil + ".npz", kode=simpan["kode"].numpy())
from triposg.models.attention_processor import TripoSGAttnProcessor2_0

pipa.vae.decoder.set_flash_processor(TripoSGAttnProcessor2_0())
bentuk = urai(pipa.vae, simpan["kode"])
bentuk.export(hasil + ".ply")
print("selesai", len(bentuk.vertices), len(bentuk.faces), round(time.time() - mulai))
