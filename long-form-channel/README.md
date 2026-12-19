# YOU HAD TO BE THERE — Project Tracker

**Goal:** Monetized long-form YouTube channel (YPP) by 2027-01-31 — thresholds hit by ~Jan 15, application before Feb 1 rule change (see `02-strategy/45-day-monetization-plan.md`).
**Branch:** working branch of navaira-y/youtube (platform session branch; project isolated in `long-form-channel/`).
**Role split:** [YOU] = owner actions (account, security, clicks in Studio) · [AGENT] = everything producible here.

---

## Status board

| # | Workstream | Status | Next action |
|---|---|---|---|
| 1 | Reference channel analysis (zackmils, NOTYOURTYPE) | ✅ `01-research/channel-analysis.md` | Weekly re-check (Sundays) |
| 2 | 45-day monetization strategy + YPP math | ✅ `02-strategy/45-day-monetization-plan.md` | Sunday KPI reviews from W1 |
| 3 | Account decision | ✅ Decided: dedicated new Google account | **[YOU] Steps 1–6 in `03-setup/channel-setup-guide.md`** |
| 4 | Brand bible | ✅ Name locked: **YOU HAD TO BE THERE** | **[YOU] approve → [AGENT] channel assets** |
| 5 | Production skill | ✅ `skills/long-form-video/SKILL.md` | Use for every episode |
| 6 | EP01 dialogue rebuild (12 scenes) | 🟡 NYT-style speaker pass underway; character audio and cue routing are being assembled over the proven rigged-animation base | Finish Harlow's gamer/reveal dialogue assets, validate timing/captions, then render EP01 v3 |
| 7 | Narrator voice | ✅ Locked: `voice-04` (energetic ~25) | — |
| 8 | Cast art | ✅ 8 funny puppets + 7 backgrounds | EP02 cast: JESSICA design pending |
| 9 | Music + SFX (in-house, copyright-safe) | ✅ `score.py`/`sfx.py` → 13.5 min score + 9 SFX | — |
| 10 | EP01 production | 🟡 S4 representative-scene gate passed; v3 timeline, character-voice inserts, caption routing, and scene-specific mouth sync implemented | Finish remaining Harlow dialogue, render the full 8:59 v3 cut, review start-to-finish, fix, then export upload encode |
| 11 | EP01 thumbnail + metadata | ✅ 2 variants w/ text + `metadata.md` | [YOU] pick V1/V2 |
| 12 | Channel assets (banner, profile, about) | ⬜ Pending | [AGENT] after [YOU] confirms name |
| 13 | EP02 script ("What If You Accidentally Went VIRAL?") | ✅ Drafted `05-production/ep02/script.md` | VO + JESSICA cast after EP01 ships |
| 14 | oddstateout Shorts cross-funnel plan | ⬜ In metadata.md (3 cuts) | [AGENT] cut after EP01 export |
| 15 | YouTube Studio KPI sheet | ⬜ Pending | [YOU] after first upload; [AGENT] maintains |

## Upcoming schedule
- **Dec 19:** EP01 finished + uploaded (or Dec 20 launch slot) · channel assets live
- **Dec 20–26:** EP01–03 published (Sun/Tue/Thu, 15:00–16:00 UTC)
- **Jan 15:** thresholds target · **Jan 20–25:** YPP application · **Jan 31:** hard cutoff before 8,000-hour rule

## Decisions log
- 2026-12-18 — Long-form = separate channel, separate Google account (risk isolation)
- 2026-12-18 — Format: second-person animated stories, global-English (Zack Mils engine + NOTYOURTYPE relatability)
- 2026-12-18 — YPP route for Pakistan = standard 1,000-sub/4,000-hour ad tier only
- 2026-12-18 — Name locked: **YOU HAD TO BE THERE** (natural spoken phrase, no collision)
- 2026-12-18 — Narrator locked: **voice-04** (user: "the voice 4 is right"); voice-01 rejected flat
- 2026-12-18 — **Creative direction (user): comedy-first, NOTYOURTYPE lane** — funny animation over Zack Mils drama
- 2026-12-18 — EP01 script comedy pass: joke every 20–30s, visual gags every scene
- 2026-12-18 — **Cast redesign (user):** funny-looking NOTYOURTYPE-style designs (big heads, goofy teeth, huge hair); narrator character also funny, fits the cast
- 2026-12-18 — Pipeline bugs fixed & verified: RGBA title crash, mouth resample, blink cache, burst cache, main guard; preview QA green (40.00s, zero green px)
- 2026-12-18 — Sandbox restart lost tools/2bg/2VO → recovered + committed `2048f5e`; **rule: commit after every milestone**
- 2026-12-18 — EP01 full render launched (16,020 frames @ ~6 fps ≈ 45 min); EP02 script drafted; 2 thumbnails + metadata done
- 2026-12-18 — **USER REJECTION (v1): EP01 looks like a slideshow of layered cutouts; mouths misplaced.** Pivot mandated: real character animation (rigged, full-body acting, accurate lip-sync, camera work). Cutout/overlay approach permanently retired.
- 2026-12-18 — **Pipeline v2 built:** `tools/anim.py` = procedural 2D rig engine (skeletons + IK, faces drawn in head-local coords so mouths can never detach, viseme lip-sync from VO envelope, keyframe easing, blink scheduler, camera keys, particle FX, squash/stretch); `tools/film.py` = 12-scene EP01 direction (props, sitters, wolf avatar, chat bubbles, crowd, punch-in zooms, flashes/shakes); flat-style bg set (8 images) matches character style. Validated via `anim_test.mp4` (EP02 milk-tray gag: grab → throw → particles → crash zoom).
- 2026-12-18 — EP01 v2 full re-render launched (16,020 frames @ 4.9 fps ≈ 53 min) → `ep01_final_v2.mp4`
- 2026-12-18 — **Representative-scene gate passed:** complete S4 hallway pilot is 54.5s / 1920×1080 / 30fps, with all 8 cue lines, distinct SAM voice, narration/YOU voice, speaker-routed lip sync, articulated acting, camera moves, evidence-phone interaction, and purposefully acting eavesdroppers. Reviewed a 1fps visual pass plus beat samples; captions remain in safe area. Audio-zero bug in first pilot render was caught in QC and fixed; final AAC is 187 kb/s, PCM peak 23,847 and RMS 4,191. The placeholder render was not kept.
- 2026-12-18 — Full EP01 rebuild active: dialogue inserts are routed to voice-05 SAM, voice-06 HARLOW, voice-07 MOM, and voice-04 YOU; narrator dialogue beats stay voice-over. Ten character clips are integrated in the v3 cue sheet; the complete S4 pilot replaces the old narrator-only S4 shot. S4 expanded 13s, later timeline shifted, and the end-card tail tightened to keep the master at 8:59. Scene sampling confirms cues/captions and named character acting align. Harlow gamer montage (S5) and recognition question (S7) VO remain to generate before final render.
- 2026-12-18 — Voice roster recorded: `voice-05` SAM, `voice-06` HARLOW, `voice-07` MOM were auto-assigned (no user vote); `voice-04` remains locked as narrator/YOU.
