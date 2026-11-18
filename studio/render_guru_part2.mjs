import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { renderFrameSvg } from "./render_point_roberts_guru.mjs";

const require = createRequire(import.meta.url);
const { Resvg } = require("@resvg/resvg-js");

const W = 1080;
const H = 1920;
const FPS = 30;
const START_FRAME = 830;
const END_FRAME = 1663;

async function main() {
  console.log(`Rendering Guru Part 2: frames ${START_FRAME} to ${END_FRAME}...`);
  const ffmpeg = spawn("/usr/local/bin/ffmpeg", [
    "-y",
    "-f", "image2pipe",
    "-vcodec", "png",
    "-r", String(FPS),
    "-i", "-",
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-profile:v", "baseline",
    "-level", "3.0",
    "-preset", "ultrafast",
    "-crf", "22",
    "/tmp/guru_part2.mp4"
  ], { stdio: ["pipe", "inherit", "inherit"] });

  ffmpeg.on("error", (err) => {
    console.error("FFmpeg error:", err);
  });

  for (let f = START_FRAME; f < END_FRAME; f++) {
    const t = f / FPS;
    const svg = renderFrameSvg(t);
    const resvg = new Resvg(svg, {
      fitTo: { mode: "width", value: W },
      shapeRendering: 2,
      textRendering: 1,
      imageRendering: 1
    });
    const png = resvg.render().asPng();
    const canWrite = ffmpeg.stdin.write(png);
    if (!canWrite) {
      await new Promise((resolve) => ffmpeg.stdin.once("drain", resolve));
    }
    if (f % 100 === 0) {
      console.log(`Rendered frame ${f}/${END_FRAME} (${t.toFixed(1)}s)...`);
    }
  }

  ffmpeg.stdin.end();
  await new Promise((resolve, reject) => {
    ffmpeg.on("close", (code) => {
      if (code === 0) resolve();
      else reject(new Error(`FFmpeg exited with code ${code}`));
    });
  });
  console.log("Guru Part 2 finished successfully!");
}

main().catch(err => {
  console.error("Fatal in part 2:", err);
  process.exit(1);
});
