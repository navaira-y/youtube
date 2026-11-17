#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { Resvg } = require("./node_modules/@resvg/resvg-js");
const d3Geo = require("./node_modules/d3-geo");
const topojson = require("./node_modules/topojson-client");

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;
const TOTAL_DURATION = 56.59;
const TOTAL_FRAMES = Math.round(TOTAL_DURATION * FPS); // 1698 frames

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const usAtlas = JSON.parse(fs.readFileSync(path.join(ROOT, "studio/node_modules/us-atlas/states-10m.json"), "utf8"));
const statesFC = topojson.feature(usAtlas, usAtlas.objects.states);
const stateById = new Map(statesFC.features.map((f) => [String(f.id).padStart(2, "0"), f]));

const countiesRaw = JSON.parse(fs.readFileSync(path.join(ROOT, "studio/node_modules/us-atlas/counties-10m.json"), "utf8"));
const counties = topojson.feature(countiesRaw, countiesRaw.objects.counties).features;
// Oklahoma Panhandle counties: Cimarron (40025), Texas (40139), Beaver (40007)
const panhandleCounties = counties.filter(f => ["40025", "40139", "40007"].includes(f.id));

const timeline = JSON.parse(fs.readFileSync(path.join(ROOT, "videos/02-oklahoma-panhandle/timeline.json"), "utf8"));

// Camera keyframes
const cameraKeyframes = [
  { t: 0.0,  lon: 98.5, lat: 36.5, scale: 3200, cy: HEIGHT * 0.44 },
  { t: 2.5,  lon: 101.0, lat: 36.85, scale: 6200, cy: HEIGHT * 0.44 },
  { t: 7.0,  lon: 99.5, lat: 32.5, scale: 2900, cy: HEIGHT * 0.44 },
  { t: 15.0, lon: 100.5, lat: 36.5, scale: 3800, cy: HEIGHT * 0.44 },
  { t: 21.0, lon: 101.0, lat: 36.5, scale: 4800, cy: HEIGHT * 0.44 },
  { t: 27.5, lon: 99.0, lat: 37.8, scale: 3800, cy: HEIGHT * 0.44 },
  { t: 33.0, lon: 103.5, lat: 37.0, scale: 3600, cy: HEIGHT * 0.44 },
  { t: 38.5, lon: 101.5, lat: 36.85, scale: 6400, cy: HEIGHT * 0.44 },
  { t: 49.0, lon: 99.0, lat: 36.0, scale: 3500, cy: HEIGHT * 0.44 },
  { t: 53.0, lon: 99.5, lat: 35.8, scale: 3400, cy: HEIGHT * 0.44 },
  { t: 56.59, lon: 99.5, lat: 35.8, scale: 3400, cy: HEIGHT * 0.44 }
];

function getCamera(t) {
  let k0 = cameraKeyframes[0];
  let k1 = cameraKeyframes[cameraKeyframes.length - 1];
  for (let i = 0; i < cameraKeyframes.length - 1; i++) {
    if (t >= cameraKeyframes[i].t && t <= cameraKeyframes[i + 1].t) {
      k0 = cameraKeyframes[i];
      k1 = cameraKeyframes[i + 1];
      break;
    }
  }
  const span = Math.max(0.001, k1.t - k0.t);
  const prog = Math.min(1, Math.max(0, (t - k0.t) / span));
  const ease = prog < 0.5 ? 2 * prog * prog : 1 - Math.pow(-2 * prog + 2, 2) / 2;
  return {
    lon: k0.lon + (k1.lon - k0.lon) * ease,
    lat: k0.lat + (k1.lat - k0.lat) * ease,
    scale: k0.scale + (k1.scale - k0.scale) * ease,
    cy: k0.cy + (k1.cy - k0.cy) * ease
  };
}

