---
name: long-form-video
description: End-to-end production pipeline for the YOU HAD TO BE THERE long-form animated story channel — idea scoring, script format, asset generation (scene art, VO, music, SFX), ffmpeg assembly, packaging, publishing cadence, and KPI review. Use whenever producing, editing, or publishing a long-form episode, or reviewing channel performance against the 45-day monetization plan.
---

# Long-Form Video Production Skill (YOU HAD TO BE THERE)

Project root: `long-form-channel/` · Brand: see `04-brand/brand-bible.md` (locks are mandatory)

## Pipeline overview

```
IDEA → SCRIPT → VOICE → SCENES → AUDIO (music/SFX) → ASSEMBLY → PACKAGE → PUBLISH → REVIEW
```
Never build one video linearly end-to-end; batch across 2–3 episodes (write 3 scripts in one session, generate assets for 2 episodes in parallel).

## Stage 1 — Idea scoring (5 min, no tools required)

Score 1–5 on: (a) universal relatability (no country lock), (b) second-person fit ("you" as protagonist), (c) twist potential ≥2 chapter breaks, (d) thumbnail face/emotion, (e) title curiosity gap. **Publish only ideas ≥20/25.** Log candidate in `05-production/tracker.md`.

## Stage 2 — Script (template in `05-production/script-template.md`)

- Runtime target 10–14 min ≈ **7,500–10,000 spoken words at ~150 wpm**
- Architecture per brand bible §6: cold open ≤15s → 3 acts → binary question outro
- Every scene gets a `SCENE n:` header with: location, time, characters, emotion, **image prompt brief** (1 line), **SFX cue**
- Open one loop per 60–90s; punchline every ~20–30s; NO scene longer than 45s of screen time
- Write in narration voice: contractions, short sentences, direct "you"

## Stage 3 — Voice

1. `add_voice` audition using the actual cold-open lines (~35 words) — ONE voice for the whole channel (brand asset)
2. `generate_speech` per scene-chunk (≤1,500 chars/call); split exactly at scene boundaries so audio aligns to images; name files `vo/scene01.wav` …
3. After all chunks: measure with `ffprobe -show_entries format=duration` → write durations into the storyboard → this drives the edit timeline

## Stage 4 — Scene art

- Every `generate_image` prompt MUST contain the style lock: *"flat vector cartoon, bold clean outlines, expressive oversized eyes, soft cel shading, navy/cream/coral/amber/teal palette, depth layers (foreground blur, character midground, background), 16:9"*
- Repeat character descriptors verbatim across prompts ("YOU: navy hoodie, messy dark hair, expressive brows")
- Consistency trick: same style sentence, same lighting words, same palette words in every prompt; key frames get wide establishing composition (space for captions bottom-center)
- Minimum scenes: 12 per episode (cold open, 3 acts × 3–4, title card, outro); generate 1–2 spare frames for pacing fixes
- 4–6 images per batch, parallel calls

## Stage 5 — Audio bed + SFX

- **Music:** `05-production/tools/score.py` renders sectioned loop (curious/playful/warm/bright) — adjust seeds/tempo per episode; never reuse one bed for 3+ episodes without variation
- **SFX:** synthesized in-house (whoosh/pop/ding/scratch/riser) — CC0-safe, zero copyright risk
- Mix targets: VO ≈ −14 LUFS, music ducked under VO (sidechain or −12 dB static), true peak ≤ −1 dBTP

## Stage 6 — Assembly (ffmpeg)

1. Build timeline from VO durations (scene start = cumulative sum + transition overlap)
2. Per scene: `zoompan` push-in/parallax (ALWAYS moving — static frames forbidden), optional punch-in cut on joke beats
3. Global: captions burned in (from script), grain+vignette, title card, chapter text pops, outro end-screen card
4. Transitions: 6–8 frame crossfades default, whip-pan (xfade) at act boundaries
5. Mux: video + VO + ducked music + SFX cues at storyboard timestamps; QC pass: watch first 30s + 3 random mid-points at 1× — if any 10s window feels static, fix before export
6. Export: 1920×1080 H.264 high, AAC 192k+, MP4, target <4 GB

## Stage 7 — Packaging (per video, before upload)

- Title ≤60 chars, 1–2 ALL-CAPS words, curiosity gap (rules in brand bible §7)
- Thumbnail 1280×720: face + emotion + ≤5 words; make **2 variants**, pick by contrast/hierarchy not taste; swap after 48h if CTR < 4%
- Description: hook line 1–2 → chapters → binary question → credits → tags
- Cards at 0:30 (next video) + 60% mark (best performer); end screen last 20s; captions on; playlist assigned

## Stage 8 — Publish

- Slot pattern: **Tue / Thu / Sun, 15:00–16:00 UTC** (US afternoon + UK evening + IN night)
- Pre/post: community post 24h before & 2h after · pinned comment = the binary question · cut a 20–40s Short from the strongest beat → oddstateout within 48h
- NEVER upload public countable content as private/unlisted (watch hours won't count)

## Stage 9 — Weekly review (Sundays)

Pull from Studio: qualified watch hours, subs, CTR, AVD/runtime %, median views, returning viewers → update `02-strategy/45-day-monetization-plan.md` §3 KPI table → apply decision rules (plan §3) — one variable changed at a time.

## Hard rules

1. Brand bible locks (style, palette, POV, single narrator) — no exceptions without updating the bible
2. 100% original/CC0 audio and art — no third-party IP in any frame or second
3. Publish bar: checklist in strategy doc §2 fully checked
4. Threshold math always current: YPP rules live in strategy doc §0 (verify against YouTube Help before key dates — bar changes 2027-02-01)
5. Log every upload + its 48h stats in the tracker the same day
