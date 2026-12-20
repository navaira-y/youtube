# 3D pipeline proof (not the requested finished demo)

This is an 8-second, low-resolution Blender Cycles test of a genuinely skinned 3D character with a looping skeletal idle animation and moving 3D camera. It uses the existing US-English narration as a temporary soundtrack. The character does not have lip sync and is not the approved narrator design. The office, lighting, character acting and visual quality do **not** meet the requested two-minute cartoon demo. Do not publish this test as the finished video.

`build_scene.py` builds the editable `scene_test.blend`; `render_test.py` renders the short proof. Requires Blender / bpy 4.3, an appropriate graphics runtime for Blender, and FFmpeg for muxing. The proof was rendered in CPU Cycles, not in a real-time engine. It does not contain the earlier 2D assets or change them.

Character: Quaternius Animated Men, CC0 1.0, obtained from `https://github.com/kendrekaran/striker-3d/blob/main/assets/player.glb`. See `assets/LICENSE-quaternius.txt`. Narration is the existing project audio.