// Inspo Character Rig
function renderChar({ x, y, size = 180, mood = "neutral", label = "", color = "#1e293b", hat = null, scale = 1, opacity = 1 }) {
  if (opacity <= 0) return "";
  const s = size;
  const half = s / 2;

  let eyeSvg = "";
  let browSvg = "";
  let mouthSvg = "";

  if (mood === "smug") {
    eyeSvg = `
      <ellipse cx="${-s*0.22}" cy="${-s*0.08}" rx="${s*0.13}" ry="${s*0.14}" fill="#ffffff"/>
      <ellipse cx="${-s*0.20}" cy="${-s*0.06}" rx="${s*0.08}" ry="${s*0.08}" fill="#0f172a"/>
      <circle cx="${-s*0.23}" cy="${-s*0.09}" r="${s*0.03}" fill="#ffffff"/>
      <ellipse cx="${s*0.22}" cy="${-s*0.08}" rx="${s*0.13}" ry="${s*0.14}" fill="#ffffff"/>
      <ellipse cx="${s*0.24}" cy="${-s*0.06}" rx="${s*0.08}" ry="${s*0.08}" fill="#0f172a"/>
      <circle cx="${s*0.21}" cy="${-s*0.09}" r="${s*0.03}" fill="#ffffff"/>
    `;
    browSvg = `
      <path d="M ${-s*0.35} ${-s*0.25} Q ${-s*0.22} ${-s*0.28} ${-s*0.10} ${-s*0.20}" fill="none" stroke="#0f172a" stroke-width="${s*0.04}" stroke-linecap="round"/>
      <path d="M ${s*0.10} ${-s*0.25} Q ${s*0.22} ${-s*0.34} ${s*0.35} ${-s*0.30}" fill="none" stroke="#0f172a" stroke-width="${s*0.04}" stroke-linecap="round"/>
    `;
    mouthSvg = `<path d="M ${-s*0.15} ${s*0.14} Q ${0} ${s*0.16} ${s*0.22} ${s*0.06}" fill="none" stroke="#0f172a" stroke-width="${s*0.05}" stroke-linecap="round"/>`;
  } else if (mood === "panicked" || mood === "screaming") {
    eyeSvg = `
      <circle cx="${-s*0.22}" cy="${-s*0.08}" r="${s*0.16}" fill="#ffffff"/>
      <circle cx="${-s*0.22}" cy="${-s*0.08}" r="${s*0.06}" fill="#0f172a"/>
      <circle cx="${s*0.22}" cy="${-s*0.08}" r="${s*0.16}" fill="#ffffff"/>
      <circle cx="${s*0.22}" cy="${-s*0.08}" r="${s*0.06}" fill="#0f172a"/>
    `;
    browSvg = `
      <path d="M ${-s*0.35} ${-s*0.28} Q ${-s*0.22} ${-s*0.36} ${-s*0.08} ${-s*0.28}" fill="none" stroke="#0f172a" stroke-width="${s*0.045}" stroke-linecap="round"/>
      <path d="M ${s*0.08} ${-s*0.28} Q ${s*0.22} ${-s*0.36} ${s*0.35} ${-s*0.28}" fill="none" stroke="#0f172a" stroke-width="${s*0.045}" stroke-linecap="round"/>
    `;
    mouthSvg = `
      <ellipse cx="0" cy="${s*0.18}" rx="${s*0.18}" ry="${s*0.14}" fill="#0f172a"/>
      <path d="M ${-s*0.12} ${s*0.22} Q 0 ${s*0.20} ${s*0.12} ${s*0.22}" fill="#ef4444"/>
    `;
  } else if (mood === "disgusted") {
    eyeSvg = `
      <circle cx="${-s*0.20}" cy="${-s*0.06}" r="${s*0.12}" fill="#ffffff"/>
      <circle cx="${-s*0.24}" cy="${-s*0.06}" r="${s*0.06}" fill="#0f172a"/>
      <circle cx="${s*0.20}" cy="${-s*0.06}" r="${s*0.12}" fill="#ffffff"/>
      <circle cx="${s*0.16}" cy="${-s*0.06}" r="${s*0.06}" fill="#0f172a"/>
    `;
    browSvg = `
      <path d="M ${-s*0.32} ${-s*0.18} L ${-s*0.08} ${-s*0.24}" fill="none" stroke="#0f172a" stroke-width="${s*0.045}" stroke-linecap="round"/>
      <path d="M ${s*0.08} ${-s*0.24} L ${s*0.32} ${-s*0.18}" fill="none" stroke="#0f172a" stroke-width="${s*0.045}" stroke-linecap="round"/>
    `;
    mouthSvg = `<path d="M ${-s*0.16} ${s*0.16} Q ${-s*0.06} ${s*0.10} 0 ${s*0.16} T ${s*0.16} ${s*0.16}" fill="none" stroke="#0f172a" stroke-width="${s*0.04}" stroke-linecap="round"/>`;
  } else if (mood === "cool") {
    // Dark sunglasses with bold white reflection!
    eyeSvg = `
      <polygon points="${-s*0.42},${-s*0.18} ${-s*0.05},${-s*0.18} ${-s*0.09},${s*0.08} ${-s*0.38},${s*0.08}" fill="#020617" stroke="#ffffff" stroke-width="3"/>
      <polygon points="${s*0.05},${-s*0.18} ${s*0.42},${-s*0.18} ${s*0.38},${s*0.08} ${s*0.09},${s*0.08}" fill="#020617" stroke="#ffffff" stroke-width="3"/>
      <line x1="${-s*0.05}" y1="${-s*0.12}" x2="${s*0.05}" y2="${-s*0.12}" stroke="#ffffff" stroke-width="4"/>
      <line x1="${-s*0.34}" y1="${-s*0.10}" x2="${-s*0.14}" y2="${0.02*s}" stroke="#38bdf8" stroke-width="4" stroke-linecap="round"/>
      <line x1="${s*0.14}" y1="${-s*0.10}" x2="${s*0.34}" y2="${0.02*s}" stroke="#38bdf8" stroke-width="4" stroke-linecap="round"/>
    `;
    mouthSvg = `<path d="M ${-s*0.12} ${s*0.16} Q 0 ${s*0.22} ${s*0.18} ${s*0.12}" fill="none" stroke="#0f172a" stroke-width="${s*0.045}" stroke-linecap="round"/>`;
  } else {
    // Neutral
    eyeSvg = `
      <circle cx="${-s*0.22}" cy="${-s*0.06}" r="${s*0.14}" fill="#ffffff"/>
      <circle cx="${-s*0.20}" cy="${-s*0.06}" r="${s*0.07}" fill="#0f172a"/>
      <circle cx="${-s*0.23}" cy="${-s*0.08}" r="${s*0.03}" fill="#ffffff"/>
      <circle cx="${s*0.22}" cy="${-s*0.06}" r="${s*0.14}" fill="#ffffff"/>
      <circle cx="${s*0.24}" cy="${-s*0.06}" r="${s*0.07}" fill="#0f172a"/>
      <circle cx="${s*0.21}" cy="${-s*0.08}" r="${s*0.03}" fill="#ffffff"/>
    `;
    browSvg = `
      <path d="M ${-s*0.32} ${-s*0.25} Q ${-s*0.22} ${-s*0.28} ${-s*0.12} ${-s*0.25}" fill="none" stroke="#0f172a" stroke-width="${s*0.04}" stroke-linecap="round"/>
      <path d="M ${s*0.12} ${-s*0.25} Q ${s*0.22} ${-s*0.28} ${s*0.32} ${-s*0.25}" fill="none" stroke="#0f172a" stroke-width="${s*0.04}" stroke-linecap="round"/>
    `;
    mouthSvg = `<path d="M ${-s*0.14} ${s*0.14} Q 0 ${s*0.22} ${s*0.14} ${s*0.14}" fill="none" stroke="#0f172a" stroke-width="${s*0.045}" stroke-linecap="round"/>`;
  }

  // Hat prop
  let hatSvg = "";
  if (hat === "cowboy") {
    hatSvg = `
      <g transform="translate(0, ${-half - 15})">
        <path d="M ${-s*0.75} ${s*0.08} C ${-s*0.5} ${-s*0.08} ${-s*0.2} ${-s*0.05} 0 ${-s*0.05} C ${s*0.2} ${-s*0.05} ${s*0.5} ${-s*0.08} ${s*0.75} ${s*0.08} C ${s*0.5} ${s*0.18} ${-s*0.5} ${s*0.18} ${-s*0.75} ${s*0.08} Z" fill="#92400e" stroke="#0f172a" stroke-width="4"/>
        <path d="M ${-s*0.32} ${s*0.02} C ${-s*0.30} ${-s*0.45} ${-s*0.12} ${-s*0.55} 0 ${-s*0.42} C ${s*0.12} ${-s*0.55} ${s*0.30} ${-s*0.45} ${s*0.32} ${s*0.02} Z" fill="#b45309" stroke="#0f172a" stroke-width="4"/>
        <path d="M ${-s*0.32} 0 Q 0 ${s*0.05} ${s*0.32} 0 L ${s*0.31} ${-s*0.08} Q 0 ${-s*0.03} ${-s*0.31} ${-s*0.08} Z" fill="#dc2626"/>
      </g>
    `;
  }

  // Label tag
  const labelSvg = label ? `
    <g transform="translate(0, ${half + 32})">
      <rect x="${-s*0.5}" y="-16" width="${s}" height="32" rx="10" fill="#0f172a" stroke="#ffffff" stroke-width="2"/>
      <text x="0" y="6" text-anchor="middle" font-family="'Montserrat', sans-serif" font-weight="900" font-size="${s*0.16}" fill="#ffffff" letter-spacing="1.5">${label}</text>
    </g>
  ` : "";

  return `
    <g transform="translate(${x}, ${y}) scale(${scale})" opacity="${opacity}">
      <rect x="${-half + 8}" y="${-half + 12}" width="${s}" height="${s}" rx="${s*0.22}" fill="#000000" opacity="0.35"/>
      <rect x="${-half}" y="${-half}" width="${s}" height="${s}" rx="${s*0.22}" fill="${color}" stroke="#0f172a" stroke-width="6"/>
      ${browSvg}
      ${eyeSvg}
      ${mouthSvg}
      ${hatSvg}
      ${labelSvg}
    </g>
  `;
}

