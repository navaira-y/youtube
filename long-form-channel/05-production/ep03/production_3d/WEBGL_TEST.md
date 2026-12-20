# Two-minute WebGL motion work-in-progress

This is a technical motion test, **not the requested final video**. The two stock characters are not the approved illustrated character designs; the animation cycles are generic mocap rather than custom joke-by-joke acting, the jaw uses an amplitude envelope rather than phoneme-based lip sync, and the office is a simple procedural environment. These gaps require character modeling, animation direction, lighting and editorial work before publication.

The scene uses actual skinned 3D characters, morph targets, motion-capture clips, 3D geometry, lighting and a camera, rendered in a WebGL 2 context. In this environment, Chromium used software rendering and the video was captured offline, not played in real time. The 2-minute MP4 is 720x404 at 12fps, with project US-English narration.

Character models and motion are derived from the Microsoft Rocketbox Avatar Library (MIT), via https://github.com/memoriesrohit/avatar-studio (MIT). See `assets/ROCKETBOX_NOTICES.txt`. The characters here are Ethan and Mia. Renderer: Three.js (MIT); the capture script uses Puppeteer and @sparticuz/chromium.

Reproduction: use Node 22, install dependencies from `web/package.json` with `npm install` in `web`, supply the Chromium system dependencies and an FFmpeg executable, and run `FFMPEG=/path/to/ffmpeg DURATION=120 node web/render.mjs` from any directory. This produces a silent MP4; mux `assets/vo01.mp3` and `assets/vo02.mp3` in order to reproduce the soundtrack. `amplitude.json` contains the existing narration envelope sampled at 12fps. The test does not contain the prior image illustrations.
