import bpy, os, sys, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
K = os.environ['K']; J = os.environ.get('J', '/root/bb-alat/kerja/')
bpy.ops.wm.open_mainfile(filepath=J + 'pria.blend')
import studio, pakaian, rekaman, topi, tokoh1

r = bpy.data.objects['pria.rig']
for o in list(bpy.data.objects):
    if o.type in ('CURVES',) and o.name.startswith('Curves'):
        bpy.data.objects.remove(o)

# pakaian
c = pakaian.pasang(J + 'celana-siap.npz', r, 'celana')
c.data.materials.append(pakaian.bahan_celana(J))
j = pakaian.pasang(J + 'jas-siap.npz', r, 'jas')
j.data.materials.append(pakaian.bahan_jas(J))

# --- diagnosa: pose dasar (tanpa gerak) ---
s0 = studio.siap(SAMP0 := 24, 700, 1050)
studio.latar(-0.003)
studio.cahaya((0, 0, 1.4))
studio.lampu('a', (2.5, -3, 3), (0, 0, 1), 260, 2.2, (1, 1, 1))
studio.lampu('b', (-3, -2, 2.2), (0, 0, 1), 90, 2.2, (0.9, 0.92, 1))
studio.kamera((0, 0, 1.1), 15, 3.0, 0.0, 50)
# cetak keadaan rangka + simpan titik terekspresi
for n in ('upperarm01.L', 'spine05', 'clavicle.L', 'lowerarm01.L'):
    pb, bd = r.pose.bones.get(n), r.data.bones.get(n)
    if pb and bd:
        print('DIAG', n, 'rest', np.round(bd.matrix_local.translation, 3),
              'pose', np.round(pb.matrix.translation, 3),
              'sama', bool(np.allclose(bd.matrix_local, pb.matrix, atol=1e-4)))
