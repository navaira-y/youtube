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
const usaFeature = worldFC.features.find((f) => String(f.id) === "840");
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
const TOTAL_DURATION = timeline.total_duration;
const FPS = 30;
const TOTAL_FRAMES = Math.round(TOTAL_DURATION * FPS);

function getSubtitle(t) {
  for (const b of timeline.beats) {
    if (t >= b.start && t < b.end) return b.text;
  }
  return "";
}

function getCamera(t) {
  if (t < 5.0) {
    const k = easeOutCubic(prog(t, 0.0, 3.5));
    return { lon: lerp(-115.0, -122.8, k), lat: lerp(45.0, 48.9, k), scale: lerp(2800, 14000, k), cy: H / 2 };
  } else if (t < 10.5) {
    const k = easeOutCubic(prog(t, 5.0, 7.5));
    return { lon: lerp(-122.8, -123.05, k), lat: lerp(48.9, 49.00, k), scale: lerp(14000, 38000, k), cy: H / 2 - 80 };
  } else if (t < 17.5) {
    const k = easeInOutCubic(prog(t, 10.5, 13.0));
    return { lon: lerp(-123.05, -120.0, k), lat: lerp(49.00, 49.0, k), scale: lerp(38000, 6500, k), cy: H / 2 + 100 };
  } else if (t < 25.0) {
    const k = easeInOutCubic(prog(t, 17.5, 20.0));
    return { lon: lerp(-120.0, -123.05, k), lat: lerp(49.0, 49.00, k), scale: lerp(6500, 42000, k), cy: H / 2 - 40 };
  } else if (t < 34.0) {
    const k = easeInOutCubic(prog(t, 25.0, 28.0));
    return { lon: lerp(-123.05, -122.8, k), lat: lerp(49.00, 49.00, k), scale: lerp(42000, 20000, k), cy: H / 2 };
  } else if (t < 43.0) {
    const k = easeInOutCubic(prog(t, 34.0, 36.5));
    return { lon: lerp(-122.8, -123.05, k), lat: lerp(49.00, 49.00, k), scale: lerp(20000, 38000, k), cy: H / 2 - 80 };
  } else if (t < 51.0) {
    const k = easeInOutCubic(prog(t, 43.0, 45.0));
    return { lon: lerp(-123.05, -123.05, k), lat: lerp(49.00, 49.00, k), scale: lerp(38000, 45000, k), cy: H / 2 - 60 };
  } else {
    const k = easeOutCubic(prog(t, 51.0, 55.0));
    return { lon: lerp(-123.05, -118.0, k), lat: lerp(49.00, 47.0, k), scale: lerp(45000, 3800, k), cy: H / 2 };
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

  let overlays = "";

  if (t < 5.0) {
    const a = fadeWindow(t, 0.2, 4.9, 0.2, 0.2);
    const pPR = projection([-123.055, 48.988]);
    if (pPR) {
      overlays += `
        <g opacity="${a.toFixed(3)}">
          <circle cx="${pPR[0]}" cy="${pPR[1]}" r="48" fill="#EF4444" fill-opacity="0.3"/>
          <circle cx="${pPR[0]}" cy="${pPR[1]}" r="14" fill="#EF4444" stroke="#FFFFFF" stroke-width="3"/>
          <rect x="140" y="240" width="800" height="110" rx="20" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3"/>
          <text x="540" y="285" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="22" letter-spacing="3" fill="#F87171">TACTICAL BORDER ALERT</text>
          <text x="540" y="325" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" letter-spacing="1.5" fill="#FFFFFF">ARMED CUSTOMS: 4x PER DAY</text>
        </g>
      `;
    }
  }

  if (t >= 5.0 && t < 10.5) {
    const a = fadeWindow(t, 5.1, 10.4, 0.2, 0.2);
    const pCan = projection([-123.055, 49.03]);
    const pPR = projection([-123.055, 48.985]);
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <text x="${pCan[0]}" y="${pCan[1]}" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="34" letter-spacing="3" fill="#EF4444" stroke="#000000" stroke-width="4">CANADA (BRITISH COLUMBIA)</text>
        <text x="${pPR[0]}" y="${pPR[1]}" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="34" letter-spacing="2" fill="#38BDF8" stroke="#000000" stroke-width="4">POINT ROBERTS (USA)</text>
        <text x="${pPR[0]}" y="${pPR[1] + 35}" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FDE047">5 SQUARE MILES · ZERO US ROADS</text>
      </g>
    `;
  }

  if (t >= 10.5 && t < 17.5) {
    const a = fadeWindow(t, 10.6, 17.4, 0.2, 0.25);
    const cardScale = easeOutBack(prog(t, 10.6, 11.1));
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(540, 560) scale(${cardScale.toFixed(3)}) translate(-540, -560)">
          <rect x="140" y="240" width="800" height="420" rx="24" fill="#091322" fill-opacity="0.95" stroke="#F59E0B" stroke-width="3"/>
          <clipPath id="treatyClip"><rect x="156" y="256" width="768" height="280" rx="16"/></clipPath>
          <image href="${IMG_TREATY}" x="156" y="256" width="768" height="280" preserveAspectRatio="xMidYMid slice" clip-path="url(#treatyClip)"/>
          <text x="540" y="580" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" letter-spacing="2" fill="#FFFFFF">OREGON TREATY (1846)</text>
          <text x="540" y="620" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FBBF24">THE 49TH PARALLEL COMPROMISE</text>
        </g>
      </g>
    `;
  }

  if (t >= 17.5 && t < 25.0) {
    const a = fadeWindow(t, 17.6, 24.9, 0.2, 0.25);
    const cardScale = easeOutBack(prog(t, 17.6, 18.1));
    const pDitch = projection([-123.055, 49.000]);
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(540, 560) scale(${cardScale.toFixed(3)}) translate(-540, -560)">
          <rect x="140" y="240" width="800" height="420" rx="24" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3"/>
          <clipPath id="ditchClip"><rect x="156" y="256" width="768" height="280" rx="16"/></clipPath>
          <image href="${IMG_DITCH}" x="156" y="256" width="768" height="280" preserveAspectRatio="xMidYMid slice" clip-path="url(#ditchClip)"/>
          <text x="540" y="580" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" letter-spacing="2" fill="#FFFFFF">56TH STREET BORDER DITCH</text>
          <text x="540" y="620" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#F87171">A DITCH DIVIDING TWO NATIONS</text>
        </g>
        <circle cx="${pDitch[0]}" cy="${pDitch[1]}" r="18" fill="#EF4444" stroke="#FFFFFF" stroke-width="4"/>
      </g>
    `;
  }

  if (t >= 25.0 && t < 34.0) {
    const a = fadeWindow(t, 25.1, 33.9, 0.2, 0.25);
    const busProg = prog(t, 25.5, 33.0);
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
              stroke="#FACC15" stroke-width="5" stroke-dasharray="10,6" fill="none"/>
        <g transform="translate(${busX}, ${busY})">
          <circle cx="0" cy="0" r="32" fill="#F59E0B" stroke="#000000" stroke-width="3"/>
          <text x="0" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="16" fill="#000000">BUS</text>
        </g>
        <rect x="140" y="200" width="800" height="120" rx="20" fill="#091322" fill-opacity="0.95" stroke="#38BDF8" stroke-width="3"/>
        <text x="540" y="245" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="3" fill="#38BDF8">STUDENT PASSPORT LOG</text>
        <text x="540" y="290" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="32" letter-spacing="2" fill="#FDE047">1,400+ BORDER STAMPS BY GRADUATION</text>
        <g transform="translate(540, ${H / 2 - 20})">
          <rect x="-180" y="-35" width="170" height="70" rx="14" fill="#DC2626"/>
          <text x="-95" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="18" fill="#FFFFFF">CANADA ENTRY</text>
          <rect x="10" y="-35" width="170" height="70" rx="14" fill="#2563EB"/>
          <text x="95" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="18" fill="#FFFFFF">USA RE-ENTRY</text>
        </g>
      </g>
    `;
  }

  if (t >= 34.0 && t < 43.0) {
    const a = fadeWindow(t, 34.1, 42.9, 0.2, 0.25);
    const cardScale = easeOutBack(prog(t, 34.1, 34.6));
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <g transform="translate(540, 560) scale(${cardScale.toFixed(3)}) translate(-540, -560)">
          <rect x="140" y="240" width="800" height="420" rx="24" fill="#091322" fill-opacity="0.95" stroke="#EF4444" stroke-width="3"/>
          <clipPath id="boothClip"><rect x="156" y="256" width="768" height="280" rx="16"/></clipPath>
          <image href="${IMG_BOOTH}" x="156" y="256" width="768" height="280" preserveAspectRatio="xMidYMid slice" clip-path="url(#boothClip)"/>
          <text x="540" y="580" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" letter-spacing="2" fill="#FFFFFF">MANDATORY CUSTOMS INSPECTION</text>
          <text x="540" y="620" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#EF4444">KIDS WITH PASSPORTS &amp; HOMEWORK</text>
        </g>
      </g>
    `;
  }

  if (t >= 43.0 && t < 51.0) {
    const a = fadeWindow(t, 43.1, 50.9, 0.2, 0.25);
    const pPR = projection([-123.055, 48.988]);
    overlays += `
      <g opacity="${a.toFixed(3)}">
        <rect x="140" y="240" width="800" height="320" rx="24" fill="#091322" fill-opacity="0.95" stroke="#10B981" stroke-width="3"/>
        <text x="540" y="300" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="22" letter-spacing="3" fill="#10B981">EXILE &amp; ISOLATION</text>
        <text x="540" y="350" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="34" letter-spacing="2" fill="#FFFFFF">1,000 RESIDENTS</text>
        <text x="540" y="400" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="26" fill="#94A3B8">FORCED TO BRAVE FOREIGN CUSTOMS</text>
        <text x="540" y="445" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="28" fill="#FDE047">FOR HIGH SCHOOL, GROCERIES &amp; WORK</text>
        <circle cx="${pPR[0]}" cy="${pPR[1]}" r="60" fill="#10B981" fill-opacity="0.25" stroke="#10B981" stroke-width="3"/>
        <text x="${pPR[0]}" y="${pPR[1] + 12}" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" fill="#FFFFFF">USA</text>
      </g>
    `;
  }

  if (t >= 51.0) {
    const a = fadeWindow(t, 51.1, 56.5, 0.2, 0.3);
    overlays += `
      <g opacity="${a.toFixed(3)}" transform="translate(540, 680)">
        <circle cx="0" cy="0" r="90" fill="#0F172A" stroke="#38BDF8" stroke-width="4"/>
        <text x="0" y="15" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="54" fill="#38BDF8">🧭</text>
        <text x="0" y="140" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="44" letter-spacing="3" fill="#FFFFFF">ODD STATE OUT</text>
        <text x="0" y="185" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="24" letter-spacing="2" fill="#FDE047">WHO WOULD CROSS THIS DAILY?</text>
      </g>
    `;
  }

  const currentSub = getSubtitle(t);
  let subSvg = "";
  if (currentSub) {
    function wrapSubtitle(text, maxChars = 32) {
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
    const lines = wrapSubtitle(currentSub, 32);
    const boxHeight = 44 + lines.length * 42;
    const boxY = H - 360 - (lines.length - 2) * 20;
    const textStart = boxY + 48;
    const textSpans = lines.map((l, i) => {
      const clean = l.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      return `<tspan x="540" dy="${i === 0 ? 0 : 42}">${clean}</tspan>`;
    }).join("");

    subSvg = `
      <g>
        <rect x="80" y="${boxY}" width="920" height="${boxHeight}" rx="22" fill="#050B14" fill-opacity="0.92" stroke="#334155" stroke-width="2.5"/>
        <text x="540" y="${textStart}" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="31" fill="#FFFFFF">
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
      </defs>
      <rect width="${W}" height="${H}" fill="url(#bgGrad)"/>
      <g id="mapLayer">
        <path d="${canadaPath}" fill="#1C2541" stroke="#475569" stroke-width="2"/>
        <path d="${waPath}" fill="#1E3A5F" stroke="#38BDF8" stroke-width="2"/>
        <path d="${ptRobPath}" fill="#2563EB" stroke="#60A5FA" stroke-width="3"/>
      </g>
      <line x1="${lineP1[0]}" y1="${lineP1[1]}" x2="${lineP2[0]}" y2="${lineP2[1]}" stroke="#FDE047" stroke-width="4" stroke-dasharray="14,8"/>
      <text x="${W - 80}" y="${lineP1[1] - 15}" text-anchor="end" font-family="Space Grotesk" font-weight="700" font-size="20" letter-spacing="2" fill="#FDE047">49°00'00" N (US-CANADA BORDER)</text>
      ${overlays}
      ${subSvg}
    </svg>
  `;
}
