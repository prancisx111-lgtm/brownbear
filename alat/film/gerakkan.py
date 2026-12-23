"""Hitung gerak tokoh dan kain, simpan titiknya per frame. argumen: <frame,frame,...>"""

import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import panggung
from jalur import KERJA

OUT = KERJA + "film/titik/"
os.makedirs(OUT, exist_ok=True)
FRAME = sorted(int(x) for x in sys.argv[1].split(","))
for q in panggung.POTONG:
    I = [f - q["mulai"] for f in FRAME if q["mulai"] <= f < q["mulai"] + q["n"]]
    if not I or not q.get("tokoh"):
        continue
    t0 = time.time()
    main = panggung.pemain(q)
    for i in I:
        S = {}
        for n, m in main.items():
            for j, awal in ((i - 1, "0"), (i, "1")):
                for k, v in m.titik_semua(j).items():
                    S[f"{awal}/{k if '|' in k else n + '|' + k}"] = v.astype("f4")
            if n == q.get("fokus"):
                tl = q.get("fokus_tulang", "head")
                S["fokus"] = m.P[i + panggung.PRA, m.ix[tl]] + (0, 0, 0.08 if tl == "head" else 0)
        np.savez(f"{OUT}{q['mulai'] + i:04d}.npz", **S)
    print("##", q["nama"], len(I), "frame", round(time.time() - t0), "s", flush=True)
