# rata.py <pakai.npz> <keluaran> <zc> <tinggi> <sudut,sudut> : foto ortografis berkas pakaian, cahaya rata
import bpy,sys,math,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]
d=np.load(A[0]); bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
me=bpy.data.meshes.new('a'); V,F=d['foto'],d['F']; me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype('i4')); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype='i4')); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.update(calc_edges=True)
o=bpy.data.objects.new('a',me); s=bpy.context.scene; s.collection.objects.link(o)
m=bpy.data.materials.new('a'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; g=float(A[5]) if len(A)>5 else .18; p.inputs['Base Color'].default_value=(g,g*.98,g*.96,1); p.inputs['Roughness'].default_value=.75; me.materials.append(m)
s.render.engine='CYCLES'; s.cycles.samples=64; s.cycles.use_denoising=False; H=float(A[3]); s.render.resolution_x,s.render.resolution_y=1024,1536; s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=H; c.sensor_fit='VERTICAL'; co=bpy.data.objects.new('c',c); s.collection.objects.link(co); s.camera=co
for a in A[4].split(','):
    r=math.radians(float(a)-90); D=Vector((math.cos(r),math.sin(r),0)); co.location=Vector((0,0,float(A[2])))+D*4; co.rotation_euler=(-D).to_track_quat('-Z','Y').to_euler()
    L=bpy.data.lights.new('l','SUN'); L.energy=1.6; L.angle=.6; lo=bpy.data.objects.new('l',L); s.collection.objects.link(lo); r2=r-math.radians(30); lo.rotation_euler=(-Vector((math.cos(r2),math.sin(r2),1.0))).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=f'{A[1]}-{a}.png'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(lo)