// Inspo Wooden Signpost
function renderSignpost({ x, y, title, subtitle, width = 480, height = 180, angle = 0 }) {
  const halfW = width / 2;
  const halfH = height / 2;
  return `
    <g transform="translate(${x}, ${y}) rotate(${angle})">
      <rect x="-24" y="${halfH - 10}" width="48" height="280" fill="#78350f" stroke="#451a03" stroke-width="5" rx="6"/>
      <rect x="${-halfW}" y="${-halfH}" width="${width}" height="${height}" rx="14" fill="#92400e" stroke="#451a03" stroke-width="6"/>
      <rect x="${-halfW + 8}" y="${-halfH + 8}" width="${width - 16}" height="${height - 16}" rx="8" fill="none" stroke="#b45309" stroke-width="3" opacity="0.6"/>
      <circle cx="${-halfW + 24}" cy="${-halfH + 24}" r="6" fill="#1e293b"/>
      <circle cx="${halfW - 24}" cy="${-halfH + 24}" r="6" fill="#1e293b"/>
      <circle cx="${-halfW + 24}" cy="${halfH - 24}" r="6" fill="#1e293b"/>
      <circle cx="${halfW - 24}" cy="${halfH - 24}" r="6" fill="#1e293b"/>
      <text x="0" y="${subtitle ? -14 : 12}" text-anchor="middle" font-family="'Space Grotesk', sans-serif" font-weight="900" font-size="${subtitle ? 34 : 44}" fill="#fef3c7" letter-spacing="2">${title}</text>
      ${subtitle ? `<text x="0" y="36" text-anchor="middle" font-family="'Montserrat', sans-serif" font-weight="800" font-size="22" fill="#fde68a" letter-spacing="1.5">${subtitle}</text>` : ""}
    </g>
  `;
}

