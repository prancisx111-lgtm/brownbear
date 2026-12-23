# Blender: peta cahaya lantai, 3 arah basis x 2 lapis, dirender ortografis dari atas + denoise
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import sys, time
from bl import *

# argumen: <sampel> <alam|lampu> <arah 0-2> <paruh 0-1>
spp, KK, II, PARUH = int(sys.argv[-4]), sys.argv[-3], int(sys.argv[-2]), int(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
D = load()
m = material("m", full=True)
e = material("e", True)
O = {}
for g in ("stone", "misc", "slate", "emit", "floor"):
    A = D[g + "A"]
    if g == "city":
        A = np.hstack([A[:, :3], np.tile([0.8, 0], (len(A), 1))])
    o = mesh(g, D[g + "V"], D[g + "F"], A, None, weld=0 if g in ("misc", "city") else 2e-4)
    o.data.materials.append(e if g == "emit" else m)
    O[g] = o
    o.visible_camera = g == "floor"
f = bpy.data.materials.new("f")
f.use_nodes = True
N = f.node_tree.nodes
L = f.node_tree.links
N.clear()
out = N.new("ShaderNodeOutputMaterial")
mix = N.new("ShaderNodeMixShader")
lp = N.new("ShaderNodeLightPath")
w = N.new("ShaderNodeBsdfDiffuse")
w.inputs[0].default_value = (1, 1, 1, 1)
r = N.new("ShaderNodeBsdfDiffuse")
r.inputs[0].default_value = (0.17, 0.15, 0.13, 1)
nn = N.new("ShaderNodeCombineXYZ")
L.new(nn.outputs[0], w.inputs["Normal"])
L.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
L.new(r.outputs[0], mix.inputs[1])
L.new(w.outputs[0], mix.inputs[2])
L.new(mix.outputs[0], out.inputs[0])
O["floor"].data.materials.clear()
O["floor"].data.materials.append(f)
s = cycles(spp)
W = world(0.5)
SU = sun(2.2, (1, 0.55, 0.26), 1.5)
LA = lamps(D["lamps"], 1.0)
x0, x1, y0, y1 = -6.5, 7.0, -13.5, 15.1
c = bpy.data.cameras.new("c")
c.type = "ORTHO"
o = bpy.data.objects.new("c", c)
s.collection.objects.link(o)
s.camera = o
# 4 pita bertumpuk 24 px, 2 pita per paruh, supaya denoiser muat di RAM 2 GB
WX, H, NB, OV = 725, 1536, 4, 24
px = (y1 - y0) / H
hb = H // NB + 2 * OV
c.sensor_fit = "VERTICAL"
c.ortho_scale = hb * px
s.render.resolution_x = WX
s.render.resolution_y = hb
s.cycles.denoising_prefilter = "FAST"
s.render.image_settings.file_format = "OPEN_EXR"
s.render.image_settings.color_depth = "32"
s.view_settings.view_transform = "Standard"
B = [(math.sqrt(2 / 3), 0, 3**-0.5), (-(6**-0.5), 2**-0.5, 3**-0.5), (-(6**-0.5), -(2**-0.5), 3**-0.5)]
for k in (KK,):
    al = k == "alam"
    W.node_tree.nodes["Background"].inputs[1].default_value = 0.5 if al else 0
    SU.hide_render = not al
    for l in LA:
        l.hide_render = al
    for x in e.node_tree.nodes:
        if x.type == "EMISSION":
            x.inputs["Strength"].default_value = 0 if al else 1
    for i, b in [(II, B[II])]:
        t = time.time()
        for j in range(3):
            nn.inputs[j].default_value = b[j]
        F = []
        for n in range(PARUH * 2, PARUH * 2 + 2):
            o.location = ((x0 + x1) / 2, y0 + (n + 0.5) * (H // NB) * px, 30)
            p = KERJA + f"lt_tmp.exr"
            s.render.filepath = p
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(p)
            im.colorspace_settings.name = "Non-Color"
            w_, h_ = im.size
            q = np.empty(w_ * h_ * 4, "f4")
            im.pixels.foreach_get(q)
            bpy.data.images.remove(im)
            F.append(q.reshape(h_, w_, 4)[OV:-OV, :, :3])
        F = np.concatenate(F)
        np.save(KERJA + f"lt_{k}_{i}_{PARUH}.npy", F)
        print("##", k, i, PARUH, F.shape, F.mean((0, 1)), round(time.time() - t), "s", flush=True)
