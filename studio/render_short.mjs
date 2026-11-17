#!/usr/bin/env node
/**
 * Broadcast-Grade Animated Satellite Cartography Engine (V2 - 57.40s)
 * Style: Vox / Johnny Harris / RealLifeLore photorealistic physical atlas
 * Real Census geography + Great Lakes + Topographic relief texture
 * + Senior motion graphics synced to all 31 story beats:
 *   1. Smooth USA dive into Michigan's 2 pieces
 *   2. Suspense spotlight & radar lock on Toledo
 *   3. 1835 bad map + Toledo Strip loupe + armed militias card
 *   4. "TOTAL DEATHS: 0" impact slam + Monroe Tavern card + Two Stickney dossier
 *   5. Jackson forced trade + 0->9,000 SQ MI live counter
 *   6. "FURIOUS" badge + Ohio Super Bowl stadium + deadpan "...over Toledo."
 *   7. Copper shockwave + Keweenaw Mine card + live 0->90% US copper gauge
 *   8. Sequential 3-state scoreboard (Ohio 1 City | Michigan Jackpot | Wisconsin Lost Roof)
 *   + Clean 1.22s hold after final word (zero audio cutoff!)
 */
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { Resvg } = require(path.resolve("studio/node_modules/@resvg/resvg-js"));
const d3Geo = require(path.resolve("studio/node_modules/d3-geo"));
const topojson = require(path.resolve("studio/node_modules/topojson-client"));

const W = 1080;
const H = 1920;

const ROOT = path.resolve(".");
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

function loadDataUri(relPath, mime) {
  const p = path.join(ROOT, relPath);
  return `data:${mime};base64,` + fs.readFileSync(p).toString("base64");
}

const TERRAIN_URI = loadDataUri("studio/assets/satellite_terrain_opt.jpg", "image/jpeg");
const IMG_MILITIA = loadDataUri("videos/01-michigan-wisconsin-roof/assets/toledo_1835.jpg", "image/jpeg");
const IMG_TAVERN = loadDataUri("videos/01-michigan-wisconsin-roof/assets/tavern_1835.jpg", "image/jpeg");
const IMG_COPPER = loadDataUri("videos/01-michigan-wisconsin-roof/assets/up_copper.jpg", "image/jpeg");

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

const toledoStripGeo = {
  type: "Feature",
  properties: { name: "Toledo Strip" },
  geometry: {
    type: "Polygon",
    coordinates: [[
      [-84.805, 41.700],
      [-83.430, 41.745],
      [-83.390, 41.685],
      [-83.475, 41.615],
      [-84.805, 41.615],
      [-84.805, 41.700],
    ]],
  },
};

const worldFC = topojson.feature(worldTopo, worldTopo.objects.countries);
const canadaFeature = worldFC.features.find((f) => f.properties && (f.properties.name === "Canada" || f.id === "124"));
const graticule = d3Geo.geoGraticule().step([5, 5])();

const NEARBY_STATES = ["17", "18", "27", "19", "21", "42", "36", "54"];

const timeline = JSON.parse(
  fs.readFileSync(path.join(VID_DIR, "timeline.json"), "utf8")
);

const HIGHLIGHT_COLORS = {
  america: "#60A5FA",
  michigan: "#FBBF24",
  split: "#FBBF24",
  two: "#FBBF24",
  pieces: "#FBBF24",
  top: "#38BDF8",
  half: "#38BDF8",
  wisconsin: "#38BDF8",
  attached: "#38BDF8",
  wild: "#FFD166",
  war: "#FF5A5F",
  fighting: "#FF5A5F",
  tiny: "#FFD166",
  city: "#FFD166",
  toledo: "#FF5A5F",
  "1835": "#FBBF24",
  militias: "#FF5A5F",
  border: "#FF5A5F",
  shots: "#FF5A5F",
  fired: "#FF5A5F",
  nobody: "#4ADE80",
  died: "#4ADE80",
  casualty: "#FBBF24",
  pocketknife: "#FBBF24",
  stickney: "#FBBF24",
  jackson: "#FBBF24",
  trade: "#60A5FA",
  carved: "#38BDF8",
  nine: "#60A5FA",
  thousand: "#60A5FA",
  forest: "#4ADE80",
  furious: "#FF5A5F",
  wasteland: "#93C5FD",
  super: "#FBBF24",
  bowl: "#FBBF24",
  digging: "#FB923C",
  copper: "#FB923C",
  iron: "#FDBA74",
  california: "#FBBF24",
  gold: "#FBBF24",
  rush: "#FBBF24",
  ninety: "#FB923C",
  percent: "#FB923C",
  jackpot: "#FBBF24",
  roof: "#38BDF8",
  single: "#4ADE80",
  shot: "#4ADE80",
};

