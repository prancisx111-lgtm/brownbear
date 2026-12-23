# Blender: bake cahaya per sudut-muka. argumen: <spp> <grup:lapis[:i/n]> ...   lapis = alam | lampu
# i/n = hanya potongan ke-i dari n, supaya satu benda besar bisa dibagi ke beberapa mesin
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import sys, time
from bl import *
import bmesh

a = sys.argv[sys.argv.index("--") + 1 :]
spp = int(a[0])
jobs = [(x.split(":") + ["0/1"])[:3] for x in a[1:]]
bpy.ops.wm.read_factory_settings(use_empty=True)
D = load()
O = {}
MAXE = {"stone": 0.5, "misc": 0.5, "slate": 1.2, "floor": 1.5}
mm = material("m")
me_ = material("e", True)
for g in ("stone", "misc", "slate", "emit", "floor", "city"):
    o = mesh(
        g,
        D[g + "V"],
        D[g + "F"],
        D[g + "A"],
        D[g + "U"] if g == "city" else None,
        weld=0 if g in ("misc", "city") else 2e-4,
    )
    O[g] = o
    b = bmesh.new()
    b.from_mesh(o.data)
    if g in MAXE:
        for it in range(6):
            E = [e for e in b.edges if e.calc_length() > MAXE[g]]
            if not E:
                break
            bmesh.ops.subdivide_edges(b, edges=E, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()
    o.data.set_sharp_from_angle(angle=math.radians(38))
    o.data.materials.append(me_ if g == "emit" else mm)
    print("##", g, len(o.data.polygons), flush=True)
s = cycles(spp, False)
s.cycles.use_adaptive_sampling = False
s.cycles.sample_clamp_indirect = 6
s.cycles.sample_clamp_direct = 60
W = world(0.5)
SU = sun(2.2, (1, 0.55, 0.26), 1.5)
LA = lamps(D["lamps"], 1.0)
s.render.bake.use_pass_direct = True
s.render.bake.use_pass_indirect = True
s.render.bake.use_pass_color = False
s.render.bake.target = "VERTEX_COLORS"


def lapis(k):
    al = k == "alam"
    W.node_tree.nodes["Background"].inputs[1].default_value = 0.5 if al else 0
    SU.hide_render = not al
    for l in LA:
        l.hide_render = al
    O["emit"].hide_render = False
    n = me_.node_tree.nodes
    for x in n:
        if x.type == "EMISSION":
            x.inputs["Strength"].default_value = 0 if al else 1


CP = {}


def salinan(o, i, dari):
    # titik sampel digeser ke dalam segitiga (82%) dan diangkat 1,5 mm supaya tepi yang menempel benda lain tidak jadi hitam
    me = o.data
    n = len(me.loops)
    V = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", V)
    I = np.empty(n, "i4")
    me.loops.foreach_get("vertex_index", I)
    N = np.empty(n * 3, "f4")
    me.corner_normals.foreach_get("vector", N)
    z = np.empty(n // 3 * 4, "f4")
    me.attributes["t"].data.foreach_get("color", z)
    a, b = (n // 3 * k // dari for k in (i, i + 1))
    I, N, z = I[a * 3 : b * 3], N.reshape(-1, 3)[a * 3 : b * 3], z[a * 4 : b * 4]
    n = len(I)
    P = V.reshape(-1, 3)[I].reshape(-1, 3, 3).astype("f8")
    c = P.mean(1, keepdims=True)
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-15
    P = c + (P - c) * 0.82 + fn[:, None] * 0.0015
    m = bpy.data.meshes.new("s")
    m.vertices.add(n)
    m.vertices.foreach_set("co", P.astype("f4").ravel())
    m.loops.add(n)
    m.loops.foreach_set("vertex_index", np.arange(n, dtype="i4"))
    m.polygons.add(n // 3)
    m.polygons.foreach_set("loop_start", np.arange(0, n, 3, dtype="i4"))
    m.polygons.foreach_set("use_smooth", np.ones(n // 3, bool))
    m.update(calc_edges=True)
    m.normals_split_custom_set(N)
    m.materials.append(mm)
    a = m.attributes.new("t", "FLOAT_COLOR", "FACE")
    a.data.foreach_set("color", z)
    q = bpy.data.objects.new("s_" + o.name, m)
    s.collection.objects.link(q)
    for v in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(q, "visible_" + v, False)
    return q


for g, k, pot in jobs:
    t = time.time()
    lapis(k)
    src = O[g]
    i, dari = map(int, pot.split("/"))
    if (g, pot) not in CP:
        for x in CP.values():
            bpy.data.objects.remove(x)
        CP.clear()
        CP[g, pot] = salinan(src, i, dari)
    o = CP[g, pot]
    me = o.data
    ca = me.color_attributes.new("L", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = ca
    me.color_attributes.render_color_index = me.color_attributes.find("L")
    for x in bpy.data.objects:
        x.select_set(x is o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="DIFFUSE")
    ca = me.color_attributes["L"]
    dst = me
    C = np.empty(len(me.loops) * 4, "f4")
    ca.data.foreach_get("color", C)
    C = C.reshape(-1, 4)[:, :3]
    me = src.data
    n = len(me.loops)
    V = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", V)
    I = np.empty(n, "i4")
    me.loops.foreach_get("vertex_index", I)
    N = np.empty(n * 3, "f4")
    me.corner_normals.foreach_get("vector", N)
    q = {}
    for at in "tp":
        z = np.empty(len(me.polygons) * 4, "f4")
        me.attributes[at].data.foreach_get("color", z)
        q[at] = z.reshape(-1, 4)[:, :3]
    out = dict(V=V.reshape(-1, 3), I=I, N=N.reshape(-1, 3), L=C, t=q["t"], p=q["p"][:, :2])
    if g == "city":
        u = np.empty(n * 2, "f4")
        me.uv_layers["u"].data.foreach_get("uv", u)
        out["U"] = u.reshape(-1, 2)
    np.savez(KERJA + f"bk_{g}_{k}_{i}.npz", **(out if i == 0 else dict(L=C)))
    dst.color_attributes.remove(ca)
    print(
        "##",
        g,
        k,
        pot,
        len(C),
        "rata",
        C.mean(0),
        "pct",
        np.percentile(C.mean(1), [1, 50, 99]),
        round(time.time() - t),
        "s",
        flush=True,
    )
