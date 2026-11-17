#!/usr/bin/env node
/**
 * Broadcast-grade 1080x1920 Animated Cartographic Map Short Renderer
 * Style: Johnny Harris / RealLifeLore / Vox dark cartography + 4K documentary frames
 * Zero external paid APIs, zero watermarks, 100% original visual storytelling.
 */
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { Resvg } = require("@resvg/resvg-js");
const d3Geo = require("d3-geo");
const topojson = require("topojson-client");

const W = 1080;
const H = 1920;

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const VID_DIR = path.join(ROOT, "videos/01-michigan-wisconsin-roof");
const FONT_DIR = path.join(ROOT, "studio/fonts");

const FONT_FILES = [
  path.join(FONT_DIR, "Montserrat-Black.ttf"),
  path.join(FONT_DIR, "Montserrat-ExtraBold.ttf"),
  path.join(FONT_DIR, "Montserrat-Bold.ttf"),
  path.join(FONT_DIR, "Montserrat-SemiBold.ttf"),
  path.join(FONT_DIR, "SpaceGrotesk-Bold.ttf"),
  path.join(FONT_DIR, "SpaceGrotesk-Medium.ttf"),
];

// ── Load real official US Census + World cartographic geometry ─────────────
const usStatesTopo = JSON.parse(
  fs.readFileSync(path.join(ROOT, "studio/node_modules/us-atlas/states-10m.json"), "utf8")
);
const usCountiesTopo = JSON.parse(
  fs.readFileSync(path.join(ROOT, "studio/node_modules/us-atlas/counties-10m.json"), "utf8")
);
const worldTopo = JSON.parse(
  fs.readFileSync(path.join(ROOT, "studio/node_modules/world-atlas/countries-50m.json"), "utf8")
);

const statesFC = topojson.feature(usStatesTopo, usStatesTopo.objects.states);
const stateById = new Map(statesFC.features.map((f) => [String(f.id).padStart(2, "0"), f]));

// Michigan's exact 15 Upper Peninsula county FIPS codes
const UP_FIPS = new Set([
  "26003", "26013", "26033", "26041", "26043",
  "26053", "26061", "26071", "26083", "26095",
  "26097", "26103", "26109", "26131", "26153",
]);
const countyGeoms = usCountiesTopo.objects.counties.geometries;
const miUP = topojson.merge(
  usCountiesTopo,
  countyGeoms.filter((g) => UP_FIPS.has(String(g.id).padStart(5, "0")))
);
const miLP = topojson.merge(
  usCountiesTopo,
  countyGeoms.filter((g) => {
    const id = String(g.id).padStart(5, "0");
    return id.startsWith("26") && !UP_FIPS.has(id);
  })
);

// Neighbor states in viewport (suppress MI=26 from base since we render miLP + miUP separately)
const NEARBY_STATES = [
  "55", // Wisconsin
  "39", // Ohio
  "18", // Indiana
  "17", // Illinois
  "27", // Minnesota
  "19", // Iowa
  "29", // Missouri
  "21", // Kentucky
  "42", // Pennsylvania
  "54", // West Virginia
  "36", // New York
  "38", // North Dakota
  "46", // South Dakota
  "31", // Nebraska
  "20", // Kansas
  "47", // Tennessee
  "51", // Virginia
];

const worldFC = topojson.feature(worldTopo, worldTopo.objects.countries);
const canadaFeature = worldFC.features.find((f) => String(f.id) === "124");

// Exact Toledo Strip (~468 sq mi wedge along the MI-OH border from IN line to Lake Erie / Maumee Bay)
const toledoStripGeo = {
  type: "Polygon",
  coordinates: [[
    [-84.806, 41.696],
    [-83.454, 41.733],
    [-83.410, 41.620],
    [-84.806, 41.595],
    [-84.806, 41.696],
  ]],
};

const graticule = d3Geo.geoGraticule().step([2, 2])();

// Embedded base64 documentary illustrations (4K generated assets)
function loadImgDataUri(filename) {
  const b64 = fs.readFileSync(path.join(VID_DIR, "assets", filename)).toString("base64");
  return `data:image/jpeg;base64,${b64}`;
}
const IMG_MILITIA = loadImgDataUri("toledo_1835.jpg");
const IMG_TAVERN = loadImgDataUri("tavern_1835.jpg");
const IMG_COPPER = loadImgDataUri("up_copper.jpg");

const timeline = JSON.parse(fs.readFileSync(path.join(VID_DIR, "timeline.json"), "utf8"));

// ── Build punchy 3–5 word Shorts caption cards from exact clause words ─────
const HIGHLIGHT_COLORS = {
  wisconsin: "#38BDF8",
  michigan: "#FBBF24",
  roof: "#FBBF24",
  ohio: "#FF5A5F",
  "1835": "#FBBF24",
  toledo: "#FF5A5F",
  militias: "#FF5A5F",
  fight: "#FF5A5F",
  nobody: "#4ADE80",
  died: "#4ADE80",
  pocketknife: "#FBBF24",
  two: "#FBBF24",
  stickney: "#FBBF24",
  jackson: "#FBBF24",
  deal: "#38BDF8",
  nine: "#60A5FA",
  thousand: "#60A5FA",
  frozen: "#93C5FD",
  hated: "#FF5A5F",
  super: "#FBBF24",
  bowl: "#FBBF24",
  digging: "#FB923C",
  wealth: "#FBBF24",
  california: "#FBBF24",
  gold: "#FBBF24",
  rush: "#FBBF24",
  ninety: "#FB923C",
  percent: "#FB923C",
  copper: "#FB923C",
  iron: "#FDBA74",
  timber: "#4ADE80",
  rich: "#4ADE80",
  lost: "#FF5A5F",
};

function buildCaptionGroups(clauses) {
  const groups = [];
  for (const c of clauses) {
    const ws = c.words;
    if (ws.length <= 4) {
      groups.push({ start: ws[0].start, end: ws[ws.length - 1].end + 0.08, words: ws });
    } else {
      // Split into balanced 3-4 word chunks so captions feel fast & snappy!
      const chunkSize = ws.length <= 8 ? Math.ceil(ws.length / 2) : 4;
      for (let i = 0; i < ws.length; i += chunkSize) {
        const slice = ws.slice(i, i + chunkSize);
        // If last dangling word is just 1 word, attach to previous chunk
        if (slice.length === 1 && groups.length > 0 && groups[groups.length - 1].words.length <= 4) {
          const prev = groups[groups.length - 1];
          prev.words.push(slice[0]);
          prev.end = slice[0].end + 0.08;
        } else {
          groups.push({
            start: slice[0].start,
            end: slice[slice.length - 1].end + 0.06,
            words: slice,
          });
        }
      }
    }
  }
  return groups;
}
const CAPTION_GROUPS = buildCaptionGroups(timeline.clauses);

// ── Math & easing helpers ──────────────────────────────────────────────────
const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
const easeInOutCubic = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const easeOutCubic = (x) => 1 - Math.pow(1 - clamp(x), 3);
const easeOutBack = (x) => {
  const t = clamp(x);
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
};
const lerp = (a, b, t) => a + (b - a) * t;
const prog = (t, t0, t1) => clamp((t - t0) / Math.max(0.0001, t1 - t0));
const fadeWindow = (t, tIn, tOut, fi = 0.32, fo = 0.32) => {
  if (t < tIn || t > tOut) return 0;
  return Math.min(clamp((t - tIn) / fi), clamp((tOut - t) / fo));
};

function escXml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function lerpHex(c1, c2, t) {
  const k = clamp(t);
  const a = parseInt(c1.slice(1), 16);
  const b = parseInt(c2.slice(1), 16);
  const r = Math.round(lerp((a >> 16) & 255, (b >> 16) & 255, k));
  const g = Math.round(lerp((a >> 8) & 255, (b >> 8) & 255, k));
  const bl = Math.round(lerp(a & 255, b & 255, k));
  return `#${((1 << 24) | (r << 16) | (g << 8) | bl).toString(16).slice(1)}`;
}

