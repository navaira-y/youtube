# Channel Setup — Decision + Walkthrough

*Decision made: 2026-12-18 · Owner actions marked **[YOU]**, agent actions marked **[AGENT]***

---

## 1. The account question: new Gmail or new channel under the existing Odd One Out account?

### Recommendation: **create a dedicated new Google account for the long-form channel** (Brand Account model)

| Criterion | Same account (brand channel under Odd One Out) | **Separate account (recommended)** |
|---|---|---|
| Risk isolation | One compromise/strike-contaminated account endangers BOTH channels | Blast radius limited to one channel |
| Ownership & exit value | Channel tangled with personal account — hard to hand off, sell, or give an editor access later | Brand Account = transferable asset; grant editors/managers access **without sharing passwords** |
| Management | One login | One extra login — mitigated with a password manager + recovery codes |
| Future scalability | Every future channel piles onto one account (worst-case: 3 strikes = everything gone) | One account per channel = standard MCN/operator practice |
| YPP requirements | Same (2SV, advanced features, AdSense — all per-channel anyway) | Same |
| Day-1 friction | None | New accounts can start with limited features → **cleared by the day-1 verification checklist below** |
| AdSense | One AdSense per *person* either way — both channels can link to the SAME AdSense account | Identical: whichever channel applies first creates/links AdSense; the other channel later links that same AdSense |

**Bottom line:** the separate account costs us 10 minutes of setup and buys isolation, transferability, and professional operation. The short-form channel keeps its current account; nothing about it changes.

### Exact setup steps

1. **[YOU]** Create Google account (e.g. `oddlytold.channel@gmail.com` — see brand doc for final name). Skip "create YouTube channel" prompts for now.
2. **[YOU]** Security, in this order, same session:
   - Set a unique password (password manager)
   - Turn on **2-Step Verification** (required for YPP later — do it now while it's fresh)
   - Add a recovery phone + recovery email (the Odd One Out account)
   - Save **backup codes** somewhere offline (password manager note)
3. **[YOU]** First login on desktop → youtube.com → create channel (use the account name or a custom channel name) → this becomes the long-form channel.
4. **[YOU]** Day-1 verification (clears "advanced features" gate before we need it):
   - YouTube Studio → Settings → **Channel → Feature eligibility → Advanced features** → verify via **phone number or video verification** (video verification preferred — unlocks everything faster)
   - Also verify phone for **custom thumbnails** (separate quick check)
   - Upload the first video as PUBLIC (never private/unlisted for anything that must count toward watch hours)
5. **[YOU]** Studio → Settings → **Channel → Basic info**: Country = **Pakistan** (YPP checks the channel's country — it must be on the eligible list, which Pakistan is), name, description (from brand doc), links.
6. **[YOU]** Studio → Settings → **Upload defaults**: category *Entertainment* (or People & Blogs), language *English*, license standard, tags seeded (from EP metadata), visibility default Public, comments *Hold potentially inappropriate* → later *All* once volume builds.
7. **[AGENT]** Supply: banner 2048×1152, profile pic 800×800, watermark 150×150, About copy, handle availability check, full channel description, playlists structure.
8. **[YOU]** Create playlists immediately: *School Stories*, *What If…*, *First Life* (empty is fine — structure signals niche to the algorithm and organizes binge paths).
9. **[YOU]** Connect: mobile YouTube Studio app login on the new account (needed for quick analytics checks), and add the account to the phone's Google account list.
10. **Later, at monetization:** Earn → Apply Now → Base Terms → link/create AdSense (⚠️ if an AdSense already exists from any earlier project, LINK that one — creating a second AdSense account for the same person violates policy).

### What NOT to do
- ❌ Don't buy/verify via VPN or set a fake country — YPP checks channel country; mismatch = rejection
- ❌ Don't upload the first videos unlisted "just to check" — unlisted hours never count
- ❌ Don't enable 2SV "later" — it's a hard YPP gate and a account-recovery risk now
- ❌ Don't create a second AdSense at any point

## 2. Brand assets checklist (all produced by [AGENT])

| Asset | Spec | Status |
|---|---|---|
| Channel name + handle | checked against collisions | ☐ |
| Profile picture | 800×800, readable at 48px | ☐ |
| Channel banner | 2048×1152 (safe area 1546×423), shows value prop + upload schedule | ☐ |
| Intro/outro card design | consistent with art direction, 3–5s | ☐ |
| About description | 150–200 words, keywords + schedule + comment hook | ☐ |
| Color palette + type | locked in brand bible | ☐ |
| Watermark (subscribe) | 150×150 transparent PNG, shown from 0:00 or mid-video | ☐ |
| Trailer (optional, W2) | 30–45s channel trailer for non-subscribers | ☐ |

## 3. Publishing mechanics (per video)

1. Render final MP4 (1920×1080, H.264, ≤12 GB, AAC audio) + thumbnail 1280×720 JPG <2MB
2. Upload → **not scheduled until**: title, description (hook line → chapters → question → credits), tags, thumbnail, cards, end screen, captions, playlist all set
3. Schedule per calendar (post times: audience peaks 16:00–20:00 US Eastern = 03:00–07:00 PKT next day → **publish 15:00–16:00 UTC** to cover US afternoon + UK evening + India night)
4. Immediately: community post (teaser frame + question) → pinned comment with question → cut 1 Short from the video's best 30s → schedule oddstateout Short within 48h
5. Log the video in the KPI sheet (05-production/tracker) the same day
