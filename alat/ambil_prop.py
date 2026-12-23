# Blender: ambil model CC0 Poly Haven -> npz (V, F, warna per sisi), disederhanakan
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import bpy, numpy as np, os

A = KERJA + "models/"
O = KERJA + "prop/"
os.makedirs(O, exist_ok=True)
CF = {  # nama: (rasio, saring)
    "street_lamp_01": 0.13,
    "street_lamp_02": 0.1,
    "horse_statue_01": 0.4,
    "tea_set_01": 0.12,
    "wine_bottles_01": 0.08,
    "potted_plant_01": 0.2,
    "potted_plant_02": 0.55,
    "standing_chalkboard_01": 1,
}


def img(mat):
    if not mat or not mat.use_nodes:
        return None, None
    b = [n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
    if not b:
        return None, None
    s = b[0].inputs["Base Color"]
    c = np.array(s.default_value)[:3]
    if s.is_linked:
        n = s.links[0].from_node
        while n.type != "TEX_IMAGE":
            L = [i for i in n.inputs if i.is_linked]
            if not L:
                return None, c
            n = L[0].links[0].from_node
        im = n.image
        w, h = im.size
        p = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(p)
        return p.reshape(h, w, 4)[..., :3], c
    return None, c


for m, rt in CF.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f"{A}{m}/{m}.gltf")
    dg = None
    out = {}
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        r = rt
        if "pebbles" in o.name:
            r = 0.02
        if "dirt" in o.name:
            r = 0.01
        if "_leaves" in o.name and m == "potted_plant_01":
            r = 0.1
        if o.name.endswith("_pot") or "stem" in o.name:
            r = 0.3
        if r < 1:
            # las dulu supaya penyederhanaan rapi
            bpy.context.view_layer.objects.active = o
            w = o.modifiers.new("w", "WELD")
            w.merge_threshold = 1e-5
            d = o.modifiers.new("d", "DECIMATE")
            d.ratio = r
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        me.calc_loop_triangles()
        n = len(me.vertices)
        V = np.empty(n * 3)
        me.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3)
        M = np.array(o.matrix_world)
        V = V @ M[:3, :3].T + M[:3, 3]
        t = len(me.loop_triangles)
        F = np.empty(t * 3, int)
        me.loop_triangles.foreach_get("vertices", F)
        F = F.reshape(-1, 3)
        L = np.empty(t * 3, int)
        me.loop_triangles.foreach_get("loops", L)
        mi = np.empty(t, int)
        me.loop_triangles.foreach_get("material_index", mi)
        uv = np.empty(len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)[L].reshape(-1, 3, 2).mean(1)
        C = np.zeros((t, 3))
        for k, ma in enumerate(o.data.materials):
            I, c = img(ma)
            s = mi == k
            if I is not None:
                h, w = I.shape[:2]
                x = (uv[s, 0] % 1 * w).astype(int) % w
                y = (uv[s, 1] % 1 * h).astype(int) % h
                q = I[y, x]
                q = np.where(q <= 0.04045, q / 12.92, ((q + 0.055) / 1.055) ** 2.4)
                C[s] = q
            elif c is not None:
                C[s] = c
        nm = np.array([ma.name for ma in o.data.materials])[mi]
        k = o.name
        out[k + "|V"] = V
        out[k + "|F"] = np.hstack([F, F[:, 2:]])
        out[k + "|C"] = C
        out[k + "|M"] = nm
        print("##", k, t, C.mean(0).round(3))
    np.savez_compressed(O + m + ".npz", **out)
