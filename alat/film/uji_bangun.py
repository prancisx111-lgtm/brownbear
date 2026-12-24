# uji_bangun.py : bangun pria.blend lengkap (tubuh, wajah, rambut, janggut, topi) ke $J
import bpy, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
J = os.environ.get('J', '/root/bb-alat/kerja/')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
import pria, studio, topi
T = ((0, -0.050, 1.826), 0.0825, 0.106)
b, r, m = pria.lengkap((topi.letak(T[0], -5), T[1], T[2]))
topi.topi(*T, miring=-5)
s = studio.siap(32, 700, 860); t = (0, -0.10, 1.79); studio.cahaya(t)
bpy.ops.wm.save_as_mainfile(filepath=J + 'pria.blend')
print('TERSIMPAN', J + 'pria.blend', 'objek', len(bpy.data.objects))
