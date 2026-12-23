import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import bpy, numpy as np


def t(s, font, ex, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = bpy.data.curves.new("t", "FONT")
    c.body = s
    c.font = bpy.data.fonts.load(font)
    c.size = 1
    c.extrude = ex
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.resolution_u = 3
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices])
    F = np.array([l.vertices for l in me.loop_triangles])
    np.savez(KERJA + "prop/" + name + ".npz", V=V, F=np.hstack([F, F[:, 2:]]))
    print("##", name, len(F), V.min(0), V.max(0))


A = KERJA
t("CAFÉ DE L'ÉCHO", A + "Federo-Regular.ttf", 0.03, "teks_kafe")
t(
    "Café de l'Écho\n\nChocolat chaud\nThé  ·  Café\nVin de la maison\n\nce soir :\nmusique",
    A + "Tangerine-Bold.ttf",
    0,
    "teks_papan",
)
