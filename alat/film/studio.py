"""Studio potret untuk memeriksa satu tokoh: lampu, latar, kamera."""

import math

import bpy
from mathutils import Vector


def siap(sampel=48, lebar=900, tinggi=1200):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = sampel, True, 0.02
    c.use_denoising, c.denoising_quality, c.denoising_prefilter = True, "BALANCED", "FAST"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 6, 3, 3, 24
    c.sample_clamp_indirect = 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = lebar, tinggi, 100
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("studio")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.34, 0.42, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    return s


def lampu(nama, letak, arah, watt, lebar, warna):
    d = bpy.data.lights.new(nama, "AREA")
    d.energy, d.size, d.color = watt, lebar, warna
    o = bpy.data.objects.new(nama, d)
    o.location = letak
    o.rotation_euler = (Vector(arah) - Vector(letak)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def cahaya(t):
    """Cahaya senja: hangat dari samping depan, dingin dari sisi lain, garis terang di belakang."""
    x, y, z = t
    lampu("utama", (x + 1.7, y - 2.0, z + 1.1), t, 95, 1.1, (1.0, 0.83, 0.66))
    lampu("isi", (x - 2.2, y - 1.8, z + 0.1), t, 28, 2.2, (0.66, 0.78, 1.0))
    lampu("tepi", (x - 1.3, y + 2.2, z + 1.3), t, 150, 0.7, (1.0, 0.72, 0.5))
    lampu("tepi2", (x + 2.0, y + 1.8, z + 0.6), t, 60, 0.7, (0.7, 0.8, 1.0))


def latar(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, z))
    o = bpy.context.object
    m = bpy.data.materials.new("latar")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.10, 0.12, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
    o.data.materials.append(m)


def kamera(t, sudut, jarak, naik=0.0, lensa=85, bukaan=None):
    """Kamera mengitari t; sudut 0 = tepat di depan."""
    s = bpy.context.scene
    a = math.radians(sudut - 90)
    o = s.camera
    if not o:
        o = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
        s.collection.objects.link(o)
        s.camera = o
    o.location = (t[0] + math.cos(a) * jarak, t[1] + math.sin(a) * jarak, t[2] + naik)
    o.rotation_euler = (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.lens = lensa
    o.data.clip_start = 0.05
    if bukaan:
        o.data.dof.use_dof = True
        o.data.dof.focus_distance = jarak - 0.09
        o.data.dof.aperture_fstop = bukaan
    return o


def potret(berkas):
    s = bpy.context.scene
    s.render.filepath = berkas
    bpy.ops.render.render(write_still=True)