function getSubtitle(t) {
  for (const c of timeline.clauses) {
    if (t >= c.start && t <= c.end) {
      return c.text;
    }
  }
  return "";
}

// Focus state FIPS map: OK=40, TX=48, KS=20, CO=08, NM=35, NE=31, MO=29, AR=05, LA=22, IA=19, WY=56, UT=49, AZ=04
const focusIds = ["40", "48", "20", "08", "35", "31", "29", "05", "22", "19", "56", "49", "04"];

export function renderFrameSVG(t) {
  const cam = getCamera(t);
  const projection = d3Geo.geoConicConformal()
    .parallels([32, 40])
    .rotate([cam.lon, 0])
    .center([0, cam.lat])
    .scale(cam.scale)
    .translate([WIDTH / 2, cam.cy]);

  const geoPath = d3Geo.geoPath(projection);

  let statesSvg = "";
  for (const id of focusIds) {
    const f = stateById.get(id);
    if (!f) continue;

    let fill = "#0f172a";
    let stroke = "#334155";
    let strokeWidth = 2.5;

    if (id === "40") {
      fill = "#0284c7"; // Oklahoma Cyan
      stroke = "#38bdf8";
      strokeWidth = 4;
    } else if (id === "48") {
      fill = "#dc2626"; // Texas Crimson
      stroke = "#f87171";
      strokeWidth = 4;
    } else if (id === "20") {
      fill = "#1e293b"; // Kansas Slate
      stroke = "#64748b";
      strokeWidth = 3;
    } else if (id === "08" || id === "35") {
      fill = "#1e293b"; // Colorado / New Mexico
      stroke = "#64748b";
      strokeWidth = 3;
    }

    const d = geoPath(f);
    if (d) {
      statesSvg += `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${strokeWidth}" opacity="0.95"/>\n`;
    }
  }

  // Panhandle highlight
  let panhandleSvg = "";
  for (const c of panhandleCounties) {
    const d = geoPath(c);
    if (d) {
      const pulse = 0.85 + 0.15 * Math.sin(t * 5);
      panhandleSvg += `<path d="${d}" fill="#f59e0b" stroke="#fbbf24" stroke-width="4" opacity="${pulse}"/>\n`;
    }
  }

  // 36°30' Parallel Laser Line
  let parallelLaserSvg = "";
  if (t >= 15.5 && t <= 26.0) {
    const p1 = projection([-108.0, 36.5]);
    const p2 = projection([-93.0, 36.5]);
    if (p1 && p2) {
      parallelLaserSvg = `
        <line x1="${p1[0]}" y1="${p1[1]}" x2="${p2[0]}" y2="${p2[1]}" stroke="#ef4444" stroke-width="6" stroke-dasharray="14,8"/>
        <line x1="${p1[0]}" y1="${p1[1]}" x2="${p2[0]}" y2="${p2[1]}" stroke="#ffffff" stroke-width="2"/>
        <g transform="translate(${(p1[0] + p2[0])/2}, ${p1[1] - 28})">
          <rect x="-180" y="-18" width="360" height="36" rx="8" fill="#ef4444" stroke="#ffffff" stroke-width="2"/>
          <text x="0" y="6" text-anchor="middle" font-family="'Space Grotesk', sans-serif" font-weight="900" font-size="20" fill="#ffffff">36° 30' MISSOURI COMPROMISE</text>
        </g>
      `;
    }
  }

  // Comedic Gags
  let gagsSvg = "";

  // 1. Intro Panhandle Question
  if (t >= 1.5 && t <= 6.8) {
    const panPos = projection([-101.5, 36.85]);
    if (panPos) {
      const pop = Math.min(1, (t - 1.5) * 4);
      gagsSvg += `
        <g transform="translate(${panPos[0]}, ${panPos[1] - 80}) scale(${pop})">
          <circle cx="0" cy="0" r="45" fill="#f59e0b" stroke="#ffffff" stroke-width="4"/>
          <text x="0" y="16" text-anchor="middle" font-family="'Montserrat', sans-serif" font-weight="900" font-size="52" fill="#0f172a">?</text>
        </g>
      `;
    }
  }

  // 2. Smug Texas Intro
  if (t >= 7.0 && t <= 13.5) {
    const txPos = projection([-99.0, 32.5]);
    if (txPos) {
      const scale = Math.min(1, (t - 7.0) * 3);
      gagsSvg += renderChar({
        x: txPos[0],
        y: txPos[1] - 40,
        size: 210,
        mood: "smug",
        label: "TEXAS",
        color: "#dc2626",
        hat: "cowboy",
        scale
      });
    }
  }

  // 3. Sawing Off Border Gag
  if (t >= 20.5 && t <= 26.5) {
    const sawPos = projection([-101.5, 36.5]);
    if (sawPos) {
      const sawCycle = Math.sin((t - 20.5) * 16) * 45;
      gagsSvg += `
        <g transform="translate(${sawPos[0] + sawCycle}, ${sawPos[1] + 10})">
          <polygon points="-80,0 60,-12 80,0 60,12" fill="#94a3b8" stroke="#0f172a" stroke-width="4"/>
          <path d="M -70 6 L -60 14 L -50 6 L -40 14 L -30 6 L -20 14 L -10 6 L 0 14 L 10 6 L 20 14 L 30 6 L 40 14 L 50 6" fill="none" stroke="#0f172a" stroke-width="3"/>
          <rect x="-120" y="-18" width="45" height="36" rx="8" fill="#b45309" stroke="#0f172a" stroke-width="4"/>
        </g>
        <circle cx="${sawPos[0] + 20}" cy="${sawPos[1] + 25}" r="${8 + (t % 0.3)*25}" fill="#fde047" opacity="0.8"/>
        <circle cx="${sawPos[0] - 25}" cy="${sawPos[1] + 30}" r="${6 + (t % 0.2)*20}" fill="#fde047" opacity="0.7"/>
      `;
      gagsSvg += renderChar({
        x: sawPos[0] + 220,
        y: sawPos[1] + 160,
        size: 190,
        mood: "panicked",
        label: "TEXAS",
        color: "#dc2626",
        hat: "cowboy"
      });
    }
  }

  // 4. Kansas Slamming Door Gag
  if (t >= 27.5 && t <= 32.5) {
    const ksPos = projection([-98.5, 38.5]);
    if (ksPos) {
      gagsSvg += renderChar({
        x: ksPos[0] + 180,
        y: ksPos[1],
        size: 180,
        mood: "disgusted",
        label: "KANSAS",
        color: "#334155"
      });
      const doorAngle = t < 30.6 ? Math.max(0, (30.6 - t) * 60) : 0;
      gagsSvg += `
        <g transform="translate(${ksPos[0] - 80}, ${ksPos[1] - 40}) rotate(${doorAngle})">
          <rect x="-60" y="-100" width="120" height="200" rx="6" fill="#78350f" stroke="#451a03" stroke-width="6"/>
          <circle cx="40" cy="0" r="10" fill="#facc15" stroke="#0f172a" stroke-width="3"/>
          <text x="0" y="-40" text-anchor="middle" font-family="'Space Grotesk', sans-serif" font-weight="900" font-size="20" fill="#fef3c7">NO</text>
          <text x="0" y="-10" text-anchor="middle" font-family="'Space Grotesk', sans-serif" font-weight="900" font-size="20" fill="#fef3c7">THANKS</text>
        </g>
      `;
    }
  }

  // 5. Colorado & New Mexico Rejection
  if (t >= 33.0 && t <= 38.0) {
    const coPos = projection([-105.0, 39.0]);
    const nmPos = projection([-105.5, 34.5]);
    if (coPos && nmPos) {
      gagsSvg += renderChar({
        x: coPos[0],
        y: coPos[1],
        size: 170,
        mood: "disgusted",
        label: "COLORADO",
        color: "#334155"
      });
      gagsSvg += renderChar({
        x: nmPos[0],
        y: nmPos[1],
        size: 170,
        mood: "disgusted",
        label: "NEW MEXICO",
        color: "#334155"
      });
    }
  }

  // 6. No Man's Land Outlaw Zone
  if (t >= 38.5 && t <= 48.5) {
    const signPos = projection([-101.5, 36.85]);
    if (signPos) {
      gagsSvg += renderSignpost({
        x: signPos[0] - 80,
        y: signPos[1] - 120,
        title: "NO MAN'S LAND",
        subtitle: "ZERO POLICE · ZERO TAXES (1850-1890)",
        width: 680,
        height: 190,
        angle: -4
      });
      gagsSvg += renderChar({
        x: signPos[0] + 340,
        y: signPos[1] - 30,
        size: 190,
        mood: "cool",
        label: "OUTLAW",
        color: "#0f172a"
      });
    }
  }

  // 7. Finale Faceoff
  if (t >= 50.0) {
    gagsSvg += renderChar({
      x: 280,
      y: 1460,
      size: 230,
      mood: "panicked",
      label: "OKLAHOMA",
      color: "#0284c7"
    });
    gagsSvg += renderChar({
      x: 800,
      y: 1460,
      size: 230,
      mood: "cool",
      label: "TEXAS",
      color: "#dc2626",
      hat: "cowboy"
    });
  }

  // Subtitles
  const sub = getSubtitle(t);
  let subSvg = "";
  if (sub) {
    // Word wrapping for clean 2-line rendering
    const words = sub.split(" ");
    let line1 = words.slice(0, Math.ceil(words.length / 2)).join(" ");
    let line2 = words.slice(Math.ceil(words.length / 2)).join(" ");
    if (words.length <= 4) {
      line1 = sub;
      line2 = "";
    }
    const boxH = line2 ? 110 : 70;
    subSvg = `
      <g transform="translate(${WIDTH / 2}, ${HEIGHT - 320})">
        <rect x="-480" y="${-boxH/2}" width="960" height="${boxH}" rx="22" fill="#030712" opacity="0.78" stroke="#334155" stroke-width="2"/>
        ${line2 ? `
          <text x="0" y="-10" text-anchor="middle" font-family="'Montserrat', sans-serif" font-weight="900" font-size="32" fill="#f8fafc" letter-spacing="0.5">${line1}</text>
          <text x="0" y="32" text-anchor="middle" font-family="'Montserrat', sans-serif" font-weight="900" font-size="32" fill="#fde047" letter-spacing="0.5">${line2}</text>
        ` : `
          <text x="0" y="12" text-anchor="middle" font-family="'Montserrat', sans-serif" font-weight="900" font-size="34" fill="#f8fafc" letter-spacing="0.5">${line1}</text>
        `}
      </g>
    `;
  }

  // Top Channel Pill
  const topHeader = `
    <g transform="translate(${WIDTH / 2}, 160)">
      <rect x="-240" y="-32" width="480" height="64" rx="32" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5" opacity="0.95"/>
      <circle cx="-190" cy="0" r="10" fill="#38bdf8"/>
      <text x="20" y="8" text-anchor="middle" font-family="'Space Grotesk', sans-serif" font-weight="900" font-size="24" fill="#ffffff" letter-spacing="3">ODD STATE OUT</text>
    </g>
  `;

  return `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${WIDTH} ${HEIGHT}" width="${WIDTH}" height="${HEIGHT}">
      <rect width="${WIDTH}" height="${HEIGHT}" fill="#0a192f"/>
      
      <!-- Coordinate Grids -->
      <g stroke="#1e293b" stroke-width="1.5" opacity="0.35">
        <line x1="0" y1="400" x2="${WIDTH}" y2="400"/>
        <line x1="0" y1="800" x2="${WIDTH}" y2="800"/>
        <line x1="0" y1="1200" x2="${WIDTH}" y2="1200"/>
        <line x1="360" y1="0" x2="360" y2="${HEIGHT}"/>
        <line x1="720" y1="0" x2="720" y2="${HEIGHT}"/>
      </g>

      ${statesSvg}
      ${panhandleSvg}
      ${parallelLaserSvg}
      ${gagsSvg}
      ${topHeader}
      ${subSvg}
    </svg>
  `;
}