// ── Camera choreography keyframes: [time, lon, lat, scale, yCenter] ────────
const CAM_KEYS = [
  [0.0,  -88.6, 44.7,  5200, 820],  // Snap in on Wisconsin
  [1.5,  -88.9, 44.9,  5750, 820],  // Slow push on Wisconsin
  [2.3,  -87.7, 45.7,  5600, 780],  // Glide up to reveal Upper Peninsula "roof"!
  [4.35, -87.4, 45.6,  5450, 780],  // Hold & breathe on UP + MI
  [5.35, -83.4, 41.3,  5700, 800],  // Whip-pan SE straight onto OHIO!
  [6.55, -83.3, 41.2,  6050, 800],  // Push into Ohio
  [7.6,  -83.95, 41.75, 11800, 780], // Zoom tight on the disputed TOLEDO STRIP!
  [11.2, -83.95, 41.70, 12800, 780], // Creep closer on Toledo Strip
  [11.8, -84.0, 41.75, 10200, 1100], // Shift map lower while 1835 Militias card plays above
  [20.9, -83.85, 41.72, 10800, 1100],// Gentle drift while Tavern card plays above
  [21.8, -86.2, 44.0,  4250, 800],  // Pull back wide across WI + UP + MI + OH for the Deal!
  [25.4, -85.9, 43.9,  4400, 800],  // Hold wide deal framing
  [26.5, -84.2, 42.3,  5600, 820],  // Quick push toward Ohio keeping Toledo
  [27.6, -87.2, 45.5,  5150, 780],  // Sweep up to 9,000 SQ MI frozen forest above Wisconsin!
  [32.8, -86.6, 45.1,  4850, 790],  // Michigan hated it
  [33.6, -83.6, 41.55, 8200, 810],  // Whip down to Ohio celebrating "Super Bowl... over Toledo"!
  [36.6, -83.55, 41.62, 9200, 810], // Tight deadpan push right on tiny Toledo dot!
  [37.5, -87.5, 46.3,  6400, 820],  // Whip north to Michigan's Upper Peninsula starting to dig!
  [39.2, -87.6, 46.4,  6800, 1080], // Frame glowing copper UP beneath the 4K Copper Mine card!
  [45.1, -87.4, 46.2,  6200, 1080], // Slow drift on molten copper UP
  [45.7, -87.4, 46.1,  6100, 780],  // Full-screen glowing copper + iron + timber UP!
  [47.4, -86.3, 44.2,  4350, 800],  // Wide 3-state finale: Ohio (Toledo) vs Michigan (Rich) vs Wisconsin!
  [51.0, -86.5, 44.4,  4500, 800],  // Hold wide comparison
  [51.7, -88.4, 45.3,  5450, 790],  // Punch in on poor Wisconsin + its stolen roof!
  [54.2, -88.55, 44.8, 5250, 815],  // Final word ends at 54.40s
  [55.91, -88.6, 44.7, 5200, 820],  // 1.50s clean outro hold seamlessly settling into loop!
];

function sampleCamera(t) {
  for (let i = 0; i < CAM_KEYS.length - 1; i++) {
    const a = CAM_KEYS[i];
    const b = CAM_KEYS[i + 1];
    if (t >= a[0] && t <= b[0]) {
      const k = easeInOutCubic((t - a[0]) / Math.max(0.0001, b[0] - a[0]));
      return {
        lon: lerp(a[1], b[1], k),
        lat: lerp(a[2], b[2], k),
        scale: lerp(a[3], b[3], k),
        cy: lerp(a[4], b[4], k),
      };
    }
  }
  const last = CAM_KEYS[CAM_KEYS.length - 1];
  return { lon: last[1], lat: last[2], scale: last[3], cy: last[4] };
}

// ── Reusable SVG UI helpers ────────────────────────────────────────────────
function renderTopBadge(t) {
  let label = "U.S. BORDER MYSTERY";
  let dot = "#FBBF24";
  if (t >= 4.7 && t < 6.55) { label = "THE CULPRIT: OHIO"; dot = "#FF5A5F"; }
  else if (t >= 6.55 && t < 13.9) { label = "THE TOLEDO WAR · 1835"; dot = "#FF5A5F"; }
  else if (t >= 13.9 && t < 21.25) { label = "WAR CASUALTY REPORT · 1835"; dot = "#FBBF24"; }
  else if (t >= 21.25 && t < 31.7) { label = "THE 1836 COMPROMISE"; dot = "#60A5FA"; }
  else if (t >= 31.7 && t < 36.7) { label = "OHIO'S BIG \"PRIZE\""; dot = "#FF5A5F"; }
  else if (t >= 36.7 && t < 47.4) { label = "1840s UPPER PENINSULA BOOM"; dot = "#FB923C"; }
  else if (t >= 47.4) { label = "WHO ACTUALLY WON?"; dot = "#4ADE80"; }

  const pillW = Math.max(360, label.length * 19 + 86);
  const px = (W - pillW) / 2;
  const py = 132;
  const pulse = 0.7 + 0.3 * Math.sin(t * 5.2);

  return `
    <g>
      <rect x="${px}" y="${py}" width="${pillW}" height="56" rx="28"
            fill="#091322" fill-opacity="0.88" stroke="#334155" stroke-width="2"/>
      <circle cx="${px + 32}" cy="${py + 28}" r="8" fill="${dot}" fill-opacity="${pulse.toFixed(2)}"/>
      <circle cx="${px + 32}" cy="${py + 28}" r="14" fill="none" stroke="${dot}" stroke-opacity="${(pulse * 0.4).toFixed(2)}" stroke-width="2"/>
      <text x="${px + 54}" y="${py + 36}" font-family="Space Grotesk" font-weight="700"
            font-size="24" letter-spacing="2" fill="#E2E8F0">${escXml(label)}</text>
    </g>
  `;
}

function renderMapPin(x, y, text, subtext, color, alpha, scalePop = 1) {
  if (alpha <= 0.01) return "";
  const w = Math.max(text.length * 18 + 44, subtext ? subtext.length * 14 + 44 : 140);
  const h = subtext ? 74 : 48;
  return `
    <g opacity="${alpha.toFixed(3)}" transform="translate(${x.toFixed(1)}, ${y.toFixed(1)}) scale(${scalePop.toFixed(3)})">
      <circle cx="0" cy="0" r="18" fill="${color}" fill-opacity="0.24"/>
      <circle cx="0" cy="0" r="8" fill="${color}" stroke="#FFFFFF" stroke-width="3"/>
      <line x1="0" y1="-10" x2="0" y2="-30" stroke="${color}" stroke-width="3"/>
      <rect x="${(-w / 2).toFixed(1)}" y="${(-30 - h).toFixed(1)}" width="${w.toFixed(1)}" height="${h}" rx="14"
            fill="#08111F" fill-opacity="0.93" stroke="${color}" stroke-width="2.5"/>
      <text x="0" y="${(-30 - h + 33).toFixed(1)}" text-anchor="middle"
            font-family="Montserrat" font-weight="800" font-size="24" letter-spacing="1" fill="#FFFFFF">${escXml(text)}</text>
      ${subtext ? `<text x="0" y="${(-30 - h + 60).toFixed(1)}" text-anchor="middle"
            font-family="Space Grotesk" font-weight="700" font-size="19" fill="${color}">${escXml(subtext)}</text>` : ""}
    </g>
  `;
}

function renderStateLabel(proj, lon, lat, name, color = "#94A3B8", size = 26, alpha = 1, sub = "") {
  if (alpha <= 0.01) return "";
  const p = proj([lon, lat]);
  if (!p || p[0] < -100 || p[0] > W + 100 || p[1] < 80 || p[1] > H - 150) return "";
  return `
    <g opacity="${alpha.toFixed(3)}">
      <text x="${p[0].toFixed(1)}" y="${p[1].toFixed(1)}" text-anchor="middle"
            font-family="Montserrat" font-weight="800" font-size="${size}" letter-spacing="2.5"
            stroke="#060D18" stroke-width="7" paint-order="stroke" stroke-linejoin="round"
            fill="${color}">${escXml(name)}</text>
      ${sub ? `<text x="${p[0].toFixed(1)}" y="${(p[1] + size + 8).toFixed(1)}" text-anchor="middle"
            font-family="Space Grotesk" font-weight="700" font-size="${Math.round(size * 0.74)}" letter-spacing="1.2"
            stroke="#060D18" stroke-width="6" paint-order="stroke" stroke-linejoin="round"
            fill="#FFFFFF">${escXml(sub)}</text>` : ""}
    </g>
  `;
}


