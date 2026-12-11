"""Zero-dependency local HTTP server & cinema-grade Spotlight Visualizer ('The Spot') for 24 Billys v2.1."""
from __future__ import annotations

import json
import socket
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

import scope
import store
import ui_state

HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>24 Billys — The Spot</title>
<style>
:root{
  --bg:#07090f; --bg2:#0c101a; --panel:#101522; --panel2:#151c2d;
  --border:rgba(148,163,184,.15); --border-hi:rgba(245,185,66,.45);
  --text:#eef2f8; --muted:#8c9ab0; --dim:#5d6b82;
  --gold:#f5b942; --cyan:#38bdf8; --emerald:#34d399; --violet:#a78bfa; --rose:#fb7185;
  --mono:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;
  --sans:system-ui,-apple-system,"Segoe UI",Roboto,Inter,"PingFang SC","Microsoft YaHei",sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0;}
html,body{height:100%;background:radial-gradient(ellipse at 32% 0%,#161c2e 0%,#07090f 62%);color:var(--text);font-family:var(--sans);-webkit-font-smoothing:antialiased;}
body{display:flex;flex-direction:column;overflow-x:hidden;}
.topbar{
  height:56px;padding:0 20px;display:flex;align-items:center;justify-content:space-between;gap:12px;
  background:rgba(10,13,22,.85);backdrop-filter:blur(12px);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:20;
}
.brand{display:flex;align-items:center;gap:10px;min-width:0;}
.brand-dot{width:10px;height:10px;border-radius:50%;background:var(--gold);box-shadow:0 0 14px var(--gold);}
.brand h1{font-size:15px;font-weight:700;letter-spacing:.04em;white-space:nowrap;}
.brand h1 span{color:var(--gold);font-weight:600;}
.pill{
  display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;
  font-size:11.5px;font-family:var(--mono);background:rgba(255,255,255,.04);border:1px solid var(--border);color:var(--muted);white-space:nowrap;
}
.pill.live{border-color:rgba(52,211,153,.35);color:#6ee7b7;background:rgba(52,211,153,.08);}
.pill.demo{border-color:rgba(245,185,66,.4);color:#fcd34d;background:rgba(245,185,66,.1);}
.pulse{width:7px;height:7px;border-radius:50%;background:currentColor;animation:blink 1.6s infinite;}
@keyframes blink{0%,100%{opacity:1;transform:scale(1);}50%{opacity:.35;transform:scale(.8);}}
.hosts{display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
.host-chip{
  display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:600;
  background:rgba(255,255,255,.04);border:1px solid var(--border);color:var(--text);
}
.host-dot{width:7px;height:7px;border-radius:50%;}
.top-actions{display:flex;align-items:center;gap:8px;}
.btn{
  cursor:pointer;border:1px solid var(--border);background:rgba(255,255,255,.04);color:var(--text);
  padding:5px 11px;border-radius:8px;font-size:12px;font-weight:600;transition:.15s;display:inline-flex;align-items:center;gap:6px;
}
.btn:hover{border-color:rgba(255,255,255,.28);background:rgba(255,255,255,.08);}
.btn.primary{border-color:rgba(245,185,66,.5);background:rgba(245,185,66,.14);color:#fde68a;}
.btn.primary:hover{background:rgba(245,185,66,.22);}
.btn.active{border-color:var(--cyan);color:#bae6fd;background:rgba(56,189,248,.14);}

.kpis{
  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;padding:12px 20px 0;
}
.kpi{
  background:linear-gradient(180deg,rgba(22,29,46,.85),rgba(14,19,31,.9));
  border:1px solid var(--border);border-radius:12px;padding:11px 14px;display:flex;flex-direction:column;gap:4px;
}
.kpi-label{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:600;}
.kpi-row{display:flex;align-items:baseline;justify-content:space-between;gap:8px;}
.kpi-val{font-size:21px;font-weight:700;font-family:var(--mono);letter-spacing:-.02em;}
.kpi-sub{font-size:11.5px;color:var(--muted);}
.bar-track{height:5px;border-radius:99px;background:rgba(255,255,255,.08);overflow:hidden;margin-top:4px;}
.bar-fill{height:100%;border-radius:99px;background:linear-gradient(90deg,var(--emerald),var(--gold));transition:width .4s ease;}

.main{
  flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1.32fr) minmax(360px,0.92fr);
  gap:14px;padding:12px 20px 16px;
}
.stage-card,.inspector{
  background:linear-gradient(180deg,rgba(16,21,34,.92),rgba(10,14,24,.96));
  border:1px solid var(--border);border-radius:14px;display:flex;flex-direction:column;min-height:510px;overflow:hidden;
}
.stage-head{
  padding:11px 15px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;gap:10px;
}
.stage-title{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);display:flex;align-items:center;gap:8px;}
.stage-title strong{color:var(--gold);}
.stage-wrap{position:relative;flex:1;min-height:360px;display:flex;align-items:center;justify-content:center;overflow:hidden;
  background:radial-gradient(circle at 50% 48%,rgba(245,185,66,.09) 0%,rgba(56,189,248,.03) 34%,transparent 68%),
  linear-gradient(rgba(148,163,184,.04) 1px,transparent 1px),
  linear-gradient(90deg,rgba(148,163,184,.04) 1px,transparent 1px);
  background-size:100% 100%,32px 32px,32px 32px;
}
svg#arena{width:100%;height:100%;max-height:470px;display:block;user-select:none;}
.node-group{cursor:pointer;transition:transform .25s ease;}
.node-group:hover .node-ring{stroke-width:3;}
.spot-halo{animation:halo 2.8s ease-in-out infinite;transform-origin:center;transform-box:fill-box;}
@keyframes halo{0%,100%{opacity:.45;transform:scale(1);}50%{opacity:.9;transform:scale(1.06);}}
.beam-flow{stroke-dasharray:7 7;animation:flow 1.2s linear infinite;}
@keyframes flow{to{stroke-dashoffset:-28;}}

.ticker{
  padding:10px 14px;border-top:1px solid var(--border);background:rgba(6,8,14,.75);
  display:flex;align-items:center;gap:10px;font-size:12.5px;min-height:42px;
}
.ticker-badge{
  padding:2px 8px;border-radius:6px;font-family:var(--mono);font-size:11px;font-weight:700;
  background:rgba(245,185,66,.16);color:#fde68a;border:1px solid rgba(245,185,66,.35);white-space:nowrap;
}
.ticker-text{color:#dce4f2;line-height:1.4;flex:1;}

.replay-bar{
  padding:8px 14px;border-top:1px solid var(--border);background:rgba(13,18,30,.9);
  display:flex;align-items:center;gap:6px;flex-wrap:wrap;
}
.step-pill{
  cursor:pointer;padding:4px 10px;border-radius:999px;font-size:11.5px;font-weight:600;
  border:1px solid var(--border);background:rgba(255,255,255,.03);color:var(--muted);transition:.15s;
}
.step-pill:hover{color:var(--text);border-color:rgba(255,255,255,.25);}
.step-pill.active{background:rgba(245,185,66,.18);border-color:var(--gold);color:#fef08a;}

.tabs{display:flex;border-bottom:1px solid var(--border);padding:0 12px;gap:4px;background:rgba(255,255,255,.015);}
.tab{
  cursor:pointer;padding:11px 12px;font-size:12.5px;font-weight:600;color:var(--muted);
  border-bottom:2px solid transparent;transition:.15s;display:flex;align-items:center;gap:6px;
}
.tab:hover{color:var(--text);}
.tab.active{color:var(--gold);border-bottom-color:var(--gold);}
.tab-cnt{font-family:var(--mono);font-size:10.5px;padding:1px 6px;border-radius:999px;background:rgba(255,255,255,.07);color:var(--muted);}
.tab.active .tab-cnt{background:rgba(245,185,66,.16);color:#fde68a;}

.panel-body{flex:1;overflow-y:auto;padding:14px 15px;display:flex;flex-direction:column;gap:12px;}
.card{
  background:rgba(255,255,255,.025);border:1px solid var(--border);border-radius:10px;padding:11px 12px;
}
.role-hdr{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:8px;}
.role-name{display:flex;align-items:center;gap:9px;font-size:16px;font-weight:700;}
.avatar{
  width:30px;height:30px;border-radius:9px;display:flex;align-items:center;justify-content:center;
  font-weight:800;font-size:13px;color:#090b10;
}
.badge{font-size:10.5px;font-family:var(--mono);padding:2px 8px;border-radius:999px;font-weight:700;text-transform:uppercase;}
.badge.active{background:rgba(52,211,153,.14);color:#6ee7b7;border:1px solid rgba(52,211,153,.35);}
.badge.dormant{background:rgba(148,163,184,.12);color:#94a3b8;border:1px solid rgba(148,163,184,.25);}
.badge.pending{background:rgba(245,185,66,.16);color:#fcd34d;border:1px solid rgba(245,185,66,.4);}
.badge.done{background:rgba(52,211,153,.13);color:#6ee7b7;border:1px solid rgba(52,211,153,.3);}
.quote{font-size:12.5px;color:#cbd5e1;border-left:2px solid var(--gold);padding-left:10px;line-height:1.5;margin:6px 0;}
.sec-lbl{font-size:10.5px;text-transform:uppercase;letter-spacing:.07em;color:var(--dim);font-weight:700;margin-bottom:5px;}
.bound-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px;}
.bound{padding:8px 10px;border-radius:8px;font-size:12px;line-height:1.45;}
.bound.do{background:rgba(52,211,153,.07);border:1px solid rgba(52,211,153,.22);color:#d1fae5;}
.bound.dont{background:rgba(251,113,133,.07);border:1px solid rgba(251,113,133,.22);color:#ffe4e6;}
.chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:4px;}
.chip{font-size:11px;padding:2px 8px;border-radius:6px;background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.22);color:#bae6fd;}
.chip.neutral{background:rgba(255,255,255,.05);border-color:var(--border);color:#cbd5e1;}

.search-row{display:flex;gap:8px;align-items:center;}
.search-input{
  flex:1;background:rgba(7,9,15,.85);border:1px solid var(--border);border-radius:8px;padding:7px 11px;
  color:var(--text);font-size:12.5px;outline:none;
}
.search-input:focus{border-color:var(--gold);}
.rbac-banner{
  font-size:11.5px;padding:7px 10px;border-radius:8px;background:rgba(56,189,248,.08);
  border:1px solid rgba(56,189,248,.25);color:#bae6fd;display:flex;justify-content:space-between;align-items:center;gap:8px;
}
.filter-row{display:flex;gap:5px;flex-wrap:wrap;}
.mem-card{
  background:rgba(255,255,255,.025);border:1px solid var(--border);border-radius:9px;padding:9px 11px;
  display:flex;flex-direction:column;gap:5px;
}
.mem-top{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;}
.mem-meta{display:flex;align-items:center;gap:5px;flex-wrap:wrap;font-size:10.5px;font-family:var(--mono);}
.vis{padding:1px 6px;border-radius:5px;font-weight:700;}
.vis.private{background:rgba(251,113,133,.14);color:#fda4af;}
.vis.shared{background:rgba(167,139,250,.16);color:#ddd6fe;}
.vis.public{background:rgba(52,211,153,.14);color:#6ee7b7;}
.imp{padding:1px 5px;border-radius:4px;background:rgba(245,185,66,.16);color:#fde68a;font-weight:700;}
.mem-body{font-size:12.5px;line-height:1.48;color:#e6edf7;}
.mem-cond{font-size:11.5px;color:var(--muted);}
.prov{font-size:10.5px;font-family:var(--mono);color:var(--dim);}

.ho-card{
  background:rgba(255,255,255,.025);border:1px solid var(--border);border-radius:10px;padding:10px 12px;
  display:flex;flex-direction:column;gap:6px;
}
.ho-card.highlight{border-color:var(--gold);background:rgba(245,185,66,.06);}
.ho-route{font-size:12.5px;font-weight:700;display:flex;align-items:center;justify-content:space-between;gap:8px;}
.ho-list{padding-left:16px;font-size:11.8px;color:#cbd5e1;line-height:1.5;}
.feed-item{font-size:11.5px;font-family:var(--mono);color:var(--muted);padding:6px 8px;border-left:2px solid var(--border);display:flex;justify-content:space-between;gap:8px;}

@media (max-width:1020px){
  .kpis{grid-template-columns:repeat(2,minmax(0,1fr));}
  .main{grid-template-columns:1fr;}
}
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <span class="brand-dot"></span>
    <h1>24 BILLYS <span>// THE SPOT</span></h1>
    <span id="proj-pill" class="pill">project</span>
    <span id="mode-pill" class="pill live"><span class="pulse"></span><span id="mode-txt">LIVE</span></span>
  </div>
  <div id="hosts-bar" class="hosts"></div>
  <div class="top-actions">
    <button id="replay-btn" class="btn primary" style="display:none">▶ Replay</button>
    <button id="lang-btn" class="btn">中文</button>
  </div>
</header>

<section class="kpis">
  <div class="kpi">
    <div class="kpi-label" data-i18n="kpi_roles">Active Personas</div>
    <div class="kpi-row"><span id="k-roles" class="kpi-val">0</span><span id="k-roles-sub" class="kpi-sub"></span></div>
  </div>
  <div class="kpi">
    <div class="kpi-label" data-i18n="kpi_budget">Spotlight Brief Budget</div>
    <div class="kpi-row"><span id="k-budget" class="kpi-val">0 tok</span><span id="k-budget-sub" class="kpi-sub"></span></div>
    <div class="bar-track"><div id="k-budget-bar" class="bar-fill" style="width:0%"></div></div>
  </div>
  <div class="kpi">
    <div class="kpi-label" data-i18n="kpi_shield">Context Isolation Shield</div>
    <div class="kpi-row"><span id="k-shield" class="kpi-val">0</span><span id="k-shield-sub" class="kpi-sub"></span></div>
  </div>
  <div class="kpi">
    <div class="kpi-label" data-i18n="kpi_mem">SQLite Memory &amp; Handoffs</div>
    <div class="kpi-row"><span id="k-mem" class="kpi-val">0</span><span id="k-mem-sub" class="kpi-sub"></span></div>
  </div>
</section>

<main class="main">
  <section class="stage-card">
    <div class="stage-head">
      <div class="stage-title"><strong data-i18n="stage_tag">THE SPOT</strong> <span data-i18n="stage_sub">· Live Persona &amp; Handoff Arena</span></div>
      <div id="stage-meta" class="pill">FTS5 · WAL</div>
    </div>
    <div class="stage-wrap">
      <svg id="arena" viewBox="0 0 760 440" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
    <div class="ticker">
      <span id="ticker-host" class="ticker-badge">CLI</span>
      <div id="ticker-text" class="ticker-text"></div>
    </div>
    <div id="replay-bar" class="replay-bar" style="display:none"></div>
  </section>

  <aside class="inspector">
    <div class="tabs">
      <div class="tab active" data-tab="persona"><span data-i18n="tab_persona">Persona</span></div>
      <div class="tab" data-tab="memory"><span data-i18n="tab_memory">Memory Vault</span><span id="cnt-mem" class="tab-cnt">0</span></div>
      <div class="tab" data-tab="handoffs"><span data-i18n="tab_handoffs">Handoffs</span><span id="cnt-ho" class="tab-cnt">0</span></div>
    </div>
    <div id="panel-body" class="panel-body"></div>
  </aside>
</main>

<script>
const IS_LIVE = __IS_LIVE__;
let STATE = __INITIAL_STATE__;
let LANG = "en";
let ACTIVE_TAB = "persona";
let SELECTED_ROLE = (STATE.spotlight && STATE.spotlight.role_id) || "role_billy";
let MEM_FILTER = "all";
let MEM_QUERY = "";
let REMOTE_SEARCH = null;
let REPLAY_IDX = -1;
let REPLAY_TIMER = null;

const I18N = {
  en: {
    kpi_roles: "Active Personas",
    kpi_budget: "Spotlight Brief Budget",
    kpi_shield: "Context Isolation Shield",
    kpi_mem: "SQLite Memory & Handoffs",
    stage_tag: "THE SPOT",
    stage_sub: "· Live Persona & Handoff Arena",
    tab_persona: "Persona",
    tab_memory: "Memory Vault",
    tab_handoffs: "Handoffs",
    in_spot: "IN THE SPOT",
    dormant: "dormant",
    active: "active",
    bg: "Background",
    personality: "Personality & Taste",
    boundaries: "Scope Boundaries",
    do_lbl: "DO",
    dont_lbl: "DON'T",
    abilities: "Learned Abilities",
    skills: "Bound Skills",
    no_skills: "No role-bound skills yet",
    rbac_view: "RBAC View as",
    walled: "private memories walled off",
    search_ph: "FTS5 search visible memories...",
    all: "All",
    priv: "Private",
    shared: "Peer Shared",
    pub: "Public",
    deliverables: "Deliverables",
    decisions: "Decisions",
    risks: "Risks",
    next_act: "Next Action",
    feed_hdr: "Live Audit Stream",
    empty_mem: "No memories visible to this persona for current filter.",
    empty_ho: "No handoffs recorded yet.",
    play: "▶ Replay",
    pause: "⏸ Pause",
    demo_mode: "DEMO",
    live_mode: "LIVE · 1.5s",
    snap_mode: "SNAPSHOT",
  },
  zh: {
    kpi_roles: "活跃人格团队",
    kpi_budget: "聚光灯简报预算",
    kpi_shield: "上下文隔离护盾",
    kpi_mem: "SQLite 记忆与交接",
    stage_tag: "聚光灯舞台",
    stage_sub: "· 实时人格调度与交接链路",
    tab_persona: "角色名片",
    tab_memory: "记忆保险库",
    tab_handoffs: "交接与日志",
    in_spot: "聚光灯执勤中",
    dormant: "休眠",
    active: "活跃",
    bg: "角色背景",
    personality: "性格与工作品味",
    boundaries: "职责边界",
    do_lbl: "核心职责",
    dont_lbl: "严禁越界",
    abilities: "已沉淀能力",
    skills: "专属绑定技能",
    no_skills: "暂未绑定专属技能",
    rbac_view: "当前权限视角",
    walled: "条他人私有记忆已隔离",
    search_ph: "FTS5 检索当前角色可见记忆...",
    all: "全部",
    priv: "私有",
    shared: "定向共享",
    pub: "项目公开",
    deliverables: "交付物",
    decisions: "关键决策",
    risks: "风险项",
    next_act: "下一棒建议",
    feed_hdr: "实时事件流",
    empty_mem: "该角色在当前筛选条件下暂无可见记忆。",
    empty_ho: "暂无交接记录。",
    play: "▶ 演练回放",
    pause: "⏸ 暂停",
    demo_mode: "演练模式",
    live_mode: "实时同步 · 1.5s",
    snap_mode: "静态快照",
  }
};

function t(k){ return (I18N[LANG] && I18N[LANG][k]) || I18N.en[k] || k; }
function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}

function effectiveSpotlight(){
  if (REPLAY_IDX >= 0 && STATE.replay_steps && STATE.replay_steps[REPLAY_IDX]) {
    const st = STATE.replay_steps[REPLAY_IDX];
    const r = STATE.roles.find(x => x.id === st.role_id) || STATE.roles[0];
    return {
      role_id: st.role_id,
      role_name: r ? r.name : st.role_id,
      status: st.status,
      task: st.task,
      host: st.host,
      estimated_tokens: st.tokens,
      budget_tokens: STATE.spotlight.budget_tokens,
      active_handoff_id: st.active_handoff_id,
      caption: LANG === "zh" ? st.caption_zh : st.caption,
    };
  }
  const sp = STATE.spotlight;
  const hostLbl = sp.host ? sp.host.label : "CLI";
  return Object.assign({}, sp, {
    active_handoff_id: STATE.handoffs[0] ? STATE.handoffs[0].id : null,
    caption: `[${hostLbl}] ${sp.role_name} · ${sp.task}`,
  });
}

function visibleMemoriesFor(roleId){
  const src = REMOTE_SEARCH !== null ? REMOTE_SEARCH : STATE.memories;
  return src.filter(m => {
    const allowed = m.owner === roleId || m.visibility === "public" ||
      (m.visibility === "shared" && Array.isArray(m.granted_readers) && m.granted_readers.includes(roleId));
    if (!allowed) return false;
    if (MEM_FILTER !== "all" && m.visibility !== MEM_FILTER) return false;
    if (REMOTE_SEARCH === null && MEM_QUERY.trim()) {
      const hay = `${m.conclusion} ${m.conditions} ${(m.tags||[]).join(" ")} ${m.owner_name}`.toLowerCase();
      return MEM_QUERY.trim().toLowerCase().split(/\s+/).every(tok => hay.includes(tok));
    }
    return true;
  });
}

function walledOffCount(roleId){
  return STATE.memories.filter(m => m.visibility === "private" && m.owner !== roleId).length;
}

function renderTopAndKpis(){
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.getElementById("proj-pill").textContent = STATE.project.name;
  const modePill = document.getElementById("mode-pill");
  const modeTxt = document.getElementById("mode-txt");
  if (STATE.demo) {
    modePill.className = "pill demo";
    modeTxt.textContent = t("demo_mode");
  } else if (IS_LIVE) {
    modePill.className = "pill live";
    modeTxt.textContent = t("live_mode");
  } else {
    modePill.className = "pill";
    modeTxt.textContent = t("snap_mode");
  }
  document.getElementById("lang-btn").textContent = LANG === "en" ? "中文" : "EN";

  const hostsBar = document.getElementById("hosts-bar");
  hostsBar.innerHTML = (STATE.hosts || []).map(h =>
    `<span class="host-chip"><span class="host-dot" style="background:${esc(h.color)}"></span>${esc(h.label)}</span>`
  ).join("");

  const sp = effectiveSpotlight();
  const m = STATE.metrics;
  document.getElementById("k-roles").textContent = `${m.active_roles} / ${m.max_roles}`;
  document.getElementById("k-roles-sub").textContent = `${m.dormant_roles} ${t("dormant")}`;

  const pct = Math.min(100, Math.round((sp.estimated_tokens / Math.max(sp.budget_tokens, 1)) * 100));
  document.getElementById("k-budget").textContent = `${sp.estimated_tokens.toLocaleString()} tok`;
  document.getElementById("k-budget-sub").textContent = `/ ${sp.budget_tokens.toLocaleString()} (${pct}%)`;
  document.getElementById("k-budget-bar").style.width = `${pct}%`;

  const walled = walledOffCount(SELECTED_ROLE);
  document.getElementById("k-shield").textContent = `${walled} 🔒`;
  document.getElementById("k-shield-sub").textContent = t("walled");

  document.getElementById("k-mem").textContent = `${m.total_memories} · ${m.total_handoffs}`;
  document.getElementById("k-mem-sub").textContent = `${m.pending_handoffs} pending · ${STATE.project.search_mode}`;
  document.getElementById("stage-meta").textContent = `${STATE.project.search_mode.toUpperCase()} · ${STATE.project.split_mode}`;

  document.getElementById("cnt-mem").textContent = visibleMemoriesFor(SELECTED_ROLE).length;
  document.getElementById("cnt-ho").textContent = STATE.handoffs.length;

  const rBtn = document.getElementById("replay-btn");
  const rBar = document.getElementById("replay-bar");
  if (STATE.replay_steps && STATE.replay_steps.length) {
    rBtn.style.display = "inline-flex";
    rBtn.textContent = REPLAY_TIMER ? t("pause") : t("play");
    rBar.style.display = "flex";
    rBar.innerHTML = STATE.replay_steps.map((st, idx) =>
      `<button class="step-pill ${idx === REPLAY_IDX ? "active" : ""}" data-step="${idx}">${esc(LANG === "zh" ? st.label_zh : st.label)}</button>`
    ).join("");
    rBar.querySelectorAll(".step-pill").forEach(b => {
      b.onclick = () => { stopReplay(); setReplayStep(Number(b.dataset.step)); };
    });
  } else {
    rBtn.style.display = "none";
    rBar.style.display = "none";
  }

  document.getElementById("ticker-host").textContent = sp.host ? sp.host.label : "CLI";
  document.getElementById("ticker-host").style.borderColor = sp.host ? sp.host.color : "var(--gold)";
  document.getElementById("ticker-text").textContent = sp.caption;
}

function displayName(r){
  if (!r) return "";
  if (r.is_master && r.name === "比利" && LANG === "en") return "Billy";
  return r.name;
}

function renderArena(){
  const svg = document.getElementById("arena");
  const W = 760, H = 440, CX = 380, CY = 232;
  const sp = effectiveSpotlight();
  const spotId = sp.role_id;
  const rolesList = STATE.roles || [];
  const spotRole = rolesList.find(r => r.id === spotId) || rolesList[0];
  const orbitRoles = rolesList.filter(r => !spotRole || r.id !== spotRole.id);

  const pos = {};
  if (spotRole) pos[spotRole.id] = { x: CX, y: CY, r: 44, isSpot: true };

  const activeOrbit = orbitRoles.filter(r => r.status === "active");
  const dormantOrbit = orbitRoles.filter(r => r.status !== "active");

  // Keep top spotlight cone (around -PI/2) completely unobstructed
  const presetAngles = {
    1: [0.15 * Math.PI],
    2: [0.12 * Math.PI, 0.88 * Math.PI],
    3: [-0.08 * Math.PI, 0.34 * Math.PI, 1.04 * Math.PI],
    4: [-0.14 * Math.PI, 0.28 * Math.PI, 0.74 * Math.PI, 1.14 * Math.PI],
  };
  const customAngles = presetAngles[activeOrbit.length];
  activeOrbit.forEach((r, i) => {
    const angle = customAngles
      ? customAngles[i]
      : (-0.22 * Math.PI) + (i * (1.56 * Math.PI) / Math.max(activeOrbit.length - 1, 1));
    pos[r.id] = { x: CX + Math.cos(angle) * 242, y: CY + Math.sin(angle) * 150, r: 29, isSpot: false };
  });
  dormantOrbit.forEach((r, i) => {
    const angle = 0.88 * Math.PI + i * 0.32;
    pos[r.id] = { x: CX + Math.cos(angle) * 316, y: CY + Math.sin(angle) * 155, r: 23, isSpot: false, dormant: true };
  });

  const parts = [];
  const labelOverlays = [];
  parts.push(`<defs>
    <linearGradient id="spotCone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f5b942" stop-opacity="0.34"/>
      <stop offset="65%" stop-color="#f5b942" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#f5b942" stop-opacity="0.0"/>
    </linearGradient>
    <radialGradient id="spotFloor" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f5b942" stop-opacity="0.28"/>
      <stop offset="70%" stop-color="#f5b942" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="#f5b942" stop-opacity="0"/>
    </radialGradient>
    <filter id="glow"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>`);

  // Stage lamp & volumetric spotlight cone
  parts.push(`<polygon points="${CX-24},0 ${CX+24},0 ${CX+138},${CY+64} ${CX-138},${CY+64}" fill="url(#spotCone)"/>`);
  parts.push(`<rect x="${CX-30}" y="0" width="60" height="8" rx="4" fill="#f5b942" opacity="0.88"/>`);
  parts.push(`<ellipse cx="${CX}" cy="${CY}" rx="244" ry="152" fill="none" stroke="rgba(148,163,184,0.14)" stroke-dasharray="4 6"/>`);
  parts.push(`<ellipse cx="${CX}" cy="${CY+18}" rx="124" ry="64" fill="url(#spotFloor)"/>`);
  parts.push(`<text x="${CX}" y="${CY+100}" text-anchor="middle" fill="rgba(245,185,66,0.72)" font-size="10" font-family="ui-monospace,monospace" letter-spacing="2.4">${esc(t("in_spot"))}</text>`);

  // Handoff curved beams
  const inReplay = REPLAY_IDX >= 0;
  (STATE.handoffs || []).slice(0, 8).forEach((h, idx) => {
    const p1 = pos[h.from_role], p2 = pos[h.to_role];
    if (!p1 || !p2 || h.from_role === h.to_role) return;
    const isActive = inReplay ? (h.id === sp.active_handoff_id) : (h.id === sp.active_handoff_id || h.status === "pending");
    const dx = p2.x - p1.x, dy = p2.y - p1.y;
    const dist = Math.hypot(dx, dy) || 1;
    // Curve perpendicular to segment, bowing cleanly away from center
    const nx = -dy / dist, ny = dx / dist;
    const bend = (idx % 2 === 0 ? 1 : -1) * 44;
    const mx = (p1.x + p2.x) / 2 + nx * bend;
    const my = (p1.y + p2.y) / 2 + ny * bend;
    const d = `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
    const color = isActive ? "#f5b942" : "#38bdf8";
    const opacity = isActive ? "0.92" : "0.26";
    parts.push(`<path id="beam_${h.id}" d="${d}" fill="none" stroke="${color}" stroke-width="${isActive ? 2.6 : 1.4}" opacity="${opacity}" class="${isActive ? "beam-flow" : ""}" filter="${isActive ? "url(#glow)" : ""}"/>`);
    if (isActive) {
      parts.push(`<circle r="4.5" fill="#fef08a" filter="url(#glow)"><animateMotion dur="1.9s" repeatCount="indefinite" path="${d}"/></circle>`);
      // Exact quadratic Bezier midpoint at t=0.5 so badge sits right on the glowing arc
      const lx = 0.25 * p1.x + 0.5 * mx + 0.25 * p2.x;
      const ly = 0.25 * p1.y + 0.5 * my + 0.25 * p2.y;
      labelOverlays.push(`<g transform="translate(${lx.toFixed(1)},${ly.toFixed(1)})">
        <rect x="-40" y="-11" width="80" height="21" rx="10.5" fill="#101624" stroke="#f5b942" stroke-width="1.2"/>
        <text x="0" y="3.5" text-anchor="middle" fill="#fde68a" font-size="10" font-family="ui-monospace,monospace" font-weight="700">Handoff #${h.id}</text>
      </g>`);
    }
  });

  // Persona nodes
  rolesList.forEach(r => {
    const p = pos[r.id];
    if (!p) return;
    const isSelected = r.id === SELECTED_ROLE;
    const isSpot = p.isSpot;
    const accent = r.accent || "#38bdf8";
    const dName = displayName(r);
    const initial = (dName || "?").slice(0, 2).toUpperCase();
    const opacity = r.status === "dormant" ? "0.55" : "1";
    parts.push(`<g class="node-group" data-role="${esc(r.id)}" opacity="${opacity}">`);
    if (isSpot) {
      parts.push(`<circle class="spot-halo" cx="${p.x}" cy="${p.y}" r="${p.r + 16}" fill="none" stroke="#f5b942" stroke-width="2" opacity="0.55"/>`);
      parts.push(`<circle cx="${p.x}" cy="${p.y}" r="${p.r + 7}" fill="rgba(245,185,66,0.12)" stroke="${accent}" stroke-width="1.5"/>`);
    } else if (isSelected) {
      parts.push(`<circle cx="${p.x}" cy="${p.y}" r="${p.r + 7}" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-dasharray="3 3"/>`);
    }
    parts.push(`<circle class="node-ring" cx="${p.x}" cy="${p.y}" r="${p.r}" fill="#0f1524" stroke="${accent}" stroke-width="${isSpot ? 3 : 2}" stroke-dasharray="${r.status === "dormant" ? "4 3" : ""}"/>`);
    parts.push(`<text x="${p.x}" y="${p.y + (isSpot ? 6 : 4.5)}" text-anchor="middle" fill="${accent}" font-size="${isSpot ? 17 : 12.5}" font-weight="800" font-family="system-ui,sans-serif">${esc(initial)}</text>`);
    parts.push(`<text x="${p.x}" y="${p.y + p.r + 18}" text-anchor="middle" fill="#eef2f8" font-size="${isSpot ? 13.5 : 12}" font-weight="700">${esc(dName)}</text>`);
    const sub = isSpot
      ? `${sp.host ? sp.host.label : r.last_host} · ${sp.estimated_tokens} tok`
      : (r.status === "dormant" ? t("dormant") : `${r.private_memories}🔒 ${r.shared_memories + r.public_memories}🌐`);
    parts.push(`<text x="${p.x}" y="${p.y + p.r + 33}" text-anchor="middle" fill="#8c9ab0" font-size="10.5" font-family="ui-monospace,monospace">${esc(sub)}</text>`);
    parts.push(`</g>`);
  });

  // Render handoff badges on top of nodes so they never clip
  parts.push(...labelOverlays);

  svg.innerHTML = parts.join("");
  svg.querySelectorAll(".node-group").forEach(g => {
    g.onclick = () => {
      SELECTED_ROLE = g.dataset.role;
      REMOTE_SEARCH = null;
      renderAll();
    };
  });
}

function renderInspector(){
  document.querySelectorAll(".tab").forEach(el => {
    el.classList.toggle("active", el.dataset.tab === ACTIVE_TAB);
  });
  const body = document.getElementById("panel-body");
  const role = STATE.roles.find(r => r.id === SELECTED_ROLE) || STATE.roles[0];
  if (!role) { body.innerHTML = ""; return; }

  if (ACTIVE_TAB === "persona") {
    const abChips = (role.abilities || []).map(a => `<span class="chip neutral">${esc(a)}</span>`).join("") || `<span class="kpi-sub">—</span>`;
    const skChips = (role.skills || []).map(s => `<span class="chip">${esc(s.name)}</span>`).join("") || `<span class="kpi-sub">${esc(t("no_skills"))}</span>`;
    body.innerHTML = `
      <div class="card">
        <div class="role-hdr">
          <div class="role-name">
            <span class="avatar" style="background:${esc(role.accent)}">${esc(role.name.slice(0,2).toUpperCase())}</span>
            <div>
              <div>${esc(role.name)}</div>
              <div class="prov">${esc(role.id)} · ${esc(role.last_host)}</div>
            </div>
          </div>
          <span class="badge ${esc(role.status)}">${esc(role.status)}</span>
        </div>
        <div class="sec-lbl">${esc(t("bg"))}</div>
        <div class="mem-body">${esc(role.background || "—")}</div>
        ${role.personality ? `<div class="sec-lbl" style="margin-top:10px">${esc(t("personality"))}</div><div class="quote">${esc(role.personality)}</div>` : ""}
        <div class="sec-lbl" style="margin-top:10px">${esc(t("boundaries"))}</div>
        <div class="bound-grid">
          <div class="bound do"><strong>${esc(t("do_lbl"))}</strong><br>${esc(role.scope_do || "—")}</div>
          <div class="bound dont"><strong>${esc(t("dont_lbl"))}</strong><br>${esc(role.scope_dont || "—")}</div>
        </div>
      </div>
      <div class="card">
        <div class="sec-lbl">${esc(t("abilities"))}</div>
        <div class="chips">${abChips}</div>
        <div class="sec-lbl" style="margin-top:11px">${esc(t("skills"))}</div>
        <div class="chips">${skChips}</div>
      </div>`;
    return;
  }

  if (ACTIVE_TAB === "memory") {
    const items = visibleMemoriesFor(role.id);
    const walled = walledOffCount(role.id);
    const cards = items.length ? items.map(m => `
      <div class="mem-card">
        <div class="mem-top">
          <div class="mem-meta">
            <span class="imp">P${m.importance}</span>
            <span class="vis ${esc(m.visibility)}">${esc(m.visibility)}</span>
            <span class="chip neutral" style="padding:1px 6px">${esc(m.category)}</span>
            <span class="prov">${esc(m.owner_name)}</span>
          </div>
          <span class="prov">${esc(m.source_host)}${m.source_sid ? " · " + esc(m.source_sid) : ""}</span>
        </div>
        <div class="mem-body">${esc(m.conclusion)}</div>
        ${m.conditions ? `<div class="mem-cond">↳ ${esc(m.conditions)}</div>` : ""}
      </div>`).join("") : `<div class="kpi-sub">${esc(t("empty_mem"))}</div>`;

    body.innerHTML = `
      <div class="rbac-banner">
        <span>${esc(t("rbac_view"))}: <strong>${esc(role.name)}</strong></span>
        <span>🔒 ${walled} ${esc(t("walled"))}</span>
      </div>
      <div class="search-row">
        <input id="mem-q" class="search-input" value="${esc(MEM_QUERY)}" placeholder="${esc(t("search_ph"))}">
      </div>
      <div class="filter-row">
        ${[["all",t("all")],["private",t("priv")],["shared",t("shared")],["public",t("pub")]].map(([k,lbl]) =>
          `<button class="btn ${MEM_FILTER === k ? "active" : ""}" data-mf="${k}">${esc(lbl)}</button>`
        ).join("")}
      </div>
      ${cards}`;

    const inp = document.getElementById("mem-q");
    if (inp) {
      inp.oninput = async () => {
        MEM_QUERY = inp.value;
        if (IS_LIVE && MEM_QUERY.trim()) {
          try {
            const res = await fetch(`/api/search?reader=${encodeURIComponent(role.id)}&q=${encodeURIComponent(MEM_QUERY.trim())}`);
            if (res.ok) { const d = await res.json(); REMOTE_SEARCH = d.items || []; }
          } catch (_) { REMOTE_SEARCH = null; }
        } else {
          REMOTE_SEARCH = null;
        }
        renderInspector();
        const nextInp = document.getElementById("mem-q");
        if (nextInp) { nextInp.focus(); nextInp.setSelectionRange(MEM_QUERY.length, MEM_QUERY.length); }
      };
    }
    body.querySelectorAll("[data-mf]").forEach(b => {
      b.onclick = () => { MEM_FILTER = b.dataset.mf; renderInspector(); };
    });
    return;
  }

  // Handoffs & Feed tab
  const sp = effectiveSpotlight();
  const hoHtml = STATE.handoffs.length ? STATE.handoffs.map(h => `
    <div class="ho-card ${h.id === sp.active_handoff_id ? "highlight" : ""}">
      <div class="ho-route">
        <span>#${h.id} · ${esc(h.from_name)} → ${esc(h.to_name)}</span>
        <span class="badge ${esc(h.status)}">${esc(h.status)}</span>
      </div>
      <div class="mem-body"><strong>${esc(h.task_title)}</strong> — ${esc(h.summary)}</div>
      ${h.deliverables && h.deliverables.length ? `<div class="sec-lbl">${esc(t("deliverables"))}</div><ul class="ho-list">${h.deliverables.map(x=>`<li><code>${esc(x)}</code></li>`).join("")}</ul>` : ""}
      ${h.risks && h.risks.length ? `<div class="sec-lbl" style="color:#fda4af">${esc(t("risks"))}</div><ul class="ho-list">${h.risks.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>` : ""}
      ${h.next_action ? `<div class="mem-cond"><strong>${esc(t("next_act"))}:</strong> ${esc(h.next_action)}</div>` : ""}
      <div class="prov">${esc(h.source_host)}${h.source_sid ? " · " + esc(h.source_sid) : ""} · ${esc(h.created_at)}</div>
    </div>`).join("") : `<div class="kpi-sub">${esc(t("empty_ho"))}</div>`;

  const feedHtml = (STATE.events || []).slice(0, 12).map(e => `
    <div class="feed-item">
      <span>[${esc(e.host)}] <strong>${esc(e.kind)}</strong> · ${esc(e.role_name)}</span>
      <span>${esc((e.created_at || "").slice(11, 19))}</span>
    </div>`).join("");

  body.innerHTML = `${hoHtml}<div class="card"><div class="sec-lbl">${esc(t("feed_hdr"))}</div>${feedHtml || '<div class="kpi-sub">—</div>'}</div>`;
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
  el.onclick = () => { ACTIVE_TAB = el.dataset.tab; renderInspector(); };
});
document.getElementById("lang-btn").onclick = () => { LANG = LANG === "en" ? "zh" : "en"; renderAll(); };
document.getElementById("replay-btn").onclick = toggleReplay;

const QS = new URLSearchParams(window.location.search);
if (QS.get("lang") === "zh" || QS.get("lang") === "en") LANG = QS.get("lang");
if (["persona","memory","handoffs"].includes(QS.get("tab"))) ACTIVE_TAB = QS.get("tab");
if (QS.get("step") !== null && STATE.replay_steps && STATE.replay_steps[Number(QS.get("step"))]) {
  REPLAY_IDX = Number(QS.get("step"));
  SELECTED_ROLE = STATE.replay_steps[REPLAY_IDX].role_id;
}

renderAll();

if (IS_LIVE && !STATE.demo) {
  setInterval(async () => {
    try {
      const res = await fetch("/api/state", { cache: "no-store" });
      if (!res.ok) return;
      const fresh = await res.json();
      const prevRole = SELECTED_ROLE;
      STATE = fresh;
      if (!STATE.roles.some(r => r.id === prevRole)) {
        SELECTED_ROLE = (STATE.spotlight && STATE.spotlight.role_id) || "role_billy";
      }
      if (ACTIVE_TAB !== "memory" || !MEM_QUERY) renderAll();
    } catch (_) {}
  }, 1500);
}
</script>
</body>
</html>
"""


def render_html(state: dict, *, live: bool = False) -> str:
    """Render a completely offline, self-contained Spotlight UI HTML page."""
    safe_json = json.dumps(state, ensure_ascii=False).replace("</", "<\\/")
    return (
        HTML_TEMPLATE
        .replace("__IS_LIVE__", "true" if live else "false")
        .replace("__INITIAL_STATE__", safe_json)
    )


def _pick_port(host: str, preferred: int, strict: bool) -> int:
    if strict:
        return preferred
    for candidate in (preferred, *range(preferred + 1, preferred + 20), 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, candidate))
                return s.getsockname()[1]
            except OSError:
                continue
    return 0


def build_server(
    ctx: scope.Scope,
    *,
    bind_host: str = "127.0.0.1",
    port: int = 4242,
    strict_port: bool = False,
    demo: bool = False,
    replay_steps: list[dict] | None = None,
) -> tuple[ThreadingHTTPServer, str]:
    """Create a read-only local ThreadingHTTPServer serving the live Spotlight UI."""

    def load_state() -> dict:
        with scope.locked(ctx.directory):
            scope.materialize(ctx)
            with store.database(ctx.directory) as db:
                return ui_state.collect_state(ctx, db, demo=demo, replay_steps=replay_steps)

    def run_search(reader: str, q: str) -> dict:
        with scope.locked(ctx.directory):
            with store.database(ctx.directory) as db:
                return ui_state.search_memories_snapshot(ctx, db, reader, q)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def _send(self, body: bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                html_doc = render_html(load_state(), live=True).encode("utf8")
                self._send(html_doc, "text/html; charset=utf-8")
                return
            if parsed.path == "/api/state":
                payload = json.dumps(load_state(), ensure_ascii=False).encode("utf8")
                self._send(payload, "application/json; charset=utf-8")
                return
            if parsed.path == "/api/search":
                qs = urllib.parse.parse_qs(parsed.query)
                reader = (qs.get("reader") or ["role_billy"])[0]
                q = (qs.get("q") or [""])[0]
                try:
                    result = run_search(reader, q)
                    self._send(json.dumps(result, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                except scope.Error as exc:
                    self._send(json.dumps({"error": str(exc)}).encode("utf8"), "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                return
            self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)

    chosen_port = _pick_port(bind_host, port, strict=strict_port)
    server = ThreadingHTTPServer((bind_host, chosen_port), Handler)
    actual_port = server.server_address[1]
    url = f"http://{bind_host}:{actual_port}"
    return server, url


def serve(
    *,
    cwd: str | None = None,
    host: str | None = None,
    bind_host: str = "127.0.0.1",
    port: int = 4242,
    strict_port: bool = False,
    demo: bool = False,
    open_browser: bool = True,
    on_ready: Callable[[str], None] | None = None,
) -> int:
    """Start the local Spotlight Visualizer server until Ctrl-C."""
    tmp_ctx = None
    replay_steps = None
    try:
        if demo:
            tmp_ctx, ctx, replay_steps = ui_state.create_demo_workspace()
        else:
            ctx = scope.resolve(cwd=cwd, host=host)
        server, url = build_server(
            ctx,
            bind_host=bind_host,
            port=port,
            strict_port=strict_port,
            demo=demo,
            replay_steps=replay_steps,
        )
        if on_ready:
            on_ready(url)
        else:
            mode_label = "DEMO" if demo else "LIVE"
            print(f"24 Billys Spotlight UI [{mode_label}] running at {url}")
            print("Press Ctrl+C to stop.")
        if open_browser:
            threading.Timer(0.25, lambda: webbrowser.open(url)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()
