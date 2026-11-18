import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const d3Geo = require("d3-geo");
const topojson = require("topojson-client");

const W = 1080;
const H = 1920;
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const VID_DIR = path.join(ROOT, "videos/02-point-roberts");

const usStatesTopo = JSON.parse(
  fs.readFileSync(path.join(ROOT, "studio/node_modules/us-atlas/states-10m.json"), "utf8")
);
const worldTopo = JSON.parse(
  fs.readFileSync(path.join(ROOT, "studio/node_modules/world-atlas/countries-50m.json"), "utf8")
);

const statesFC = topojson.feature(usStatesTopo, usStatesTopo.objects.states);
const worldFC = topojson.feature(worldTopo, worldTopo.objects.countries);

const canadaFeature = worldFC.features.find((f) => String(f.id) === "124");
const waState = statesFC.features.find((f) => String(f.id).padStart(2, "0") === "53");
const pointRobertsGeom = waState.geometry.coordinates[7];
const pointRobertsFeature = {
  type: "Feature",
  geometry: {
    type: "Polygon",
    coordinates: pointRobertsGeom
  }
};

function loadImgDataUri(filename) {
  const b64 = fs.readFileSync(path.join(VID_DIR, "assets", filename)).toString("base64");
  return `data:image/jpeg;base64,${b64}`;
}
const SAT_PNW = loadImgDataUri("sat_pnw_globe.jpg");
const SAT_AERIAL = loadImgDataUri("sat_point_roberts_aerial.jpg");
const IMG_TREATY = loadImgDataUri("doc_treaty_1846.jpg");
const IMG_DITCH = loadImgDataUri("doc_border_ditch.jpg");
const IMG_BOOTH = loadImgDataUri("doc_border_booth.jpg");