function buildCaptionGroups(clauses) {
  const groups = [];
  for (const c of clauses) {
    const ws = c.words;
    if (ws.length <= 4) {
      groups.push({ start: ws[0].start, end: ws[ws.length - 1].end + 0.08, words: ws });
    } else {
      const chunkSize = ws.length <= 8 ? Math.ceil(ws.length / 2) : 4;
      for (let i = 0; i < ws.length; i += chunkSize) {
        const slice = ws.slice(i, i + chunkSize);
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
const fadeWindow = (t, tIn, tOut, fi = 0.22, fo = 0.22) => {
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

// ── Camera Choreography Keyframes for 57.40s Short ─────────────────────────
const CAM_KEYS = [
  // BEAT 1 (0–5.59s): USA satellite view -> dive into Michigan's 2 pieces
  [0.0,   -96.0, 39.5,  2400, 960],
  [1.3,   -87.8, 44.2,  3800, 910],
  [2.4,   -86.2, 44.8,  5400, 830],
  [4.1,   -87.4, 45.8,  5800, 780],
  [5.6,   -87.4, 45.8,  5800, 780],

  // BEAT 2 (5.91–13.04s): Suspense pull -> pan to MI & OH -> lock on Toledo
  [5.9,   -86.8, 44.5,  4600, 840],
  [8.9,   -86.0, 43.8,  4900, 840],
  [9.2,   -84.5, 42.4,  5600, 820],
  [11.8,  -83.6, 41.65, 8200, 810],
  [13.1,  -83.6, 41.65, 8900, 810],

  // BEAT 3 (13.38–20.71s): 1835 bad map -> Toledo Strip close-up -> militias standoff
  [13.4,  -83.9, 41.72, 11200, 780],
  [17.4,  -83.9, 41.72, 12000, 780],
  [17.8,  -83.9, 41.72, 10200, 1120],
  [20.7,  -83.8, 41.72, 10600, 1120],

  // BEAT 4 (21.00–28.40s): 0 deaths slam -> Tavern card + Two Stickney
  [21.0,  -83.8, 41.72, 10200, 1100],
  [23.5,  -83.8, 41.72, 10400, 1100],
  [24.0,  -83.7, 41.72, 10200, 1100],
  [28.4,  -83.6, 41.72, 10600, 1100],

  // BEAT 5 (28.69–37.07s): Jackson forced trade -> 9,000 sq mi UP transfer!
  [28.7,  -85.8, 43.8,  4300, 820],
  [31.2,  -84.2, 42.1,  5400, 830],
  [33.2,  -87.2, 45.6,  5300, 780],
  [37.0,  -87.0, 45.6,  5500, 780],

  // BEAT 6 (37.37–43.56s): Michigan furious -> Ohio Super Bowl -> deadpan "...over Toledo."
  [37.4,  -86.4, 44.8,  5200, 800],
  [40.5,  -83.5, 41.4,  6800, 810],
  [42.8,  -83.54, 41.66, 9600, 810],
  [43.6,  -83.54, 41.66, 9800, 810],

  // BEAT 7 (43.92–50.12s): Michigan digs -> Copper Rush beat CA Gold Rush -> 90% US copper!
  [44.0,  -87.5, 46.4,  6200, 820],
  [45.8,  -87.6, 46.5,  6600, 1080],
  [50.1,  -87.4, 46.4,  6400, 1080],

  // BEAT 8 (50.46–57.40s): 3-state scoreboard -> Wisconsin lost roof -> 1.22s clean hold & loop
  [50.5,  -86.2, 44.2,  4400, 800],
  [52.6,  -86.5, 44.4,  4500, 800],
  [53.8,  -88.5, 45.3,  5400, 790],
  [56.1,  -88.6, 45.0,  5300, 800],
  [57.4,  -88.6, 44.8,  5200, 820],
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

function renderTopBadge(t) {
  let label = "U.S. BORDER MYSTERY";
  let dot = "#FBBF24";
  if (t >= 5.8 && t < 13.2) { label = "THE TOLEDO WAR · 1835"; dot = "#FF5A5F"; }
  else if (t >= 13.2 && t < 20.8) { label = "THE 468-SQ-MILE DISPUTE"; dot = "#FF5A5F"; }
  else if (t >= 20.8 && t < 28.5) { label = "WAR CASUALTY REPORT · 1835"; dot = "#FBBF24"; }
  else if (t >= 28.5 && t < 37.2) { label = "THE 1836 CONGRESSIONAL DEAL"; dot = "#60A5FA"; }
  else if (t >= 37.2 && t < 43.7) { label = "OHIO'S \"PRIZE\" VS MICHIGAN"; dot = "#FF5A5F"; }
  else if (t >= 43.7 && t < 50.3) { label = "1840s UPPER PENINSULA BOOM"; dot = "#FB923C"; }
  else if (t >= 50.3) { label = "WHO ACTUALLY WON?"; dot = "#4ADE80"; }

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

function renderStateLabel(proj, lon, lat, name, color = "#FFFFFF", size = 26, alpha = 1, sub = "") {
  if (alpha <= 0.01) return "";
  const p = proj([lon, lat]);
  if (!p || p[0] < -100 || p[0] > W + 100 || p[1] < 80 || p[1] > H - 150) return "";
  return `
    <g opacity="${alpha.toFixed(3)}">
      <text x="${p[0].toFixed(1)}" y="${p[1].toFixed(1)}" text-anchor="middle"
            font-family="Montserrat" font-weight="800" font-size="${size}" letter-spacing="2.5"
            stroke="#050C16" stroke-width="7" paint-order="stroke" stroke-linejoin="round"
            fill="${color}">${escXml(name)}</text>
      ${sub ? `<text x="${p[0].toFixed(1)}" y="${(p[1] + size + 8).toFixed(1)}" text-anchor="middle"
            font-family="Space Grotesk" font-weight="700" font-size="${Math.round(size * 0.74)}" letter-spacing="1.2"
            stroke="#050C16" stroke-width="6" paint-order="stroke" stroke-linejoin="round"
            fill="#FDE047">${escXml(sub)}</text>` : ""}
    </g>
  `;
}

function renderDocCard(imgUri, t, tStart, tEnd, borderColor, tagLeft, tagRight, panDir = 1) {
  const alpha = fadeWindow(t, tStart, tEnd, 0.22, 0.24);
  if (alpha <= 0.01) return "";
  const p = prog(t, tStart, tEnd);
  const slideY = (1 - easeOutCubic(prog(t, tStart, tStart + 0.30))) * 36;
  const cx = 74, cy = 228 + slideY, cw = 932, ch = 576;
  const kbScale = lerp(1.02, 1.13, p);
  const kbX = lerp(panDir > 0 ? -12 : 12, panDir > 0 ? 12 : -12, p);
  const kbY = lerp(-8, 8, p);
  const imgW = cw * kbScale;
  const imgH = ch * kbScale;
  const imgX = cx - (imgW - cw) / 2 + kbX;
  const imgY = cy - (imgH - ch) / 2 + kbY;

  return `
    <g opacity="${alpha.toFixed(3)}">
      <rect x="${cx + 8}" y="${cy + 14}" width="${cw}" height="${ch}" rx="28" fill="#000000" fill-opacity="0.65"/>
      <defs>
        <clipPath id="docCardClip_${Math.round(tStart * 10)}">
          <rect x="${cx}" y="${cy}" width="${cw}" height="${ch}" rx="26"/>
        </clipPath>
      </defs>
      <g clip-path="url(#docCardClip_${Math.round(tStart * 10)})">
        <image href="${imgUri}" x="${imgX.toFixed(1)}" y="${imgY.toFixed(1)}"
               width="${imgW.toFixed(1)}" height="${imgH.toFixed(1)}" preserveAspectRatio="xMidYMid slice"/>
        <rect x="${cx}" y="${cy + ch - 130}" width="${cw}" height="130" fill="url(#cardBottomGrad)"/>
      </g>
      <rect x="${cx}" y="${cy}" width="${cw}" height="${ch}" rx="26"
            fill="none" stroke="${borderColor}" stroke-width="3.5"/>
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
  let grp = null;
  for (const g of CAPTION_GROUPS) {
    if (t >= g.start - 0.03 && t <= g.end) {
      grp = g;
      break;
    }
  }
  if (!grp) return "";

  let activeIdx = 0;
  for (let i = 0; i < grp.words.length; i++) {
    if (t >= grp.words[i].start - 0.02) activeIdx = i;
  }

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

  // Dynamic state highlights
  let wiHighlight = "#38BDF8";
  let wiAlpha = 0.18;
  let wiBorder = "#38BDF8";
  let wiWidth = 3.5;

  let lpHighlight = "#FBBF24";
  let lpAlpha = 0.18;
  let lpBorder = "#FBBF24";
  let lpWidth = 3.5;

  let upHighlight = "#FBBF24";
  let upAlpha = 0.18;
  let upBorder = "#FBBF24";
  let upWidth = 3.5;
  let upGlow = "";

  let ohHighlight = "#EF4444";
  let ohAlpha = 0.18;
  let ohBorder = "#EF4444";
  let ohWidth = 3.5;
  let ohGlow = "";

  let upOffsetX = 0;
  let upOffsetY = 0;
  let upDropShadow = false;

  if (t < 5.8) {
    if (t >= 2.5 && t < 5.8) {
      lpAlpha = 0.28;
      lpWidth = 4.5;
      upAlpha = 0.35;
      upBorder = "#FDE047";
      upWidth = 5.5;
      upGlow = "#FBBF24";
      if (t >= 4.19) {
        const liftP = easeOutBack(prog(t, 4.19, 4.75));
        upOffsetX = -12 * liftP;
        upOffsetY = -18 * liftP;
        upDropShadow = true;
      }
    }
  } else if (t >= 5.8 && t < 13.2) {
    wiAlpha = 0.22;
    lpAlpha = 0.28;
    ohAlpha = 0.35;
    ohBorder = "#FF5A5F";
    ohWidth = 5.0;
    ohGlow = "#FF5A5F";
  } else if (t >= 13.2 && t < 20.8) {
    lpAlpha = 0.30;
    ohAlpha = 0.35;
    ohBorder = "#FF5A5F";
    ohGlow = "#FF5A5F";
  } else if (t >= 28.5 && t < 37.2) {
    const dealK = easeOutCubic(prog(t, 33.2, 36.5));
    upHighlight = lerpHex("#38BDF8", "#FBBF24", dealK);
    upBorder = lerpHex("#93C5FD", "#FDE047", dealK);
    upAlpha = 0.35;
    upWidth = 5.5;
    upGlow = "#60A5FA";
  } else if (t >= 37.2 && t < 43.7) {
    lpHighlight = "#EF4444";
    lpBorder = "#FF5A5F";
    lpAlpha = 0.32;
    ohHighlight = "#F59E0B";
    ohBorder = "#FDE047";
    ohAlpha = 0.40;
    ohGlow = "#FBBF24";
  } else if (t >= 43.7 && t < 50.3) {
    const copK = easeOutCubic(prog(t, 44.0, 46.2));
    upHighlight = lerpHex("#FBBF24", "#EA580C", copK);
    upBorder = "#FEF08A";
    upAlpha = 0.45;
    upWidth = 6.5;
    upGlow = "#FB923C";
  } else if (t >= 50.3) {
    ohAlpha = 0.25;
    lpAlpha = 0.32;
    upHighlight = "#F59E0B";
    upBorder = "#FEF08A";
    upAlpha = 0.40;
    upGlow = "#FBBF24";
    wiHighlight = "#38BDF8";
    wiBorder = "#38BDF8";
    wiAlpha = 0.28;
    wiWidth = 5.0;
  }

  const wiD = geoPath(stateById.get("55")) || "";
  const ohD = geoPath(stateById.get("39")) || "";
  const lpD = geoPath(miLP) || "";
  const upD = geoPath(miUP) || "";
  const stripD = geoPath(toledoStripGeo) || "";
  const canadaD = canadaFeature ? geoPath(canadaFeature) : "";
  const gratD = geoPath(graticule) || "";

  let allLandD = "";
  for (const f of statesFC.features) {
    const d = geoPath(f);
    if (d) allLandD += d + " ";
  }
  if (canadaD) allLandD += canadaD + " ";

  let neighborBorders = "";
  for (const id of NEARBY_STATES) {
    if (id === "55" || id === "39") continue;
    const f = stateById.get(id);
    if (!f) continue;
    const d = geoPath(f);
    if (d) neighborBorders += `<path d="${d}" fill="none" stroke="#334155" stroke-width="1.8" stroke-opacity="0.55" stroke-linejoin="round"/>`;
  }

  let stripSvg = "";
  if (t >= 11.9 && stripD) {
    const a = easeOutCubic(prog(t, 11.9, 12.5));
    const ohioOwned = t >= 31.15;
    const fill = ohioOwned ? "#EF4444" : "url(#disputeStripes)";
    const stroke = ohioOwned ? "#FCA5A5" : "#FDE047";
    stripSvg = `
      <g opacity="${a.toFixed(3)}">
        <path d="${stripD}" fill="none" stroke="${stroke}" stroke-width="14" stroke-opacity="0.32" stroke-linejoin="round"/>
        <path d="${stripD}" fill="${fill}" stroke="${stroke}" stroke-width="3.5" stroke-linejoin="round"/>
      </g>
    `;
  }

  let overlays = "";

  // BEAT 1 (0–5.59s): Map of America -> Michigan's two pieces
  if (t < 5.8) {
    const usA = fadeWindow(t, 0.05, 1.8, 0.2, 0.25);
    if (usA > 0.01) {
      overlays += `
        <g opacity="${usA.toFixed(3)}">
          <text x="540" y="380" text-anchor="middle" font-family="Montserrat" font-weight="900"
                font-size="52" letter-spacing="4" fill="#FFFFFF" stroke="#060D18" stroke-width="12" paint-order="stroke">UNITED STATES OF AMERICA</text>
        </g>
      `;
    }

    if (t >= 1.35) {
      const a = fadeWindow(t, 1.35, 5.7, 0.25, 0.25);
      overlays += renderStateLabel(projection, -89.7, 44.5, "WISCONSIN", "#BAE6FD", 32, a);
      overlays += renderStateLabel(projection, -84.6, 43.4, "MICHIGAN", "#FDE68A", 30, a);

      if (t >= 2.5) {
        const p1 = projection([-84.6, 43.8]);
        const p2 = projection([-87.2, 46.5]);
        const pop1 = easeOutBack(prog(t, 2.5, 2.85));
        const pop2 = easeOutBack(prog(t, 3.2, 3.6));
        if (p1) {
          overlays += `
            <g opacity="${a.toFixed(3)}" transform="translate(${p1[0].toFixed(1)}, ${p1[1].toFixed(1)}) scale(${pop1.toFixed(3)})">
              <circle cx="0" cy="0" r="32" fill="#091322" fill-opacity="0.9" stroke="#FBBF24" stroke-width="3"/>
              <text x="0" y="11" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" fill="#FBBF24">1</text>
            </g>
          `;
        }
        if (p2 && t >= 3.2) {
          overlays += `
            <g opacity="${a.toFixed(3)}" transform="translate(${p2[0].toFixed(1)}, ${p2[1].toFixed(1)}) scale(${pop2.toFixed(3)})">
              <circle cx="0" cy="0" r="32" fill="#091322" fill-opacity="0.9" stroke="#FBBF24" stroke-width="3"/>
              <text x="0" y="11" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" fill="#FBBF24">2</text>
            </g>
          `;
        }
      }

      if (t >= 4.19) {
        const pPin = projection([-87.5, 46.55]);
        if (pPin) {
          overlays += renderMapPin(pPin[0] + upOffsetX, pPin[1] + upOffsetY, "ATTACHED TO WISCONSIN!", "MICHIGAN'S \"ROOF\"", "#FBBF24", a, easeOutBack(prog(t, 4.19, 4.6)));
        }
      }
    }
  }

  // BEAT 2 (5.91–13.04s): Suspense Hook
  if (t >= 5.8 && t < 13.2) {
    const a = fadeWindow(t, 5.9, 13.1, 0.25, 0.25);
    overlays += renderStateLabel(projection, -89.7, 44.5, "WISCONSIN", "#94A3B8", 26, a);
    overlays += renderStateLabel(projection, -84.6, 43.1, "MICHIGAN", "#93C5FD", 28, a);
    overlays += renderStateLabel(projection, -82.75, 40.25, "OHIO", "#FCA5A5", 34, a, "THE RIVAL");

    if (t >= 7.27 && t < 9.1) {
      const wa = fadeWindow(t, 7.3, 9.05, 0.15, 0.2);
      const wp = easeOutBack(prog(t, 7.3, 7.65));
      overlays += `
        <g opacity="${wa.toFixed(3)}" transform="translate(540, 290) scale(${wp.toFixed(3)}) translate(-540, -290)">
          <rect x="230" y="246" width="620" height="88" rx="20" fill="#091322" fill-opacity="0.94" stroke="#38BDF8" stroke-width="3"/>
          <text x="540" y="303" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="34" letter-spacing="2" fill="#38BDF8">NOT LOST IN A WAR</text>
        </g>
      `;
    }

    if (t >= 9.15) {
      const pMI = projection([-84.2, 42.6]);
      const pOH = projection([-83.2, 40.6]);
      const pTol = projection([-83.54, 41.65]);
      if (pMI && pOH && pTol) {
        overlays += renderCurvedArrow(pMI[0], pMI[1], pTol[0] - 8, pTol[1] - 8, -25, "#60A5FA", prog(t, 9.3, 10.8), a);
        overlays += renderCurvedArrow(pOH[0], pOH[1], pTol[0] + 8, pTol[1] + 8, 25, "#FF5A5F", prog(t, 9.3, 10.8), a);
      }
    }

    if (t >= 11.93) {
      const pTol = projection([-83.54, 41.65]);
      if (pTol) {
        const rp = easeOutBack(prog(t, 11.93, 12.35));
        const ring = 32 + 8 * Math.sin(t * 8);
        overlays += `
          <g opacity="${a.toFixed(3)}" transform="translate(${pTol[0].toFixed(1)}, ${pTol[1].toFixed(1)}) scale(${rp.toFixed(3)})">
            <circle cx="0" cy="0" r="${ring.toFixed(1)}" fill="none" stroke="#FF5A5F" stroke-width="3" stroke-dasharray="8 6"/>
            <line x1="-40" y1="0" x2="-14" y2="0" stroke="#FF5A5F" stroke-width="3"/>
            <line x1="14" y1="0" x2="40" y2="0" stroke="#FF5A5F" stroke-width="3"/>
            <line x1="0" y1="-40" x2="0" y2="-14" stroke="#FF5A5F" stroke-width="3"/>
            <line x1="0" y1="14" x2="0" y2="40" stroke="#FF5A5F" stroke-width="3"/>
          </g>
        `;
        overlays += renderMapPin(pTol[0], pTol[1], "ONE TINY CITY", "TOLEDO · 468 SQ MI", "#FF5A5F", a, rp);
      }
    }
  }

  // BEAT 3 (13.38–20.71s): 1835 Bad Map & Militias
  if (t >= 13.2 && t < 20.8) {
    const a = fadeWindow(t, 13.4, 20.7, 0.25, 0.25);
    overlays += renderStateLabel(projection, -84.4, 42.35, "MICHIGAN", "#93C5FD", 30, a);
    overlays += renderStateLabel(projection, -83.6, 40.95, "OHIO", "#FCA5A5", 30, a);

    if (t < 17.7) {
      overlays += `
        <g opacity="${a.toFixed(3)}">
          <text x="540" y="340" text-anchor="middle" font-family="Montserrat" font-weight="900"
                font-size="112" letter-spacing="6" fill="#FFFFFF" stroke="#07111E" stroke-width="12" paint-order="stroke">1835</text>
          <text x="540" y="392" text-anchor="middle" font-family="Space Grotesk" font-weight="700"
                font-size="26" letter-spacing="4" fill="#FBBF24">FAULTY MAP SURVEY · THE TOLEDO STRIP</text>
        </g>
      `;
    }

    if (t >= 17.75) {
      overlays += renderDocCard(IMG_MILITIA, t, 17.75, 20.8, "#FF5A5F", "BORDER STANDOFF · 1835", "MI vs. OH MILITIAS", 1);
    }
  }

  // BEAT 4 (21.00–28.40s): 0 Deaths + Tavern & Two Stickney
  if (t >= 20.8 && t < 28.5) {
    if (t < 23.7) {
      if (t >= 22.7) {
        const sa = fadeWindow(t, 22.7, 23.7, 0.1, 0.2);
        const sp = lerp(1.3, 1.0, easeOutCubic(prog(t, 22.7, 23.0)));
        overlays += `
          <g opacity="${sa.toFixed(3)}" transform="translate(540, 680) scale(${sp.toFixed(3)}) translate(-540, -680)">
            <rect x="210" y="620" width="660" height="120" rx="24" fill="#052E16" fill-opacity="0.96" stroke="#4ADE80" stroke-width="4"/>
            <text x="540" y="694" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="52" letter-spacing="4" fill="#4ADE80">TOTAL DEATHS: 0</text>
          </g>
        `;
      }
    } else {
      overlays += renderDocCard(IMG_TAVERN, t, 23.7, 28.5, "#FBBF24", "JULY 15, 1835 · MONROE TAVERN", "SOLE INJURY", -1);
      const cardA = fadeWindow(t, 23.8, 28.45, 0.25, 0.25);
      const showStickney = t >= 26.8;
      const sPop = showStickney ? easeOutBack(prog(t, 26.8, 27.2)) : 0;
      overlays += `
        <g opacity="${cardA.toFixed(3)}">
          <rect x="74" y="838" width="932" height="${showStickney ? 232 : 112}" rx="22"
                fill="#091322" fill-opacity="0.94" stroke="#334155" stroke-width="2.5"/>
          <text x="112" y="886" font-family="Space Grotesk" font-weight="700" font-size="21" letter-spacing="2" fill="#94A3B8">ONLY CASUALTY OF THE WAR</text>
          <text x="112" y="928" font-family="Montserrat" font-weight="800" font-size="29" fill="#F8FAFC">1 Deputy Sheriff · Poked With a Pocketknife</text>
          ${showStickney ? `
            <line x1="112" y1="954" x2="968" y2="954" stroke="#1E293B" stroke-width="2"/>
            <g transform="translate(540, 1014) scale(${sPop.toFixed(3)}) translate(-540, -1014)">
              <text x="112" y="994" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FBBF24">REAL LEGAL NAME OF SUSPECT (BROTHER OF "ONE")</text>
              <text x="112" y="1044" font-family="Montserrat" font-weight="900" font-size="40" letter-spacing="2" fill="#FDE047">TWO STICKNEY</text>
            </g>
          ` : ""}
        </g>
      `;
    }
  }

  // BEAT 5 (28.69–37.07s): Jackson Forced Trade & 9,000 SQ MI
  if (t >= 28.5 && t < 37.2) {
    const a = fadeWindow(t, 28.7, 37.15, 0.25, 0.25);
    overlays += renderStateLabel(projection, -89.7, 44.5, "WISCONSIN", "#94A3B8", 26, a);
    overlays += renderStateLabel(projection, -84.6, 43.3, "MICHIGAN", "#93C5FD", 28, a);
    overlays += renderStateLabel(projection, -82.8, 40.3, "OHIO", "#FCA5A5", 28, a);

    if (t < 32.1) {
      overlays += `
        <g opacity="${a.toFixed(3)}">
          <rect x="150" y="232" width="780" height="106" rx="22" fill="#091322" fill-opacity="0.94" stroke="#60A5FA" stroke-width="2.5"/>
          <text x="540" y="276" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="21" letter-spacing="2.5" fill="#60A5FA">PRESIDENT ANDREW JACKSON &amp; CONGRESS</text>
          <text x="540" y="318" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="34" letter-spacing="1.5" fill="#FFFFFF">FORCED A LAND TRADE (1836)</text>
        </g>
      `;
    }

    if (t >= 31.15 && t < 33.15) {
      const pTol = projection([-83.54, 41.65]);
      if (pTol) {
        overlays += renderMapPin(pTol[0], pTol[1], "OHIO KEPT TOLEDO", "468 SQ MILES", "#FF5A5F", a, easeOutBack(prog(t, 31.15, 31.5)));
      }
    }

    if (t >= 33.18) {
      const pUP = projection([-87.55, 46.55]);
      const pLP = projection([-84.8, 44.6]);
      if (pLP && pUP) {
        overlays += renderCurvedArrow(pLP[0], pLP[1], pUP[0] + 55, pUP[1] + 20, -45, "#93C5FD", prog(t, 33.3, 35.0), a);
      }
      if (pUP) {
        const cntP = easeOutCubic(prog(t, 33.5, 35.5));
        const sqmi = Math.round(9000 * cntP).toLocaleString();
        overlays += renderMapPin(pUP[0], pUP[1], `+${sqmi} SQ MILES`, "CARVED OFF WISCONSIN", "#60A5FA", a, easeOutBack(prog(t, 33.2, 33.7)));
      }
    }
  }

  // BEAT 6 (37.37–43.56s): Michigan Furious / Ohio Super Bowl / Deadpan "...over Toledo."
  if (t >= 37.2 && t < 43.7) {
    const a = fadeWindow(t, 37.4, 43.65, 0.22, 0.22);
    if (t < 40.5) {
      overlays += renderStateLabel(projection, -84.6, 43.4, "MICHIGAN", "#FF5A5F", 34, a, "FURIOUS!");
      const pUP = projection([-87.55, 46.55]);
      if (pUP) {
        overlays += renderMapPin(pUP[0], pUP[1], "\"WORTHLESS WASTELAND\"", "FROZEN WILDERNESS", "#FF5A5F", a, easeOutBack(prog(t, 37.4, 37.9)));
      }
    } else {
      overlays += renderStateLabel(projection, -82.85, 40.45, "OHIO", "#FDE047", 38, a);
      const pTol = projection([-83.54, 41.65]);
      if (pTol) {
        const punchline = t >= 42.89;
        overlays += renderMapPin(
          pTol[0],
          pTol[1],
          punchline ? "...IT'S TOLEDO." : "SUPER BOWL CELEBRATION!",
          punchline ? "468 SQ MI CITY STRIP" : "\"WE WON THE WAR!\"",
          punchline ? "#FF5A5F" : "#FBBF24",
          a,
          punchline ? lerp(1.22, 1.0, easeOutCubic(prog(t, 42.89, 43.15))) : easeOutBack(prog(t, 40.6, 41.1))
        );
      }
    }
  }

  // BEAT 7 (43.92–50.12s): Keweenaw Copper Boom Card & 90% Gauge
  if (t >= 43.7 && t < 50.3) {
    overlays += renderDocCard(IMG_COPPER, t, 43.95, 50.25, "#FB923C", "KEWEENAW COPPER BOOM · 1840s", "BEAT THE CA GOLD RUSH", 1);
    overlays += renderStateLabel(projection, -87.3, 46.4, "UPPER PENINSULA", "#FEF08A", 28, fadeWindow(t, 44.0, 50.2, 0.25, 0.25));

    if (t >= 47.0) {
      const ba = fadeWindow(t, 47.0, 50.25, 0.2, 0.25);
      const pctP = easeOutCubic(prog(t, 47.2, 49.2));
      const pct = Math.round(90 * pctP);
      const barW = Math.round(856 * 0.9 * pctP);
      overlays += `
        <g opacity="${ba.toFixed(3)}">
          <rect x="74" y="834" width="932" height="148" rx="22" fill="#091322" fill-opacity="0.95" stroke="#FB923C" stroke-width="3"/>
          <text x="112" y="888" font-family="Space Grotesk" font-weight="700" font-size="23" letter-spacing="2" fill="#FDBA74">SHARE OF AMERICA'S COPPER SUPPLY (1860s)</text>
          <text x="968" y="892" text-anchor="end" font-family="Montserrat" font-weight="900" font-size="44" fill="#FDE047">${pct}%</text>
          <rect x="112" y="916" width="856" height="32" rx="16" fill="#1E293B"/>
          <rect x="112" y="916" width="${Math.max(24, barW)}" height="32" rx="16" fill="url(#copperBarGrad)"/>
        </g>
      `;
    }
  }

  // BEAT 8 (50.46–57.40s): Sequential 3-State Finale Scoreboard & Clean Hold
  if (t >= 50.3) {
    const a = fadeWindow(t, 50.5, 57.40, 0.22, 0.35);

    const cards = [
      { tStart: 50.46, col: "#EF4444", state: "OHIO", res: "1 CITY", x: 200 },
      { tStart: 51.60, col: "#F59E0B", state: "MICHIGAN", res: "JACKPOT", x: 540 },
      { tStart: 52.88, col: "#38BDF8", state: "WISCONSIN", res: "LOST ROOF", x: 880 },
    ];
    cards.forEach((c) => {
      if (t < c.tStart) return;
      const sp = easeOutBack(prog(t, c.tStart, c.tStart + 0.35));
      overlays += `
        <g opacity="${a.toFixed(3)}" transform="translate(${c.x}, 275) scale(${sp.toFixed(3)})">
          <rect x="-150" y="-38" width="300" height="76" rx="20" fill="#091322" fill-opacity="0.94" stroke="${c.col}" stroke-width="3"/>
          <text x="0" y="-8" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="19" letter-spacing="2" fill="#94A3B8">${escXml(c.state)}</text>
          <text x="0" y="24" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="26" letter-spacing="1" fill="${c.col}">${escXml(c.res)}</text>
        </g>
      `;
    });

    if (t >= 52.88) {
      const lost = t >= 54.84;
      overlays += renderStateLabel(
        projection,
        -89.65,
        44.55,
        "WISCONSIN",
        "#BAE6FD",
        34,
        a,
        lost ? "LOST ITS ROOF · 0 SHOTS" : "NOT EVEN IN THE FIGHT"
      );
      const pUP = projection([-87.55, 46.55]);
      if (pUP && lost) {
        overlays += renderMapPin(
          pUP[0],
          pUP[1],
          "STILL MICHIGAN'S",
          "SORRY, WISCONSIN",
          "#FBBF24",
          a,
          easeOutBack(prog(t, 54.84, 55.25))
        );
      }
    }
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  <defs>
    <radialGradient id="waterBg" cx="50%" cy="44%" r="72%">
      <stop offset="0%" stop-color="#0E243A"/>
      <stop offset="65%" stop-color="#081524"/>
      <stop offset="100%" stop-color="#030912"/>
    </radialGradient>
    <linearGradient id="topBottomVig" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#030712" stop-opacity="0.75"/>
      <stop offset="14%" stop-color="#030712" stop-opacity="0.0"/>
      <stop offset="68%" stop-color="#030712" stop-opacity="0.0"/>
      <stop offset="86%" stop-color="#030712" stop-opacity="0.80"/>
      <stop offset="100%" stop-color="#030712" stop-opacity="0.94"/>
    </linearGradient>
    <linearGradient id="cardBottomGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#030712" stop-opacity="0"/>
      <stop offset="100%" stop-color="#030712" stop-opacity="0.90"/>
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
    <clipPath id="allLandClip">
      <path d="${allLandD}"/>
    </clipPath>
  </defs>

  <rect width="${W}" height="${H}" fill="url(#waterBg)"/>
  <path d="${gratD}" fill="none" stroke="#1E3A5F" stroke-opacity="0.25" stroke-width="1.2"/>

  <!-- Coastal shelf turquoise glow hugging all shores -->
  <path d="${allLandD}" fill="none" stroke="#38BDF8" stroke-width="18" stroke-opacity="0.14" stroke-linejoin="round"/>
  <path d="${allLandD}" fill="none" stroke="#0284C7" stroke-width="8" stroke-opacity="0.22" stroke-linejoin="round"/>

  <!-- REALISTIC PHYSICAL SATELLITE ATLAS LANDMASS -->
  <g clip-path="url(#allLandClip)">
    <image href="${TERRAIN_URI}" x="0" y="0" width="${W}" height="${H}" preserveAspectRatio="none"/>
    <rect width="${W}" height="${H}" fill="#143820" fill-opacity="0.24"/>
  </g>

  <!-- Surrounding U.S. State Borders -->
  ${neighborBorders}

  <!-- Feature States Overlays & Cartographic Highlighting -->
  <!-- Wisconsin -->
  <path d="${wiD}" fill="${wiHighlight}" fill-opacity="${wiAlpha.toFixed(2)}"
        stroke="${wiBorder}" stroke-width="${wiWidth.toFixed(1)}" stroke-linejoin="round"/>

  <!-- Ohio -->
  ${ohGlow ? `<path d="${ohD}" fill="none" stroke="${ohGlow}" stroke-width="20" stroke-opacity="0.30" stroke-linejoin="round"/>` : ""}
  <path d="${ohD}" fill="${ohHighlight}" fill-opacity="${ohAlpha.toFixed(2)}"
        stroke="${ohBorder}" stroke-width="${ohWidth.toFixed(1)}" stroke-linejoin="round"/>

  <!-- Michigan Lower Peninsula -->
  <path d="${lpD}" fill="${lpHighlight}" fill-opacity="${lpAlpha.toFixed(2)}"
        stroke="${lpBorder}" stroke-width="${lpWidth.toFixed(1)}" stroke-linejoin="round"/>

  <!-- Michigan Upper Peninsula (with optional 3D lift & cartographic bloom!) -->
  ${upDropShadow ? `<path d="${upD}" transform="translate(${upOffsetX + 14}, ${upOffsetY + 20})" fill="#000000" fill-opacity="0.65" stroke="#000000" stroke-width="6" stroke-linejoin="round"/>` : ""}
  <g transform="translate(${upOffsetX.toFixed(1)}, ${upOffsetY.toFixed(1)})">
    ${upGlow ? `<path d="${upD}" fill="none" stroke="${upGlow}" stroke-width="24" stroke-opacity="0.32" stroke-linejoin="round"/>` : ""}
    ${upGlow ? `<path d="${upD}" fill="none" stroke="${upGlow}" stroke-width="12" stroke-opacity="0.45" stroke-linejoin="round"/>` : ""}
    <path d="${upD}" fill="${upHighlight}" fill-opacity="${upAlpha.toFixed(2)}"
          stroke="${upBorder}" stroke-width="${upWidth.toFixed(1)}" stroke-linejoin="round"/>
  </g>

  <!-- Disputed Toledo Strip -->
  ${stripSvg}

  <!-- Soft cinematic top & bottom vignette -->
  <rect width="${W}" height="${H}" fill="url(#topBottomVig)"/>

  <!-- Senior Motion-Graphics Overlays, Pins, Dossiers & Scoreboards -->
  ${overlays}

  <!-- Top Chapter Pill -->
  ${renderTopBadge(t)}

  <!-- Synced Captions (Inside Safe Zone) -->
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
    const outDir = "/tmp/v2_short_previews";
    fs.mkdirSync(outDir, { recursive: true });
    const sampleTimes = [1.2, 4.8, 8.5, 12.5, 19.5, 27.2, 35.0, 42.5, 48.5, 54.5, 56.8];
    console.log(`Rendering ${sampleTimes.length} V2 preview frames...`);
    const t0 = Date.now();
    for (const st of sampleTimes) {
      const png = svgToPng(renderFrameSvg(st));
      const p = path.join(outDir, `frame_${st.toFixed(1).replace(".", "s")}.png`);
      fs.writeFileSync(p, png);
    }
    const elapsed = Date.now() - t0;
    console.log(`Rendered preview frames in ${elapsed}ms (${(elapsed / sampleTimes.length).toFixed(1)}ms/frame)`);
    return;
  }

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
    if ((f + 1) % 150 === 0 || f === totalFrames - 1) {
      const sec = ((Date.now() - startMs) / 1000).toFixed(1);
      const fpsReal = ((f + 1) / ((Date.now() - startMs) / 1000)).toFixed(1);
      console.log(`  [${f + 1}/${totalFrames}] ${sec}s elapsed (${fpsReal} fps)`);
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
