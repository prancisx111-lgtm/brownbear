"""Gambar acuan menjadi bentuk 3D dengan TripoSG (lisensi MIT), cukup dengan CPU.

python bentuk3d.py <folder TripoSG> <folder bobot> <gambar.png> <benih> <langkah> <hasil>
Hasil: <hasil>.npz (kode bentuk, bisa diurai ulang) dan <hasil>.ply.
"""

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
from triposg.pipelines import pipeline_triposg as P  # noqa: E402

torch.set_grad_enabled(False)
SISI = 1.005


def urai(vae, kode, dalam=9, kasar=6, sekali=60000):
    """Permukaan dari kode bentuk: kisi kasar dulu, lalu hanya diperhalus di dekat permukaan."""

    def tanya(ijk, n):
        q = torch.from_numpy(ijk.astype(np.float32) / n * 2 * SISI - SISI)
        return torch.cat([vae.decode(kode, sampled_points=b[None]).sample[0, :, 0] for b in q.split(sekali)]).numpy()

    n = 2**kasar
    kisi = np.stack(np.meshgrid(*[np.arange(n + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    v = tanya(kisi, n).reshape((n + 1,) * 3).astype(np.float32)
    while n < 2**dalam:
        n *= 2
        t = torch.nn.functional.interpolate(
            torch.from_numpy(v)[None, None], size=(n + 1,) * 3, mode="trilinear", align_corners=True
        )[0, 0]
        s = (t > 0).float()[None, None]
        r = 5 if n <= 256 else 3
        maks = torch.nn.functional.max_pool3d(s, r, 1, r // 2)
        mini = -torch.nn.functional.max_pool3d(-s, r, 1, r // 2)
        dekat = torch.nonzero((maks != mini)[0, 0]).numpy()
        v = t.numpy()
        v[tuple(dekat.T)] = tanya(dekat, n)
        print("kisi", n, "titik", len(dekat), round(time.time() - mulai), flush=True)
    p, f, _, _ = measure.marching_cubes(v, 0.0)
    return trimesh.Trimesh(p / n * 2 * SISI - SISI, f[:, ::-1])


mulai = time.time()
pipa = P.TripoSGPipeline.from_pretrained(bobot, torch_dtype=torch.float32)
simpan = {}


def tangkap(kode, *_, **__):
    simpan["kode"] = kode
    return []


P.flash_extract_geometry = tangkap
pipa(
    image=Image.open(gambar).convert("RGB"),
    generator=torch.Generator().manual_seed(int(benih)),
    num_inference_steps=int(langkah),
    callback_on_step_end=lambda _p, i, _t, k: print("langkah", i, round(time.time() - mulai), flush=True) or k,
)
np.savez_compressed(hasil + ".npz", kode=simpan["kode"].numpy())
from triposg.models.attention_processor import TripoSGAttnProcessor2_0  # noqa: E402

pipa.vae.decoder.set_flash_processor(TripoSGAttnProcessor2_0())
bentuk = urai(pipa.vae, simpan["kode"])
bentuk.export(hasil + ".ply")
print("selesai", len(bentuk.vertices), len(bentuk.faces), round(time.time() - mulai))