// CLI dispatcher
const mode = process.argv[2] || "preview";
const ffmpegPath = process.argv[3] || "ffmpeg";

if (mode === "preview") {
  const testTimes = [2.5, 9.0, 22.5, 29.5, 35.0, 42.0, 52.5, 55.5];
  fs.mkdirSync("/tmp/v2_previews", { recursive: true });
  for (const t of testTimes) {
    const svg = renderFrameSVG(t);
    const resvg = new Resvg(svg, { fitTo: { mode: "width", value: WIDTH } });
    const png = resvg.render().asPng();
    const outPath = `/tmp/v2_previews/frame_${t.toFixed(1).replace(".", "s")}.png`;
    fs.writeFileSync(outPath, png);
    console.log(`Saved preview: ${outPath} (${png.length} bytes)`);
  }
} else if (mode === "render") {
  const outFile = path.resolve("./videos/02-oklahoma-panhandle/final_short.mp4");
  const audioFile = path.resolve("./videos/02-oklahoma-panhandle/audio_final.mp3");

  console.log(`Rendering ${TOTAL_FRAMES} frames @ ${FPS}fps (${TOTAL_DURATION}s) -> ${outFile}`);

  const ffmpeg = spawn(ffmpegPath, [
    "-y",
    "-f", "image2pipe",
    "-vcodec", "png",
    "-r", String(FPS),
    "-i", "-",
    "-i", audioFile,
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "18",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-movflags", "+faststart",
    outFile
  ]);

  const startTime = Date.now();
  let frame = 0;

  function writeNext() {
    if (frame >= TOTAL_FRAMES) {
      ffmpeg.stdin.end();
      return;
    }
    const t = frame / FPS;
    const svg = renderFrameSVG(t);
    const resvg = new Resvg(svg, { fitTo: { mode: "width", value: WIDTH } });
    const png = resvg.render().asPng();

    const ok = ffmpeg.stdin.write(png);
    frame++;

    if (frame % 300 === 0 || frame === TOTAL_FRAMES) {
      const el = ((Date.now() - startTime) / 1000).toFixed(1);
      console.log(`  [${frame}/${TOTAL_FRAMES}] ${el}s elapsed`);
    }

    if (ok) {
      setImmediate(writeNext);
    } else {
      ffmpeg.stdin.once("drain", writeNext);
    }
  }

  writeNext();

  ffmpeg.on("close", (code) => {
    if (code === 0) {
      const stats = fs.statSync(outFile);
      console.log(`DONE! Saved ${outFile} (${(stats.size / 1024 / 1024).toFixed(2)} MB)`);
    } else {
      console.error(`FFmpeg failed with code ${code}`);
    }
  });
}
