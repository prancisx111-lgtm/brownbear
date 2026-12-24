import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import pas, numpy as np

TUBUH = os.environ.get('TUBUH', '/var/tmp/k/tubuh.npz')
D = os.environ.get('D', '/var/tmp/b3/pakai/')
WARNA = os.environ.get('WARNA', '/var/tmp/k/jas-w')

t = pas.Tubuh(TUBUH)
ply = sys.argv[1] if len(sys.argv) > 1 else '/var/tmp/b3/51490281202/bentuk-jas-3/jas-3.ply'
V, F, w = pas.jas(t, ply)
V = pas.licinkan(V, F, 30)
R = pas.ke_dasar(t, V, w)
W, g = w
W = np.where(W < .004, 0, W)
W /= W.sum(1, keepdims=True)
q = pas.foto(V, F, {0: WARNA + '-0.png', 180: WARNA + '-180.png'}, 1.20, 2.15)
k = np.clip(1 - np.maximum(q[0][1], q[180][1]), 0, 1)  # tepi = rongga bayangan
np.savez_compressed(D + 'jas-siap.npz',
                    P=R.astype('f4'), F=F.astype('i4'), W=W.astype('f4'), B=np.array(t.nama)[g],
                    a_letak=V.astype('f4'), a_kulit=k,
                    a_uv0=q[0][0], a_w0=q[0][1], a_uv180=q[180][0], a_w180=q[180][1])
print('jas-siap', R.shape, 'kulit min/max', round(float(k.min()), 3), round(float(k.max()), 3))
