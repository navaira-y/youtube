import os, subprocess, json
import numpy as np
import wave

# 1. Pacing & duration calculation
beats = [
    ("beat1", "American kids in this town have to clear armed international customs four times a day... just to go to high school."),
    ("beat2", "Welcome to Point Roberts, Washington—a tiny piece of America that got accidentally glued to Canada."),
    ("beat3", "Back in 1846, Britain and the US agreed the forty-ninth parallel would be the border, without either government ever looking at an actual coastline map."),
    ("beat4", "So the line chopped straight through the tip of a Canadian peninsula, leaving an American neighborhood stranded south of the line with zero roads to the rest of the country."),
    ("beat5", "To do literally anything—see a doctor, buy milk, or catch the school bus—residents have to drive through Canada and re-enter America. By graduation, local teenagers have thicker passports than international diplomats."),
    ("beat6", "During twenty-twenty border lockdowns, the town was completely trapped. If you stepped across this tiny two-foot grass ditch to hand your neighbor a cup of sugar... you were committing an international felony."),
    ("beat7", "The silver lining? It is practically crime-free. Because if you rob a store here, your only getaway route is waiting in customs to declare your stolen cash."),
    ("beat8", "Which means the only people bold enough to cross this international border every single day... are the American kids...")
]

# Apply natural 1.30x pacing to voice clips
cur_time = 0.0
timeline = []

with open("/tmp/pr_concat.txt", "w") as f_concat:
    for idx, (b_name, text) in enumerate(beats, 1):
        raw_p = f"studio/audio/point_roberts/beat{idx}.mp3"
        paced_p = f"studio/audio/point_roberts/paced_beat{idx}.mp3"
        subprocess.run([
            "ffmpeg", "-y", "-i", raw_p,
            "-filter:a", "atempo=1.30",
            paced_p
        ], check=True, capture_output=True)
        
        # Get duration
        res = subprocess.run(["ffmpeg", "-i", paced_p], capture_output=True, text=True)
        dur = 5.0
        for line in res.stderr.splitlines():
            if "Duration:" in line:
                dur_str = line.split("Duration:")[1].split(",")[0].strip()
                h, m, s = dur_str.split(":")
                dur = float(h)*3600 + float(m)*60 + float(s)
                break
                
        f_concat.write(f"file '{os.path.abspath(paced_p)}'\n")
        timeline.append({
            "beat": idx,
            "id": b_name,
            "start": round(cur_time, 2),
            "end": round(cur_time + dur, 2),
            "duration": round(dur, 2),
            "text": text
        })
        cur_time += dur

total_runtime = cur_time + 1.2
print(f"Total voiceover duration: {cur_time:.2f}s, Total master runtime: {total_runtime:.2f}s")

with open("videos/02-point-roberts/timeline.json", "w") as f:
    json.dump({"total_duration": total_runtime, "beats": timeline}, f, indent=2)

subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "/tmp/pr_concat.txt",
    "-c", "copy", "videos/02-point-roberts/voiceover_clean.mp3"
], check=True)

# 2. Synthesize High-End Vox/Johnny Harris tension bed (Acoustic Pluck + Heartbeat Kick + Tension Drone)
sample_rate = 44100
total_len_s = total_runtime + 1.0
num_samples = int(sample_rate * total_len_s)
t = np.linspace(0, total_len_s, num_samples, endpoint=False)
audio_l = np.zeros(num_samples)
audio_r = np.zeros(num_samples)

# 124 BPM Heartbeat Pulse
bpm = 124
beat_interval = 60.0 / bpm
total_beats = int(total_len_s / beat_interval)

for b in range(total_beats):
    beat_t = b * beat_interval
    start_idx = int(beat_t * sample_rate)
    decay_len = int(0.18 * sample_rate)
    end_idx = min(start_idx + decay_len, num_samples)
    actual_len = end_idx - start_idx
    if actual_len <= 0: continue
    decay = np.exp(-np.linspace(0, 10, actual_len))
    
    if b % 2 == 0:
        kick_freq = np.linspace(85, 38, actual_len)
        kick_wave = np.sin(2 * np.pi * kick_freq * np.linspace(0, 0.18, actual_len)) * decay * 0.14
        audio_l[start_idx:end_idx] += kick_wave
        audio_r[start_idx:end_idx] += kick_wave
    else:
        tap_noise = (np.random.rand(actual_len) - 0.5) * decay * 0.04
        tap_tone = np.sin(2 * np.pi * 650 * np.linspace(0, 0.18, actual_len)) * decay * 0.05
        audio_l[start_idx:end_idx] += tap_noise + tap_tone
        audio_r[start_idx:end_idx] += tap_noise * 0.8 + tap_tone

# Atmospheric Tension Drone
drone = (np.sin(2 * np.pi * 55.0 * t) * 0.07 +
         np.sin(2 * np.pi * 110.0 * t) * 0.05 +
         np.sin(2 * np.pi * 164.81 * t) * 0.04)

audio_l += drone
audio_r += drone

# Add tactile SFX impacts
def add_sfx(start_s, duration_s, sfx_type):
    st = int(start_s * sample_rate)
    ed = min(st + int(duration_s * sample_rate), num_samples)
    ln = ed - st
    if ln <= 0: return
    env = np.exp(-np.linspace(0, 8, ln))
    if sfx_type == "whoosh":
        noise = (np.random.rand(ln) - 0.5) * np.sin(np.linspace(0, np.pi, ln)) * 0.18
        audio_l[st:ed] += noise
        audio_r[st:ed] += noise
    elif sfx_type == "stamp":
        thud = np.sin(2 * np.pi * np.linspace(150, 40, ln) * np.linspace(0, duration_s, ln)) * env * 0.22
        click = (np.random.rand(ln) - 0.5) * np.exp(-np.linspace(0, 30, ln)) * 0.15
        audio_l[st:ed] += thud + click
        audio_r[st:ed] += thud + click
    elif sfx_type == "slice":
        whoosh = (np.random.rand(ln) - 0.5) * np.exp(-np.linspace(0, 12, ln)) * 0.20
        ping = np.sin(2 * np.pi * 1200 * np.linspace(0, duration_s, ln)) * env * 0.10
        audio_l[st:ed] += whoosh + ping
        audio_r[st:ed] += whoosh + ping

add_sfx(0.0, 0.6, "whoosh")
add_sfx(16.5, 0.4, "slice")
add_sfx(24.5, 0.35, "stamp")
add_sfx(28.8, 0.35, "stamp")

audio_l = np.clip(audio_l, -0.95, 0.95)
audio_r = np.clip(audio_r, -0.95, 0.95)

int_l = (audio_l * 32767).astype(np.int16)
int_r = (audio_r * 32767).astype(np.int16)
interleaved = np.empty((num_samples * 2,), dtype=np.int16)
interleaved[0::2] = int_l
interleaved[1::2] = int_r

with wave.open("/tmp/pr_music.wav", "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(sample_rate)
    wf.writeframes(interleaved.tobytes())

# Mix master broadcast audio
subprocess.run([
    "ffmpeg", "-y",
    "-i", "videos/02-point-roberts/voiceover_clean.mp3",
    "-i", "/tmp/pr_music.wav",
    "-filter_complex",
    "[1:a]volume=0.50[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
    "-map", "[aout]",
    "-c:a", "mp3", "-b:a", "192k",
    "videos/02-point-roberts/audio_final.mp3"
], check=True)

print("Broadcast audio_final.mp3 completed perfectly!")