function renderChar(name, stateColor, eyeState = 'neutral', mouthState = 'neutral', accessory = null, scale = 1) {
  const w = 210, h = 150;
  return `
    <g transform="scale(${scale})">
      <rect x="8" y="12" width="${w}" height="${h}" rx="30" fill="#000000" fill-opacity="0.45"/>
      <rect x="0" y="0" width="${w}" height="${h}" rx="30" fill="${stateColor}" stroke="#FFFFFF" stroke-width="5.5"/>
      <rect x="22" y="106" width="${w - 44}" height="32" rx="10" fill="#000000" fill-opacity="0.62"/>
      <text x="${w / 2}" y="128" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="18" fill="#FFFFFF" letter-spacing="1.5">${escXml(name)}</text>
      <ellipse cx="70" cy="54" rx="28" ry="34" fill="#FFFFFF" stroke="#0F172A" stroke-width="4.5"/>
      <ellipse cx="140" cy="54" rx="28" ry="34" fill="#FFFFFF" stroke="#0F172A" stroke-width="4.5"/>
      <circle cx="74" cy="57" r="15" fill="#0F172A"/>
      <circle cx="144" cy="57" r="15" fill="#0F172A"/>
      <circle cx="80" cy="50" r="6" fill="#FFFFFF"/>
      <circle cx="150" cy="50" r="6" fill="#FFFFFF"/>
      ${eyeState === 'angry' ? `
        <line x1="38" y1="20" x2="94" y2="36" stroke="#0F172A" stroke-width="7.5" stroke-linecap="round"/>
        <line x1="172" y1="20" x2="116" y2="36" stroke="#0F172A" stroke-width="7.5" stroke-linecap="round"/>
      ` : eyeState === 'sad' ? `
        <line x1="44" y1="35" x2="92" y2="20" stroke="#0F172A" stroke-width="7.5" stroke-linecap="round"/>
        <line x1="166" y1="35" x2="118" y2="20" stroke="#0F172A" stroke-width="7.5" stroke-linecap="round"/>
      ` : eyeState === 'smug' ? `
        <path d="M 42 22 Q 70 16 94 25" fill="none" stroke="#0F172A" stroke-width="6.5" stroke-linecap="round"/>
        <path d="M 168 22 Q 140 16 116 25" fill="none" stroke="#0F172A" stroke-width="6.5" stroke-linecap="round"/>
      ` : `
        <line x1="44" y1="22" x2="92" y2="26" stroke="#0F172A" stroke-width="6" stroke-linecap="round"/>
        <line x1="166" y1="22" x2="118" y2="26" stroke="#0F172A" stroke-width="6" stroke-linecap="round"/>
      `}
      ${mouthState === 'open' ? `
        <path d="M 82 84 Q 105 106 128 84 Z" fill="#0F172A"/>
      ` : mouthState === 'smirk' ? `
        <path d="M 84 84 Q 108 98 130 78" fill="none" stroke="#0F172A" stroke-width="6" stroke-linecap="round"/>
      ` : mouthState === 'frown' ? `
        <path d="M 82 90 Q 105 76 128 90" fill="none" stroke="#0F172A" stroke-width="6" stroke-linecap="round"/>
      ` : `
        <line x1="88" y1="86" x2="122" y2="86" stroke="#0F172A" stroke-width="6" stroke-linecap="round"/>
      `}
      ${accessory === 'sunglasses' ? `
        <path d="M 36 38 L 100 42 L 94 72 L 42 68 Z" fill="#0F172A" stroke="#1E293B" stroke-width="3"/>
        <path d="M 110 42 L 174 38 L 168 68 L 116 72 Z" fill="#0F172A" stroke="#1E293B" stroke-width="3"/>
        <line x1="98" y1="43" x2="112" y2="43" stroke="#0F172A" stroke-width="5.5"/>
      ` : accessory === 'foam_finger' ? `
        <g transform="translate(170, 15) rotate(15)">
          <path d="M 0 50 L 0 18 Q 0 0 16 0 Q 32 0 32 18 L 32 50 Z" fill="#EF4444" stroke="#FFFFFF" stroke-width="3"/>
          <text x="16" y="34" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="18" fill="#FFFFFF">#1</text>
        </g>
      ` : ''}
    </g>
  `;
}

function renderSignpost(x, y, line1, line2, alpha = 1) {
  if (alpha <= 0.01) return "";
  return `
    <g opacity="${alpha.toFixed(3)}" transform="translate(${x.toFixed(1)}, ${y.toFixed(1)})">
      <rect x="-16" y="20" width="32" height="220" rx="6" fill="#000000" fill-opacity="0.35"/>
      <rect x="-210" y="-50" width="420" height="120" rx="14" fill="#000000" fill-opacity="0.35"/>
      <rect x="-20" y="10" width="40" height="230" rx="6" fill="#854D0E" stroke="#451A03" stroke-width="4"/>
      <rect x="-215" y="-60" width="430" height="125" rx="16" fill="#B45309" stroke="#451A03" stroke-width="5"/>
      <line x1="-195" y1="-20" x2="195" y2="-20" stroke="#78350F" stroke-width="2.5" stroke-dasharray="40 15 60 10"/>
      <line x1="-195" y1="25" x2="195" y2="25" stroke="#78350F" stroke-width="2.5" stroke-dasharray="50 20 40 15"/>
      <circle cx="-185" cy="-35" r="5" fill="#E2E8F0" stroke="#334155" stroke-width="2"/>
      <circle cx="185" cy="-35" r="5" fill="#E2E8F0" stroke="#334155" stroke-width="2"/>
      <circle cx="0" cy="-35" r="5.5" fill="#E2E8F0" stroke="#334155" stroke-width="2"/>
      <circle cx="0" cy="42" r="5.5" fill="#E2E8F0" stroke="#334155" stroke-width="2"/>
      <text x="0" y="-6" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="34" fill="#FEF3C7" letter-spacing="1.5">${escXml(line1)}</text>
      ${line2 ? `<text x="0" y="36" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="24" fill="#FDE68A" letter-spacing="1">${escXml(line2)}</text>` : ''}
    </g>
  `;
}

function renderDocCard(imgUri, t, tStart, tEnd, borderColor, tagLeft, tagRight, panDir = 1) {
  const alpha = fadeWindow(t, tStart, tEnd, 0.28, 0.30);
  if (alpha <= 0.01) return "";
  const p = prog(t, tStart, tEnd);
  const slideY = (1 - easeOutCubic(prog(t, tStart, tStart + 0.34))) * 36;
  const cx = 74, cy = 228 + slideY, cw = 932, ch = 576;
  // Smooth cinematic Ken Burns zoom + subtle horizontal drift
  const kbScale = lerp(1.02, 1.13, p);
  const kbX = lerp(panDir > 0 ? -12 : 12, panDir > 0 ? 12 : -12, p);
  const kbY = lerp(-8, 8, p);
  const imgW = cw * kbScale;
  const imgH = ch * kbScale;
  const imgX = cx - (imgW - cw) / 2 + kbX;
  const imgY = cy - (imgH - ch) / 2 + kbY;

  return `
    <g opacity="${alpha.toFixed(3)}">
      <!-- Deep card shadow -->
      <rect x="${cx + 8}" y="${cy + 14}" width="${cw}" height="${ch}" rx="28" fill="#000000" fill-opacity="0.62"/>
      <defs>
        <clipPath id="docCardClip">
          <rect x="${cx}" y="${cy}" width="${cw}" height="${ch}" rx="26"/>
        </clipPath>
      </defs>
      <g clip-path="url(#docCardClip)">
        <image href="${imgUri}" x="${imgX.toFixed(1)}" y="${imgY.toFixed(1)}"
               width="${imgW.toFixed(1)}" height="${imgH.toFixed(1)}" preserveAspectRatio="xMidYMid slice"/>
        <!-- Subtle bottom vignette for tag contrast -->
        <rect x="${cx}" y="${cy + ch - 130}" width="${cw}" height="130" fill="url(#cardBottomGrad)"/>
      </g>
      <rect x="${cx}" y="${cy}" width="${cw}" height="${ch}" rx="26"
            fill="none" stroke="${borderColor}" stroke-width="3.5"/>
      <!-- Archival documentary caption strip inside card -->
      <text x="${cx + 30}" y="${cy + ch - 28}" font-family="Montserrat" font-weight="800"
            font-size="25" letter-spacing="1.5" fill="#FFFFFF">${escXml(tagLeft)}</text>
      <text x="${cx + cw - 30}" y="${cy + ch - 28}" text-anchor="end" font-family="Space Grotesk" font-weight="700"
            font-size="23" letter-spacing="1.5" fill="${borderColor}">${escXml(tagRight)}</text>
    </g>
  `;
}

