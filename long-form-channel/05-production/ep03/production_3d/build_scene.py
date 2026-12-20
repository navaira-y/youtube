"""3D test scene. Run with Blender's Python (bpy 4.3), CPU Cycles."""
import bpy, math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(P/'assets/quaternius_man.glb'))
if bpy.data.objects.get('Icosphere'):bpy.data.objects.remove(bpy.data.objects['Icosphere'],do_unlink=True)
root=bpy.data.objects['RootNode'];root.scale=(.38,)*3
arm=bpy.data.objects['HumanArmature'];idle=next(a for a in bpy.data.actions if '|Man_Idle_' in a.name);arm.animation_data.action=idle
for fc in idle.fcurves:fc.modifiers.new('CYCLES')
def color(name,col):
 m=bpy.data.materials.get(name)
 if m:
  m.diffuse_color=(*col,1)
  if m.use_nodes:
   shader=m.node_tree.nodes.get('Principled BSDF')
   if shader:shader.inputs['Base Color'].default_value=(*col,1)
for n,c in [('Shirt2',(.025,.22,.19)),('Shirt',(.8,.48,.08)),('Skin',(.82,.58,.42)),('Pants',(.10,.12,.15)),('Hair',(.035,.022,.018)),('Hair2',(.035,.022,.018))]:color(n,c)
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);return m
def cube(name,loc,scale,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
floor=mat('Warm floor',(.45,.32,.23)); wall=mat('Warm wall',(.67,.72,.69));desk=mat('Desk wood',(.5,.29,.16));dark=mat('Slate',(.035,.06,.075));window=mat('Window blue',(.30,.51,.6));white=mat('Whiteboard',(.8,.81,.75));paper=mat('Paper',(.85,.78,.65))
cube('floor',(0,0,-.04),(12,12,.08),floor);cube('back wall',(0,3.5,2.0),(12,.15,4),wall)
for x in [-3,0,3]:
 cube('windowframe',(x,3.39,2.5),(2.5,.05,2.1),dark);cube('window',(x,3.34,2.5),(2.3,.03,1.9),window)
cube('whiteboard',(2.3,3.2,1.8),(2.0,.08,1.2),white)
for x in [-2.7,2.8]:
 cube('desktop',(x,1.1,.85),(2.1,1.0,.1),desk)
 for dx in [-.8,.8]:
  for dy in [-.36,.36]:cube('desk leg',(x+dx,1.1+dy,.4),(.08,.08,.8),dark)
 cube('monitor',(x,1.17,1.2),(.8,.12,.5),dark);cube('monitor stand',(x,1.2,1.0),(.09,.1,.25),dark)
bpy.ops.object.camera_add(location=(0,-7.4,2.15));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=4.5;bpy.context.scene.camera=cam
for loc,power,size in [((0,-4,5),800,5),((-4,0,4),500,4),((3,2,4),350,3)]:
 bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.rotation_euler=(Vector((0,0,1))-l.location).to_track_quat('-Z','Y').to_euler()
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x=768;s.render.resolution_y=432;s.render.resolution_percentage=100;s.world=bpy.data.worlds.new('World');s.world.color=(.3,.3,.3);s.view_settings.view_transform='AgX';s.frame_set(24)
s.render.image_settings.file_format='PNG';s.render.filepath=str(P/'test_frame.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'scene_test.blend'))
