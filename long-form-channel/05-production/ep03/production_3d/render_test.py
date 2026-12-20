"""Render a short 3D rig test; not the final production video."""
import bpy
from pathlib import Path
P=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(P/'scene_test.blend'))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=2;s.render.resolution_x=480;s.render.resolution_y=270;s.render.resolution_percentage=100;s.render.fps=12
s.frame_start=1;s.frame_end=96;s.render.image_settings.file_format='PNG';s.render.filepath=str(P/'frames/frame_')
cam=s.camera;cam.data.ortho_scale=3.1
cam.location.x=-0.15;cam.keyframe_insert(data_path='location',frame=1)
cam.location.x=0.15;cam.keyframe_insert(data_path='location',frame=96)
bpy.ops.render.render(animation=True)
