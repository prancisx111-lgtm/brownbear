import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import pas, numpy as np

TUBUH = os.environ.get('TUBUH', '/var/tmp/k/tubuh.npz')
OUT = os.environ.get('JAS_NPZ', '/var/tmp/b3/pakai/jas.npz')

t = pas.Tubuh(TUBUH)
ply = sys.argv[1]
V, F, w = pas.jas(t, ply, simpan_dbg=os.path.join(os.path.dirname(OUT) or ".", "jas-dbg.npz"))
W, g = w
W = np.where(W < .004, 0, W)
W /= W.sum(1, keepdims=True)
np.savez_compressed(OUT,
                    foto=V.astype('f4'), P=V.astype('f4'), F=F.astype('i4'),
                    W=W.astype('f4'), B=np.array(t.nama)[g])
print('jas.npz', V.shape, 'z', round(float(V[:, 2].min()), 3), '..', round(float(V[:, 2].max()), 3),
      'x', round(float(V[:, 0].min()), 3), '..', round(float(V[:, 0].max()), 3))
