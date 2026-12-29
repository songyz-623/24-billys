"""Task, provenance, memory and handoff panels."""

INSPECTOR = r"""
let panelKey = "";
const pageSize = 12;
function showList(tab, list=""){
  ACTIVE_TAB = tab;
  ROLE_LIST = list;
  PAGE[tab] = 0;
  renderInspector();
  if (window.innerWidth <= 1020) byId("panel-body").scrollIntoView({block:"nearest"});
}
function elapsed(entry){
  if (!entry || !entry.started_at || REPLAY_IDX >= 0) return "";
  const end = live ? Date.now() : Date.parse(STATE.updated_at);
  const minutes = Math.floor((end - Date.parse(entry.started_at))/60000);
  return minutes >= 0 ? (minutes < 60 ? minutes+" min" : Math.floor(minutes/60)+" h "+minutes%60+" min") : "";
}
function roleStatus(role){
  const spot = effectiveSpotlights().find(s => s.role_id === role.id);
  const task = STATE.tasks.find(x => x.id === role.task_id);
  const label = spot ? "running" : REPLAY_IDX >= 0 && role.status === "active" ? "idle" : role.work_state;
  const title = spot ? spot.task : REPLAY_IDX < 0 && task && task.title;
  const why = spot?.route_reason || task?.route_reason;
  const app = spot?.host || task?.host;
  return `<div class="sess-meta"><span class="badge ${spot ? "active" : ""}">${esc(t(label))}</span>
    ${renderHostBadge(app)} <span class="prov">${esc(elapsed(spot))}</span></div>
    ${title ? `<div class="tip-sub mem-body">${esc(title)}</div>` : ""}
    ${why ? `<div class="tip-sub mem-cond">${esc(t("why"))} · ${esc(why)}</div>` : ""}`;
}
function taskLink(id){
  const x = STATE.tasks.find(a => a.id === id);
  return x ? `<button class="role-link" data-task="${esc(id)}">${esc(x.title)}</button>` : "";
}
function taskDetail(x){
  const related = STATE.tasks.filter(o => o.parent_id === x.id || o.related_id === x.id || o.dependencies.includes(x.id));
  const prev = [x.parent_id, x.related_id, ...x.dependencies].filter(Boolean);
  const packetIds = [x.handoff_id, ...(x.executions || []).map(e => e.emitted_handoff)].filter(Boolean);
  const recovery = "billy resume --task " + x.id;
  return `<div class="mem-body">${esc(x.outcome || x.criteria)}</div>
    <div class="mem-cond">${esc(t("verification"))} · ${esc(t(x.verification))} ${esc(x.evidence)}</div>
    <div class="mem-cond">${esc(t("feedback"))} · ${esc(t(x.feedback))}</div>
    ${x.route_reason ? `<div class="mem-cond">${esc(t("why"))} · ${esc(x.route_reason)}</div>` : ""}
    ${["deliverables","decisions","risks","remaining"].map(key => fields(key,x[key])).join("")}
    ${x.next_action ? `<div class="mem-body">→ ${esc(x.next_action)}</div>` : ""}
    ${prev.length ? `<div class="mem-cond">${esc(t("upstream"))} · ${prev.map(taskLink).join(" · ")}</div>` : ""}
    ${related.length ? `<div class="mem-cond">${esc(t("downstream"))} · ${related.map(o => taskLink(o.id)).join(" · ")}</div>` : ""}
    ${(x.executions || []).map(e => `<div class="prov-row">${esc(e.started_at)} → ${esc(e.ended_at || t(x.work_state))}
      ${e.start_sid && (e.start_host !== e.host || e.start_sid !== e.sid) ? renderSidPill(e.start_sid,e.start_host) : ""}
      ${renderHostBadge(e.host)}${renderSidPill(e.sid,e.host)}</div>`).join("")}
    ${x.budget_tokens ? `<div class="prov-row">${esc(t("kpi_budget"))} · ${x.estimated_tokens} / ${x.budget_tokens} tok</div>` : ""}
    <div class="filter-row">
      ${packetIds.map(id => `<button class="mini-btn" data-packet="${id}">${esc(t("tab_handoffs"))} #${id}</button>`).join("")}
      <button class="mini-btn" data-copy="${esc(recovery)}" title="${esc(recovery)}">⧉ ${esc(t("resume"))}</button>
      <button class="mini-btn" data-copy="${esc(x.id)}" title="${esc(x.id)}">⧉ ID</button>
    </div>`;
}
function fields(label, values){
  return values?.length ? `<div class="sec-lbl">${esc(t(label))}</div><ul class="ho-list">${values.map(v => `<li>${esc(v)}</li>`).join("")}</ul>` : "";
}
function pageList(items, row){
  const page = Math.min(PAGE[ACTIVE_TAB] || 0, Math.max(0,Math.ceil(items.length/pageSize)-1));
  const start = page*pageSize;
  const end = Math.min(start+pageSize,items.length);
  const controls = items.length > pageSize
    ? `<button class="mini-btn" data-page="${page-1}" ${page===0?"disabled":""}>←</button>
       <span class="prov">${start+1}–${end} / ${items.length}</span>
       <button class="mini-btn" data-page="${page+1}" ${end===items.length?"disabled":""}>→</button>`
    : `<span class="prov">${items.length}</span>`;
  return `<div class="filter-row">${controls}</div>` + items.slice(start,end).map(row).join("");
}
function rolePanel(role){
  if (ROLE_LIST){
    const items = ROLE_LIST === "working" ? STATE.roles.filter(r => effectiveSpotlights().some(s => s.role_id === r.id)) : STATE.roles;
    return pageList(items,r => `<div class="card">
      <button class="role-link" data-role-link="${esc(r.id)}"><strong>${esc(displayName(r))}</strong></button>
      ${roleStatus(r)}</div>`);
  }
  const recent = STATE.memories.filter(m => m.owner === role.id).sort((a,b) => b.updated_at.localeCompare(a.updated_at)).slice(0,3);
  const active = role.skills.find(s => (s.package || s.name) === SELECTED_SKILL_KEY);
  const abilities = role.abilities.map(a => `<button class="chip neutral clickable" data-search="${esc(a)}">${esc(a)}</button>`).join("");
  const skills = role.skills.map(s => `<button class="chip clickable" data-skill="${esc(s.package || s.name)}">${esc(s.name)}</button>`).join("");
  return `<div class="card">
    <div class="role-hdr">
      <div class="role-name"><span class="avatar-box" style="border-color:${esc(role.accent)}">
       <svg width="36" height="36" viewBox="0 0 36 36" style="shape-rendering:crispEdges">${renderPixelSprite(role,18,18,2,role.status === "dormant",false)}</svg>
      </span>${esc(displayName(role))}</div>
      ${!role.is_master && (live || STATE.demo) ? `<button class="badge clickable ${role.status}" data-toggle-role>${esc(t(role.status))}</button>` : ""}
    </div>
    ${roleStatus(role)}
    <div class="filter-row">
      <button class="mini-btn" data-role-tab="tasks">${esc(t("tasks"))} · ${STATE.tasks.filter(a=>a.role_id===role.id).length}</button>
      <button class="mini-btn" data-role-tab="sessions">${esc(t("session_tab"))} · ${role.session_count}</button>
      <button class="mini-btn" data-role-tab="handoffs">${esc(t("tab_handoffs"))} · ${role.handoffs_in+role.handoffs_out}</button>
    </div>
    <div class="chips">${role.agent_hosts.map(h=>renderHostBadge(h.id,h.label,h.color)).join("")}</div>
    <div class="mem-body">${esc(role.background || "—")}</div>
    ${role.personality ? `<div class="quote">${esc(role.personality)}</div>` : ""}
    <div class="bound-grid">
      <div class="bound do"><strong>${esc(t("do_lbl"))}</strong><br>${esc(role.scope_do || "—")}</div>
      <div class="bound dont"><strong>${esc(t("dont_lbl"))}</strong><br>${esc(role.scope_dont || "—")}</div>
    </div>
  </div>
  ${recent.length ? `<div class="card"><div class="sec-lbl">${esc(t("recent"))}</div>
    ${recent.map(m=>`<div class="mem-body"><button class="role-link" data-search="${esc(m.id)}">${esc(m.conclusion)}</button></div>
      <div class="mem-cond">${esc(m.conditions)} ${esc(m.updated_at)} ${taskLink(m.task_id)}</div>`).join("")}</div>` : ""}
  ${abilities || skills ? `<div class="card">
    ${abilities ? `<div class="sec-lbl">${esc(t("abilities"))}</div><div class="chips">${abilities}</div>` : ""}
    ${skills ? `<div class="sec-lbl">${esc(t("skills"))}</div><div class="chips">${skills}</div>` : ""}
    ${active ? `<div class="skill-detail">${esc(active.description)}<br>${esc(active.entry)}
     ${live ? `<button class="mini-btn warn" data-unbind="${esc(active.name)}">${esc(t("unbind"))}</button>` : ""}</div>` : ""}
  </div>` : ""}
  ${STATE.drafts.map(d=>`<details class="card" data-key="${esc(d.slug)}">
    <summary>${esc(t("draft"))} · ${esc(d.slug)}</summary>
    <pre>${esc(d.body)}</pre>
    ${live && d.revision ? `<button class="mini-btn" data-promote="${esc(d.slug)}" data-revision="${esc(d.revision)}">${esc(t("promote"))} → ${esc(displayName(role))}</button>` : ""}
  </details>`).join("")}`;
}
function taskPanel(){
  const list = STATE.tasks.filter(x => (!TASK_ID || x.id === TASK_ID) && (!TASK_ROLE || x.role_id === TASK_ROLE));
  return (TASK_ID || TASK_ROLE ? clearFilter() : "") + pageList(list,x => `
    <details class="card" data-key="${esc(x.id)}" ${TASK_ID?"open":""}>
      <summary><span class="badge ${x.status==="delivered"?"done":"pending"}">${esc(t(x.status))}</span> ${esc(x.title)}
        <div class="prov">${esc(x.role_name)} · ${esc(x.updated_at)} · ${esc(t(x.work_state))}</div></summary>
      ${taskDetail(x)}
    </details>`);
}
function clearFilter(){
  return `<div class="filter-row"><button class="mini-btn" data-clear>${esc(t("clear_filter"))}</button></div>`;
}
function sessionPanel(){
  const titles = new Map(STATE.tasks.map(x=>[x.id,x.title]));
  const list = STATE.sessions.filter(x => (!SESSION_ROLE || x.roles.includes(SESSION_ROLE)) &&
    matches([x.host,x.host_label,x.sid,x.created_at,x.last_seen,x.summary,...x.role_names,...x.deliverables,...x.task_ids.map(id=>titles.get(id))].join(" "),SESSION_QUERY));
  return (SESSION_ROLE ? clearFilter() : "") + searchField("sessions",SESSION_QUERY,"find_session") + pageList(list,x => `
    <div class="sess-row"><div class="sess-top">
      <div class="sess-meta">${renderHostBadge(x.host,x.host_label,x.host_color)}${renderSidPill(x.sid,x.host)}</div>
      ${x.memory_ids.length ? `<button class="mini-btn" data-filter-sid="${esc(x.sid)}" data-filter-host="${esc(x.host)}">${esc(t("tab_memory"))} →</button>` : ""}
    </div>
    <div class="sess-sum">${esc(x.task_ids.map(id=>titles.get(id)).join(" · ") || x.summary)}</div>
    <div class="sess-foot">${esc(x.role_names.join(" · "))} · ${esc(x.last_seen)}</div>
    ${x.host === "cli" ? `<span class="prov">${esc(t("incomplete"))}</span>` : ""}
    </div>`);
}
function searchField(key,value,label){
  return `<input type="search" id="${key}-q" class="search-input" value="${esc(value)}" aria-label="${esc(t(label))}" placeholder="${esc(t(label))}">`;
}
function memoryPanel(role){
  const items = visibleMemoriesFor(role.id);
  const flags = {all:"all",private:"priv",shared:"shared",public:"pub"};
  return `<div class="rbac-bar"><label>${esc(t("view_as"))}
    <select class="px-select" id="reader">${STATE.roles.map(r=>`<option value="${esc(r.id)}" ${r.id===role.id?"selected":""}>${esc(displayName(r))}</option>`).join("")}</select>
    </label><span title="${esc(t("exclusive_walled"))}">${renderPixelIconHtml("brain",2)} ${exclusiveIsolatedCount(role.id)}</span></div>
    ${MEM_SOURCE ? `<div class="filter-row">${renderHostBadge(MEM_SOURCE.host)}${renderSidPill(MEM_SOURCE.sid,MEM_SOURCE.host)}</div>${clearFilter()}` : ""}
    ${searchField("memory",MEM_QUERY,"search")}
    <div class="filter-row">${Object.entries(flags).map(([id,lbl]) => `
      <button class="px-btn ${MEM_FILTER===id?"active":""}" data-mf="${id}">${esc(t(lbl))}</button>`).join("")}</div>`
    + pageList(items,m => `<div class="mem-card">
       <div class="mem-top"><div class="mem-meta"><span class="imp">P${m.importance}</span>
         <span class="vis ${esc(m.visibility)}">${esc(t(flags[m.visibility]))}</span>
         <span class="prov">${esc(m.scope)} · ${esc(m.category)}</span></div>
         <button class="role-link" data-role-link="${esc(m.owner)}">${esc(m.owner_name)}</button></div>
       <div class="mem-body">${esc(m.conclusion)}</div>
       <div class="mem-cond">${esc(m.conditions)} ${taskLink(m.task_id)}</div>
       <div class="chips">${m.tags.map(tag=>`<button class="chip neutral clickable" data-search="${esc(tag)}">#${esc(tag)}</button>`).join("")}</div>
       ${source(m)}
       <details data-key="${esc(m.id)}"><summary>${esc(t("history"))} · ${m.adopted_count || 0} ${m.frozen ? esc(t("frozen")) : ""}</summary>
         <div class="prov">${esc(m.id)} · ${esc(m.updated_at)}</div>
         ${live ? `<button class="mini-btn" data-op="explain" data-id="${esc(m.id)}">${esc(t("history"))}</button><div class="mem-cond" data-history></div>` : ""}
         ${live && role.id===m.owner ? ["correct", m.frozen?"unfreeze":"freeze","consolidate","supersede","forget"].map(op=>
           `<button class="mini-btn ${op==="forget"?"warn":""}" data-op="${op}" data-id="${esc(m.id)}">${esc(t(op))}</button>`).join("") : ""}
       </details>
    </div>`) + (!items.length ? `<span class="kpi-sub">${esc(t("empty_mem"))}</span>` : "");
}
function source(x){
  return `<div class="prov-row">${renderHostBadge(x.source_host,x.source_host_label,x.source_host_color)}
    ${renderSidPill(x.source_sid,x.source_host)} <span class="prov">${esc((x.created_at||"").slice(0,16))}</span></div>`;
}
function jumpHandoff(id){
  HO_FILTER = "all"; HO_ROLE = ""; SELECTED_HANDOFF_ID = id;
  EXPANDED_HO_IDS.add(id);
  PAGE.handoffs = Math.max(0,Math.floor(STATE.handoffs.findIndex(h=>h.id===id)/pageSize));
  ACTIVE_TAB = "handoffs";
  renderAll();
  const card=byId("panel-body").querySelector(".highlight");
  if (card){ card.open=true; card.scrollIntoView({block:"nearest"}); }
}
function handoffPanel(){
  const items = STATE.handoffs.filter(h=>!HO_ROLE || [h.from_role,h.to_role].includes(HO_ROLE));
  const open = h=>["pending","accepted"].includes(h.status);
  const lists = {all:items,open:items.filter(open),done:items.filter(h=>!open(h))};
  return (HO_ROLE?clearFilter():"") + `<div class="filter-row">${["all","open","done"].map(k=>
    `<button class="px-btn ${HO_FILTER===k?"active":""}" data-hf="${k}">${esc(t(k==="all"?k:"ho_"+k))} (${lists[k].length})</button>`
  ).join("")}</div>` + pageList(lists[HO_FILTER],h=>`
    <details data-key="ho-${h.id}" class="ho-card ${SELECTED_HANDOFF_ID===h.id?"highlight":""}" ${open(h)||EXPANDED_HO_IDS.has(h.id)?"open":""}>
      <summary>#${h.id} · ${esc(h.from_name)} → ${esc(h.to_name)} <span class="badge ${esc(h.status)}">${esc(t(h.status))}</span>
      <div class="mem-body"><strong>${esc(h.task_title)}</strong></div></summary>
      <div class="mem-body">${esc(h.summary)}</div>
      ${["deliverables","decisions","risks"].map(key=>fields(key,h[key])).join("")}
      <div class="mem-cond">${esc(h.next_action)}</div>
      ${source(h)}
      <div class="filter-row">${STATE.tasks.filter(x=>x.handoff_id===h.id || x.executions?.some(e=>e.emitted_handoff===h.id)).map(x=>taskLink(x.id)).join(" · ")}</div>
      ${h.in_use ? `<div class="mem-cond">${esc(t("handoff_in_use"))}</div>` : ""}
      ${(live||STATE.demo) && open(h) && !h.in_use ? `<div class="ho-actions">
        <button class="mini-btn ok" data-hid="${h.id}" data-status="done">✓ ${esc(t("mark_done"))}</button>
        <button class="mini-btn warn" data-hid="${h.id}" data-status="cancelled">✕ ${esc(t("mark_cancel"))}</button></div>` : ""}
    </details>`) + `<div class="card"><div class="sec-lbl">${esc(t("feed_hdr"))}</div>${STATE.events.slice(0,14).map(e=>
      `<div class="feed-item"><button class="role-link" data-role-link="${esc(e.role_id)}">${esc(e.role_name)}</button>
        <span>${esc(e.kind)} · ${esc(e.created_at.slice(11,19))}</span></div>`).join("")}</div>`;
}
function showMemoryEditor(btn,role,m,op){
  const panel=btn.closest("details");
  panel.querySelector("form")?.remove();
  const form=document.createElement("form");
  const needsOther=op!=="correct";
  const needsText=op!=="supersede";
  form.innerHTML=`
    ${needsOther?`<label class="mem-cond">${esc(t("select_other"))}
      <input type="search" name="filter" placeholder="${esc(t("search"))}" class="search-input">
      <select name="other" class="px-select" required></select></label>`:""}
    ${needsText?`<textarea name="conclusion" rows="3" required class="search-input" aria-label="${esc(t("edit"))}">${esc(m.conclusion)}</textarea>`:""}
    <button class="mini-btn ok" type="submit">${esc(t(op))}</button>
    <button class="mini-btn" type="button" data-dismiss>${esc(t("mark_cancel"))}</button>`;
  panel.appendChild(form);
  const {filter,other,conclusion}=form.elements;
  if (needsOther){
    function update(){
      const rows=STATE.memories.filter(o=>o.id!==m.id && o.owner===role.id && !o.frozen &&
          matches(o.id+" "+o.conclusion,filter.value)).slice(0,30);
      other.innerHTML=`<option value="">${esc(t("select_other"))}</option>`+rows.map(o=>
        `<option value="${esc(o.id)}">${esc(o.conclusion.slice(0,120))}</option>`).join("");
    }
    filter.oninput=update;
    update();
  }
  form.onclick=ev=>{
    ev.stopPropagation();
    if (ev.target.hasAttribute("data-dismiss")) form.remove();
  };
  form.onsubmit=async ev=>{
    ev.preventDefault();
    const target=STATE.memories.find(o=>o.id===other?.value);
    if (needsOther && !target) return;
    if (needsText && !conclusion.value.trim()) return;
    if (!confirm([t(op),m.conclusion,target?.conclusion,conclusion?.value].filter(Boolean).join("\n"))) return;
    try {
      const out=await change("/api/memory",{op,id:m.id,reader:role.id,other:target?.id,conclusion:conclusion?.value});
      form.remove();
      MEM_QUERY=out.new_id || out.id || "";
      MEM_SOURCE=null;
      MEM_FILTER="all";
      PAGE.memory=0;
      await refreshLiveState(true);
    } catch (e){ showToast(e.message); }
  };
  (filter||conclusion).focus();
}
async function manage(btn,role){
  try {
    if (btn.hasAttribute("data-promote")){
      if (!confirm(t("promote")+" · "+btn.dataset.promote+" → "+displayName(role)+"?")) return;
      await change("/api/skill",{op:"promote",slug:btn.dataset.promote,role:role.id,revision:btn.dataset.revision});
    } else if (btn.hasAttribute("data-unbind")){
      if (!confirm(t("unbind")+" · "+btn.dataset.unbind+"?")) return;
      await change("/api/skill",{op:"unbind",name:btn.dataset.unbind,role:role.id});
    } else {
      const op = btn.dataset.op, id = btn.dataset.id;
      const m = STATE.memories.find(o=>o.id===id);
      if (!m || !canRead(m,role.id)) return;
      const data = {op,id,reader:role.id};
      if (op==="explain"){
        const res = await change("/api/memory",data);
        btn.nextElementSibling.innerHTML = esc(res.reason) + " · " + esc(res.supersedes.join(" · ")) +
          res.history.map(e=>`<div>${esc(e.kind)} · ${esc(e.created_at)} · ${esc(e.verification)} · ${esc(e.feedback)}
            ${taskLink(e.task_id)} ${renderSidPill(e.sid,e.host)}</div>`).join("");
        return;
      }
      if (["correct","consolidate","supersede"].includes(op)){
        return showMemoryEditor(btn,role,m,op);
      }
      if (!confirm([t(op),m.conclusion].join("\n"))) return;
      await change("/api/memory",data);
      MEM_QUERY = "";
    }
    await refreshLiveState(true);
  } catch (e){ showToast(e.message); }
}
function renderInspector(){
  document.querySelectorAll(".tab").forEach(el => {
    el.classList.toggle("active",el.dataset.tab===ACTIVE_TAB);
    el.setAttribute("aria-pressed",el.dataset.tab===ACTIVE_TAB);
  });
  const body = byId("panel-body");
  const role = STATE.roles.find(r=>r.id===SELECTED_ROLE) || STATE.roles[0];
  if (!role){ body.innerHTML=""; return; }
  const key = JSON.stringify([ACTIVE_TAB,ROLE_LIST,SELECTED_ROLE,PAGE[ACTIVE_TAB],TASK_ID,HO_FILTER,HO_ROLE,SESSION_ROLE,MEM_SOURCE]);
  const same = key === panelKey;
  const scroll = same ? body.scrollTop : 0;
  const states = new Map([...body.querySelectorAll("details[data-key]")].map(el=>[el.dataset.key,el.open]));
  const editor=body.querySelector("details form");
  const editing=editor?.parentElement.dataset.key;
  const methods = {persona:rolePanel,tasks:taskPanel,sessions:sessionPanel,memory:memoryPanel,handoffs:handoffPanel};
  body.innerHTML = methods[ACTIVE_TAB](role);
  if (same) body.querySelectorAll("details[data-key]").forEach(el=>{
    if (states.has(el.dataset.key)) el.open=states.get(el.dataset.key);
    if (editing && el.dataset.key===editing) el.appendChild(editor);
  });
  panelKey=key;
  body.scrollTop=scroll;
  const reader = byId("reader");
  if (reader) reader.onchange=()=>{ SELECTED_ROLE=reader.value; PAGE.memory=0; renderAll(); };
  const q = byId(ACTIVE_TAB+"-q");
  if (q) {
    q.oninput = ev => {
      if (ev.isComposing) return;
      const start=q.selectionStart, end=q.selectionEnd;
      if (ACTIVE_TAB==="sessions") SESSION_QUERY=q.value;
      else MEM_QUERY=q.value;
      PAGE[ACTIVE_TAB]=0;
      renderInspector();
      const input=byId(q.id);
      input.focus({preventScroll:true});
      input.setSelectionRange(start,end);
      body.scrollTop=0;
    };
  }
  body.onclick=ev=>{
    const btn=ev.target.closest("button");
    if (!btn) return;
    const d=btn.dataset;
    if (d.openSid) return openSessionModal(d.openSid,d.openHost);
    if (d.copy) return copyText(d.copy);
    if (d.roleLink) return selectRole(d.roleLink);
    if (d.packet) return jumpHandoff(Number(d.packet));
    if (d.status) return updateHandoffStatus([Number(d.hid)],d.status);
    if ("toggleRole" in d) return toggleRoleStatus(role);
    if (d.op || d.promote || d.unbind) return manage(btn,role);
    if (d.task) { TASK_ID=d.task; TASK_ROLE=""; return showList("tasks"); }
    if (d.roleTab){
      if (d.roleTab==="tasks") { TASK_ROLE=role.id; TASK_ID=""; }
      if (d.roleTab==="sessions") { SESSION_ROLE=role.id; SESSION_QUERY=""; }
      if (d.roleTab==="handoffs") { HO_ROLE=role.id; HO_FILTER="all"; }
      return showList(d.roleTab);
    }
    if (d.search || d.filterSid) {
      MEM_QUERY=d.search || "";
      MEM_SOURCE=d.filterSid ? {sid:d.filterSid,host:d.filterHost} : null;
      MEM_FILTER="all";
      return showList("memory");
    }
    if ("clear" in d){
      TASK_ROLE=""; TASK_ID=""; SESSION_ROLE=""; HO_ROLE=""; MEM_SOURCE=null;
      PAGE[ACTIVE_TAB]=0;
    }
    if (d.mf){ MEM_FILTER=d.mf; PAGE.memory=0; }
    if (d.hf){ HO_FILTER=d.hf; PAGE.handoffs=0; }
    if (d.skill) SELECTED_SKILL_KEY=SELECTED_SKILL_KEY===d.skill?"":d.skill;
    if (d.page) PAGE[ACTIVE_TAB]=Number(d.page);
    renderInspector();
  };
}
"""
