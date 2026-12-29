"""Spotlight controller and stage choreography."""

CLIENT = r"""const IS_LIVE = __IS_LIVE__;
const API_BASE = __API_BASE__;
let STATE = __INITIAL_STATE__;
let LANG = STATE.lang || "en";
let ACTIVE_TAB = "persona";
let SELECTED_ROLE = (STATE.spotlight && STATE.spotlight.role_id) || "role_billy";
let MEM_FILTER = "all";
let MEM_QUERY = "";
let MEM_SOURCE = null;
let ROLE_LIST = "";
let HO_ROLE = "";
let SESSION_QUERY = "";
let SESSION_ROLE = "";
let TASK_ROLE = "";
let TASK_ID = "";
let PAGE = {};
const byId = id => document.getElementById(id);
const live = IS_LIVE && !STATE.demo;
let REPLAY_IDX = -1;
let REPLAY_TIMER = null;
let LAST_SPOT_ROLE = null;
let SELECTED_HANDOFF_ID = null;
let HO_FILTER = "all";
let SHOW_DONE_BEAMS = false;
let EXPANDED_HO_IDS = new Set();
let SELECTED_SKILL_KEY = "";
let TOAST_TIMER = null;
let MODAL_DATA = null;
let MODAL_TAB = "overview";

function showToast(msg){
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.style.display = "block";
  if (TOAST_TIMER) clearTimeout(TOAST_TIMER);
  TOAST_TIMER = setTimeout(() => { el.style.display = "none"; }, 1800);
}
function copyText(text){
  if (!text) return;
  const done = () => showToast(`${t("copied")}: ${text}`);
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
  } else {
    fallbackCopy(text, done);
  }
}
function fallbackCopy(text, cb){
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand("copy"); } catch (_) {}
  document.body.removeChild(ta);
  if (cb) cb();
}
function shortSid(sid){
  const s = String(sid || "");
  if (s.length <= 18) return s;
  return s.slice(0, 9) + "…" + s.slice(-6);
}
function renderHostBadge(host, label, color){
  if (!host && !label) return "";
  const col = color || "#8f9db8";
  const txt = label || host || "CLI";
  return `<span class="host-badge" style="border-color:${esc(col)};color:${esc(col)}"><span class="host-dot" style="background:${esc(col)}"></span>${esc(txt)}</span>`;
}
function renderSidPill(sid, host){
  if (!sid) return `<span class="prov">${esc(t("incomplete"))}</span>`;
  return `<span class="sid-wrap"><button type="button" class="sid-pill" data-open-sid="${esc(sid)}" data-open-host="${esc(host || "")}" title="${esc(sid)}">SID:${esc(shortSid(sid))}</button><button type="button" class="sid-copy" data-copy="${esc(sid)}" title="Copy ${esc(sid)}">⧉</button></span>`;
}
function selectRole(roleId, openTab){
  if (!roleId) return;
  if (STATE.roles.some(r => r.id === roleId)) {
    SELECTED_ROLE = roleId;
    ROLE_LIST = "";
    MEM_SOURCE = null;
    PAGE = {};
    SELECTED_SKILL_KEY = "";
    ACTIVE_TAB = openTab || "persona";
    renderAll();
  }
}
let refreshEpoch = 0;
let refreshing = 0;
let pendingRefresh = false;
function refreshPanel(){
  const panel = byId("panel-body");
  if (panel.contains(document.activeElement) || byId("sess-modal").classList.contains("open")){
    pendingRefresh = true;
    renderTopAndKpis();
    renderArena();
    return;
  }
  pendingRefresh = false;
  renderAll();
}
async function refreshLiveState(force=false){
  if (!live || (!force && refreshing)) return;
  const ticket = refreshing = ++refreshEpoch;
  try {
    const url = API_BASE + "/api/state" + (!force && STATE.revision ? "?revision=" + encodeURIComponent(STATE.revision) : "");
    const res = await fetch(url, { cache:"no-store" });
    if (res.status === 204) return;
    if (!res.ok) throw Error();
    const fresh = await res.json();
    if (ticket !== refreshing || fresh.project.id !== STATE.project.id) return;
    STATE = fresh;
    if (!STATE.roles.some(r => r.id === SELECTED_ROLE)) SELECTED_ROLE = "role_billy";
    if (force) renderAll();
    else refreshPanel();
  } catch (_) {
    if (force) showToast(t("unknown"));
  } finally {
    if (ticket === refreshing) refreshing = 0;
  }
}
async function change(path, data){
  const res = await fetch(API_BASE + path, {
    method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify({...data, project_id:STATE.project.id}),
  });
  const out = await res.json();
  if (!res.ok) throw Error(out.error || t("unknown"));
  return out;
}
async function updateHandoffStatus(ids, status){
  const list = Array.isArray(ids) ? ids : [ids];
  if (!list.length) return;
  if (!IS_LIVE || STATE.demo) {
    (STATE.handoffs || []).forEach(h => {
      if (list.includes(h.id)) h.status = status;
    });
    STATE.metrics.pending_handoffs = (STATE.handoffs || []).filter(h => h.status === "pending" || h.status === "accepted").length;
    renderAll();
    return;
  }
  try {
    await change("/api/handoff/status", {ids:list, status});
    await refreshLiveState(true);
  } catch (error) { showToast(error.message === "handoff_in_use" ? t("handoff_in_use") : error.message); }
}
async function toggleRoleStatus(role){
  if (!role || role.is_master) return;
  const next = role.status === "active" ? "dormant" : "active";
  if (!IS_LIVE || STATE.demo) {
    role.status = next;
    role.work_state = next === "dormant" ? "dormant" : "idle";
    STATE.metrics.active_roles = STATE.roles.filter(r => r.status === "active").length;
    STATE.metrics.dormant_roles = STATE.roles.filter(r => r.status !== "active").length;
    renderAll();
    return;
  }
  try {
    await change("/api/role/state", {id:role.id, status:next});
    await refreshLiveState(true);
  } catch (error) { showToast(error.message); }
}

function t(k){
  const bundles = STATE.i18n || {};
  return (bundles[LANG] && bundles[LANG][k]) || (bundles.en && bundles.en[k]) || k;
}
function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}
function displayName(r){
  if (!r) return "";
  if (r.is_master && (r.name === "比利" || r.name === "Billy")) return t("master_name");
  return r.name;
}

function effectiveSpotlights(){
  const defaultBudget = (STATE.spotlight && STATE.spotlight.budget_tokens) || 2500;
  if (REPLAY_IDX >= 0 && STATE.replay_steps && STATE.replay_steps[REPLAY_IDX]) {
    const st = STATE.replay_steps[REPLAY_IDX];
    if (Array.isArray(st.spotlights)) {
      return st.spotlights.map(item => {
        const r = STATE.roles.find(x => x.id === item.role_id);
        return {
          role_id: item.role_id,
          role_name: r ? displayName(r) : (item.role_name || item.role_id),
          status: item.status || "in_spot",
          task: item.task || st.task,
          estimated_tokens: Number(item.estimated_tokens != null ? item.estimated_tokens : (st.tokens || 0)),
          budget_tokens: Number(item.budget_tokens || defaultBudget),
        };
      });
    }
    if (st.status === "in_spot") {
      const r = STATE.roles.find(x => x.id === st.role_id) || STATE.roles[0];
      return [{
        role_id: st.role_id,
        role_name: displayName(r),
        status: "in_spot",
        task: st.task,
        estimated_tokens: Number(st.tokens || 0),
        budget_tokens: defaultBudget,
      }];
    }
    return [];
  }
  const raw = STATE.spotlights.filter(s=>STATE.roles.some(r=>r.id===s.role_id && r.status==="active"));
  return raw.map(item => {
    const r = STATE.roles.find(x => x.id === item.role_id);
    return Object.assign({}, item, {
      role_name: r ? displayName(r) : item.role_name,
    });
  });
}

function effectiveSpotlight(){
  const activeSpots = effectiveSpotlights();
  if (REPLAY_IDX >= 0 && STATE.replay_steps && STATE.replay_steps[REPLAY_IDX]) {
    const st = STATE.replay_steps[REPLAY_IDX];
    const focused = activeSpots.find(s => s.role_id === SELECTED_ROLE) || activeSpots[0];
    const r = STATE.roles.find(x => x.id === (focused ? focused.role_id : st.role_id)) || STATE.roles[0];
    const isZh = LANG === "zh-CN" || LANG === "zh-TW";
    return {
      role_id: focused ? focused.role_id : st.role_id,
      role_name: displayName(r),
      status: focused ? focused.status : st.status,
      task: focused ? focused.task : st.task,
      estimated_tokens: focused ? focused.estimated_tokens : st.tokens,
      budget_tokens: (focused && focused.budget_tokens) || STATE.spotlight.budget_tokens,
      active_handoff_id: st.active_handoff_id,
      caption: isZh ? st.caption_zh : st.caption,
      parallel_count: activeSpots.length,
    };
  }
  if (activeSpots.length > 0) {
    const focused = activeSpots.find(s => s.role_id === SELECTED_ROLE) || activeSpots[activeSpots.length - 1];
    const openHo = (STATE.handoffs || []).find(h => h.status === "pending" || h.status === "accepted");
    return Object.assign({}, focused, {
      active_handoff_id: openHo ? openHo.id : null,
      caption: `${focused.role_name} · ${focused.task}`,
      parallel_count: activeSpots.length,
    });
  }
  const sp = STATE.spotlight;
  const r = STATE.roles.find(x => x.id === sp.role_id);
  const openHo = (STATE.handoffs || []).find(h => h.status === "pending" || h.status === "accepted");
  return Object.assign({}, sp, {
    role_name: r ? displayName(r) : sp.role_name,
    active_handoff_id: openHo ? openHo.id : null,
    caption: `${r ? displayName(r) : sp.role_name} · ${sp.task}`,
    parallel_count: 0,
  });
}

function canRead(m, roleId){
  return m.owner === roleId || m.visibility === "public" ||
    (m.visibility === "shared" && (m.granted_readers || []).includes(roleId));
}
function matches(text, query){
  const lower = text.toLowerCase();
  return query.trim().toLowerCase().split(/\s+/).every(word => lower.includes(word));
}
function visibleMemoriesFor(roleId){
  const selected = MEM_SOURCE && STATE.sessions.find(s=>s.host===MEM_SOURCE.host && s.sid===MEM_SOURCE.sid);
  const linked = new Set(selected?.memory_ids);
  return STATE.memories.filter(m =>
    canRead(m,roleId) && (MEM_FILTER === "all" || m.visibility === MEM_FILTER) &&
    (!MEM_SOURCE || linked.has(m.id)) &&
    matches([m.conclusion, m.conditions, ...(m.tags||[]), m.owner_name, m.source_host_label,
      m.source_sid, m.id].join(" "),MEM_QUERY)
  );
}

function exclusiveIsolatedCount(roleId){
  const selected = MEM_SOURCE && STATE.sessions.find(s=>s.host===MEM_SOURCE.host && s.sid===MEM_SOURCE.sid);
  const linked = new Set(selected?.memory_ids);
  return STATE.memories.filter(m => m.visibility === "private" && m.owner !== roleId).length;
}

function populateLangSelect(){
  const sel = document.getElementById("lang-sel");
  const langs = STATE.supported_langs || [{code:"en",label:"English"},{code:"zh-CN",label:"简体中文"}];
  if (!sel.options.length) {
    sel.innerHTML = langs.map(l => `<option value="${esc(l.code)}">${esc(l.label)}</option>`).join("");
  }
  sel.value = LANG;
}

function renderTopAndKpis(){
  populateLangSelect();
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.getElementById("proj-pill").textContent = STATE.project.name;

  const modePill = document.getElementById("mode-pill");
  const modeTxt = document.getElementById("mode-txt");
  if (STATE.demo) {
    modePill.className = "px-tag demo";
    modeTxt.textContent = t("demo_mode");
  } else if (IS_LIVE) {
    modePill.className = "px-tag live";
    modeTxt.textContent = t("live_mode");
  } else {
    modePill.className = "px-tag";
    modeTxt.textContent = t("snap_mode");
  }

  const sp = effectiveSpotlight();
  const m = STATE.metrics;
  document.documentElement.lang = LANG;
  byId("k-roles").textContent = STATE.roles.length;
  byId("k-roles-sub").textContent = m.dormant_roles ? `${m.dormant_roles} zZ` : "";
  byId("k-working").textContent = sp.parallel_count;
  byId("k-pending").textContent = m.pending_handoffs;
  byId("k-mem").textContent = m.total_memories;
  byId("offline-note").hidden = live;
  byId("offline-note").textContent = t("offline");
  byId("modal-copy-btn").textContent = "⧉ " + t("copy");
  byId("modal-close-btn").setAttribute("aria-label",t("close"));
  const stageMeta = document.getElementById("stage-meta");
  if (sp.parallel_count && sp.parallel_count >= 2) {
    stageMeta.className = "px-tag demo";
    stageMeta.textContent = `${sp.parallel_count} ${t("on_duty")}`;
  } else {
    stageMeta.className = "px-tag";
    stageMeta.textContent = STATE.project.split_mode.toUpperCase();
  }

  const histBtn = document.getElementById("hist-lines-btn");
  if (histBtn) {
    const hasDone = (STATE.handoffs || []).some(h => h.status === "done" || h.status === "cancelled");
    histBtn.style.display = hasDone ? "inline-flex" : "none";
    histBtn.classList.toggle("active", SHOW_DONE_BEAMS);
  }

  const rBtn = document.getElementById("replay-btn");
  const rBar = document.getElementById("replay-bar");
  const isZh = LANG === "zh-CN" || LANG === "zh-TW";
  if (STATE.replay_steps && STATE.replay_steps.length) {
    rBtn.style.display = "inline-flex";
    rBtn.textContent = REPLAY_TIMER ? `⏸ ${t("pause")}` : `▶ ${t("play")}`;
    rBar.style.display = "flex";
    rBar.innerHTML = STATE.replay_steps.map((st, idx) =>
      `<button class="step-pill ${idx === REPLAY_IDX ? "active" : ""}" data-step="${idx}">${esc(isZh ? st.label_zh : st.label)}</button>`
    ).join("");
    rBar.querySelectorAll(".step-pill").forEach(b => {
      b.onclick = () => { stopReplay(); setReplayStep(Number(b.dataset.step)); };
    });
  } else {
    rBtn.style.display = "none";
    rBar.style.display = "none";
  }

  document.getElementById("ticker-role").textContent = (sp.role_name || "BILLY").toUpperCase();
  document.getElementById("ticker-text").textContent = sp.task ? sp.caption : t("idle");
}

function renderArena(){
  const svg = document.getElementById("arena");
  const CX = 380, CY = 240;
  const sp = effectiveSpotlight();
  const activeSpots = effectiveSpotlights();
  const allRoles = STATE.roles || [];

  // ALL active on-duty personas stand together inside the expanding central spotlight
  const mainSpots = activeSpots.slice(0, 8);
  const picked = activeSpots.find(s => s.role_id === SELECTED_ROLE);
  if (picked && !mainSpots.includes(picked)) mainSpots[7] = picked;
  const mainSpotMap = {};
  mainSpots.forEach((s, i) => { mainSpotMap[s.role_id] = Object.assign({ slotIdx: i }, s); });
  const spotSig = mainSpots.map(s => s.role_id).join(",");
  const spotChanged = LAST_SPOT_ROLE !== null && LAST_SPOT_ROLE !== spotSig;
  LAST_SPOT_ROLE = spotSig;

  const spotRoles = mainSpots.map(s => allRoles.find(r => r.id === s.role_id)).filter(Boolean);
  if (!mainSpots.length && allRoles.length) spotRoles.push(allRoles.find(r=>r.is_master) || allRoles[0]);
  const spotIdSet = new Set(spotRoles.map(r => r.id));
  const spotCount = Math.max(1, spotRoles.length);
  const isMultiRow = spotCount >= 4;

  // Stage overflow guard: keep all on-duty personas inside the spotlight + cap standby rim cleanly
  let rolesList = allRoles;
  const rosterBar = document.getElementById("roster-bar");
  const maxOthers = spotCount === 1 ? 8 : 6;
  if (allRoles.length > spotRoles.length + maxOthers) {
    const hoIds = new Set();
    (STATE.handoffs || []).slice(0, 6).forEach(h => { hoIds.add(h.from_role); hoIds.add(h.to_role); });
    const others = allRoles.filter(r => !spotIdSet.has(r.id));
    others.sort((a, b) => {
      const sa = (a.id === SELECTED_ROLE ? 100 : 0) + (hoIds.has(a.id) ? 30 : 0) + (a.status === "active" ? 10 : 0);
      const sb = (b.id === SELECTED_ROLE ? 100 : 0) + (hoIds.has(b.id) ? 30 : 0) + (b.status === "active" ? 10 : 0);
      return sb - sa;
    });
    rolesList = spotRoles.concat(others.slice(0, maxOthers));
    rosterBar.style.display = "flex";
    rosterBar.innerHTML = `<span class="roster-lbl">${allRoles.length}</span>` + allRoles.map(r =>
      `<button class="step-pill ${r.id === SELECTED_ROLE ? "active" : ""}" data-pick="${esc(r.id)}">${esc(displayName(r))}</button>`
    ).join("");
    rosterBar.querySelectorAll("[data-pick]").forEach(b => {
      b.onclick = () => { selectRole(b.dataset.pick); };
    });
  } else {
    rosterBar.style.display = "none";
  }

  // Dynamic expanding central spotlight profile: grows smoothly with on-duty count (1 -> 2 -> 3 -> 4+ multi-row)
  const beamProfile = spotCount === 1
    ? { lampW: 68, coneHalfW: 162, floorRx: 146, floorRy: 44, floorY: CY + 44, dustCount: 8, pxSize: 5 }
    : spotCount === 2
    ? { lampW: 112, coneHalfW: 218, floorRx: 196, floorRy: 52, floorY: 258, dustCount: 10, pxSize: 4 }
    : spotCount === 3
    ? { lampW: 152, coneHalfW: 266, floorRx: 242, floorRy: 58, floorY: 258, dustCount: 12, pxSize: 4 }
    : { lampW: 196, coneHalfW: 306, floorRx: 274, floorRy: 84, floorY: 214, dustCount: 14, pxSize: 3 };

  // Compute stage coordinates for all on-duty personas inside THE SPOT (single row for 1-3, 2 rows for 4+)
  const pos = {};
  if (spotCount === 1) {
    if (spotRoles[0]) pos[spotRoles[0].id] = { x: CX, y: CY - 14, isSpot: !!mainSpots.length, pxSize: 5, slotIdx: 0 };
  } else if (spotCount === 2) {
    const xs = [295, 465];
    spotRoles.forEach((r, i) => {
      pos[r.id] = { x: xs[i], y: 210, isSpot: true, pxSize: 4, slotIdx: i };
    });
  } else if (spotCount === 3) {
    const xs = [244, 380, 516];
    spotRoles.forEach((r, i) => {
      pos[r.id] = { x: xs[i], y: 210, isSpot: true, pxSize: 4, slotIdx: i };
    });
  } else {
    // 4+ personas: crisp 2-row RPG party formation inside the grand spotlight
    const backCount = Math.floor(spotCount / 2);
    const frontCount = spotCount - backCount;
    const backSpan = backCount === 2 ? 170 : Math.min(340, (backCount - 1) * 130);
    const frontSpan = frontCount === 2 ? 250 : Math.min(390, (frontCount - 1) * 140);
    spotRoles.forEach((r, i) => {
      if (i < backCount) {
        const x = backCount === 1 ? CX : Math.round(CX - backSpan / 2 + (i * backSpan) / (backCount - 1));
        pos[r.id] = { x, y: 124, isSpot: true, pxSize: 3, slotIdx: i };
      } else {
        const fi = i - backCount;
        const x = frontCount === 1 ? CX : Math.round(CX - frontSpan / 2 + (fi * frontSpan) / (frontCount - 1));
        pos[r.id] = { x, y: 226, isSpot: true, pxSize: 3, slotIdx: i };
      }
    });
  }

  const orbitRoles = rolesList.filter(r => !spotIdSet.has(r.id));
  const activeOrbit = orbitRoles.filter(r => r.status === "active");
  const dormantOrbit = orbitRoles.filter(r => r.status !== "active");

  if (spotCount === 1) {
    const presetCoords = {
      1: [[156, 252]],
      2: [[148, 242], [612, 242]],
      3: [[140, 212], [620, 212], [210, 344]],
      4: [[144, 186], [616, 186], [202, 342], [558, 342]],
    };
    const coords = presetCoords[activeOrbit.length];
    activeOrbit.forEach((r, i) => {
      if (coords) {
        pos[r.id] = { x: coords[i][0], y: coords[i][1], isSpot: false, pxSize: 4, idx: i };
      } else {
        const ang = (-0.18 * Math.PI) + (i * (1.42 * Math.PI) / Math.max(activeOrbit.length - 1, 1));
        pos[r.id] = { x: Math.round(CX + Math.cos(ang) * 255), y: Math.round(CY + Math.sin(ang) * 145), isSpot: false, pxSize: 4, idx: i };
      }
    });
    dormantOrbit.forEach((r, i) => {
      pos[r.id] = { x: 76 + i * 74, y: 334, isSpot: false, dormant: true, pxSize: 3, idx: i };
    });
  } else {
    // Expanded spotlight mode: standby & dormant personas line up cleanly along the lower dark apron
    const apronRoles = activeOrbit.concat(dormantOrbit);
    const apronY = isMultiRow ? 360 : 356;
    const minX = 104, maxX = 656;
    apronRoles.forEach((r, i) => {
      const x = apronRoles.length === 1
        ? CX
        : Math.round(minX + (i * (maxX - minX)) / (apronRoles.length - 1));
      pos[r.id] = {
        x,
        y: apronY,
        isSpot: false,
        dormant: r.status !== "active",
        pxSize: 3,
        idx: i,
      };
    });
  }

  const parts = [];

  // Retro dark grid stage floor
  parts.push(`<rect x="0" y="0" width="760" height="440" fill="#060810"/>`);
  for (let gx = 0; gx < 760; gx += 32) {
    parts.push(`<line x1="${gx}" y1="0" x2="${gx}" y2="440" stroke="#0d1324" stroke-width="1"/>`);
  }
  for (let gy = 0; gy < 440; gy += 32) {
    parts.push(`<line x1="0" y1="${gy}" x2="760" y2="${gy}" stroke="#0d1324" stroke-width="1"/>`);
  }

  // Overhead pixel stage truss + expanding central spotlight fixture
  parts.push(`<rect x="0" y="0" width="760" height="12" fill="#0d1220"/>`);
  parts.push(`<rect x="0" y="12" width="760" height="2" fill="#232f4d"/>`);
  for (let tx = 16; tx < 760; tx += 36) {
    parts.push(`<rect x="${tx}" y="3" width="12" height="6" fill="#182238"/>`);
  }

  const lampHalf = Math.round(beamProfile.lampW / 2);
  const bulbHalf = Math.round(lampHalf * 0.78);
  const coreHalf = Math.round(lampHalf * 0.56);
  const midHalf = Math.round(beamProfile.coneHalfW * 0.76);
  const innerHalf = Math.round(beamProfile.coneHalfW * 0.52);
  const coneBottomY = beamProfile.floorY + Math.round(beamProfile.floorRy * 0.45);

  parts.push(`<rect x="${CX - lampHalf}" y="4" width="${beamProfile.lampW}" height="14" fill="#1b243b" stroke="#475985" stroke-width="2"/>`);
  if (mainSpots.length) {
  parts.push(`<rect x="${CX - bulbHalf}" y="16" width="${bulbHalf * 2}" height="6" fill="#f5c451"/>`);
  parts.push(`<rect x="${CX - coreHalf}" y="18" width="${coreHalf * 2}" height="4" fill="#fff3c4"/>`);

  // Stepped 8-bit volumetric spotlight cone expanding with parallel team size
  parts.push(`<g class="lamp-pulse">`);
  parts.push(`<polygon points="${CX - bulbHalf},22 ${CX + bulbHalf},22 ${CX + beamProfile.coneHalfW},${coneBottomY} ${CX - beamProfile.coneHalfW},${coneBottomY}" fill="rgba(245,196,81,0.08)"/>`);
  parts.push(`<polygon points="${CX - coreHalf - 4},22 ${CX + coreHalf + 4},22 ${CX + midHalf},${coneBottomY - 10} ${CX - midHalf},${coneBottomY - 10}" fill="rgba(245,196,81,0.12)"/>`);
  parts.push(`<polygon points="${CX - coreHalf + 2},22 ${CX + coreHalf - 2},22 ${CX + innerHalf},${coneBottomY - 20} ${CX - innerHalf},${coneBottomY - 20}" fill="rgba(255,235,148,0.10)"/>`);
  for (let sy = 36; sy < coneBottomY - 8; sy += 12) {
    const tFrac = (sy - 22) / Math.max(coneBottomY - 22, 1);
    const halfW = Math.round(bulbHalf * 0.85 + tFrac * (beamProfile.coneHalfW * 0.78));
    parts.push(`<rect x="${CX - halfW}" y="${sy}" width="${halfW * 2}" height="2" fill="rgba(255,235,148,0.045)"/>`);
  }
  parts.push(`</g>`);

  // Drifting pixel dust motes distributed proportionally across the beam width
  const dustSpecs = [
    [-0.28, 72, 3, 0.0], [0.22, 92, 4, 0.4], [-0.10, 122, 3, 0.9], [0.36, 146, 3, 1.3],
    [-0.44, 164, 4, 1.8], [0.12, 56, 3, 2.2], [-0.20, 184, 3, 2.7], [0.28, 114, 3, 3.0],
    [-0.56, 134, 3, 0.6], [0.54, 158, 4, 1.5], [-0.36, 98, 3, 2.0], [0.46, 108, 3, 2.5],
    [-0.62, 178, 3, 1.1], [0.62, 182, 3, 2.9],
  ];
  dustSpecs.slice(0, beamProfile.dustCount).forEach(([rxFrac, dy, sz, delay]) => {
    const dx = Math.round(CX + rxFrac * beamProfile.coneHalfW);
    parts.push(`<rect class="dust-fall" style="animation-delay:${delay}s" x="${dx}" y="${dy}" width="${sz}" height="${sz}" fill="#ffe484" opacity="0.68"/>`);
  });

  // Illuminated concentric pixel stage floor ("THE SPOT")
  parts.push(`<ellipse cx="${CX}" cy="${beamProfile.floorY + 2}" rx="${beamProfile.floorRx}" ry="${beamProfile.floorRy}" fill="rgba(245,196,81,0.07)" stroke="#6e5318" stroke-width="2" stroke-dasharray="6 6"/>`);
  parts.push(`<ellipse class="ring-pulse" cx="${CX}" cy="${beamProfile.floorY}" rx="${Math.round(beamProfile.floorRx * 0.76)}" ry="${Math.round(beamProfile.floorRy * 0.72)}" fill="rgba(245,196,81,0.14)" stroke="#f5c451" stroke-width="2"/>`);
  parts.push(`<ellipse cx="${CX}" cy="${beamProfile.floorY - 2}" rx="${Math.round(beamProfile.floorRx * 0.48)}" ry="${Math.round(beamProfile.floorRy * 0.44)}" fill="rgba(255,235,148,0.22)"/>`);

  }

  // Handoff pixel beams (only open pending/accepted beams by default; no blocking #ID boxes!)
  const inReplay = REPLAY_IDX >= 0;
  let activeReceiver = null;
  const stageHandoffs = (STATE.handoffs || []).filter(h => {
    if (inReplay) return h.id === sp.active_handoff_id;
    const isOpen = h.status === "pending" || h.status === "accepted";
    return isOpen || SHOW_DONE_BEAMS;
  }).slice(0, 10);

  stageHandoffs.forEach((h, idx) => {
    const p1 = pos[h.from_role], p2 = pos[h.to_role];
    if (!p1 || !p2 || h.from_role === h.to_role) return;
    const isOpen = inReplay ? (h.id === sp.active_handoff_id) : (h.status === "pending" || h.status === "accepted");
    const isSelectedHo = h.id === SELECTED_HANDOFF_ID;
    const dx = p2.x - p1.x, dy = p2.y - p1.y;
    const dist = Math.hypot(dx, dy) || 1;
    const nx = -dy / dist, ny = dx / dist;
    const bend = (idx % 2 === 0 ? 1 : -1) * (36 + (idx % 3) * 14);
    const mx = (p1.x + p2.x) / 2 + nx * bend;
    const my = (p1.y + p2.y) / 2 + ny * bend;
    const d = `M ${p1.x} ${p1.y} Q ${Math.round(mx)} ${Math.round(my)} ${p2.x} ${p2.y}`;
    const color = isSelectedHo ? "#ffe484" : (h.status === "accepted" ? "#38e8ff" : (isOpen ? "#f5c451" : "#596682"));
    const opacity = isSelectedHo ? "1" : (isOpen ? "0.9" : "0.24");
    const strokeW = isSelectedHo ? 3.5 : (isOpen ? 2.5 : 1.5);

    parts.push(`<g class="ho-beam-group" role="button" tabindex="0" aria-label="${esc(h.task_title)}" data-ho="${h.id}">`);
    parts.push(`<path class="ho-beam-hit" d="${d}"/>`);
    parts.push(`<path class="ho-beam-line ${isOpen ? "beam-march" : ""}" d="${d}" fill="none" stroke="${color}" stroke-width="${strokeW}" opacity="${opacity}"/>`);

    if (isOpen) {
      activeReceiver = h.to_role;
      const envFill = h.status === "accepted" ? "#7ceeff" : "#ffe484";
      const envStroke = h.status === "accepted" ? "#155e75" : "#8b5a14";
      parts.push(`<g style="pointer-events:none">
        <rect x="-7" y="-5" width="14" height="10" fill="${envFill}" stroke="#000" stroke-width="2"/>
        <path d="M -5 -3 L 0 1 L 5 -3" fill="none" stroke="${envStroke}" stroke-width="2"/>
        <animateMotion dur="2.1s" repeatCount="indefinite" path="${d}"/>
      </g>`);
    }
    parts.push(`</g>`);
  });

  // Render Pixel RPG Persona Characters (back-to-front by Y so front row cleanly overlaps back row if needed)
  const orderedRoles = rolesList.slice().sort((a, b) => ((pos[a.id] && pos[a.id].y) || 0) - ((pos[b.id] && pos[b.id].y) || 0));
  orderedRoles.forEach(r => {
    const p = pos[r.id];
    if (!p) return;
    const isSelected = r.id === SELECTED_ROLE;
    const isSpot = p.isSpot;
    const isDormant = r.status === "dormant";
    const accent = r.accent || "#38e8ff";
    const dName = displayName(r);
    const pxSize = p.pxSize || (isSpot ? 5 : (isDormant ? 3 : 4));
    const spriteH = 14 * pxSize;
    const spotEntry = mainSpotMap[r.id] || null;

    parts.push(`<g class="node-group ${isSpot && spotChanged ? "spot-enter" : ""}" tabindex="0" role="button" aria-label="${esc(dName)}" data-role="${esc(r.id)}">`);

    if (isSpot) {
      const shRx = pxSize === 5 ? 34 : (pxSize === 4 ? 26 : 20);
      const shRy = pxSize === 5 ? 9 : (pxSize === 4 ? 7 : 5);
      const curW = pxSize === 3 ? 6 : 8;
      const curTop = p.y - spriteH / 2 - (pxSize === 3 ? 16 : 20);
      const curTip = p.y - spriteH / 2 - (pxSize === 3 ? 8 : 9);
      parts.push(`<ellipse cx="${p.x}" cy="${p.y + spriteH/2 + 4}" rx="${shRx}" ry="${shRy}" fill="#000" opacity="0.58"/>`);
      const curDelay = p.slotIdx ? `style="animation-delay:${(p.slotIdx * 0.22).toFixed(2)}s"` : "";
      parts.push(`<g class="cursor-bob" ${curDelay}>
        <polygon points="${p.x - curW},${curTop} ${p.x + curW},${curTop} ${p.x},${curTip}" fill="#f5c451" stroke="#000" stroke-width="2"/>
      </g>`);
    } else {
      const pedW = pxSize === 3 ? 48 : 64;
      parts.push(`<rect class="plate" x="${p.x - pedW/2}" y="${p.y + spriteH/2 - 4}" width="${pedW}" height="11" fill="#0d1324" stroke="${isSelected ? "#ffffff" : (isDormant ? "#2d3752" : accent)}" stroke-width="2"/>`);
      parts.push(`<rect x="${p.x - pedW/2 + 3}" y="${p.y + spriteH/2 + 7}" width="${pedW}" height="3" fill="#000"/>`);
    }

    // Active handoff target sparkle!
    if (r.id === activeReceiver && !isSpot) {
      const sx = p.x + 24, sy = p.y - 20;
      parts.push(`<g class="spark-twinkle">
        <rect x="${sx-1}" y="${sy-6}" width="3" height="13" fill="#ffe484"/>
        <rect x="${sx-6}" y="${sy-1}" width="13" height="3" fill="#ffe484"/>
      </g>`);
    }

    // Character pixel sprite (2-frame blink/glint + bobbing!)
    const bobClass = isSpot ? "hero-bob" : (isDormant ? "" : "idle-bob");
    const bobDelay = isSpot
      ? (p.slotIdx ? `style="animation-delay:${(p.slotIdx * 0.25).toFixed(2)}s"` : "")
      : (!isDormant ? `style="animation-delay:${((p.idx || 0) * 0.55).toFixed(2)}s"` : "");
    parts.push(`<g class="${bobClass}" ${bobDelay}>`);
    parts.push(renderPixelSprite(r, p.x, p.y, pxSize, isDormant, isSpot));
    parts.push(`</g>`);

    // Dual staggered floating z / Z pixels for sleeping personas
    if (isDormant) {
      parts.push(`<g class="zzz-1"><text x="${p.x + 16}" y="${p.y - 12}" fill="#8da4d4" font-size="9" font-family="ui-monospace,monospace" font-weight="800">z</text></g>`);
      parts.push(`<g class="zzz-2"><text x="${p.x + 23}" y="${p.y - 20}" fill="#6e85b8" font-size="11" font-family="ui-monospace,monospace" font-weight="800">Z</text></g>`);
    }

    // Minimalist nameplate
    const labelY = p.y + spriteH / 2 + (isSpot && pxSize === 3 ? 17 : 23);
    const nameW = Math.max(pxSize === 3 ? 56 : 66, dName.length * 9 + 20);
    if (!isSpot) {
      parts.push(`<rect x="${p.x - nameW/2}" y="${labelY - 12}" width="${nameW}" height="18" fill="#090d1a" stroke="${isSelected ? "#fff" : "#283454"}" stroke-width="1.5"/>`);
      parts.push(`<text x="${p.x}" y="${labelY + 1}" text-anchor="middle" fill="${isDormant ? "#7c8ba8" : "#eef2ff"}" font-size="11" font-family="ui-monospace,monospace" font-weight="800">${esc(dName)}</text>`);
      if (!isDormant) {
        const sy = labelY + 14;
        parts.push(`<text x="${p.x - 16}" y="${sy + 3}" text-anchor="end" fill="#8f9db8" font-size="10" font-family="ui-monospace,monospace" font-weight="700">${r.private_memories}</text>`);
        parts.push(renderPixelIconGroup("brain", p.x - 8, sy, 1));
        parts.push(`<text x="${p.x + 11}" y="${sy + 3}" text-anchor="end" fill="#8f9db8" font-size="10" font-family="ui-monospace,monospace" font-weight="700">${r.shared_memories + r.public_memories}</text>`);
        parts.push(renderPixelIconGroup("globe", p.x + 18, sy, 1));
      }
    } else {
      const duration = elapsed(spotEntry) || t("running");
      const nameFs = pxSize === 5 ? 14.5 : (pxSize === 4 ? 13 : 11.5);
      const tokFs = pxSize === 3 ? 10 : 11;
      const tokGap = pxSize === 3 ? 14 : 18;
      if (spotCount > 1 && isSelected) {
        parts.push(`<rect x="${p.x - nameW/2 - 3}" y="${labelY - 12}" width="${nameW + 6}" height="18" fill="rgba(9,13,26,0.84)" stroke="#ffffff" stroke-width="1.5"/>`);
      }
      parts.push(`<text x="${p.x}" y="${labelY + 1}" text-anchor="middle" fill="#ffffff" font-size="${nameFs}" font-family="ui-monospace,monospace" font-weight="800">${esc(dName)}</text>`);
      parts.push(`<text x="${p.x}" y="${labelY + tokGap}" text-anchor="middle" fill="#ffe484" font-size="${tokFs}" font-family="ui-monospace,monospace" font-weight="700">${esc(duration)}</text>`);
    }

    parts.push(`</g>`);
  });

  svg.innerHTML = parts.join("");
  const tip = document.getElementById("stage-tooltip");
  tip.style.display = "none";
  const wrap = svg.parentElement;
  const hideTip = () => { if (tip) tip.style.display = "none"; };
  const moveTip = (ev) => {
    if (!tip || !wrap) return;
    const rect = wrap.getBoundingClientRect();
    let x = ev.clientX - rect.left + 12;
    let y = ev.clientY - rect.top + 12;
    x = Math.max(4,Math.min(x, rect.width-tip.offsetWidth-6));
    y = Math.max(4,Math.min(y, rect.height-tip.offsetHeight-6));
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  };

  svg.querySelectorAll(".node-group").forEach(g => {
    const role = allRoles.find(r => r.id === g.dataset.role);
    g.onmouseenter = ev => {
      tip.innerHTML = roleStatus(role);
      tip.style.display = "block";
      moveTip(ev);
    };
    g.onmousemove = moveTip;
    g.onmouseleave = hideTip;
    g.onclick = () => {
      hideTip();
      selectRole(g.dataset.role);
      if (window.innerWidth <= 1020) byId("panel-body").scrollIntoView({block:"start"});
    };
  });

  const hoById = {};
  (STATE.handoffs || []).forEach(h => { hoById[h.id] = h; });
  svg.querySelectorAll(".ho-beam-group").forEach(g => {
    const hid = Number(g.dataset.ho);
    const h = hoById[hid];
    if (!h) return;
    g.onmouseenter = (ev) => {
      if (!tip) return;
      tip.innerHTML = `<div><strong>#${h.id}</strong> ${esc(h.from_name)} → ${esc(h.to_name)} <span class="badge ${esc(h.status)}" style="margin-left:4px">${esc(h.status)}</span></div>`
        + `<div class="tip-sub">${esc(h.task_title)}</div>`;
      tip.style.display = "block";
      moveTip(ev);
    };
    g.onmousemove = moveTip;
    g.onmouseleave = hideTip;
    g.onclick = (ev) => {
      ev.stopPropagation();
      hideTip();
      jumpHandoff(hid);
    };
  });
}

function setReplayStep(idx){
  REPLAY_IDX = idx;
  const st = STATE.replay_steps[idx];
  if (st) SELECTED_ROLE = st.role_id;
  renderAll();
}
function stopReplay(){
  if (REPLAY_TIMER) { clearInterval(REPLAY_TIMER); REPLAY_TIMER = null; }
  renderTopAndKpis();
}
function toggleReplay(){
  if (!STATE.replay_steps || !STATE.replay_steps.length) return;
  if (REPLAY_TIMER) { stopReplay(); return; }
  const next = (REPLAY_IDX + 1) % STATE.replay_steps.length;
  setReplayStep(next);
  REPLAY_TIMER = setInterval(() => {
    setReplayStep((REPLAY_IDX + 1) % STATE.replay_steps.length);
  }, 2400);
  renderTopAndKpis();
}
function renderAll(){
  renderTopAndKpis();
  renderArena();
  renderInspector();
}

document.querySelectorAll(".tab").forEach(el => {
  el.onclick = () => {
    ROLE_LIST = "";
    ACTIVE_TAB = el.dataset.tab;
    if (ACTIVE_TAB === "tasks") { TASK_ROLE = ""; TASK_ID = ""; }
    if (ACTIVE_TAB === "sessions") SESSION_ROLE = "";
    if (ACTIVE_TAB === "handoffs") HO_ROLE = "";
    renderInspector();
  };
});
byId("lang-sel").onchange = e => { LANG = e.target.value; renderAll(); };
byId("replay-btn").onclick = toggleReplay;
byId("hist-lines-btn").onclick = () => { SHOW_DONE_BEAMS = !SHOW_DONE_BEAMS; renderAll(); };
byId("ticker-role").onclick = () => selectRole(effectiveSpotlight().role_id);
byId("kpi-roles-card").onclick = () => showList("persona", "all");
byId("kpi-working-card").onclick = () => showList("persona", "working");
byId("kpi-pending-card").onclick = () => { HO_FILTER = "open"; HO_ROLE = ""; showList("handoffs"); };
byId("kpi-mem-card").onclick = () => { MEM_FILTER = "all"; MEM_QUERY = ""; MEM_SOURCE = null; showList("memory"); };
byId("panel-body").addEventListener("focusout", () => {
  setTimeout(() => { if (pendingRefresh) refreshPanel(); },0);
});
document.getElementById("modal-close-btn").onclick = closeSessionModal;
document.getElementById("sess-modal").onclick = (ev) => {
  if (ev.target && ev.target.id === "sess-modal") closeSessionModal();
};
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && byId("sess-modal").classList.contains("open")) closeSessionModal();
  if (["Enter"," "].includes(ev.key) && ev.target.matches('[role="button"]')) {
    ev.preventDefault();
    ev.target.dispatchEvent(new MouseEvent("click",{bubbles:true}));
  }
  if (ev.key === "Tab" && byId("sess-modal").classList.contains("open")){
    const focusable = Array.from(byId("sess-modal").querySelectorAll("button,input,summary"))
      .filter(el => !el.disabled && el.offsetWidth);
    const first = focusable[0], last = focusable[focusable.length-1];
    if (ev.shiftKey && ev.target === first){ ev.preventDefault(); last.focus(); }
    if (!ev.shiftKey && ev.target === last){ ev.preventDefault(); first.focus(); }
  }
});

const QS = new URLSearchParams(window.location.search);
if (QS.get("lang") && STATE.i18n && STATE.i18n[QS.get("lang")]) LANG = QS.get("lang");
else if (QS.get("lang") === "zh") LANG = "zh-CN";
if (["persona","tasks","sessions","memory","handoffs"].includes(QS.get("tab"))) ACTIVE_TAB = QS.get("tab");
if (QS.get("step") !== null && STATE.replay_steps && STATE.replay_steps[Number(QS.get("step"))]) {
  REPLAY_IDX = Number(QS.get("step"));
  SELECTED_ROLE = STATE.replay_steps[REPLAY_IDX].role_id;
}

renderAll();
if (live) setInterval(() => refreshLiveState(), 2000);
"""
