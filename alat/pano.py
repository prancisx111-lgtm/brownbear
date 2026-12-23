# Blender: panorama 360 dari tengah teras, 2 lapis, untuk pantulan
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import sys, time
from bl import *

spp, KK = int(sys.argv[-2]), sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
D = load()
m = material("m", full=True)
e = material("e", True)
for g in ("stone", "misc", "slate", "emit", "floor", "city"):
    A = D[g + "A"]
    if g == "city":
        A = np.hstack([A[:, :3], np.tile([0.8, 0], (len(A), 1))])
    o = mesh(g, D[g + "V"], D[g + "F"], A, None, weld=0 if g in ("misc", "city") else 2e-4)
    o.data.materials.append(e if g == "emit" else m)
s = cycles(spp)
W = world(0.5)
SU = sun(2.2, (1, 0.55, 0.26), 1.5)
LA = lamps(D["lamps"], 1.0)
c = bpy.data.cameras.new("c")
c.type = "PANO"
c.panorama_type = "EQUIRECTANGULAR"
c.clip_end = 5000
o = bpy.data.objects.new("c", c)
o.location = (0.6, 1.2, 2.0)
o.rotation_euler = (math.pi / 2, 0, 0)
s.collection.objects.link(o)
s.camera = o
s.render.resolution_x = 1024
s.render.resolution_y = 512
s.render.image_settings.file_format = "OPEN_EXR"
s.render.image_settings.color_depth = "32"
s.view_settings.view_transform = "Standard"
for k in (KK,):
    al = k == "alam"
    W.node_tree.nodes["Background"].inputs[1].default_value = 0.5 if al else 0
    SU.hide_render = not al
    for l in LA:
        l.hide_render = al
    for x in e.node_tree.nodes:
        if x.type == "EMISSION":
            x.inputs["Strength"].default_value = 0 if al else 1
    t = time.time()
    p = KERJA + f"pano_{k}.exr"
    s.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p)
    im.colorspace_settings.name = "Non-Color"
    q = np.empty(1024 * 512 * 4, "f4")
    im.pixels.foreach_get(q)
    np.save(p[:-4] + ".npy", q.reshape(512, 1024, 4)[::-1, :, :3])
    print("##", k, round(time.time() - t), flush=True)
