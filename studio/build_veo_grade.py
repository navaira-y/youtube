#!/usr/bin/env python3
"""
High-Speed Native Hardware FFmpeg Filtergraph Compositor
Builds the 6 Hollywood/Veo cinematic scenes with:
- True 2.5D Ken Burns zoom-ins, pans, and drifts
- Exact timing matching the 56.59s narrative audio master
- Subtitle burnt-in with stylish styling
"""
import os, subprocess, json
import imageio_ffmpeg

ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()

# Scene definitions with exact start/end and pan/zoom commands
scenes = [
    # 0.0s - 7.0s: 3D Globe dive into Oklahoma Panhandle
    {"img": "studio/assets/v2_scenes/scene_intro_globe.png", "dur": 7.0, "zoom": "min(zoom+0.0012,1.25)", "x": "iw/2-(iw/zoom/2)", "y": "ih/2-(ih/zoom/2)"},
    # 7.0s - 14.5s: Smug Texas Cowboy on relief map
    {"img": "studio/assets/v2_scenes/scene_texas_smug_map.png", "dur": 7.5, "zoom": "min(zoom+0.0010,1.20)", "x": "iw/2-(iw/zoom/2)", "y": "ih/2-(ih/zoom/2)"},
    # 14.5s - 27.5s: Sweating Texas sawing off top border
    {"img": "studio/assets/v2_scenes/scene_texas_sawing.png", "dur": 13.0, "zoom": "min(zoom+0.0008,1.18)", "x": "iw/2-(iw/zoom/2)+sin(time*25)*10", "y": "ih/2-(ih/zoom/2)+cos(time*20)*6"},
    # 27.5s - 38.5s: Kansas door slam ('NO THANKS')
    {"img": "studio/assets/v2_scenes/scene_door_slam.png", "dur": 11.0, "zoom": "min(zoom+0.0010,1.20)", "x": "iw/2-(iw/zoom/2)", "y": "ih/2-(ih/zoom/2)"},
    # 38.5s - 49.0s: Outlaw in lawn chair in 1880s desert
    {"img": "studio/assets/v2_scenes/scene_outlaw_lawnchair.png", "dur": 10.5, "zoom": "min(zoom+0.0009,1.18)", "x": "iw/2-(iw/zoom/2)+time*8", "y": "ih/2-(ih/zoom/2)"},
    # 49.0s - 56.59s: Congressional Gavel smash & Oklahoma holding panhandle
    {"img": "studio/assets/v2_scenes/scene_congress_dump.png", "dur": 7.59, "zoom": "min(zoom+0.0012,1.22)", "x": "iw/2-(iw/zoom/2)", "y": "ih/2-(ih/zoom/2)"},
]

# Create temporary video clips for each scene
clip_files = []
for i, s in enumerate(scenes):
    out_clip = f"/tmp/scene_clip_{i}.mp4"
    dur_frames = int(s["dur"] * 30)
    # 1080x1920 crop and zoompan
    vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='{s['zoom']}':x='{s['x']}':y='{s['y']}':d={dur_frames}:s=1080x1920:fps=30"
    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1",
        "-i", s["img"],
        "-vf", vf,
        "-t", str(s["dur"]),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        out_clip
    ]
    subprocess.run(cmd, check=True)
    clip_files.append(out_clip)
    print(f"Generated clip {i}: {s['dur']}s")

# Concat clips
with open("/tmp/clips_concat.txt", "w") as f:
    for c in clip_files:
        f.write(f"file '{c}'\n")

concat_mp4 = "/tmp/raw_visuals.mp4"
subprocess.run([ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", "/tmp/clips_concat.txt", "-c", "copy", concat_mp4], check=True)
print("Concatenated all visual scenes!")

# Final composite with audio & subtitles
final_mp4 = "videos/02-oklahoma-panhandle/final_short.mp4"
audio_file = "videos/02-oklahoma-panhandle/audio_final.mp3"

# Subtitle SRT generation
with open("videos/02-oklahoma-panhandle/timeline.json") as f:
    timeline = json.load(f)["clauses"]

def format_srt_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

with open("/tmp/subs.srt", "w") as f:
    for idx, c in enumerate(timeline, start=1):
        f.write(f"{idx}\n")
        f.write(f"{format_srt_time(c['start'])} --> {format_srt_time(c['end'])}\n")
        f.write(f"{c['text']}\n\n")

# Burnt-in styled subtitles with drawtext or subtitles filter
# Using subtitles filter with stylish styling: bold yellow/white font, dark outline, elevated position
sub_style = "subtitles=/tmp/subs.srt:force_style='FontName=Arial,FontSize=20,Bold=1,PrimaryColour=&H00FFFFFF,SecondaryColour=&H0000FFFF,OutlineColour=&H00000000,BackColour=&H80000000,BorderStyle=3,Outline=2,Shadow=2,Alignment=2,MarginV=120'"

cmd = [
    ffmpeg_bin, "-y",
    "-i", concat_mp4,
    "-i", audio_file,
    "-vf", sub_style,
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "18",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-movflags", "+faststart",
    final_mp4
]
subprocess.run(cmd, check=True)
print(f"SUCCESS! Finished master video -> {final_mp4}")
