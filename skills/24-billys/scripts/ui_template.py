"""Self-contained Spotlight page shell."""

TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>24 Billys — The Spot</title>
<style>__CSS__</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <span class="brand-sq"></span>
    <h1>24 BILLYS</h1>
    <span id="proj-pill" class="px-tag">project</span>
    <span id="mode-pill" class="px-tag live"><span class="blink-sq"></span><span id="mode-txt">LIVE</span></span>
  </div>
  <div class="top-actions">
    <button id="replay-btn" class="px-btn gold" style="display:none">▶ PLAY</button>
    <select id="lang-sel" class="px-select" aria-label="Language"></select>
    <a class="px-btn" href="https://github.com/songyz-623/24-billys" target="_blank" rel="noopener noreferrer" title="Star 24 Billys on GitHub">★ GitHub</a>
  </div>
</header>

<section class="kpis">
  <div class="kpi clickable" id="kpi-roles-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="kpi_roles">Team</div>
    <div class="kpi-row"><span id="k-roles" class="kpi-val gold">0</span><span id="k-roles-sub" class="kpi-sub"></span></div>
  </div>
  <div class="kpi clickable" id="kpi-working-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="working">Working</div>
    <div class="kpi-row"><span id="k-working" class="kpi-val cyan">0</span></div>
  </div>
  <div class="kpi clickable" id="kpi-pending-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="pending_handoffs">Open Handoffs</div>
    <div class="kpi-row"><span id="k-pending" class="kpi-val emerald">0</span></div>
  </div>
  <div class="kpi clickable" id="kpi-mem-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="kpi_mem">Project Memories</div>
    <div class="kpi-row"><span id="k-mem" class="kpi-val">0</span></div>
  </div>
</section>

<main class="main">
  <section class="stage-card">
    <div class="stage-head">
      <div class="stage-title" data-i18n="stage_tag">THE SPOT</div>
      <div class="stage-head-right">
        <button id="hist-lines-btn" class="px-btn" style="padding:3px 8px;font-size:10.5px" data-i18n="history_lines">History Lines</button>
        <div id="stage-meta" class="px-tag">ASK</div>
      </div>
    </div>
    <div class="stage-wrap">
      <svg id="arena" viewBox="0 0 760 440" preserveAspectRatio="xMidYMid meet"></svg>
      <div id="stage-tooltip" class="stage-tip" style="display:none"></div>
    </div>
    <div class="ticker">
      <span id="ticker-role" class="ticker-badge">BILLY</span>
      <div id="ticker-text" class="ticker-text"></div>
    </div>
    <div id="roster-bar" class="roster-bar" style="display:none"></div>
    <div id="offline-note" hidden></div>
    <div id="replay-bar" class="replay-bar" style="display:none"></div>
  </section>

  <aside class="inspector">
    <div class="tabs">
      <button class="tab active" data-tab="persona" data-i18n="tab_persona">Persona</button>
      <button class="tab" data-tab="tasks" data-i18n="tasks">Tasks</button>
      <button class="tab" data-tab="sessions" data-i18n="session_tab">Sessions</button>
      <button class="tab" data-tab="memory" data-i18n="tab_memory">Memory</button>
      <button class="tab" data-tab="handoffs" data-i18n="tab_handoffs">Handoffs</button>
    </div>
    <div id="panel-body" class="panel-body"></div>
  </aside>
</main>
<div id="sess-modal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="modal-title">
  <div class="modal-box">
    <div class="modal-head">
      <div id="modal-title" class="modal-title"></div>
      <div style="display:flex;align-items:center;gap:6px">
        <button type="button" id="modal-copy-btn" class="mini-btn">⧉ Copy</button>
        <button type="button" id="modal-close-btn" class="mini-btn warn">✕</button>
      </div>
    </div>
    <div id="modal-tabs" class="modal-tabs"></div>
    <div id="modal-subagents" class="subagent-bar" style="display:none"></div>
    <input id="modal-search" type="search" class="search-input">
    <div id="modal-body" class="modal-body"></div>
  </div>
</div>
<div role="status" id="toast" class="toast"></div>

<script>
__CLIENT__
</script>
</body>
</html>
"""