function renderCurvedArrow(x1, y1, x2, y2, bend, color, progress, alpha = 1) {
  if (alpha <= 0.01 || progress <= 0.01) return "";
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2 + bend;
  const p = clamp(progress);
  // Quadratic Bezier point & tangent at p for clean arrowhead
  const qx = (1 - p) * (1 - p) * x1 + 2 * (1 - p) * p * mx + p * p * x2;
  const qy = (1 - p) * (1 - p) * y1 + 2 * (1 - p) * p * my + p * p * y2;
  const tx = 2 * (1 - p) * (mx - x1) + 2 * p * (x2 - mx);
  const ty = 2 * (1 - p) * (my - y1) + 2 * p * (y2 - my);
  const ang = (Math.atan2(ty, tx) * 180) / Math.PI;
  const approxLen = Math.hypot(x2 - x1, y2 - y1) * 1.35;
  const drawn = approxLen * p;

  return `
    <g opacity="${alpha.toFixed(3)}">
      <path d="M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}"
            fill="none" stroke="${color}" stroke-width="6" stroke-linecap="round"
            stroke-dasharray="${drawn.toFixed(1)} ${approxLen.toFixed(1)}"/>
      <g transform="translate(${qx.toFixed(1)}, ${qy.toFixed(1)}) rotate(${ang.toFixed(1)})">
        <polygon points="0,0 -22,-11 -17,0 -22,11" fill="${color}"/>
      </g>
    </g>
  `;
}

function renderCaptions(t) {
  // Find active group (allow tiny bridge between back-to-back chunks)
  let grp = null;
  for (const g of CAPTION_GROUPS) {
    if (t >= g.start - 0.03 && t <= g.end) {
      grp = g;
      break;
    }
  }
  if (!grp) return "";

  // Determine current active word
  let activeIdx = 0;
  for (let i = 0; i < grp.words.length; i++) {
    if (t >= grp.words[i].start - 0.02) activeIdx = i;
  }

  // Split into max 2 crisp lines if total chars > 17 so it NEVER clips left/right safe margins
  const lines = [];
  let cur = [];
  let curChars = 0;
  grp.words.forEach((w, idx) => {
    if (cur.length > 0 && curChars + w.word.length + 1 > 18) {
      lines.push(cur);
      cur = [{ ...w, idx }];
      curChars = w.word.length;
    } else {
      cur.push({ ...w, idx });
      curChars += w.word.length + 1;
    }
  });
  if (cur.length) lines.push(cur);

  // Subtle pop-in when a new caption chunk appears
  const pop = lerp(0.94, 1.0, easeOutCubic(prog(t, grp.start, grp.start + 0.11)));
  const baseY = lines.length === 1 ? 1445 : 1405;
  const lineH = 78;

  let textSvg = "";
  lines.forEach((line, li) => {
    const y = baseY + li * lineH;
    const spans = line
      .map((w) => {
        const clean = w.word.replace(/[^a-zA-Z0-9]/g, "").toLowerCase();
        const isActive = w.idx === activeIdx;
        const kwColor = HIGHLIGHT_COLORS[clean];
        let fill = "#FFFFFF";
        if (isActive) fill = kwColor || "#FFD166";
        else if (w.idx < activeIdx && kwColor) fill = kwColor;
        const display = w.word.toUpperCase();
        return `<tspan fill="${fill}">${escXml(display)} </tspan>`;
      })
      .join("");

    // Soft drop shadow layer + crisp thick outline text (reads clearly over ANY map frame!)
    const plainLine = line.map((w) => w.word.toUpperCase()).join(" ");
    textSvg += `
      <text x="540" y="${y + 6}" text-anchor="middle"
            font-family="Montserrat" font-weight="900" font-size="60" letter-spacing="1"
            fill="#000000" fill-opacity="0.65" stroke="#000000" stroke-opacity="0.65"
            stroke-width="18" stroke-linejoin="round" paint-order="stroke">${escXml(plainLine)}</text>
      <text x="540" y="${y}" text-anchor="middle"
            font-family="Montserrat" font-weight="900" font-size="60" letter-spacing="1"
            stroke="#060B14" stroke-width="15" stroke-linejoin="round" paint-order="stroke">${spans}</text>
    `;
  });

  return `
    <g transform="translate(540, ${baseY}) scale(${pop.toFixed(3)}) translate(-540, ${-baseY})">
      ${textSvg}
    </g>
  `;
}

