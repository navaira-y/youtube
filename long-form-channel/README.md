# YOU HAD TO BE THERE — Project Tracker

**Goal:** Monetized long-form YouTube channel (YPP) by 2027-01-31 — thresholds hit by ~Jan 15, application before Feb 1 rule change (see `02-strategy/45-day-monetization-plan.md`).
**Branch:** working branch of navaira-y/youtube (platform session branch; project isolated in `long-form-channel/`).
**Role split:** [YOU] = owner actions (account, security, clicks in Studio) · [AGENT] = everything producible here.

---

## Status board

| # | Workstream | Status | Next action |
|---|---|---|---|
| 1 | Reference channel analysis (zackmils, NOTYOURTYPE) | ✅ Done — `01-research/channel-analysis.md` | Re-check competitor cadence weekly (Sundays) |
| 2 | 45-day monetization strategy + YPP math | ✅ Done — `02-strategy/45-day-monetization-plan.md` | Sunday KPI reviews from W1 |
| 3 | Account decision (new Gmail vs existing) | ✅ Decided: dedicated new Google account — `03-setup/channel-setup-guide.md` | **[YOU] Steps 1–6 (create account, 2SV, channel, verification)** |
| 4 | Brand bible (name, art, voice, audio) | ✅ Draft — `04-brand/brand-bible.md` | Confirm final name (Oddly Told is taken → decide backup), **[YOU]** approve |
| 5 | Production skill | ✅ Done — `skills/long-form-video/SKILL.md` | Use for every episode |
| 6 | EP01 script | ✅ Done — `05-production/ep01/script.md` | [AGENT] voice audition → VO → scenes |
| 7 | EP01 voice (registered narrator) | ⬜ Pending | [AGENT] `add_voice` with cold-open lines — **needs your vote** |
| 8 | EP01 scene art (14 frames) | ⬜ Pending | [AGENT] generate in 3 batches, style-locked |
| 9 | EP01 music + SFX (in-house, copyright-safe) | ⬜ Pending | [AGENT] `score.py` + SFX synth |
| 10 | EP01 assembly + captions + export | ⬜ Pending | [AGENT] ffmpeg pipeline |
| 11 | EP01 thumbnail + metadata | ⬜ Pending | [AGENT] 2 thumbnail variants + title/desc/chapters/tags |
| 12 | Channel assets (banner, profile, about copy) | ⬜ Pending | [AGENT] after name confirmed |
| 13 | EP02–03 scripts (batch) | ⬜ Pending | [AGENT] while EP01 renders |
| 14 | oddstateout Shorts cross-funnel plan | ⬜ Pending | [AGENT] cut EP01 Shorts, schedule |
| 15 | YouTube Studio KPI sheet | ⬜ Pending | [YOU] after first upload; [AGENT] maintains |

## Upcoming schedule (from strategy doc)
- **Dec 19:** EP01 finished, uploaded (or Dec 20 launch slot) · channel assets live
- **Dec 20–26:** EP01–03 published (Sun/Tue/Thu pattern)
- **Jan 15:** thresholds target · **Jan 20–25:** YPP application · **Jan 31:** hard cutoff before 8,000-hour rule

## Decisions log
- 2026-12-18 — Long-form = separate channel, separate Google account (risk isolation, transferability)
- 2026-12-18 — Format: second-person animated stories, global-English relatable material (Zack Mils engine + NOTYOURTYPE relatability)
- 2026-12-18 — YPP route for Pakistan = standard 1,000-sub/4,000-hour ad tier only (no fan-funding tier in PK)
- 2026-12-18 — "Oddly Told" + "Plot Twisted" both taken → name locked: **YOU HAD TO BE THERE** (natural spoken phrase, NOTYOURTYPE-style, no story-channel collision found)
- 2026-12-18 — Narrator voice: audition skipped → auto-assigned `voice-01`; user flagged tone as critical → re-audition available anytime (index+1), regenerating VO is cheap
- 2026-12-18 — **Creative direction (user): comedy-first, NOTYOURTYPE lane** — funny animation over Zack Mils drama; `voice-01` rejected as flat → fresh audition (index 2/3) with energetic comedic delivery
- 2026-12-18 — EP01 script comedy pass applied: joke every 20–30s, exaggerated visual gags in every scene brief, delivery cues per scene
