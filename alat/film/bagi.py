"""Bagi frame film ke beberapa mesin, tiap mesin dapat rentang berurutan yang bebannya setara. argumen: <mesin> <jumlah>"""

import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import panggung

BEBAN = {"awan": 0.5, "kota": 1.35}
m, n = int(sys.argv[1]), int(sys.argv[2])
w = [BEBAN.get(q["nama"], 1.25) for q in panggung.POTONG for _ in range(q["n"])]
total, jumlah = sum(w), 0.0
R = []
for f, x in enumerate(w):
    if int(min(jumlah / total * n, n - 1)) == m:
        R.append(f)
    jumlah += x
print(",".join(map(str, R)))