// ── Main Frame Composer ────────────────────────────────────────────────────
function renderFrameSvg(t) {
  const cam = sampleCamera(t);
  const projection = d3Geo
    .geoConicConformal()
    .parallels([39, 46])
    .rotate([-cam.lon, 0])
    .center([0, cam.lat])
    .scale(cam.scale)
    .translate([W / 2, cam.cy]);

  const geoPath = d3Geo.geoPath(projection);

  // ── Dynamic state colors based on exact story beats ──────────────────────
  // Wisconsin: warm teal on hook & finale, subtle slate-teal during middle beats
  let wiFill = "#1C354D";
  let wiStroke = "#3B6B94";
  let wiStrokeW = 2.5;
  if (t < 4.7) {
    const k = easeOutCubic(prog(t, 0.05, 0.65));
    wiFill = lerpHex("#18283D", "#155E75", k);
    wiStroke = lerpHex("#334B68", "#38BDF8", k);
    wiStrokeW = lerp(2, 5, k);
  } else if (t >= 26.8 && t < 32.8) {
    wiFill = "#173D52";
    wiStroke = "#38BDF8";
    wiStrokeW = 3;
  } else if (t >= 47.4) {
    const k = easeOutCubic(prog(t, 51.0, 51.8));
    wiFill = lerpHex("#18384C", "#155E75", k);
    wiStroke = "#38BDF8";
    wiStrokeW = lerp(3, 5.5, k);
  }

  // Lower Michigan: lights up amber/blue when referenced
  let lpFill = "#18283D";
  let lpStroke = "#354D6B";
  let lpStrokeW = 2.2;
  if (t >= 1.65 && t < 4.7) {
    const k = easeOutCubic(prog(t, 1.65, 2.3));
    lpFill = lerpHex("#18283D", "#4A3712", k);
    lpStroke = lerpHex("#354D6B", "#FBBF24", k);
    lpStrokeW = 3.5;
  } else if (t >= 6.6 && t < 36.7) {
    lpFill = "#1A365D";
    lpStroke = "#60A5FA";
    lpStrokeW = 3.5;
  } else if (t >= 36.7) {
    lpFill = "#3B2814";
    lpStroke = "#F59E0B";
    lpStrokeW = 3.2;
  }

  // Upper Peninsula (THE STAR OF THE VIDEO!)
  let upFill = "#18283D";
  let upStroke = "#354D6B";
  let upStrokeW = 2.2;
  let upGlow = "";
  const pulse = 0.5 + 0.5 * Math.sin(t * 6.0);

  if (t >= 1.6 && t < 4.9) {
    const k = easeOutCubic(prog(t, 1.6, 2.25));
    upFill = lerpHex("#18283D", "#D97706", k);
    upStroke = "#FDE047";
    upStrokeW = lerp(2.2, 6, k);
    upGlow = "#FBBF24";
  } else if (t >= 26.8 && t < 36.7) {
    // "9,000 square miles of frozen forest" -> icy frost blue; "Michigan hated it" -> dim stormy blue
    const k = easeOutCubic(prog(t, 26.8, 27.7));
    const hate = prog(t, 31.75, 32.3);
    const iceCol = lerpHex("#1E4E8C", "#2563EB", pulse * 0.4);
    upFill = lerpHex("#18283D", lerpHex(iceCol, "#1E3A5F", hate * 0.5), k);
    upStroke = lerpHex("#93C5FD", "#60A5FA", hate);
    upStrokeW = 5.5;
    upGlow = "#60A5FA";
  } else if (t >= 36.7) {
    // Copper + Gold Rush jackpot!! Rich glowing molten copper-gold!
    const k = easeOutCubic(prog(t, 37.6, 39.5));
    const copperRich = lerpHex("#C2410C", "#F59E0B", 0.45 + 0.35 * pulse);
    upFill = lerpHex("#1E3A5F", copperRich, k);
    upStroke = "#FEF08A";
    upStrokeW = 6;
    upGlow = "#FB923C";
  }

  // Ohio: crimson rival!
  let ohFill = "#18283D";
  let ohStroke = "#354D6B";
  let ohStrokeW = 2.2;
  let ohGlow = "";
  if (t >= 4.85) {
    const k = easeOutCubic(prog(t, 4.85, 5.45));
    const active = (t >= 4.85 && t < 14.0) || (t >= 25.4 && t < 27.2) || (t >= 32.9 && t < 36.7) || (t >= 47.4 && t < 49.7);
    ohFill = lerpHex("#18283D", active ? "#991B1B" : "#4C1D24", k);
    ohStroke = active ? "#FF5A5F" : "#B91C1C";
    ohStrokeW = active ? 5 : 2.8;
    if (active) ohGlow = "#FF5A5F";
  }

  // Build base state paths
  let neighborSvg = "";
  for (const id of NEARBY_STATES) {
    if (id === "55" || id === "39") continue;
    const f = stateById.get(id);
    if (!f) continue;
    const d = geoPath(f);
    if (d) {
      neighborSvg += `<path d="${d}" fill="#142032" stroke="#263A54" stroke-width="1.8" stroke-linejoin="round"/>`;
    }
  }

  const canadaPath = canadaFeature ? geoPath(canadaFeature) : "";
  const gratPath = geoPath(graticule) || "";
  const wiPath = geoPath(stateById.get("55")) || "";
  const ohPath = geoPath(stateById.get("39")) || "";
  const lpPath = geoPath(miLP) || "";
  const upPath = geoPath(miUP) || "";
  const stripPath = geoPath(toledoStripGeo) || "";

  // Disputed Toledo Strip visibility (from 7.2s onward!)
  let stripSvg = "";
  if (t >= 7.1 && stripPath) {
    const a = easeOutCubic(prog(t, 7.1, 7.8));
    const ohioOwned = t >= 25.5;
    const fill = ohioOwned ? "#EF4444" : "url(#disputeStripes)";
    const stroke = ohioOwned ? "#FCA5A5" : "#FDE047";
    stripSvg = `
      <g opacity="${a.toFixed(3)}">
        <path d="${stripPath}" fill="none" stroke="${stroke}" stroke-width="12" stroke-opacity="0.28" stroke-linejoin="round"/>
        <path d="${stripPath}" fill="${fill}" stroke="${stroke}" stroke-width="3.2" stroke-linejoin="round"/>
      </g>
    `;
  }

  // ── Scene-specific overlays, callouts, arrows, stat bars & cards ─────────
  let overlays = "";

  // [0.0 - 4.7s] Hook labels: WISCONSIN -> UPPER PENINSULA ("MICHIGAN'S?!") + connecting arc
  if (t < 4.8) {
    overlays += renderStateLabel(projection, -89.7, 44.5, "WISCONSIN", "#BAE6FD", 30, fadeWindow(t, 0.15, 4.75, 0.25, 0.25));
    if (t >= 1.7) {
      const a = fadeWindow(t, 1.7, 4.75, 0.25, 0.25);
      overlays += renderStateLabel(projection, -84.6, 43.4, "MICHIGAN", "#FDE68A", 26, a);
      const pLP = projection([-84.9, 44.6]);
      const pUP = projection([-86.8, 46.2]);
      if (pLP && pUP) {
        overlays += renderCurvedArrow(pLP[0], pLP[1], pUP[0], pUP[1], -55, "#FDE047", prog(t, 1.85, 2.55), a);
      }
      const pPin = projection([-87.5, 46.55]);
      if (pPin) {
        overlays += renderMapPin(pPin[0], pPin[1], "OWNED BY MICHIGAN?!", "WISCONSIN'S \"ROOF\"", "#FBBF24", a, easeOutBack(prog(t, 1.75, 2.15)));
      }
    }
  }

  // [4.9 - 6.6s] Whip to OHIO with cute smug Ohio character!
  if (t >= 4.9 && t < 6.8) {
    const a = fadeWindow(t, 4.95, 6.75, 0.2, 0.25);
    overlays += renderStateLabel(projection, -82.75, 40.25, "OHIO", "#FFFFFF", 42, a, "BLAME THIS STATE");
    overlays += renderStateLabel(projection, -84.6, 43.1, "MICHIGAN", "#93C5FD", 24, a * 0.85);
    // Smug Ohio character on the map
    const pop = easeOutBack(prog(t, 5.0, 5.4));
    overlays += `
      <g opacity="${a.toFixed(3)}" transform="translate(435, 1020) scale(${pop.toFixed(3)})">
        ${renderChar('OHIO', '#DC2626', 'smug', 'smirk', null, 0.95)}
      </g>
    `;
  }

  // [6.6 - 11.4s] Zoom on 1835 TOLEDO STRIP!
  if (t >= 6.6 && t < 11.55) {
    const a = fadeWindow(t, 6.65, 11.5, 0.25, 0.25);
    overlays += renderStateLabel(projection, -84.3, 42.35, "MICHIGAN", "#93C5FD", 32, a);
    overlays += renderStateLabel(projection, -83.6, 40.95, "OHIO", "#FCA5A5", 32, a);
    // Big bold 1835 documentary year stamp above the map
    const ya = fadeWindow(t, 6.65, 11.4, 0.22, 0.28);
    overlays += `
      <g opacity="${ya.toFixed(3)}">
        <text x="540" y="340" text-anchor="middle" font-family="Montserrat" font-weight="900"
              font-size="112" letter-spacing="6" fill="#FFFFFF" stroke="#07111E" stroke-width="12" paint-order="stroke">1835</text>
        <text x="540" y="392" text-anchor="middle" font-family="Space Grotesk" font-weight="700"
              font-size="26" letter-spacing="4" fill="#FBBF24">DISPUTED BORDER · 468 SQ MILES</text>
      </g>
    `;
    const pTol = projection([-83.54, 41.65]);
    if (pTol && t >= 8.2) {
      overlays += renderMapPin(pTol[0], pTol[1], "TOLEDO STRIP", "CLAIMED BY BOTH", "#FDE047",
        fadeWindow(t, 8.2, 11.5, 0.22, 0.25), easeOutBack(prog(t, 8.2, 8.6)));
    }
  }

  // [11.35 - 14.9s] Documentary Card #1: 1835 Armed Militias + "NOBODY DIED" stamp!
  if (t >= 11.3 && t < 14.95) {
    overlays += renderDocCard(IMG_MILITIA, t, 11.32, 14.92, "#FF5A5F", "TOLEDO BORDER STANDOFF", "MI vs. OH MILITIAS", 1);
    const a = fadeWindow(t, 11.5, 14.9, 0.25, 0.25);
    overlays += renderStateLabel(projection, -84.3, 42.22, "MICHIGAN MILITIA", "#93C5FD", 24, a);
    overlays += renderStateLabel(projection, -83.7, 41.08, "OHIO MILITIA", "#FCA5A5", 24, a);

    // At 13.95s: punchy "DEATHS: 0" emerald documentary stamp banner!
    if (t >= 13.92) {
      const sa = fadeWindow(t, 13.92, 14.92, 0.1, 0.2);
      const sp = lerp(1.25, 1.0, easeOutCubic(prog(t, 13.92, 14.18)));
      overlays += `
        <g opacity="${sa.toFixed(3)}" transform="translate(540, 888) scale(${sp.toFixed(3)}) translate(-540, -888)">
          <rect x="250" y="844" width="580" height="88" rx="18" fill="#052E16" fill-opacity="0.95" stroke="#4ADE80" stroke-width="3.5"/>
          <text x="540" y="901" text-anchor="middle" font-family="Montserrat" font-weight="900"
                font-size="38" letter-spacing="3" fill="#4ADE80">TOTAL DEATHS: ZERO</text>
        </g>
      `;
    }
  }

  // [14.9 - 21.25s] Documentary Card #2: Tavern pocketknife + "TWO STICKNEY" archival dossier!
  if (t >= 14.88 && t < 21.3) {
    overlays += renderDocCard(IMG_TAVERN, t, 14.9, 21.25, "#FBBF24", "JULY 15, 1835 · MONROE TAVERN", "SOLE INJURY", -1);
    const cardA = fadeWindow(t, 15.1, 21.2, 0.25, 0.25);
    const showStickney = t >= 19.6;
    const sPop = showStickney ? easeOutBack(prog(t, 19.6, 20.0)) : 0;
    overlays += `
      <g opacity="${cardA.toFixed(3)}">
        <rect x="74" y="838" width="932" height="${showStickney ? 228 : 112}" rx="22"
              fill="#091322" fill-opacity="0.93" stroke="#334155" stroke-width="2.5"/>
        <text x="112" y="886" font-family="Space Grotesk" font-weight="700" font-size="21" letter-spacing="2" fill="#94A3B8">ONLY CASUALTY OF THE WAR</text>
        <text x="112" y="928" font-family="Montserrat" font-weight="800" font-size="29" fill="#F8FAFC">1 Deputy Sheriff · Poked With a Pocketknife</text>
        ${showStickney ? `
          <line x1="112" y1="954" x2="968" y2="954" stroke="#1E293B" stroke-width="2"/>
          <g transform="translate(540, 1012) scale(${sPop.toFixed(3)}) translate(-540, -1012)">
            <text x="112" y="994" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FBBF24">REAL LEGAL NAME OF SUSPECT (BROTHER OF "ONE")</text>
            <text x="112" y="1042" font-family="Montserrat" font-weight="900" font-size="38" letter-spacing="1.5" fill="#FDE047">TWO STICKNEY</text>
          </g>
        ` : ""}
      </g>
    `;
  }

  // [21.3 - 32.9s] The 1836 Compromise: Toledo -> Ohio | 9,000 SQ MI Frozen Forest -> Michigan!
  if (t >= 21.3 && t < 32.95) {
    const baseA = fadeWindow(t, 21.5, 32.9, 0.3, 0.25);
    overlays += renderStateLabel(projection, -89.7, 44.5, "WISCONSIN", "#94A3B8", 25, baseA);
    overlays += renderStateLabel(projection, -84.6, 43.3, "MICHIGAN", "#93C5FD", 26, baseA);
    overlays += renderStateLabel(projection, -82.8, 40.3, "OHIO", "#FCA5A5", 28, baseA);

    if (t >= 21.5 && t < 25.5) {
      const ja = fadeWindow(t, 21.5, 25.45, 0.25, 0.25);
      overlays += `
        <g opacity="${ja.toFixed(3)}">
          <rect x="150" y="232" width="780" height="106" rx="22" fill="#091322" fill-opacity="0.92" stroke="#60A5FA" stroke-width="2.5"/>
          <text x="540" y="276" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="21" letter-spacing="2.5" fill="#60A5FA">PRESIDENT ANDREW JACKSON &amp; CONGRESS</text>
          <text x="540" y="318" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="34" letter-spacing="1.5" fill="#FFFFFF">FORCED A LAND TRADE (1836)</text>
        </g>
      `;
    }

    if (t >= 25.5 && t < 27.4) {
      const pTol = projection([-83.54, 41.65]);
      if (pTol) {
        overlays += renderMapPin(pTol[0], pTol[1], "OHIO KEPT TOLEDO", "468 SQ MILES", "#FF5A5F",
          fadeWindow(t, 25.5, 27.4, 0.18, 0.25), easeOutBack(prog(t, 25.5, 25.85)));
      }
    }

    if (t >= 26.85) {
      const ua = fadeWindow(t, 26.85, 32.9, 0.25, 0.25);
      const pUP = projection([-87.55, 46.55]);
      const pLP = projection([-84.8, 44.6]);
      if (pLP && pUP) {
        overlays += renderCurvedArrow(pLP[0], pLP[1], pUP[0] + 55, pUP[1] + 20, -45, "#93C5FD", prog(t, 27.0, 27.9), ua);
      }
      const hated = t >= 31.75;
      if (pUP) {
        if (!hated) {
          overlays += renderMapPin(
            pUP[0],
            pUP[1],
            "+9,000 SQ MILES",
            "FROZEN WOODS TO MICHIGAN",
            "#60A5FA",
            ua,
            easeOutBack(prog(t, 26.9, 27.35))
          );
        } else {
          // Inspo-style rustic wooden signpost hammered into the Upper Peninsula!
          const signPop = easeOutBack(prog(t, 31.75, 32.1));
          overlays += `
            <g opacity="${ua.toFixed(3)}" transform="translate(${pUP[0].toFixed(1)}, ${(pUP[1] - 40).toFixed(1)}) scale(${signPop.toFixed(3)})">
              ${renderSignpost(0, 0, "FROZEN WASTELAND", "- CONGRESS, 1836")}
            </g>
          `;
          // Angry Michigan character fuming below the signpost!
          const miPop = easeOutBack(prog(t, 31.85, 32.2));
          overlays += `
            <g opacity="${ua.toFixed(3)}" transform="translate(${(pUP[0] - 105).toFixed(1)}, ${(pUP[1] + 160).toFixed(1)}) scale(${miPop.toFixed(3)})">
              ${renderChar('MICHIGAN', '#1D4ED8', 'angry', 'frown', null, 0.95)}
            </g>
          `;
        }
      }
    }
  }

  // [32.95 - 36.7s] Inspo Comedy: Ohio celebrates with #1 foam finger -> Michigan throws egg -> splats right on "...over Toledo."!
  if (t >= 32.95 && t < 36.72) {
    const a = fadeWindow(t, 33.0, 36.68, 0.22, 0.22);
    overlays += renderStateLabel(projection, -82.85, 40.45, "OHIO", "#FCA5A5", 38, a);
    overlays += renderStateLabel(projection, -84.55, 42.95, "MICHIGAN", "#64748B", 26, a * 0.85);

    const pTol = projection([-83.54, 41.65]);
    if (pTol) {
      const punchline = t >= 35.70;
      overlays += renderMapPin(
        pTol[0],
        pTol[1],
        punchline ? "...IT'S TOLEDO." : "OHIO CELEBRATED!",
        punchline ? "468 SQ MI CITY STRIP" : "\"WE WON THE WAR!\"",
        punchline ? "#FF5A5F" : "#FBBF24",
        a,
        punchline ? lerp(1.18, 1.0, easeOutCubic(prog(t, 35.70, 35.95))) : easeOutBack(prog(t, 33.1, 33.5))
      );
    }

    // Animated Inspo Characters on screen!
    // Michigan on left (x=160, y=980), Ohio on right (x=710, y=980)
    // t: 33.0..34.8 = Ohio waving foam finger celebrating
    // t: 34.8..35.5 = Michigan throws egg across screen
    // t: 35.5..36.7 = Splats on Ohio's face with runny yolk!
    const miX = 140, miY = 960;
    const ohX = 730, ohY = 960;
    const splatted = t >= 35.50;

    let eggSvg = '';
    if (t >= 34.70 && t < 35.50) {
      const flyP = (t - 34.70) / 0.80;
      const curX = miX + 180 + (ohX + 105 - (miX + 180)) * flyP;
      const curY = miY + 20 - Math.sin(flyP * Math.PI) * 150;
      eggSvg = `
        <g opacity="${a.toFixed(3)}" transform="translate(${curX.toFixed(1)}, ${curY.toFixed(1)}) rotate(${(flyP * 360).toFixed(1)})">
          <ellipse cx="0" cy="0" rx="18" ry="24" fill="#FEF3C7" stroke="#D97706" stroke-width="3"/>
        </g>
      `;
    } else if (splatted) {
      const r = 52;
      eggSvg = `
        <g opacity="${a.toFixed(3)}" transform="translate(${ohX + 105}, ${ohY + 55})">
          <path d="M ${-r} ${-r*0.2} C ${-r*1.1} ${-r*0.8}, ${-r*0.4} ${-r*1.1}, 0 ${-r} C ${r*0.6} ${-r*1.1}, ${r*1.2} ${-r*0.6}, ${r} 0 C ${r*1.1} ${r*0.7}, ${r*0.5} ${r*1.1}, 0 ${r} C ${-r*0.5} ${r*1.2}, ${-r*1.1} ${r*0.6}, ${-r} ${-r*0.2} Z" fill="#FEF3C7" stroke="#FDE68A" stroke-width="3"/>
          <circle cx="-60" cy="-35" r="7" fill="#FEF3C7"/>
          <circle cx="65" cy="-20" r="6" fill="#FEF3C7"/>
          <circle cx="45" cy="55" r="7.5" fill="#FEF3C7"/>
          <ellipse cx="2" cy="-2" rx="${r*0.45}" ry="${r*0.40}" fill="#F59E0B" stroke="#D97706" stroke-width="3"/>
          <circle cx="-6" cy="-8" r="${r*0.12}" fill="#FFFFFF" fill-opacity="0.8"/>
          <path d="M ${-r*0.2} ${r*0.7} Q ${-r*0.1} ${r*1.5} ${-r*0.18} ${r*1.8} Q ${-r*0.26} ${r*1.5} ${-r*0.2} ${r*0.7}" fill="#FEF3C7"/>
          <path d="M ${r*0.2} ${r*0.8} Q ${r*0.3} ${r*1.6} ${r*0.22} ${r*2.0} Q ${r*0.14} ${r*1.6} ${r*0.2} ${r*0.8}" fill="#FEF3C7"/>
        </g>
      `;
    }

    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(${miX}, ${miY})">
          ${renderChar('MICHIGAN', '#1D4ED8', 'angry', 'frown', null, 0.95)}
        </g>
        <g transform="translate(${ohX}, ${ohY})">
          ${renderChar('OHIO', '#DC2626', splatted ? 'sad' : 'smug', splatted ? 'open' : 'smirk', splatted ? null : 'foam_finger', 0.95)}
        </g>
        ${eggSvg}
      </g>
    `;
  }

  // [36.72 - 39.15s] Michigan starts digging in the Upper Peninsula!
  if (t >= 36.72 && t < 39.15) {
    const a = fadeWindow(t, 36.8, 39.1, 0.22, 0.2);
    overlays += renderStateLabel(projection, -89.4, 44.7, "WISCONSIN", "#64748B", 24, a);
    const pKeweenaw = projection([-88.2, 47.15]);
    if (pKeweenaw) {
      overlays += renderMapPin(pKeweenaw[0], pKeweenaw[1], "1840s SURVEY", "KEWEENAW PENINSULA", "#FB923C", a, easeOutBack(prog(t, 37.2, 37.6)));
    }
  }

  // [39.0 - 45.25s] Documentary Card #3: 4K Copper Mine + "> CA GOLD RUSH" + live 0->90% U.S. COPPER bar!
  if (t >= 38.95 && t < 45.3) {
    overlays += renderDocCard(IMG_COPPER, t, 39.0, 45.25, "#FB923C", "KEWEENAW COPPER RUSH", "BEAT THE CA GOLD RUSH", 1);
    overlays += renderStateLabel(projection, -87.3, 46.4, "UPPER PENINSULA", "#FEF08A", 26, fadeWindow(t, 39.2, 45.2, 0.25, 0.25));

    if (t >= 42.4) {
      const ba = fadeWindow(t, 42.4, 45.25, 0.2, 0.25);
      const pctP = easeOutCubic(prog(t, 42.55, 44.0));
      const pct = Math.round(90 * pctP);
      const barW = Math.round(856 * 0.9 * pctP);
      overlays += `
        <g opacity="${ba.toFixed(3)}">
          <rect x="74" y="834" width="932" height="148" rx="22" fill="#091322" fill-opacity="0.94" stroke="#FB923C" stroke-width="3"/>
          <text x="112" y="888" font-family="Space Grotesk" font-weight="700" font-size="23" letter-spacing="2" fill="#FDBA74">SHARE OF AMERICA'S COPPER SUPPLY (1860s)</text>
          <text x="968" y="892" text-anchor="end" font-family="Montserrat" font-weight="900" font-size="42" fill="#FDE047">${pct}%</text>
          <rect x="112" y="916" width="856" height="32" rx="16" fill="#1E293B"/>
          <rect x="112" y="916" width="${Math.max(24, barW)}" height="32" rx="16" fill="url(#copperBarGrad)"/>
        </g>
      `;
    }
  }

  // [45.25 - 47.45s] Full-map mineral jackpot badges: COPPER + IRON ORE + TIMBER
  if (t >= 45.25 && t < 47.45) {
    const a = fadeWindow(t, 45.28, 47.4, 0.2, 0.22);
    const pills = [
      { label: "90% U.S. COPPER", col: "#FB923C", x: 185 },
      { label: "#1 U.S. IRON ORE", col: "#FBBF24", x: 540 },
      { label: "VAST TIMBER", col: "#4ADE80", x: 885 },
    ];
    overlays += `<g opacity="${a.toFixed(3)}">`;
    pills.forEach((pl, idx) => {
      const sp = easeOutBack(prog(t, 45.3 + idx * 0.16, 45.65 + idx * 0.16));
      overlays += `
        <g transform="translate(${pl.x}, 275) scale(${sp.toFixed(3)})">
          <rect x="-152" y="-34" width="304" height="68" rx="18" fill="#091322" fill-opacity="0.93" stroke="${pl.col}" stroke-width="3"/>
          <text x="0" y="9" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="23" fill="${pl.col}">${escXml(pl.label)}</text>
        </g>
      `;
    });
    overlays += `</g>`;
    overlays += renderStateLabel(projection, -87.4, 46.45, "UPPER PENINSULA", "#FFFFFF", 32, a, "MICHIGAN'S JACKPOT");
    overlays += renderStateLabel(projection, -89.5, 44.6, "WISCONSIN", "#94A3B8", 25, a);
  }

  // [47.45 - end] Finale 3-State Scoreboard + Poor Wisconsin "LOST ITS ROOF" punchline!
  if (t >= 47.45) {
    const a = fadeWindow(t, 47.5, 55.0, 0.22, 0.2);

    // 1. Ohio: got Toledo
    if (t < 51.5) {
      const oa = fadeWindow(t, 47.5, 51.45, 0.2, 0.25);
      overlays += renderStateLabel(projection, -82.8, 40.3, "OHIO", "#FCA5A5", 28, oa, "GOT TOLEDO");
    }
    // 2. Michigan: walked away rich
    if (t >= 49.55) {
      const ma = fadeWindow(t, 49.55, 54.5, 0.2, 0.35);
      overlays += renderStateLabel(projection, -84.6, 43.35, "MICHIGAN", "#FDE047", 27, ma, "GOT RICH");
    }
    // 3. Wisconsin: wasn't even in the fight — AND STILL LOST ITS ROOF!
    if (t >= 51.05) {
      const wa = fadeWindow(t, 51.05, 55.91, 0.2, 0.2);
      const lost = t >= 53.18;
      overlays += renderStateLabel(
        projection,
        -89.65,
        44.55,
        "WISCONSIN",
        "#BAE6FD",
        34,
        wa,
        lost ? "LOST ITS ROOF" : "NOT EVEN IN THE FIGHT"
      );
      const pUP = projection([-87.55, 46.55]);
      if (pUP && lost) {
        overlays += renderMapPin(
          pUP[0],
          pUP[1],
          "STILL MICHIGAN'S",
          "SORRY, WISCONSIN",
          "#FBBF24",
          fadeWindow(t, 53.18, 55.8, 0.15, 0.2),
          easeOutBack(prog(t, 53.18, 53.5))
        );
      }
      // Inspo character comedy in finale!
      // Cool Michigan with sunglasses on the right, sad Wisconsin on the left
      const miPop = easeOutBack(prog(t, 49.65, 50.1));
      const wiPop = easeOutBack(prog(t, 51.13, 51.6));
      overlays += `
        <g opacity="${a.toFixed(3)}">
          <g transform="translate(740, 970) scale(${miPop.toFixed(3)})">
            ${renderChar('MICHIGAN', '#D97706', 'smug', 'smirk', 'sunglasses', 0.95)}
          </g>
          <g transform="translate(130, 970) scale(${wiPop.toFixed(3)})">
            ${renderChar('WISCONSIN', '#0284C7', 'sad', 'frown', null, 0.95)}
          </g>
        </g>
      `;
    }
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  <defs>
    <radialGradient id="oceanGrad" cx="50%" cy="44%" r="68%">
      <stop offset="0%" stop-color="#0E223B"/>
      <stop offset="65%" stop-color="#081526"/>
      <stop offset="100%" stop-color="#040A13"/>
    </radialGradient>
    <linearGradient id="topBottomVig" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#030712" stop-opacity="0.72"/>
      <stop offset="14%" stop-color="#030712" stop-opacity="0.0"/>
      <stop offset="68%" stop-color="#030712" stop-opacity="0.0"/>
      <stop offset="86%" stop-color="#030712" stop-opacity="0.78"/>
      <stop offset="100%" stop-color="#030712" stop-opacity="0.92"/>
    </linearGradient>
    <linearGradient id="cardBottomGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#030712" stop-opacity="0"/>
      <stop offset="100%" stop-color="#030712" stop-opacity="0.88"/>
    </linearGradient>
    <linearGradient id="copperBarGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#EA580C"/>
      <stop offset="60%" stop-color="#F59E0B"/>
      <stop offset="100%" stop-color="#FDE047"/>
    </linearGradient>
    <pattern id="disputeStripes" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="8" height="16" fill="#EF4444"/>
      <rect x="8" width="8" height="16" fill="#3B82F6"/>
    </pattern>
  </defs>

  <!-- Deep Cartographic Great Lakes & Ocean Canvas -->
  <rect width="${W}" height="${H}" fill="url(#oceanGrad)"/>
  <path d="${gratPath}" fill="none" stroke="#1E3A5F" stroke-opacity="0.28" stroke-width="1.2"/>

  <!-- Canada landmass so Great Lakes carve out cleanly -->
  ${canadaPath ? `<path d="${canadaPath}" fill="#0E1929" stroke="#1E3148" stroke-width="1.6" stroke-linejoin="round"/>` : ""}

  <!-- Neighboring U.S. States -->
  ${neighborSvg}

  <!-- Wisconsin -->
  <path d="${wiPath}" fill="${wiFill}" stroke="${wiStroke}" stroke-width="${wiStrokeW}" stroke-linejoin="round"/>

  <!-- Ohio (+ soft outer glow when active) -->
  ${ohGlow ? `<path d="${ohPath}" fill="none" stroke="${ohGlow}" stroke-width="18" stroke-opacity="0.22" stroke-linejoin="round"/>` : ""}
  <path d="${ohPath}" fill="${ohFill}" stroke="${ohStroke}" stroke-width="${ohStrokeW}" stroke-linejoin="round"/>

  <!-- Michigan Lower Peninsula -->
  <path d="${lpPath}" fill="${lpFill}" stroke="${lpStroke}" stroke-width="${lpStrokeW}" stroke-linejoin="round"/>

  <!-- Michigan Upper Peninsula (+ soft outer cartographic bloom!) -->
  ${upGlow ? `<path d="${upPath}" fill="none" stroke="${upGlow}" stroke-width="22" stroke-opacity="0.28" stroke-linejoin="round"/>` : ""}
  ${upGlow ? `<path d="${upPath}" fill="none" stroke="${upGlow}" stroke-width="11" stroke-opacity="0.42" stroke-linejoin="round"/>` : ""}
  <path d="${upPath}" fill="${upFill}" stroke="${upStroke}" stroke-width="${upStrokeW}" stroke-linejoin="round"/>

  <!-- Disputed Toledo Strip -->
  ${stripSvg}

  <!-- Subtle Great Lakes water labels when zoomed wide -->
  ${cam.scale < 6200 ? `
    <text x="${(projection([-87.0, 43.7]) || [-999, -999])[0].toFixed(1)}"
          y="${(projection([-87.0, 43.7]) || [-999, -999])[1].toFixed(1)}"
          text-anchor="middle" font-family="Space Grotesk" font-weight="500" font-size="16"
          letter-spacing="3" fill="#38BDF8" fill-opacity="0.32">LAKE MICHIGAN</text>
    <text x="${(projection([-87.3, 48.1]) || [-999, -999])[0].toFixed(1)}"
          y="${(projection([-87.3, 48.1]) || [-999, -999])[1].toFixed(1)}"
          text-anchor="middle" font-family="Space Grotesk" font-weight="500" font-size="16"
          letter-spacing="3" fill="#38BDF8" fill-opacity="0.32">LAKE SUPERIOR</text>
  ` : ""}

  <!-- Soft cinematic top/bottom vignette -->
  <rect width="${W}" height="${H}" fill="url(#topBottomVig)"/>

  <!-- Story Overlays, Pins, Documentary Cards & Data Bars -->
  ${overlays}

  <!-- Top Chapter Pill -->
  ${renderTopBadge(t)}

  <!-- Synced High-Retention Captions (Strictly inside YouTube Shorts Safe Zone) -->
  ${renderCaptions(t)}
</svg>`;
}

function svgToPng(svg) {
  const resvg = new Resvg(svg, {
    fitTo: { mode: "width", value: W },
    font: {
      fontFiles: FONT_FILES,
      loadSystemFonts: false,
      defaultFontFamily: "Montserrat",
    },
  });
  return resvg.render().asPng();
}

async function main() {
  const mode = process.argv[2] || "preview";

  if (mode === "preview") {
    const outDir = "/tmp/short_previews";
    fs.mkdirSync(outDir, { recursive: true });
    const sampleTimes = [2.8, 5.6, 14.3, 20.4, 32.2, 35.8, 43.8, 53.8, 55.4];
    const t0 = Date.now();
    for (const st of sampleTimes) {
      const png = svgToPng(renderFrameSvg(st));
      const p = path.join(outDir, `frame_${st.toFixed(1).replace(".", "s")}.png`);
      fs.writeFileSync(p, png);
    }
    const elapsed = Date.now() - t0;
    console.log(`Rendered ${sampleTimes.length} preview frames in ${elapsed}ms (${(elapsed / sampleTimes.length).toFixed(1)}ms/frame)`);
    return;
  }

  // Full 1080x1920 30fps MP4 render piped directly into FFmpeg!
  const ffmpegBin = process.argv[3];
  if (!ffmpegBin) throw new Error("Pass ffmpeg path as argv[3]");
  const audioPath = path.join(VID_DIR, "audio_final.wav");
  const outMp4 = path.join(VID_DIR, "final_short.mp4");
  const fps = timeline.fps || 30;
  const totalFrames = Math.ceil(timeline.duration * fps);

  console.log(`Rendering ${totalFrames} frames @ ${fps}fps (${timeline.duration}s) -> ${outMp4}`);
  const ff = spawn(
    ffmpegBin,
    [
      "-y",
      "-f", "image2pipe",
      "-vcodec", "png",
      "-framerate", String(fps),
      "-i", "-",
      "-i", audioPath,
      "-c:v", "libx264",
      "-preset", "veryfast",
      "-crf", "18",
      "-pix_fmt", "yuv420p",
      "-r", String(fps),
      "-c:a", "aac",
      "-b:a", "192k",
      "-movflags", "+faststart",
      "-shortest",
      outMp4,
    ],
    { stdio: ["pipe", "inherit", "pipe"] }
  );

  let stderrBuf = "";
  ff.stderr.on("data", (d) => { stderrBuf += d.toString(); });

  const startMs = Date.now();
  for (let f = 0; f < totalFrames; f++) {
    const t = f / fps;
    const png = svgToPng(renderFrameSvg(t));
    const ok = ff.stdin.write(png);
    if (!ok) {
      await new Promise((resolve) => ff.stdin.once("drain", resolve));
    }
    if ((f + 1) % 300 === 0 || f === totalFrames - 1) {
      const sec = ((Date.now() - startMs) / 1000).toFixed(1);
      console.log(`  [${f + 1}/${totalFrames}] ${sec}s elapsed`);
    }
  }
  ff.stdin.end();

  const code = await new Promise((resolve) => ff.on("close", resolve));
  if (code !== 0) {
    console.error(stderrBuf.slice(-2000));
    process.exit(code);
  }
  const stat = fs.statSync(outMp4);
  console.log(`DONE! Saved ${outMp4} (${(stat.size / 1024 / 1024).toFixed(2)} MB)`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