print('DIAG aksi', list(bpy.data.actions.keys()))
print('DIAG objek-mesh', sorted(o.name for o in bpy.data.objects if o.type == 'MESH'))
# simpan vertik tubuh untuk dibandingkan dengan tubuh.npz
for nama in ('pria', 'pria.high-poly'):
    ob = bpy.data.objects.get(nama)
    if not ob:
        print('DIAG tidak-ada', nama)
        continue
    print('DIAG', nama, 'hide-render', ob.hide_render, 'hide-view', ob.hide_viewport,
          'mod', [m.type for m in ob.modifiers])
    dg3 = bpy.context.evaluated_depsgraph_get()
    be = ob.evaluated_get(dg3)
    bme = be.to_mesh()
    Bv = np.empty(len(bme.vertices) * 3)
    bme.vertices.foreach_get('co', Bv)
    np.savez_compressed(K + f'diag-{nama}-verts.npz', V=Bv.reshape(-1, 3).astype('f4'))
    be.to_mesh_clear()
    print('DIAG', nama, 'vert', len(Bv) // 3)
dg = bpy.context.evaluated_depsgraph_get()
jo = bpy.data.objects['jas']
ev = jo.evaluated_get(dg)
me = ev.to_mesh()
Vd = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get('co', Vd)
Vd = Vd.reshape(-1, 3)
np.savez_compressed(K + 'diag-jas-rest.npz', V=Vd.astype('f4'))
ev.to_mesh_clear()
jo.modifiers['rangka'].show_render = False
studio.potret(K + 'diag-rest-nomod.png')
jo.modifiers['rangka'].show_render = True
studio.potret(K + 'diag-rest.png')
# jas saja (bahan jas) pada pose dasar
for nama in ('pria', 'celana'):
    o = bpy.data.objects.get(nama)
    if o:
        o.hide_render = True
studio.potret(K + 'diag-jas-bahan.png')
for nama in ('pria', 'celana'):
    o = bpy.data.objects.get(nama)
    if o:
        o.hide_render = False
# tubuh saja
jo.hide_render = True
o = bpy.data.objects.get('celana')
if o:
    o.hide_render = True
studio.potret(K + 'diag-tubuh.png')
jo.hide_render = False
if o:
    o.hide_render = False
# uji kedalaman: titik jas di sisi dalam permukaan tubuh?
from mathutils.bvhtree import BVHTree
from mathutils import Vector
dg2 = bpy.context.evaluated_depsgraph_get()
bod = bpy.data.objects['pria'].evaluated_get(dg2)
bvh = BVHTree.FromObject(bod, dg2)
neg = 0
dd = []
titik_dalam = []
for c in Vd[::7]:
    cv = Vector((float(c[0]), float(c[1]), float(c[2])))
    loc, nor, idx, dist = bvh.find_nearest(cv)
    if nor is None:
        continue
    dd.append(dist)
    if dist < 0.004:
        neg += 1
        titik_dalam.append((float(c[0]), float(c[1]), float(c[2])))
print('DIAG kedalaman n', len(dd), 'menempel<4mm:', neg,
      'p50/p90', np.round(np.percentile(dd, [50, 90]), 3))
if titik_dalam:
    a = np.array(titik_dalam)
    print('DIAG dalam-xyz min', np.round(a.min(0), 2), 'max', np.round(a.max(0), 2),
          'z-rata', round(float(a[:, 2].mean()), 2))

# gerak + tongkat + topi mengikuti kepala
G, top = tokoh1.gerak(r)
for o in bpy.data.objects:
    if o.name.startswith('topi'):
        pass
tokoh1.ikut_kepala(r, [o for o in bpy.data.objects if o.name.startswith('topi')])
tokoh1.pasang_tongkat(top)
rekaman.terapkan(r, G)

# adegan
if '--' in sys.argv:
    A = sys.argv[sys.argv.index('--') + 1:]
else:
    idx = next(i for i, a in enumerate(sys.argv) if a.endswith('rakit1.py'))
    A = sys.argv[idx + 1:]
SAMP = int(A[0]) if len(A) > 0 else 40
RW = int(A[1]) if len(A) > 1 else 900
RH = int(A[2]) if len(A) > 2 else 1400
s = studio.siap(SAMP, RW, RH)
studio.latar(-0.003)
studio.cahaya((0, 0, 1.4))
studio.lampu('a', (2.5, -3, 3), (0, 0, 1), 260, 2.2, (1, 1, 1))
studio.lampu('b', (-3, -2, 2.2), (0, 0, 1), 90, 2.2, (0.9, 0.92, 1))
studio.lampu('c', (0, 3, 1.6), (0, 0, 1), 70, 2.5, (1, 0.96, 0.9))
for L in [l for l in s.objects if l.type == 'LIGHT' and l.name.startswith('isi')]:
    bpy.data.objects.remove(L)

# bidikan: dekat, tubuh penuh, beberapa sudut
for i, (fr, ang, d, z, lens) in enumerate([
    (93, 18, 2.6, 1.02, 55),   # 3/4 sentuh topi
    (1, 0, 2.9, 1.0, 50),      # depan istirahat
    (93, -22, 2.7, 1.02, 55),  # sisi lain
    (200, 12, 3.0, 1.0, 45),   # berat pindah
]):
    s.frame_set(fr)
    studio.kamera((0, 0, z), ang, d, 0.0, lens)
    studio.potret(K + f'char{i}.png')
# close-up dada/jas
s.frame_set(93)
studio.kamera((0, 0, 1.35), 15, 1.25, 0.0, 70)
studio.potret(K + 'char4.png')

# --- diagnosa: jas saja pada frame yang sama ---
for nama in ('pria', 'celana', 'tongkat'):
    o = bpy.data.objects.get(nama)
    if o:
        o.hide_render = True
for o in bpy.data.objects:
    if o.name.startswith(('topi', 'rambut', 'janggut', 'alis', 'bulu')):
        o.hide_render = True
s.frame_set(93)
studio.kamera((0, 0, 1.1), 15, 3.0, 0.0, 50)
studio.potret(K + 'diag-jas93.png')
print('SELESAI')
