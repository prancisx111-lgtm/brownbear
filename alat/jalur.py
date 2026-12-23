"""Lokasi folder kerja: aset mentah dan hasil hitung cahaya. Tidak ikut repo."""

import os

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KERJA = os.environ.get("KERJA", os.path.join(AKAR, ".kerja")).rstrip("/") + "/"
