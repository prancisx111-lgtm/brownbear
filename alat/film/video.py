"""Gabungkan gambar f_0000.png dan seterusnya menjadi satu video. argumen: <keluaran.mp4> [crf]"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import imageio_ffmpeg
from jalur import KERJA
from panggung import FPS, JUMLAH

kurang = [f for f in range(JUMLAH) if not os.path.exists(f"{KERJA}film/f_{f:04d}.png")]
if kurang:
    sys.exit(f"gambar kurang: {kurang}")
subprocess.run(
    [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{KERJA}film/f_%04d.png"]
    + ["-c:v", "libx264", "-preset", "slow", "-crf", sys.argv[2] if len(sys.argv) > 2 else "23"]
    + ["-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[1]],
    check=True,
)
print(sys.argv[1], round(os.path.getsize(sys.argv[1]) / 1e6, 2), "MB")
