import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jalur import KERJA
import bpy, numpy as np, math, sys
from mathutils import Vector

SUN_AZ = math.radians(28)
SUN_EL = math.radians(9)


def load():
    return np.load(KERJA + "geo.npz")


def rapikan_sisi(F, A):
    """Segi empat yang dua titiknya sama dijadikan segitiga, sisi yang gepeng atau kembar dibuang.

    Tanpa ini Blender bisa berhenti mendadak di mesin 4 CPU ke atas. Sisi segitiga ditulis (a, b, c, c).
    """
    hasil, baris, ada = [], [], set()
    for i, f in enumerate(F.tolist()):
        u = [v for k, v in enumerate(f) if v != f[k - 1]]
        kunci = tuple(sorted(u))
        if len(u) < 3 or len(set(u)) < len(u) or kunci in ada:
            continue
        ada.add(kunci)
        hasil.append(u if len(u) == 4 else u + u[-1:])
        baris.append(i)
    return np.array(hasil, F.dtype), A[baris]


def mesh(name, V, F, A, U=None, weld=2e-4, ang=38):
    F, A = rapikan_sisi(F, A)
    tri = F[:, 2] == F[:, 3]
    n = len(F)
    cnt = np.where(tri, 3, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype("f4").ravel())
    L = F.ravel()[(np.stack([np.ones(n, bool)] * 3 + [~tri], 1)).ravel()]
    me.loops.add(len(L))
    me.loops.foreach_set("vertex_index", L)
    st = np.r_[0, np.cumsum(cnt)[:-1]]
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", st)
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    me.update(calc_edges=True)
    for k, i in (("t", slice(0, 3)), ("p", slice(3, 5))):
        a = me.attributes.new(k, "FLOAT_COLOR", "FACE")
        c = np.ones((n, 4), "f4")
        q = A[:, i]
        c[:, : q.shape[1]] = q
        a.data.foreach_set("color", c.ravel())
    if U is not None:
        uv = me.uv_layers.new(name="u")
        uv.data.foreach_set("uv", U[L].astype("f4").ravel())
    if me.validate():
        print("## peringatan: bentuk", name, "masih punya sisi rusak", flush=True)
    if weld:
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
        bm.to_mesh(me)
        bm.free()
    me.set_sharp_from_angle(angle=math.radians(ang))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def material(name, emit=False, full=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = m.node_tree.nodes
    L = m.node_tree.links
    N.clear()
    o = N.new("ShaderNodeOutputMaterial")
    a = N.new("ShaderNodeAttribute")
    a.attribute_name = "t"
    if emit:
        s = N.new("ShaderNodeEmission")
        L.new(a.outputs["Color"], s.inputs["Color"])
    elif full:
        s = N.new("ShaderNodeBsdfPrincipled")
        s.inputs["Specular IOR Level"].default_value = 0.3
        p = N.new("ShaderNodeAttribute")
        p.attribute_name = "p"
        x = N.new("ShaderNodeSeparateColor")
        L.new(p.outputs["Color"], x.inputs[0])
        L.new(x.outputs[0], s.inputs["Roughness"])
        L.new(x.outputs[1], s.inputs["Metallic"])
        L.new(a.outputs["Color"], s.inputs["Base Color"])
    else:
        s = N.new("ShaderNodeBsdfDiffuse")
        L.new(a.outputs["Color"], s.inputs["Color"])
    L.new(s.outputs[0], o.inputs[0])
    return m


def world(strength=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    N = w.node_tree.nodes
    L = w.node_tree.links
    t = N.new("ShaderNodeTexEnvironment")
    t.image = bpy.data.images.load(KERJA + "langit_bl.hdr")
    L.new(t.outputs[0], N["Background"].inputs[0])
    N["Background"].inputs[1].default_value = strength
    w.cycles.sampling_method = "MANUAL"
    w.cycles.sample_map_resolution = 512
    return w


def sun(e=3.2, col=(1, 0.62, 0.32), ang=1.2):
    l = bpy.data.lights.new("sun", "SUN")
    l.energy = e
    l.color = col
    l.angle = math.radians(ang)
    o = bpy.data.objects.new("sun", l)
    bpy.context.scene.collection.objects.link(o)
    d = Vector((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def lamps(Q, k=1.0):
    r = []
    for q in Q:
        l = bpy.data.lights.new("l", "POINT")
        l.energy = float(q[3]) * k
        l.color = q[4:7]
        l.shadow_soft_size = float(q[7])
        o = bpy.data.objects.new("l", l)
        o.location = q[:3]
        bpy.context.scene.collection.objects.link(o)
        r.append(o)
    return r


def cycles(spp, denoise=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = spp
    s.cycles.use_denoising = denoise
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 4
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.render.threads_mode = "FIXED"
    s.render.threads = 2
    s.cycles.use_adaptive_sampling = True
    s.cycles.sample_clamp_indirect = 8
    return s
