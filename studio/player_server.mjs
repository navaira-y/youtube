#!/usr/bin/env node
import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const PORT = Number(process.env.PORT || 3000);
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const VIDEO_PATH = path.join(ROOT, "videos/01-michigan-wisconsin-roof/final_short.mp4");

const HTML = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Shorts Studio Preview — Video #01</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    min-height: 100vh;
    background: radial-gradient(circle at top, #111c2e 0%, #060a12 70%);
    color: #f1f5f9;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 24px 16px;
    gap: 18px;
  }
  .header { text-align: center; }
  .header h1 { font-size: 18px; font-weight: 700; letter-spacing: 0.3px; }
  .header p { font-size: 13px; color: #94a3b8; margin-top: 4px; }
  .phone {
    position: relative;
    width: min(360px, 90vw);
    aspect-ratio: 9 / 16;
    border-radius: 26px;
    overflow: hidden;
    background: #000;
    box-shadow: 0 24px 70px rgba(0,0,0,0.75), 0 0 0 2px rgba(255,255,255,0.1);
  }
  video {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    background: #000;
  }
  .yt-overlay {
    pointer-events: none;
    position: absolute;
    inset: 0;
    transition: opacity 0.2s ease;
  }
  .yt-overlay.hidden { opacity: 0; }
  .yt-right {
    position: absolute;
    right: 10px;
    bottom: 92px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    align-items: center;
    font-size: 11px;
    color: #fff;
    text-shadow: 0 1px 4px rgba(0,0,0,0.8);
  }
  .yt-btn {
    width: 38px; height: 38px; border-radius: 50%;
    background: rgba(255,255,255,0.14);
    backdrop-filter: blur(4px);
    display: grid; place-items: center; font-size: 16px;
  }
  .yt-bottom {
    position: absolute;
    left: 12px;
    right: 60px;
    bottom: 42px;
    text-shadow: 0 1px 4px rgba(0,0,0,0.9);
  }
  .yt-handle { font-size: 12px; font-weight: 700; display: flex; align-items: center; gap: 7px; }
  .yt-sub { background: #fff; color: #000; font-size: 10px; font-weight: 700; padding: 3px 9px; border-radius: 99px; }
  .yt-title { font-size: 12px; margin-top: 5px; line-height: 1.3; color: #f8fafc; }
  .controls {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: center;
  }
  a.btn, button.btn {
    background: #fbbf24;
    color: #0b1120;
    border: none;
    padding: 10px 18px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 700;
    text-decoration: none;
    cursor: pointer;
  }
  button.btn.secondary {
    background: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
  }
</style>
</head>
<body>
  <div class="header">
    <h1>Video #01 — Why Michigan Owns Wisconsin's Entire Roof</h1>
    <p>1080×1920 Full HD · 54.6s · Tap Play with Sound On (Auto-Loops Like YouTube Shorts)</p>
  </div>

  <div class="phone">
    <video id="vid" src="/video.mp4" controls loop playsinline preload="metadata"></video>
    <div id="overlay" class="yt-overlay">
      <div class="yt-right">
        <div><div class="yt-btn">👍</div>142K</div>
        <div><div class="yt-btn">💬</div>4.8K</div>
        <div><div class="yt-btn">↗</div>Share</div>
      </div>
      <div class="yt-bottom">
        <div class="yt-handle">@oddstateout <span class="yt-sub">Subscribe</span></div>
        <div class="yt-title">Why Michigan owns Wisconsin's entire roof</div>
      </div>
    </div>
  </div>

  <div class="controls">
    <a class="btn" href="/video.mp4?download=1" download="01-michigan-wisconsin-roof.mp4">⬇ Download MP4 (1080p)</a>
    <button class="btn secondary" onclick="document.getElementById('overlay').classList.toggle('hidden')">
      Toggle YouTube Shorts UI Preview
    </button>
  </div>
</body>
</html>`;

const server = http.createServer((req, res) => {
  const url = new URL(req.url || "/", "http://localhost");
  res.setHeader("Access-Control-Allow-Origin", "*");

  if (url.pathname === "/video.mp4") {
    const stat = fs.statSync(VIDEO_PATH);
    const total = stat.size;
    const isDownload = url.searchParams.get("download") === "1";
    if (isDownload) {
      res.setHeader("Content-Disposition", 'attachment; filename="01-michigan-wisconsin-roof.mp4"');
    }
    const range = req.headers.range;
    if (range) {
      const m = /^bytes=(\d*)-(\d*)$/.exec(range);
      const start = m && m[1] ? parseInt(m[1], 10) : 0;
      const end = m && m[2] ? Math.min(parseInt(m[2], 10), total - 1) : total - 1;
      if (start >= total || start > end) {
        res.writeHead(416, { "Content-Range": `bytes */${total}` });
        res.end();
        return;
      }
      res.writeHead(206, {
        "Content-Range": `bytes ${start}-${end}/${total}`,
        "Accept-Ranges": "bytes",
        "Content-Length": end - start + 1,
        "Content-Type": "video/mp4",
      });
      fs.createReadStream(VIDEO_PATH, { start, end }).pipe(res);
    } else {
      res.writeHead(200, {
        "Content-Length": total,
        "Accept-Ranges": "bytes",
        "Content-Type": "video/mp4",
      });
      fs.createReadStream(VIDEO_PATH).pipe(res);
    }
    return;
  }

  res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
  res.end(HTML);
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`Shorts preview player listening on http://0.0.0.0:${PORT}`);
});
