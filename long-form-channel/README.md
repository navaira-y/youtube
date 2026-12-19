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
| 6 | EP01 script (12 scenes, comedy-passed) | ✅ `05-production/ep01/script.md` | — |
| 7 | Narrator voice | ✅ Locked: `voice-04` (energetic ~25) | — |
| 8 | Cast art | ✅ 8 funny puppets + 7 backgrounds | EP02 cast: JESSICA design pending |
| 9 | Music + SFX (in-house, copyright-safe) | ✅ `score.py`/`sfx.py` → 13.5 min score + 9 SFX | — |
| 10 | EP01 production | ⏸️ Prior v2 cut exists, but current gate is the S4 representative scene; pilot code + visual QA are in progress | Finish the two pending S4 VO clips, render/review pilot, then rebuild the full episode only if it passes |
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
- 2026-12-18 — **Representative-scene gate:** S4 pilot gets captions wrapped to safe area, an animated on-screen evidence phone, and purposeful eavesdropper acting. Visual sample QA passed after these fixes; placeholder render discarded. Six of eight new S4 lines exist; n4 + battle cry are blocked by the speech-generation cap. No full-episode rebuild until the complete pilot is reviewed.
- 2026-12-18 — Voice roster recorded: `voice-05` SAM, `voice-06` HARLOW, `voice-07` MOM were auto-assigned (no user vote); `voice-04` remains locked as narrator/YOU.