function lerp(a, b, t) { return a + (b - a) * t; }
function prog(t, a, b) { return Math.max(0, Math.min(1, (t - a) / (b - a))); }
function easeOutCubic(x) { return 1 - Math.pow(1 - x, 3); }
function easeInOutCubic(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
function easeOutBack(x) {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}
function fadeWindow(t, start, end, fadeIn = 0.25, fadeOut = 0.25) {
  if (t < start || t > end) return 0;
  if (t < start + fadeIn) return (t - start) / fadeIn;
  if (t > end - fadeOut) return (end - t) / fadeOut;
  return 1;
}

const timeline = JSON.parse(fs.readFileSync(path.join(VID_DIR, "timeline.json"), "utf8"));
export const TOTAL_DURATION = timeline.total_duration;
export const FPS = 30;
export const TOTAL_FRAMES = Math.round(TOTAL_DURATION * FPS);

function getSubtitle(t) {
  for (const b of timeline.beats) {
    if (t >= b.start && t < b.end) return b.text;
  }
  return "";
}

function getCamera(t) {
  if (t < 7.16) {
    // Beat 1: Hook - Space down to PNW / 49th parallel
    const k = easeOutCubic(prog(t, 0.0, 5.0));
    return { lon: lerp(-115.0, -122.9, k), lat: lerp(45.0, 48.95, k), scale: lerp(3200, 16000, k), cy: H / 2 };
  } else if (t < 13.18) {
    // Beat 2: Zoom straight into Point Roberts
    const k = easeOutCubic(prog(t, 7.16, 11.0));
    return { lon: lerp(-122.9, -123.05, k), lat: lerp(48.95, 49.00, k), scale: lerp(16000, 42000, k), cy: H / 2 - 80 };
  } else if (t < 20.07) {
    // Beat 3: Oregon treaty 1846 - pull out to show the 49th parallel slicing straight across
    const k = easeInOutCubic(prog(t, 13.18, 16.5));
    return { lon: lerp(-123.05, -120.0, k), lat: lerp(49.00, 49.0, k), scale: lerp(42000, 7000, k), cy: H / 2 + 100 };
  } else if (t < 27.17) {
    // Beat 4: Sliced peninsula - close up on 56th street border
    const k = easeInOutCubic(prog(t, 20.07, 23.5));
    return { lon: lerp(-120.0, -123.05, k), lat: lerp(49.0, 49.00, k), scale: lerp(7000, 44000, k), cy: H / 2 - 40 };
  } else if (t < 38.41) {
    // Beat 5: Daily commute route across border to Blaine
    const k = easeInOutCubic(prog(t, 27.17, 30.5));
    return { lon: lerp(-123.05, -122.8, k), lat: lerp(49.00, 49.00, k), scale: lerp(44000, 21000, k), cy: H / 2 };
  } else if (t < 48.06) {
    // Beat 6: Crime getaway route punchline - customs booth
    const k = easeInOutCubic(prog(t, 38.41, 41.5));
    return { lon: lerp(-122.8, -123.05, k), lat: lerp(49.00, 49.00, k), scale: lerp(21000, 39000, k), cy: H / 2 - 70 };
  } else {
    // Beat 7: Infinite loop zoom out
    const k = easeOutCubic(prog(t, 48.06, 53.0));
    return { lon: lerp(-123.05, -118.0, k), lat: lerp(49.00, 46.5, k), scale: lerp(39000, 3400, k), cy: H / 2 };
  }
}

export function renderFrameSvg(t) {
  const cam = getCamera(t);
  const projection = d3Geo.geoMercator().center([cam.lon, cam.lat]).scale(cam.scale).translate([W / 2, cam.cy]);
  const geoPath = d3Geo.geoPath(projection);

  const canadaPath = geoPath(canadaFeature) || "";
  const waPath = geoPath(waState) || "";
  const ptRobPath = geoPath(pointRobertsFeature) || "";

  const lineP1 = projection([-130.0, 49.0]);
  const lineP2 = projection([-110.0, 49.0]);

  let satLayer = "";
  // In beat 1 (hook), blend in realistic satellite photo backdrop for physical relief
  if (t < 7.16) {
    const satOpacity = 0.65;
    const pCenter = projection([-123.1, 49.1]);
    const satW = 1800 * (cam.scale / 16000);
    const satH = satW * 1.2;
    satLayer = `
      <g opacity="${satOpacity.toFixed(2)}">
        <image href="${SAT_PNW}" x="${pCenter[0] - satW/2}" y="${pCenter[1] - satH/2}" width="${satW}" height="${satH}" preserveAspectRatio="xMidYMid slice"/>
      </g>
    `;
  } else if (t >= 7.16 && t < 13.18) {
    // Beat 2: High altitude aerial satellite view of the actual peninsula
    const pPR = projection([-123.055, 48.988]);
    const satW = 1400 * (cam.scale / 42000);
    const satH = satW;
    satLayer = `
      <g opacity="0.6">
        <image href="${SAT_AERIAL}" x="${pPR[0] - satW/2}" y="${pPR[1] - satH/2}" width="${satW}" height="${satH}" preserveAspectRatio="xMidYMid slice"/>
      </g>
    `;
  }

  let overlays = "";

  // Beat 1: Hook (0.0s -> 7.16s)
  if (t < 7.16) {
    const a = fadeWindow(t, 0.2, 7.0, 0.25, 0.25);
    const pPR = projection([-123.055, 48.988]);
    if (pPR) {
      overlays += `
        <g opacity="${a.toFixed(3)}">
          <circle cx="${pPR[0]}" cy="${pPR[1]}" r="60" fill="#EF4444" fill-opacity="0.3"/>
          <circle cx="${pPR[0]}" cy="${pPR[1]}" r="18" fill="#EF4444" stroke="#FFFFFF" stroke-width="4"/>
          <rect x="140" y="220" width="800" height="110" rx="22" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3"/>
          <text x="540" y="265" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="22" letter-spacing="3" fill="#F87171">TACTICAL BORDER ALERT</text>
          <text x="540" y="305" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" letter-spacing="1.5" fill="#FFFFFF">ARMED CUSTOMS: 4x PER DAY</text>
        </g>
      `;
    }
  }

  // Beat 2: Welcome to Point Roberts (7.16s -> 13.18s) - Crystal Clean Tactical Heads-Up Display
  if (t >= 7.16 && t < 13.18) {
    const a = fadeWindow(t, 7.2, 13.0, 0.2, 0.2);
    const pCan = projection([-123.055, 49.04]);
    const pPR = projection([-123.055, 48.975]);
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <!-- Top Canadian Header Badge -->
        <rect x="140" y="200" width="800" height="110" rx="22" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3"/>
        <text x="540" y="245" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="3" fill="#F87171">NORTH OF 49TH PARALLEL</text>
        <text x="540" y="285" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" letter-spacing="2" fill="#FFFFFF">BRITISH COLUMBIA (CANADA)</text>

        <!-- Point Roberts Pin Callout -->
        <g transform="translate(${pPR[0]}, ${pPR[1]})">
          <rect x="-240" y="0" width="480" height="90" rx="18" fill="#091322" fill-opacity="0.96" stroke="#38BDF8" stroke-width="3"/>
          <text x="0" y="38" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="24" letter-spacing="2" fill="#38BDF8">POINT ROBERTS (USA)</text>
          <text x="0" y="68" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="17" letter-spacing="1.5" fill="#FDE047">5 SQ MILES · ZERO US ROADS</text>
        </g>
      </g>
    `;
  }

  // Beat 3: 1846 Oregon Treaty (13.18s -> 20.07s)
  if (t >= 13.18 && t < 20.07) {
    const a = fadeWindow(t, 13.3, 19.9, 0.2, 0.25);
    const cardScale = easeOutBack(prog(t, 13.3, 13.8));
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(540, 560) scale(${cardScale.toFixed(3)}) translate(-540, -560)">
          <rect x="140" y="240" width="800" height="420" rx="24" fill="#091322" fill-opacity="0.95" stroke="#F59E0B" stroke-width="3.5"/>
          <clipPath id="treatyClip"><rect x="156" y="256" width="768" height="280" rx="16"/></clipPath>
          <image href="${IMG_TREATY}" x="156" y="256" width="768" height="280" preserveAspectRatio="xMidYMid slice" clip-path="url(#treatyClip)"/>
          <text x="540" y="580" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" letter-spacing="2" fill="#FFFFFF">OREGON TREATY (1846)</text>
          <text x="540" y="620" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FBBF24">THE 49TH PARALLEL COMPROMISE</text>
        </g>
      </g>
    `;
  }

  // Beat 4: Sliced Peninsula & Ditch (20.07s -> 27.17s)
  if (t >= 20.07 && t < 27.17) {
    const a = fadeWindow(t, 20.2, 27.0, 0.2, 0.25);
    const cardScale = easeOutBack(prog(t, 20.2, 20.7));
    const pDitch = projection([-123.055, 49.000]);
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(540, 560) scale(${cardScale.toFixed(3)}) translate(-540, -560)">
          <rect x="140" y="240" width="800" height="420" rx="24" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3.5"/>
          <clipPath id="ditchClip"><rect x="156" y="256" width="768" height="280" rx="16"/></clipPath>
          <image href="${IMG_DITCH}" x="156" y="256" width="768" height="280" preserveAspectRatio="xMidYMid slice" clip-path="url(#ditchClip)"/>
          <text x="540" y="580" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" letter-spacing="2" fill="#FFFFFF">56TH STREET BORDER DITCH</text>
          <text x="540" y="620" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#F87171">A DITCH DIVIDING TWO NATIONS</text>
        </g>
        <circle cx="${pDitch[0]}" cy="${pDitch[1]}" r="20" fill="#EF4444" stroke="#FFFFFF" stroke-width="4"/>
      </g>
    `;
  }

  // Beat 5: Commute Bus & Diplomat Passports (27.17s -> 38.41s)
  if (t >= 27.17 && t < 38.41) {
    const a = fadeWindow(t, 27.3, 38.2, 0.2, 0.25);
    const busProg = prog(t, 27.5, 37.5);
    const pPR = projection([-123.055, 48.988]);
    const pBC = projection([-123.055, 49.015]);
    const pBL = projection([-122.75, 48.99]);

    let busX, busY;
    if (busProg < 0.3) {
      const k = busProg / 0.3;
      busX = lerp(pPR[0], pBC[0], k);
      busY = lerp(pPR[1], pBC[1], k);
    } else if (busProg < 0.7) {
      const k = (busProg - 0.3) / 0.4;
      busX = lerp(pBC[0], pBL[0], k);
      busY = lerp(pBC[1], pBL[1] - 40, k);
    } else {
      const k = (busProg - 0.7) / 0.3;
      busX = lerp(pBL[0], pBL[0], k);
      busY = lerp(pBL[1] - 40, pBL[1] + 50, k);
    }

    overlays += `
      <g opacity="${a.toFixed(3)}">
        <path d="M${pPR[0]},${pPR[1]} L${pBC[0]},${pBC[1]} Q${lerp(pBC[0], pBL[0], 0.5)},${pBC[1] - 60} ${pBL[0]},${pBL[1] - 40} L${pBL[0]},${pBL[1] + 50}" 
              stroke="#FACC15" stroke-width="6" stroke-dasharray="12,6" fill="none"/>
        <g transform="translate(${busX}, ${busY})">
          <circle cx="0" cy="0" r="34" fill="#F59E0B" stroke="#000000" stroke-width="3.5"/>
          <text x="0" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="16" fill="#000000">BUS</text>
        </g>
        <rect x="140" y="180" width="800" height="120" rx="22" fill="#091322" fill-opacity="0.95" stroke="#38BDF8" stroke-width="3"/>
        <text x="540" y="225" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="3" fill="#38BDF8">STUDENT PASSPORT LOG</text>
        <text x="540" y="270" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" letter-spacing="2" fill="#FDE047">1,400+ BORDER STAMPS BY GRADUATION</text>
        <g transform="translate(540, ${H / 2 - 20})">
          <rect x="-180" y="-35" width="170" height="70" rx="14" fill="#DC2626"/>
          <text x="-95" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="18" fill="#FFFFFF">CANADA ENTRY</text>
          <rect x="10" y="-35" width="170" height="70" rx="14" fill="#2563EB"/>
          <text x="95" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="18" fill="#FFFFFF">USA RE-ENTRY</text>
        </g>
      </g>
    `;
  }

  // Beat 6: Crime Free / Getaway Route Payoff (38.41s -> 48.06s)
  if (t >= 38.41 && t < 48.06) {
    const a = fadeWindow(t, 38.6, 47.9, 0.2, 0.25);
    const cardScale = easeOutBack(prog(t, 38.6, 39.1));
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(540, 560) scale(${cardScale.toFixed(3)}) translate(-540, -560)">
          <rect x="140" y="240" width="800" height="420" rx="24" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3.5"/>
          <clipPath id="boothClip"><rect x="156" y="256" width="768" height="280" rx="16"/></clipPath>
          <image href="${IMG_BOOTH}" x="156" y="256" width="768" height="280" preserveAspectRatio="xMidYMid slice" clip-path="url(#boothClip)"/>
          <text x="540" y="580" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" letter-spacing="2" fill="#FFFFFF">GETAWAY ROUTE: CUSTOMS LINE</text>
          <text x="540" y="620" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#EF4444">WAITING IN LINE TO DECLARE STOLEN CASH</text>
        </g>
      </g>
    `;
  }

  // Beat 7: Infinite Loop Hook Setup (48.06s -> 55.43s)
  if (t >= 48.06) {
    const a = fadeWindow(t, 48.2, 55.4, 0.2, 0.3);
    overlays += `
      <g opacity="${a.toFixed(3)}" transform="translate(540, 680)">
        <circle cx="0" cy="0" r="95" fill="#0F172A" stroke="#38BDF8" stroke-width="4"/>
        <text x="0" y="15" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="56" fill="#38BDF8">🧭</text>
        <text x="0" y="145" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="44" letter-spacing="3" fill="#FFFFFF">ODD STATE OUT</text>
        <text x="0" y="190" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="24" letter-spacing="2" fill="#FDE047">WHO WOULD CROSS THIS DAILY?</text>
      </g>
    `;
  }

  // Guru-Grade Kinetic Word-Wrapped Subtitles
  const currentSub = getSubtitle(t);
  let subSvg = "";
  if (currentSub) {
    function wrapSubtitle(text, maxChars = 30) {
      const words = text.split(/\s+/);
      const lines = [];
      let cur = "";
      for (const w of words) {
        if (!cur) {
          cur = w;
        } else if ((cur + " " + w).length <= maxChars) {
          cur += " " + w;
        } else {
          lines.push(cur);
          cur = w;
        }
      }
      if (cur) lines.push(cur);
      return lines;
    }
    const lines = wrapSubtitle(currentSub, 30);
    const boxHeight = 48 + lines.length * 44;
    const boxY = H - 350 - (lines.length - 2) * 22;
    const textStart = boxY + 50;
    const textSpans = lines.map((l, i) => {
      const clean = l.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      return `<tspan x="540" dy="${i === 0 ? 0 : 44}">${clean}</tspan>`;
    }).join("");

    subSvg = `
      <g>
        <rect x="70" y="${boxY}" width="940" height="${boxHeight}" rx="24" fill="#050B14" fill-opacity="0.94" stroke="#38BDF8" stroke-width="2.5"/>
        <text x="540" y="${textStart}" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="32" fill="#FFFFFF">
          ${textSpans}
        </text>
      </g>
    `;
  }

  return `
    <svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
      <defs>
        <linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#050C18"/>
          <stop offset="100%" stop-color="#0B132B"/>
        </linearGradient>
        <radialGradient id="satFade" cx="50%" cy="50%" r="50%">
          <stop offset="70%" stop-color="#FFFFFF" stop-opacity="1"/>
          <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
        </radialGradient>
        <mask id="aerialMask">
          <rect width="1080" height="1920" fill="url(#satFade)"/>
        </mask>
      </defs>
      <rect width="${W}" height="${H}" fill="url(#bgGrad)"/>
      ${satLayer}
      <g id="mapLayer">
        <path d="${canadaPath}" fill="#1C2541" fill-opacity="0.85" stroke="#475569" stroke-width="2"/>
        <path d="${waPath}" fill="#1E3A5F" fill-opacity="0.85" stroke="#38BDF8" stroke-width="2"/>
        <path d="${ptRobPath}" fill="#2563EB" stroke="#60A5FA" stroke-width="3.5"/>
      </g>
      <line x1="${lineP1[0]}" y1="${lineP1[1]}" x2="${lineP2[0]}" y2="${lineP2[1]}" stroke="#FDE047" stroke-width="5" stroke-dasharray="14,8"/>
      <text x="${W - 80}" y="${lineP1[1] - 15}" text-anchor="end" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FDE047">49°00'00" N (US-CANADA BORDER)</text>
      ${overlays}
      ${subSvg}
    </svg>
  `;
}
