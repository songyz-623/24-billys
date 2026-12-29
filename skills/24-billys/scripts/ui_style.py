"""Pixel-Noir stage and inspector styles."""

CSS = r"""
:root{
  --void:#070911;
  --panel:#0e1322;
  --panel-hi:#151c32;
  --inset:#090c17;
  --border:#283352;
  --border-light:#445582;
  --gold:#f5c451;
  --gold-dim:#8b6a1e;
  --cyan:#38e8ff;
  --emerald:#36f199;
  --rose:#ff5c7c;
  --violet:#b78bfa;
  --text:#f0f4ff;
  --muted:#8f9db8;
  --dim:#596682;
  --px-font:ui-monospace,"SF Mono",Menlo,Monaco,Consolas,"Courier New",monospace;
  --sans:system-ui,-apple-system,"PingFang SC","Microsoft YaHei","Noto Sans JP","Noto Sans KR",sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0;border-radius:0!important;}
html,body{
  height:100%;
  background:var(--void);
  color:var(--text);
  font-family:var(--sans);
  image-rendering:pixelated;
}
body{
  display:flex;flex-direction:column;overflow-x:hidden;
  background-image:
    linear-gradient(rgba(56,232,255,.024) 1px,transparent 1px),
    linear-gradient(90deg,rgba(56,232,255,.024) 1px,transparent 1px);
  background-size:16px 16px;
}

.topbar{
  height:54px;padding:0 18px;display:flex;align-items:center;justify-content:space-between;gap:12px;
  background:#0a0e1b;border-bottom:2px solid var(--border);box-shadow:0 4px 0 #000;position:sticky;top:0;z-index:20;
}
.brand{display:flex;align-items:center;gap:10px;min-width:0;}
.brand-sq{
  width:13px;height:13px;background:var(--gold);border:2px solid #fff3c4;
  box-shadow:2px 2px 0 #000;flex-shrink:0;
}
.brand h1{
  font-family:var(--px-font);font-size:15px;font-weight:800;letter-spacing:.08em;white-space:nowrap;
  text-shadow:2px 2px 0 #000;
}
.px-tag{
  display:inline-flex;align-items:center;gap:6px;padding:3px 9px;
  font-family:var(--px-font);font-size:11px;font-weight:700;letter-spacing:.04em;
  background:var(--panel-hi);border:2px solid var(--border);color:var(--muted);
  box-shadow:2px 2px 0 #000;white-space:nowrap;
}
.px-tag.live{border-color:var(--emerald);color:var(--emerald);background:#0b1f1a;}
.px-tag.demo{border-color:var(--gold);color:#ffe484;background:#221a09;}
.blink-sq{width:7px;height:7px;background:currentColor;animation:step-blink 1s steps(2,end) infinite;}
@keyframes step-blink{0%{opacity:1;}100%{opacity:0.2;}}

.top-actions{display:flex;align-items:center;gap:8px;}
.px-btn,.px-select{
  cursor:pointer;font-family:var(--px-font);font-size:11.5px;font-weight:700;letter-spacing:.04em;
  padding:5px 11px;background:var(--panel-hi);color:var(--text);
  border:2px solid var(--border-light);box-shadow:3px 3px 0 #000;outline:none;
  text-decoration:none;display:inline-flex;align-items:center;gap:5px;
}
.px-btn:hover,.px-select:hover{border-color:var(--cyan);color:#fff;}
.px-btn:active{transform:translate(2px,2px);box-shadow:1px 1px 0 #000;}
.px-btn.gold{background:#291f0a;border-color:var(--gold);color:#ffe484;}
.px-btn.gold:hover{background:#3a2b0d;}
.px-btn.active{background:#0e2536;border-color:var(--cyan);color:var(--cyan);}
.px-select option{background:#0e1322;color:#f0f4ff;}

/* Clean Minimal KPI Strip — Title + Value only, zero micro-copy noise */
.kpis{
  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;padding:12px 18px 0;
}
.kpi{
  background:var(--panel);border:2px solid var(--border);box-shadow:4px 4px 0 #000;
  padding:10px 14px;display:flex;flex-direction:column;justify-content:center;gap:6px;position:relative;
}
.kpi.clickable{cursor:pointer;transition:border-color .12s,transform .12s;}
.kpi.clickable:hover{border-color:var(--cyan);background:#12192d;}
.kpi.clickable:active{transform:translate(2px,2px);box-shadow:2px 2px 0 #000;}
.kpi::before{
  content:"";position:absolute;top:0;left:0;right:0;height:2px;background:rgba(255,255,255,.06);
}
.kpi-label{
  font-family:var(--px-font);font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;
  color:var(--muted);font-weight:700;
}
.kpi-row{display:flex;align-items:baseline;justify-content:space-between;gap:8px;}
.kpi-val{
  font-family:var(--px-font);font-size:22px;font-weight:800;letter-spacing:.02em;
  text-shadow:2px 2px 0 #000;color:var(--text);white-space:nowrap;flex-shrink:0;
}
.kpi-val.gold{color:var(--gold);}
.kpi-val.cyan{color:var(--cyan);}
.kpi-val.emerald{color:var(--emerald);}
.kpi-sub{font-size:11.5px;color:var(--muted);font-family:var(--px-font);white-space:nowrap;}
.px-bar{
  height:8px;background:#070a13;border:2px solid var(--border);display:flex;padding:1px;
}
.px-bar-fill{height:100%;background:repeating-linear-gradient(90deg,var(--gold) 0 6px,#c99420 6px 8px);}

/* Main Stage + Inspector */
.main{
  flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1.38fr) minmax(355px,0.88fr);
  gap:14px;padding:12px 18px 16px;
}
.stage-card,.inspector{
  background:var(--panel);border:2px solid var(--border);box-shadow:5px 5px 0 #000;
  display:flex;flex-direction:column;min-height:515px;overflow:hidden;
}
.stage-head{
  padding:9px 14px;border-bottom:2px solid var(--border);background:#0b101d;
  display:flex;align-items:center;justify-content:space-between;gap:10px;
}
.stage-head-right{display:flex;align-items:center;gap:8px;}
.stage-title{
  font-family:var(--px-font);font-size:12px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;
  color:var(--gold);text-shadow:2px 2px 0 #000;
}
.stage-wrap{
  position:relative;flex:1;min-height:365px;display:flex;align-items:center;justify-content:center;
  overflow:hidden;background:#06080f;
}
.stage-tip{
  position:absolute;pointer-events:none;z-index:15;max-width:290px;
  background:#090d1a;border:2px solid var(--gold);box-shadow:3px 3px 0 #000;
  padding:6px 9px;font-family:var(--px-font);font-size:11px;line-height:1.45;color:var(--text);
}
.stage-tip .tip-sub{color:var(--muted);font-family:var(--sans);font-size:11px;margin-top:2px;}
svg#arena{width:100%;height:100%;max-height:480px;display:block;user-select:none;shape-rendering:crispEdges;}
.node-group{cursor:pointer;}
.node-group:hover .plate{stroke:#ffffff;}
.ho-beam-group{cursor:pointer;}
.ho-beam-hit{fill:none;stroke:transparent;stroke-width:16;pointer-events:stroke;}
.ho-beam-group:hover .ho-beam-line{opacity:1!important;stroke-width:3.5!important;}

/* Tasteful Retro 8-Bit / 16-Bit Animations */
.hero-bob{animation:hero-bob 0.9s steps(2,end) infinite;}
@keyframes hero-bob{0%{transform:translateY(0);}100%{transform:translateY(-4px);}}
.idle-bob{animation:idle-bob 2.2s steps(2,end) infinite;}
@keyframes idle-bob{0%{transform:translateY(0);}100%{transform:translateY(-2px);}}
.frame-a{animation:swap-a 1.8s steps(1,end) infinite;}
.frame-b{animation:swap-b 1.8s steps(1,end) infinite;}
@keyframes swap-a{0%,72%{opacity:1;}73%,100%{opacity:0;}}
@keyframes swap-b{0%,72%{opacity:0;}73%,100%{opacity:1;}}
.cursor-bob{animation:cur-bob 0.72s steps(2,end) infinite;}
@keyframes cur-bob{0%{transform:translateY(0);}100%{transform:translateY(-5px);}}
.lamp-pulse{animation:lamp-flicker 2.6s steps(3,end) infinite;}
@keyframes lamp-flicker{0%,100%{opacity:1;}50%{opacity:.86;}}
.ring-pulse{animation:ring-pop 1.6s steps(2,end) infinite;}
@keyframes ring-pop{0%{opacity:.95;}100%{opacity:.62;}}
.zzz-1{animation:zzz-rise 2.2s steps(4,end) infinite;}
.zzz-2{animation:zzz-rise 2.2s steps(4,end) 1.1s infinite;}
@keyframes zzz-rise{0%{transform:translate(0,0);opacity:.9;}100%{transform:translate(8px,-14px);opacity:.15;}}
.dust-fall{animation:dust 3.4s steps(7,end) infinite;}
@keyframes dust{0%{transform:translate(0,0);opacity:.75;}100%{transform:translate(4px,34px);opacity:.1;}}
.spark-twinkle{animation:spark 0.7s steps(2,end) infinite;}
@keyframes spark{0%{opacity:1;}100%{opacity:0.2;}}
.beam-march{stroke-dasharray:8 6;animation:march .85s steps(4,end) infinite;}
@keyframes march{to{stroke-dashoffset:-28;}}
.spot-enter{animation:enter-drop 0.28s steps(3,end) 1;}
@keyframes enter-drop{0%{transform:translateY(-10px);opacity:.6;}100%{transform:translateY(0);opacity:1;}}

.ticker{
  padding:10px 14px;border-top:2px solid var(--border);background:#070a14;
  display:flex;align-items:center;gap:10px;font-size:12.5px;min-height:42px;
}
.ticker-badge{
  padding:2px 8px;font-family:var(--px-font);font-size:11px;font-weight:800;
  background:#291f0a;color:#ffe484;border:2px solid var(--gold);white-space:nowrap;cursor:pointer;
}
.ticker-badge:hover{background:#3a2b0d;border-color:#fff;}
.ticker-text{color:#e6edff;line-height:1.4;flex:1;}

.replay-bar,.roster-bar{
  padding:8px 14px;border-top:2px solid var(--border);background:#0b101d;
  display:flex;align-items:center;gap:6px;flex-wrap:wrap;
}
.roster-bar{background:#080c17;padding:6px 14px;}
.roster-lbl{font-family:var(--px-font);font-size:10px;font-weight:800;color:var(--dim);letter-spacing:.06em;margin-right:2px;}
.step-pill{
  cursor:pointer;padding:4px 9px;font-family:var(--px-font);font-size:11px;font-weight:700;
  border:2px solid var(--border);background:var(--panel);color:var(--muted);box-shadow:2px 2px 0 #000;
}
.step-pill:hover{color:var(--text);border-color:var(--border-light);}
.step-pill.active{background:#2c210a;border-color:var(--gold);color:#ffe484;}

/* Inspector Tabs & Cards */
.tabs{display:flex;border-bottom:2px solid var(--border);background:#0b101d;padding:0 12px;gap:6px;}
.tab{
  cursor:pointer;padding:10px 12px;font-family:var(--px-font);font-size:12px;font-weight:700;
  color:var(--muted);border-bottom:3px solid transparent;display:flex;align-items:center;gap:6px;
}
.tab:hover{color:var(--text);}
.tab.active{color:var(--gold);border-bottom-color:var(--gold);}
.tab-cnt{
  font-family:var(--px-font);font-size:10px;padding:1px 5px;background:#192238;
  border:1px solid var(--border);color:var(--muted);
}
.tab.active .tab-cnt{border-color:var(--gold-dim);color:#ffe484;background:#291f0a;}

.panel-body{flex:1;overflow-y:auto;padding:13px 14px;display:flex;flex-direction:column;gap:11px;}
.card{
  background:var(--inset);border:2px solid var(--border);box-shadow:3px 3px 0 #000;padding:11px 12px;
}
.role-hdr{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:10px;}
.role-name{display:flex;align-items:center;gap:10px;font-size:16px;font-weight:800;}
.avatar-box{
  width:42px;height:42px;background:#0c1120;border:2px solid var(--border-light);
  box-shadow:2px 2px 0 #000;display:flex;align-items:center;justify-content:center;flex-shrink:0;
}
.badge{
  font-size:10px;font-family:var(--px-font);padding:2px 7px;font-weight:800;text-transform:uppercase;
  border:2px solid var(--border);
}
.badge.active{background:#0b261c;color:var(--emerald);border-color:var(--emerald);}
.badge.dormant{background:#181e2e;color:#94a3b8;border-color:#475569;}
.badge.pending{background:#291f0a;color:var(--gold);border-color:var(--gold);}
.badge.accepted{background:#0c2233;color:var(--cyan);border-color:var(--cyan);}
.badge.done{background:#0b261c;color:var(--emerald);border-color:var(--emerald);}
.badge.cancelled{background:#181e2e;color:#8f9db8;border-color:#475569;}
.badge.clickable{cursor:pointer;}
.badge.clickable:hover{filter:brightness(1.2);box-shadow:2px 2px 0 #000;}

.quote{
  font-size:12.5px;color:#d6e0f5;border-left:3px solid var(--gold);
  padding:5px 0 5px 10px;line-height:1.5;margin:6px 0;background:rgba(245,196,81,.04);
}
.sec-lbl{
  font-family:var(--px-font);font-size:10px;text-transform:uppercase;letter-spacing:.08em;
  color:var(--dim);font-weight:800;margin-bottom:5px;
}
.bound-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px;}
.bound{padding:8px 9px;font-size:12px;line-height:1.45;border:2px solid;}
.bound.do{background:#091f18;border-color:#1f6f52;color:#c9fae2;}
.bound.dont{background:#240d15;border-color:#7c243a;color:#ffd4de;}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px;}
.chip{
  font-family:var(--px-font);font-size:10.5px;padding:2px 7px;background:#0d2136;
  border:1px solid #2b648f;color:#a5e9ff;
}
.chip.neutral{background:#131a2e;border-color:var(--border);color:#cfd9f0;}
.chip.clickable{cursor:pointer;}
.chip.clickable:hover{border-color:var(--cyan);color:#fff;}
.chip.selected{border-color:var(--gold);color:#ffe484;background:#291f0a;}

.host-badge{
  display:inline-flex;align-items:center;gap:4px;padding:1px 6px;
  font-family:var(--px-font);font-size:10px;font-weight:800;letter-spacing:.03em;
  background:#0a1020;border:1px solid var(--border-light);color:var(--cyan);white-space:nowrap;
}
.host-dot{width:6px;height:6px;display:inline-block;flex-shrink:0;}
.sid-wrap{display:inline-flex;align-items:center;gap:2px;}
.sid-pill{
  cursor:pointer;display:inline-flex;align-items:center;gap:4px;padding:1px 6px;
  font-family:var(--px-font);font-size:10px;background:#090f1d;
  border:1px solid var(--border);color:#a7b8d8;max-width:175px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
.sid-pill:hover{border-color:var(--gold);color:#ffe484;background:#1a150a;}
.sid-copy{
  cursor:pointer;display:inline-flex;align-items:center;justify-content:center;
  padding:1px 4px;font-family:var(--px-font);font-size:10px;background:#090f1d;
  border:1px solid var(--border);color:var(--dim);
}
.sid-copy:hover{border-color:var(--cyan);color:var(--cyan);}
.sess-row{
  cursor:pointer;background:#070b15;border:1px solid var(--border);padding:7px 9px;
  display:flex;flex-direction:column;gap:4px;
}
.sess-row:hover{border-color:var(--gold);background:#0c1120;}

/* Session Detail Modal */
.modal-backdrop{
  position:fixed;inset:0;z-index:80;background:rgba(4,6,12,.82);
  display:none;align-items:center;justify-content:center;padding:18px;
}
.modal-backdrop.open{display:flex;}
.modal-box{
  width:min(760px,100%);max-height:84vh;background:var(--panel);
  border:2px solid var(--gold);box-shadow:8px 8px 0 #000;
  display:flex;flex-direction:column;overflow:hidden;
}
.modal-head{
  padding:10px 14px;background:#0a0f1d;border-bottom:2px solid var(--border);
  display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
}
.modal-title{display:flex;align-items:center;gap:8px;min-width:0;flex-wrap:wrap;}
.modal-sid{font-family:var(--px-font);font-size:11.5px;color:#e2e8f0;word-break:break-all;}
.modal-tabs{display:flex;gap:6px;padding:0 14px;background:#0b101d;border-bottom:2px solid var(--border);}
.modal-tab{
  cursor:pointer;padding:8px 10px;font-family:var(--px-font);font-size:11.5px;font-weight:700;
  color:var(--muted);border-bottom:3px solid transparent;display:flex;align-items:center;gap:6px;
}
.modal-tab:hover{color:var(--text);}
.modal-tab.active{color:var(--gold);border-bottom-color:var(--gold);}
.modal-body{flex:1;overflow-y:auto;padding:13px 14px;display:flex;flex-direction:column;gap:10px;}
.chat-msg{
  background:#070b15;border:2px solid var(--border);padding:9px 11px;
  display:flex;flex-direction:column;gap:5px;
}
.chat-msg.user{border-left:4px solid var(--gold);background:#12100a;}
.chat-msg.assistant{border-left:4px solid var(--cyan);background:#08101c;}
.chat-msg.step{border-left:3px solid var(--violet);background:#090b16;padding:7px 10px;}
.chat-meta{display:flex;align-items:center;justify-content:space-between;font-family:var(--px-font);font-size:10px;color:var(--muted);}
.chat-role{font-weight:800;text-transform:uppercase;}
.chat-msg.user .chat-role{color:var(--gold);}
.chat-msg.assistant .chat-role{color:var(--cyan);}
.chat-msg.step .chat-role{color:var(--violet);}
.chat-text{font-size:12.5px;line-height:1.55;color:#eef2ff;white-space:pre-wrap;word-break:break-word;}
.think-box{font-size:11.5px;color:var(--muted);background:#060912;border:1px dashed #263150;padding:4px 8px;}
.think-box summary{cursor:pointer;font-family:var(--px-font);font-size:10.5px;color:#9eaed1;user-select:none;}
.think-box pre{margin-top:5px;white-space:pre-wrap;word-break:break-word;font-family:var(--sans);font-size:11.5px;line-height:1.48;color:#b8c5e0;}
.tool-list{display:flex;flex-direction:column;gap:4px;margin-top:2px;}
.tool-item{display:flex;flex-direction:column;gap:3px;padding:4px 7px;background:#060a14;border:1px solid #1f2a47;}
.tool-head{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;font-family:var(--px-font);font-size:10.5px;}
.tool-name{color:var(--emerald);font-weight:800;white-space:nowrap;}
.tool-detail{color:#cbd5e1;word-break:break-all;}
.tool-body{margin-top:2px;padding:6px 8px;background:#0a1220;border-left:2px solid var(--emerald);font-size:12px;line-height:1.5;color:#e8f4ff;white-space:pre-wrap;word-break:break-word;}
.modal-note{
  padding:9px 11px;background:#0a1324;border:1px dashed var(--border-light);
  font-size:12px;line-height:1.5;color:var(--muted);
}
.subagent-bar{
  padding:8px 14px;background:#080c17;border-bottom:2px solid var(--border);
  display:flex;align-items:center;gap:6px;flex-wrap:wrap;
}
.subagent-lbl{
  font-family:var(--px-font);font-size:10px;font-weight:800;color:var(--dim);
  text-transform:uppercase;letter-spacing:.06em;margin-right:2px;
}
.sub-pill{
  cursor:pointer;display:inline-flex;align-items:center;gap:5px;padding:3px 8px;
  font-family:var(--px-font);font-size:10.5px;font-weight:700;
  background:#10172b;border:2px solid var(--border);color:var(--muted);
}
.sub-pill:hover{border-color:var(--cyan);color:#fff;}
.sub-pill.active{background:#0e2536;border-color:var(--cyan);color:var(--cyan);}
.sub-pill.main.active{background:#291f0a;border-color:var(--gold);color:#ffe484;}
.sub-cnt{font-size:9.5px;color:var(--dim);}
.sub-pill.active .sub-cnt{color:inherit;opacity:.85;}
.role-link{
  cursor:pointer;color:var(--text);background:none;border:none;padding:0;
  font:inherit;text-decoration:underline;text-decoration-color:rgba(245,196,81,.45);text-underline-offset:2px;
}
.role-link:hover{color:var(--gold);text-decoration-color:var(--gold);}
.skill-detail{
  margin-top:8px;padding:8px 10px;background:#070c17;border:1px solid var(--cyan);
  font-size:11.5px;line-height:1.45;color:#dbeafe;
}
.skill-detail code{font-family:var(--px-font);font-size:10.5px;color:var(--muted);word-break:break-all;}
.sess-list{display:flex;flex-direction:column;gap:7px;margin-top:6px;}
.sess-top{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;}
.sess-meta{display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
.sess-sum{font-size:11.5px;color:#cfd9f0;line-height:1.4;}
.sess-foot{display:flex;align-items:center;justify-content:space-between;gap:8px;font-family:var(--px-font);font-size:10px;color:var(--dim);}
.mini-btn{
  cursor:pointer;font-family:var(--px-font);font-size:10px;font-weight:800;
  padding:2px 7px;background:#121b30;color:var(--text);border:1px solid var(--border-light);
}
.mini-btn:hover{border-color:var(--cyan);color:#fff;}
.mini-btn.ok{background:#0b261c;border-color:var(--emerald);color:var(--emerald);}
.mini-btn.ok:hover{background:#11392a;}
.mini-btn.warn{background:#29111a;border-color:var(--rose);color:#ff9db0;}
.mini-btn.warn:hover{background:#3a1623;}
.prov-row{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;margin-top:3px;padding-top:4px;border-top:1px dashed #1c2540;}
.ho-card.compact{opacity:.82;}
.ho-head-click{cursor:pointer;}
.ho-actions{display:flex;align-items:center;gap:6px;margin-top:4px;}
.feed-item.clickable{cursor:pointer;}
.feed-item.clickable:hover{background:#121a2e;border-left-color:var(--gold);color:var(--text);}
.toast{
  position:fixed;bottom:16px;right:18px;z-index:50;
  background:#0b261c;border:2px solid var(--emerald);color:#c9fae2;
  box-shadow:3px 3px 0 #000;padding:6px 12px;font-family:var(--px-font);font-size:11px;font-weight:800;
  display:none;
}

.search-input{
  width:100%;background:#060912;border:2px solid var(--border);padding:7px 10px;
  color:var(--text);font-family:var(--px-font);font-size:12px;outline:none;box-shadow:inset 2px 2px 0 #000;
}
.search-input:focus{border-color:var(--gold);}
.rbac-bar{
  font-family:var(--px-font);font-size:11.5px;padding:6px 10px;background:#0c1c2e;
  border:2px solid #26608a;color:#a9e6ff;display:flex;justify-content:space-between;align-items:center;gap:8px;
}
.filter-row{display:flex;gap:6px;flex-wrap:wrap;}
.mem-card{
  background:var(--inset);border:2px solid var(--border);box-shadow:3px 3px 0 #000;
  padding:9px 11px;display:flex;flex-direction:column;gap:5px;
}
.mem-top{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;}
.mem-meta{display:flex;align-items:center;gap:5px;flex-wrap:wrap;font-size:10px;font-family:var(--px-font);}
.vis{padding:1px 6px;font-weight:800;border:1px solid;}
.vis.private{background:#290e18;border-color:var(--rose);color:#ff9db0;}
.vis.shared{background:#1f1436;border-color:var(--violet);color:#dfd0ff;}
.vis.public{background:#0b261c;border-color:var(--emerald);color:#8af7c3;}
.imp{padding:1px 5px;background:#291f0a;border:1px solid var(--gold);color:#ffe484;font-weight:800;}
.mem-body{font-size:12.5px;line-height:1.48;color:#edf2ff;}
.mem-cond{font-size:11.5px;color:var(--muted);}
.prov{font-size:10px;font-family:var(--px-font);color:var(--dim);}

.ho-card{
  background:var(--inset);border:2px solid var(--border);box-shadow:3px 3px 0 #000;
  padding:10px 12px;display:flex;flex-direction:column;gap:6px;
}
.ho-card.highlight{border-color:var(--gold);background:#17130a;}
.ho-route{font-family:var(--px-font);font-size:12px;font-weight:800;display:flex;align-items:center;justify-content:space-between;gap:8px;}
.ho-list{padding-left:16px;font-size:11.8px;color:#d2dcf2;line-height:1.5;}
.feed-item{
  font-size:11px;font-family:var(--px-font);color:var(--muted);padding:5px 8px;
  border-left:3px solid var(--border-light);display:flex;justify-content:space-between;gap:8px;
}

@media (max-width:1020px){
  .kpis{grid-template-columns:repeat(2,minmax(0,1fr));}
  .main{grid-template-columns:1fr;}
}

.tabs,.modal-tabs{gap:0;padding:0 7px;flex-wrap:wrap}
.tab,.modal-tab{padding:10px 6px;border:0;border-bottom:3px solid transparent;background:none;justify-content:center;flex:1}
.tab{font-size:11.5px}
.panel-body>*,.modal-body>*{flex-shrink:0;overflow-wrap:anywhere;min-width:0}
.panel-body .kpi-sub{white-space:normal}
.panel-body summary,.modal-body summary{cursor:pointer;color:#d6e0f5;font-size:13px;line-height:1.6}
.panel-body details[open]>summary{margin-bottom:7px}
.panel-body pre,.modal-body pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.5 var(--px-font);color:#d6e0f5}
.filter-row,.role-hdr,.sess-top,.mem-top,.ho-route,.prov-row{flex-wrap:wrap}
:focus-visible{outline:2px solid var(--cyan)!important;outline-offset:2px}
.px-btn:disabled,.mini-btn:disabled{opacity:.42;cursor:default}
#proj-pill{overflow:hidden;text-overflow:ellipsis;display:block}
#modal-search{width:calc(100% - 28px);margin:10px 14px 0}
.modal-box{height:min(720px,84vh)}
.inspector .px-select{max-width:100%;min-width:0}
.inspector details .mini-btn{margin-top:5px}
.inspector .search-input{font:13px/1.5 var(--sans)}
.stage-tip,.toast{overflow-wrap:anywhere}
.stage-tip .tip-sub{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
#offline-note{font:11px/1.45 var(--px-font);color:var(--muted);padding:7px 12px;border-top:1px solid var(--border)}
@media(max-width:1020px){
  .main{grid-template-columns:minmax(0,1fr);grid-template-rows:auto minmax(515px,72vh)}
  .stage-card{min-height:0}.stage-wrap{min-height:180px}
  .brand,.topbar,.top-actions,.stage-head{flex-wrap:wrap}
  .topbar{height:auto;min-height:54px;padding:9px 14px;position:static}
  .stage-head-right{flex-wrap:wrap}
  .modal-backdrop{padding:8px}.modal-box{height:94vh;max-height:94vh}
}
"""
