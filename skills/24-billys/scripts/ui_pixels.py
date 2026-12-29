"""Original modular 12×14 pixel characters and icons."""

PIXELS = r"""/* ============================================================================
   Modular 12x14 Retro RPG Pixel Paper-Doll Engine (46,000+ Unique Personas!)
   Layers composed cleanly top-to-bottom: Body -> Outfit -> Hair -> Eyes -> Prop
   ============================================================================ */
const BASE_BODY = [
  "............",
  "............",
  "...SSSSSS...",
  "..SSSSSSSS..",
  "..SSsSSsSS..",
  "...SSSSSS...",
  "...CCCCCC...",
  "..CCCCCCCC..",
  ".SSCCCCCCSS.",
  "...CCCCCC...",
  "...cc..cc...",
  "...cc..cc...",
  "...cc..cc...",
  "..BBB..BBB.."
];

const OUTFIT_LAYERS = {
  trench: [
    "............","............","............","............","............","............",
    "..CCcAAcCC..",".CCCcAAcCCC.",".CCcCCCCcCC.",".SScCCCCcSS.","..CcCCCCcC..","...CC..CC...",
    "............","............"
  ],
  hoodie: [
    "............","............","............","............","............","..hCCCCCCCh.",
    ".CCCcAAcCCC.",".CCcAAAAcCC.",".SScCCCCcSS.","...CCCCCC...","............","............",
    "............","............"
  ],
  blazer: [
    "............","............","............","............","............","...SSGGSS...",
    "..CCcGGcCC..",".CCCcCCcCCC.",".CCcCCCCcCC.",".SScCCCCcSS.","...CCCCCC...","............",
    "............","............"
  ],
  scarf: [
    "............","............","............","............","............","..ccAAAAcc..",
    ".CCCcCCcCCC.",".CCcCCCCcCC.",".SScCCCCcSS.","...CCCCCC...","............","............",
    "............","............"
  ],
  vest: [
    "............","............","............","............","............","...CCCCCC...",
    ".CCCcAAcCCC.",".CCcCCCCcCC.",".SScCCCCcSS.","...CCCCCC...","............","............",
    "............","............"
  ],
  labcoat: [
    "............","............","............","............","............","...GGccGG...",
    ".GGGcAAcGGG.",".GGcGGGGcGG.",".SScGGGGcSS.","..GGcGGcGG..","..GG....GG..","............",
    "............","............"
  ],
  sweater: [
    "............","............","............","............","............","...cccccc...",
    ".CCcCCCCcCC.",".CCcAAAAcCC.",".SScCCCCcSS.","...CCCCCC...","............","............",
    "............","............"
  ]
};

const HAIR_LAYERS = {
  messy:    ["...HHHHHH...","..HHHHHHHH..","..HH....HH.."],
  parted:   ["...HHHHHH...","..HHHHHHHH..","..H......H.."],
  bob:      ["..HHHHHHHH..",".HHHHHHHHHH.",".HH......HH.",".H........H.",".H........H."],
  ponytail: ["...HHHHHH...","..HHHHHHHHh.","..H......Hhh","..........h."],
  spiky:    ["..H.H..H.H..",".HHHHHHHHHH.","..H......H.."],
  beret:    ["..hhhhhhh...",".hhhhhhhhh..","..HH....HH.."],
  cap:      ["..hhhhhhhh..",".hhhhhhhhhA.","..HH....HH.."],
  hood:     ["..hHHHHHHh..",".hHHHHHHHHh.",".hH......Hh."],
  beanie:   ["...hhhhhh...","..hhhhhhhh..","..AAhhhhAA.."],
  headband: ["...HHHHHH...","..hhhhhhhh..","..H......H.."]
};

const EYE_LAYERS = {
  plain:          { a: { 3: "...E....E..." }, b: { 3: "...s....s..." } },
  shades:         { a: { 3: "..EEEGEE...." }, b: { 3: "..EGEEGE...." } },
  square_glasses: { a: { 3: ".HEGESSGEGH." }, b: { 3: ".HGGESSGGGH." } },
  round_glasses:  { a: { 3: "..GEsSSsEG.." }, b: { 3: "..GGsSSsGG.." } },
  visor:          { a: { 3: "..hGGGGGGh.." }, b: { 3: "..hGAAAAAh.." } }
};

const PROP_LAYERS = {
  none:      {},
  palette:   { 7:"..........A.", 8:".........AA.", 9:".........A.." },
  blueprint: { 7:"..........A.", 8:".........AA.", 9:".........AA." },
  terminal:  { 7:".....AA.....", 8:"....AAAA...." },
  magnifier: { 6:"..........G.", 7:".........GG.", 8:".........GG.", 9:".........c.." },
  shield:    { 6:"....AAAA....", 7:"....AAAA....", 8:"....AAAA....", 9:".....AA....." },
  megaphone: { 6:"..........A.", 7:".........AA.", 8:".........AA." },
  clipboard: { 6:".........AA.", 7:".........AA.", 8:".........AA." },
  briefcase: { 8:".........cc.", 9:"........cAAc", 10:"........cccc" },
  chart:     { 6:".........AG.", 7:".........AA.", 8:".........AA." },
  quill:     { 5:"..........A.", 6:".........AG.", 7:".........A..", 8:"........A..." },
  mug:       { 7:".........GG.", 8:".........GA.", 9:".........GG." }
};

function mergeLayer(base, overlay){
  const out = base.slice();
  if (!overlay) return out;
  if (Array.isArray(overlay)) {
    for (let r = 0; r < overlay.length && r < out.length; r++) {
      const src = overlay[r];
      let row = out[r].split("");
      for (let c = 0; c < src.length && c < row.length; c++) {
        if (src[c] !== ".") row[c] = src[c];
      }
      out[r] = row.join("");
    }
  } else {
    Object.keys(overlay).forEach(k => {
      const r = Number(k);
      if (r < 0 || r >= out.length) return;
      const src = overlay[k];
      let row = out[r].split("");
      for (let c = 0; c < src.length && c < row.length; c++) {
        if (src[c] !== ".") row[c] = src[c];
      }
      out[r] = row.join("");
    });
  }
  return out;
}

function getSpriteSpec(role){
  const av = role.avatar_spec || {
    hair: "parted", eyes: "plain", outfit: "blazer", prop: "none",
    pal: { H:"#4a3425", h: role.accent || "#38e8ff", S:"#f4c29a", s:"#d19269", E:"#0a0e17", G:"#d4f7ff", C:"#1f3a68", c:"#12223d", A: role.accent || "#f5c451", B:"#12151f" }
  };
  let gridA = mergeLayer(BASE_BODY, OUTFIT_LAYERS[av.outfit] || OUTFIT_LAYERS.blazer);
  gridA = mergeLayer(gridA, HAIR_LAYERS[av.hair] || HAIR_LAYERS.parted);
  const eyeSpec = EYE_LAYERS[av.eyes] || EYE_LAYERS.plain;
  const propSpec = PROP_LAYERS[av.prop] || {};
  const frameA = mergeLayer(mergeLayer(gridA, eyeSpec.a), propSpec);
  const frameB = mergeLayer(mergeLayer(gridA, eyeSpec.b), propSpec);
  return { grid: frameA, gridB: frameB, pal: av.pal };
}

function renderGrid(rows, pal, x, y, pxSize, dimmed){
  const cols = rows[0].length;
  const w = cols * pxSize;
  const h = rows.length * pxSize;
  const ox = Math.round(x - w / 2);
  const oy = Math.round(y - h / 2);
  const rects = [];
  for (let r = 0; r < rows.length; r++) {
    const line = rows[r];
    for (let c = 0; c < line.length; c++) {
      const ch = line[c];
      if (ch === ".") continue;
      let col = pal[ch] || "#ffffff";
      if (dimmed) {
        col = (ch === "E" || ch === "B" || ch === "c") ? "#1b2338" : (ch === "S" ? "#6c7894" : "#404d6e");
      }
      rects.push(`<rect x="${ox + c * pxSize}" y="${oy + r * pxSize}" width="${pxSize}" height="${pxSize}" fill="${col}"/>`);
    }
  }
  return rects.join("");
}

function renderPixelSprite(role, x, y, pxSize, dimmed, animated){
  const spec = getSpriteSpec(role);
  if (animated && !dimmed && spec.gridB) {
    return `<g class="frame-a">${renderGrid(spec.grid, spec.pal, x, y, pxSize, false)}</g>`
         + `<g class="frame-b">${renderGrid(spec.gridB, spec.pal, x, y, pxSize, false)}</g>`;
  }
  return renderGrid(spec.grid, spec.pal, x, y, pxSize, dimmed);
}

/* Crisp 8-bit pixel icons (zero smooth OS emojis!) */
const PX_ICONS = {
  brain: {
    grid: [
      "..PPPPPP..",
      ".PppddppP.",
      "PppPddPppP",
      "PpPPddPPpP",
      "PppddddppP",
      "PppPddPppP",
      ".PppddppP.",
      "..PP..PP.."
    ],
    pal: { P:"#ff6b9d", p:"#ffc4db", d:"#9e2858" }
  },
  globe: {
    grid: [
      "..CCCCC..",
      ".CccCccC.",
      "CcCcccCcC",
      "CCCCCCCCC",
      "CcCcccCcC",
      ".CccCccC.",
      "..CCCCC.."
    ],
    pal: { C:"#38e8ff", c:"#154a6b" }
  }
};

function renderPixelIconGroup(kind, x, y, pxSize){
  const ic = PX_ICONS[kind];
  return renderGrid(ic.grid, ic.pal, x, y, pxSize, false);
}

function renderPixelIconHtml(kind, pxSize){
  const ic = PX_ICONS[kind];
  const w = ic.grid[0].length * pxSize;
  const h = ic.grid.length * pxSize;
  const body = renderGrid(ic.grid, ic.pal, w / 2, h / 2, pxSize, false);
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="display:inline-block;vertical-align:middle;shape-rendering:crispEdges;margin-top:-2px">${body}</svg>`;
}

"""
