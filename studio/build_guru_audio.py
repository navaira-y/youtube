import subprocess
import os
import json

clips = [f'/tmp/clip_clean_{i}.mp3' for i in range(7)]

# 1. Use concat demuxer
with open("/tmp/guru_concat.txt", "w") as f:
    for c in clips:
        f.write(f"file '{c}'\n")

cmd_concat = "ffmpeg -y -f concat -safe 0 -i /tmp/guru_concat.txt -c copy /tmp/vo_guru_full.mp3"
subprocess.run(cmd_concat, shell=True, check=True)

durations = []
for c in clips:
    p = subprocess.run(['ffmpeg', '-i', c], capture_output=True, text=True)
    for line in p.stderr.splitlines():
        if 'Duration:' in line:
            dur_str = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = dur_str.split(':')
            dur = int(h)*3600 + int(m)*60 + float(s)
            durations.append(dur)
            break

total_vo_dur = sum(durations)
print(f"Total voiceover duration: {total_vo_dur:.2f}s")

# 2. Ambient Tension sound bed
cmd_bed = f"""
ffmpeg -y -f lavfi -i "sine=frequency=55:duration={total_vo_dur + 1.0}" \
-f lavfi -i "sine=frequency=110:duration={total_vo_dur + 1.0}" \
-f lavfi -i "anoisesrc=d={total_vo_dur + 1.0}:c=pink:r=24000:a=0.015" \
-filter_complex "[0:a]volume=0.08[b1];[1:a]volume=0.04[b2];[2:a]lowpass=f=400[noise];[b1][b2][noise]amix=inputs=3" \
-c:a libmp3lame /tmp/cinematic_drone.mp3
"""
subprocess.run(cmd_bed, shell=True, check=True)

# 3. Master audio mix
cmd_mix = """
ffmpeg -y -i /tmp/vo_guru_full.mp3 -i /tmp/cinematic_drone.mp3 \
-filter_complex "[0:a]volume=1.35[vo];[1:a]volume=0.35[drone];[vo][drone]amix=inputs=2:duration=first:dropout_transition=2" \
-c:a libmp3lame -b:a 192k videos/02-point-roberts/audio_final.mp3
"""
subprocess.run(cmd_mix, shell=True, check=True)

# 4. Timeline data
current_t = 0.0
timeline_beats = []
texts = [
    "These American kids have to clear armed international customs four times every day, just to go to high school.",
    "Welcome to Point Roberts, Washington—a chunk of the US accidentally stranded south of Canada.",
    "In 1846, diplomats drew the forty-ninth parallel border without looking at an actual coastline map.",
    "The line sliced clean through this peninsula, trapping an American town with zero roads to the rest of the country.",
    "To buy milk, see a doctor, or ride the school bus, residents must cross into Canada and re-enter the US. By graduation, these kids have more border stamps than international diplomats.",
    "The silver lining? It is virtually crime-free. Because if you rob a store here, your only getaway route is waiting in customs to declare your stolen cash.",
    "Which means the only people bold enough to cross this international border every single day... are the American high schoolers..."
]

for i, (d, txt) in enumerate(zip(durations, texts)):
    timeline_beats.append({
        "id": f"beat_{i+1}",
        "start": round(current_t, 2),
        "end": round(current_t + d, 2),
        "duration": round(d, 2),
        "text": txt
    })
    current_t += d

timeline_data = {
    "total_duration": round(current_t, 2),
    "fps": 30,
    "beats": timeline_beats
}

with open("videos/02-point-roberts/timeline.json", "w") as f:
    json.dump(timeline_data, f, indent=2)

print("Guru Audio Mastered & Timeline Built! Duration:", current_t)
