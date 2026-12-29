"""Session navigator shared by snapshots and local live views."""

MODAL = r"""
let modalRequest = 0;
let modalReturn = null;
let modalPage = 0;

function closeSessionModal(){
  ++modalRequest;
  byId("sess-modal").classList.remove("open");
  MODAL_DATA = null;
  modalReturn?.focus({preventScroll:true});
  modalReturn = null;
  if (pendingRefresh) refreshPanel();
}
function buildLocalSessionDetail(sid, host){
  const found = STATE.sessions.find(s=>s.sid===sid && s.host===host);
  const same = x=>x.source_sid===sid && x.source_host===host;
  const linked = new Set(found?.memory_ids);
  const records = STATE.memories.filter(m=>same(m) || linked.has(m.id));
  const visible = records.filter(m=>canRead(m,SELECTED_ROLE));
  const children = STATE.sessions.filter(s=>s.host===host && s.parent_sid===sid);
  return {
    turns:[],actions:[],growth:[],...found,sid,host,
    memories:visible,isolated_memories:records.length-visible.length,
    handoffs:STATE.handoffs.filter(same),subagents:children.map(s=>({id:s.sid,label:s.role_names.join(" · ")||s.sid})),
    transcript:{status:"unavailable",messages:[]}
  };
}
function fold(text){
  const str=String(text||"");
  return str.length>440 || str.split("\n").length>8
    ? `<details><summary>${esc(str.slice(0,88))}…</summary><pre>${esc(str)}</pre></details>`
    : `<div class="chat-text">${esc(str)}</div>`;
}
function modalContent(){
  const d=MODAL_DATA, tr=d.transcript;
  const connected = d.host && d.host!=="cli" && d.sid;
  const availability = tr.status==="available" ? "available" : connected ? "unavailable" : "incomplete";
  const notes = [`<div class="modal-note">${esc(t(availability))} · ${esc(d.last_activity_at || d.last_seen || d.created_at)}
    ${!live ? " · "+esc(t("offline")) : ""}</div>`];
  const record = STATE.sessions.find(s=>s.sid===d.sid && s.host===d.host);
  if (record) record.task_ids.forEach(id=>notes.push(`<div class="card">${taskLink(id)}</div>`));
  d.turns.forEach(a=>notes.push(`<div class="card"><strong>${esc(a.topic || a.turn)}</strong>${fold(a.outcome)}</div>`));
  if (!(record?.task_ids.length || d.turns.length+d.actions.length+d.growth.length+d.memories.length+d.handoffs.length)) {
    notes.push(`<div class="modal-note">${esc(t("empty_records"))}</div>`);
  }
  const conversations = tr.messages.map(m=>`<div class="chat-msg ${m.role==="user"?"user":"assistant"}">
    <div class="chat-meta"><span class="chat-role">${esc(m.role)}</span>${esc(m.ts)}</div>
    ${(m.tools||[]).map(tool=>`<div class="tool-item"><div class="tool-name">${esc(tool.name)}</div>${fold(tool.detail)}${fold(tool.body)}</div>`).join("")}
    ${fold(m.text)}${m.clipped?`<div class="prov">${esc(t("clipped"))}</div>`:""}</div>`);
  const execution = d.actions.map(a=>`<div class="card"><button class="role-link" data-role-link="${esc(a.role_id)}">${esc(a.role_name)}</button>
    <span class="prov">${esc(a.turn)}</span>${fold(a.action)}${fold(a.result)}</div>`);
  d.growth.forEach(g=>execution.push(`<div class="card">${esc(g.role_name)} · ${esc(g.kind)}</div>`));
  const memories=d.memories.map(m=>`<div class="mem-card"><span class="prov">${esc(m.owner_name)} · ${esc(m.category)}</span>
      ${fold(m.conclusion)}${fold(m.conditions)}${source(m)}</div>`);
  const packets=d.handoffs.map(h=>`<div class="ho-card">
    <button class="role-link" data-packet="${h.id}">#${h.id} · ${esc(h.from_name)} → ${esc(h.to_name)}</button>
    <strong>${esc(h.task_title)}</strong>${fold(h.summary)}${fields("decisions",h.decisions)}${source(h)}</div>`);
  return {overview:notes,tab_transcript:conversations,execution,tab_memory:memories,tab_handoffs:packets};
}
function renderSessionModal(){
  if (!MODAL_DATA) return;
  const d=MODAL_DATA;
  const tabs=modalContent();
  byId("modal-title").innerHTML=renderHostBadge(d.host,d.host_label,d.host_color)+`<span class="modal-sid">${esc(d.sid)}</span>`;
  byId("modal-copy-btn").disabled=false;
  byId("modal-copy-btn").onclick=()=>copyText(d.sid);
  const tabsEl=byId("modal-tabs");
  tabsEl.innerHTML=Object.keys(tabs).map(key=>`
    <button class="modal-tab ${MODAL_TAB===key?"active":""}" data-mtab="${key}">${esc(t(key))}
    ${key==="overview"?"":`<span class="tab-cnt">${tabs[key].length}</span>`}</button>`).join("");
  tabsEl.onclick=ev=>{
    const btn=ev.target.closest("[data-mtab]");
    if (!btn) return;
    MODAL_TAB=btn.dataset.mtab;
    modalPage=0;
    byId("modal-search").value="";
    renderSessionModal();
    tabsEl.querySelector(".active").focus();
  };
  const subs=byId("modal-subagents");
  const parent=d.active_subagent ? d.parent_sid : d.sid;
  subs.style.display=d.parent_sid || d.subagents.length ? "flex" : "none";
  subs.innerHTML=(d.parent_sid ? `<button class="sub-pill main" data-parent="${esc(d.parent_sid)}">← ${esc(t("main_sess"))}</button>` : "")
    + d.subagents.map(s=>`<button class="sub-pill ${s.id===d.active_subagent?"active":""}" data-child="${esc(s.id)}" title="${esc(s.id)}">${esc(s.label||s.id)}</button>`).join("");
  subs.onclick=ev=>{
    const btn=ev.target.closest("button");
    if (!btn) return;
    if (btn.dataset.parent) openSessionModal(btn.dataset.parent,d.host,null,true);
    else openSessionModal(parent,d.host,btn.dataset.child,true);
  };
  const search=byId("modal-search");
  const body=byId("modal-body");
  search.placeholder=t("search");
  search.setAttribute("aria-label",t("search"));
  function filter(){
    const query=search.value;
    const rows=tabs[MODAL_TAB].filter(html=>!query || matches(html.replace(/<[^>]+>/g," "),query));
    const offset=modalPage*pageSize;
    const tr=d.transcript;
    const notice = MODAL_TAB==="tab_transcript" && tr.status!=="available"
      ? t(d.host==="cli"?"incomplete":"unavailable")
      : MODAL_TAB==="tab_transcript" && tr.truncated ? tr.messages.length+" / "+tr.total_messages
      : MODAL_TAB==="tab_memory" && d.isolated_memories ? d.isolated_memories+" "+t("exclusive_walled") : "";
    const pager=rows.length>pageSize ? `<div class="filter-row">
      <button class="mini-btn" data-mpage="-1" ${offset?"":"disabled"}>←</button>
      <span class="prov">${offset+1}–${Math.min(offset+pageSize,rows.length)} / ${rows.length}</span>
      <button class="mini-btn" data-mpage="1" ${offset+pageSize>=rows.length?"disabled":""}>→</button></div>` : "";
    body.innerHTML=pager+(notice?`<div class="modal-note">${esc(notice)}</div>`:"")+
      (rows.slice(offset,offset+pageSize).join("") || (notice?"":`<div class="modal-note">${esc(t("empty_records"))}</div>`));
    body.scrollTop=0;
  }
  search.oninput=()=>{ modalPage=0; filter(); };
  body.onclick=ev=>{
    const btn=ev.target.closest("button");
    if (!btn) return;
    const k=btn.dataset;
    if (k.mpage){ modalPage+=Number(k.mpage); filter(); return; }
    if (k.copy) return copyText(k.copy);
    if (k.openSid) return openSessionModal(k.openSid,k.openHost);
    closeSessionModal();
    if (k.roleLink) selectRole(k.roleLink);
    if (k.packet) jumpHandoff(Number(k.packet));
    if (k.task){ TASK_ID=k.task; TASK_ROLE=""; showList("tasks"); }
  };
  filter();
}
async function openSessionModal(sid,host,child=null,keepTab=false){
  if (!sid || !host) return;
  const ticket=++modalRequest;
  const active=child||sid;
  const dialog=byId("sess-modal");
  if (!dialog.classList.contains("open")) modalReturn=document.activeElement;
  if (!keepTab) MODAL_TAB="overview";
  modalPage=0;
  MODAL_DATA=null;
  byId("modal-title").textContent=active;
  byId("modal-copy-btn").disabled=true;
  byId("modal-tabs").innerHTML="";
  byId("modal-search").value="";
  byId("modal-body").textContent=t("loading");
  if (!keepTab) byId("modal-subagents").style.display="none";
  dialog.classList.add("open");
  byId("modal-close-btn").focus();
  let data;
  if (live){
    try {
      const query=new URLSearchParams({sid,host,reader:SELECTED_ROLE,project_id:STATE.project.id,max_messages:"1000"});
      if (child) query.set("subagent",child);
      const res=await fetch(API_BASE+"/api/session?"+query,{cache:"no-store"});
      if (!res.ok) throw Error();
      data=await res.json();
      if (data.sid!==active || data.host!==host || data.project_id!==STATE.project.id) throw Error();
    } catch (_){ data=null; }
  }
  if (ticket!==modalRequest) return;
  MODAL_DATA=data || buildLocalSessionDetail(active,host);
  if (child && !data) MODAL_DATA.parent_sid=sid;
  renderSessionModal();
}
"""
