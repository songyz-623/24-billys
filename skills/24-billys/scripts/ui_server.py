"""Zero-dependency local HTTP server & Retro Pixel-Noir Spotlight Visualizer ('The Spot') for 24 Billys."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

import handoffs
import roles
import scope
import session_viewer
import store
import ui_state

DEFAULT_PORT = 9871

HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>24 Billys — The Spot</title>
<style>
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
</style>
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
    <div class="kpi-label" data-i18n="kpi_roles">Active Personas</div>
    <div class="kpi-row"><span id="k-roles" class="kpi-val gold">0</span><span id="k-roles-sub" class="kpi-sub"></span></div>
  </div>
  <div class="kpi clickable" id="kpi-budget-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="kpi_budget">Brief Size</div>
    <div class="kpi-row"><span id="k-budget" class="kpi-val cyan">0 tok</span></div>
  </div>
  <div class="kpi clickable" id="kpi-excl-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="kpi_exclusive">Exclusive Memory</div>
    <div class="kpi-row"><span id="k-excl" class="kpi-val emerald">0</span></div>
  </div>
  <div class="kpi clickable" id="kpi-mem-card" role="button" tabindex="0">
    <div class="kpi-label" data-i18n="kpi_mem">Memory / Handoff</div>
    <div class="kpi-row"><span id="k-mem" class="kpi-val">0 / 0</span></div>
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
    <div id="replay-bar" class="replay-bar" style="display:none"></div>
  </section>

  <aside class="inspector">
    <div class="tabs">
      <div class="tab active" data-tab="persona"><span data-i18n="tab_persona">Persona</span></div>
      <div class="tab" data-tab="memory"><span data-i18n="tab_memory">Memory</span><span id="cnt-mem" class="tab-cnt">0</span></div>
      <div class="tab" data-tab="handoffs"><span data-i18n="tab_handoffs">Handoffs</span><span id="cnt-ho" class="tab-cnt">0</span></div>
    </div>
    <div id="panel-body" class="panel-body"></div>
  </aside>
</main>
<div id="sess-modal" class="modal-backdrop" role="dialog" aria-modal="true">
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
    <div id="modal-body" class="modal-body"></div>
  </div>
</div>
<div id="toast" class="toast"></div>

<script>
const IS_LIVE = __IS_LIVE__;
const API_BASE = __API_BASE__;
let STATE = __INITIAL_STATE__;
let LANG = STATE.lang || "en";
let ACTIVE_TAB = "persona";
let SELECTED_ROLE = (STATE.spotlight && STATE.spotlight.role_id) || "role_billy";
let MEM_FILTER = "all";
let MEM_QUERY = "";
let MEM_SID_FILTER = "";
let REMOTE_SEARCH = null;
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
let MODAL_TAB = "transcript";
let MODAL_LOADING = false;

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
  if (!sid) return "";
  return `<span class="sid-wrap"><button type="button" class="sid-pill" data-open-sid="${esc(sid)}" data-open-host="${esc(host || "")}" title="${esc(sid)}">SID:${esc(shortSid(sid))}</button><button type="button" class="sid-copy" data-copy="${esc(sid)}" title="Copy ${esc(sid)}">⧉</button></span>`;
}
function closeSessionModal(){
  const m = document.getElementById("sess-modal");
  if (m) m.classList.remove("open");
  MODAL_DATA = null;
  MODAL_LOADING = false;
}
function buildLocalSessionDetail(sid, host){
  const mems = visibleMemoriesFor(SELECTED_ROLE).filter(m => m.source_sid === sid);
  const isolated = (STATE.memories || []).filter(m => m.source_sid === sid && !mems.some(x => x.id === m.id)).length;
  const hos = (STATE.handoffs || []).filter(h => h.source_sid === sid);
  let resolvedHost = host || "cli", hLabel = "CLI", hColor = "#8f9db8";
  const allRoles = STATE.roles || [];
  for (const r of allRoles) {
    const found = (r.sessions || []).find(s => s.sid === sid);
    if (found) { resolvedHost = found.host; hLabel = found.host_label; hColor = found.host_color; break; }
  }
  return {
    sid,
    host: resolvedHost,
    host_label: hLabel,
    host_color: hColor,
    turns: [],
    actions: [],
    growth: [],
    memories: mems,
    isolated_memories: isolated,
    handoffs: hos,
    subagents: [],
    active_subagent: null,
    transcript: { status: "unavailable", source: resolvedHost, messages: [], truncated: false, total_messages: 0 },
  };
}
function renderSessionModal(){
  const modal = document.getElementById("sess-modal");
  const titleEl = document.getElementById("modal-title");
  const tabsEl = document.getElementById("modal-tabs");
  const subEl = document.getElementById("modal-subagents");
  const bodyEl = document.getElementById("modal-body");
  if (!modal || !titleEl || !tabsEl || !bodyEl) return;
  if (MODAL_LOADING) {
    modal.classList.add("open");
    if (!MODAL_DATA) {
      tabsEl.innerHTML = "";
      if (subEl) subEl.style.display = "none";
    }
    bodyEl.innerHTML = `<div class="modal-note">${esc(t("loading"))}</div>`;
    return;
  }
  if (!MODAL_DATA) return;
  const d = MODAL_DATA;
  modal.classList.add("open");
  const activeSubObj = d.active_subagent ? (d.subagents || []).find(s => s.id === d.active_subagent) : null;
  const shownSid = activeSubObj ? activeSubObj.id : d.sid;
  titleEl.innerHTML = `${renderHostBadge(d.host, d.host_label, d.host_color)}${activeSubObj ? `<span class="badge accepted">${esc(activeSubObj.label)}</span>` : ""}<span class="modal-sid">${esc(shownSid)}</span>`;
  const copyBtn = document.getElementById("modal-copy-btn");
  if (copyBtn) copyBtn.onclick = () => copyText(shownSid);

  const tr = d.transcript || { status: "unavailable", messages: [] };
  const msgCount = (tr.messages || []).length;
  const subList = d.subagents || [];
  const billyCount = (d.turns || []).length + (d.actions || []).length + (d.memories || []).length + (d.handoffs || []).length;

  tabsEl.innerHTML = `
    <div class="modal-tab ${MODAL_TAB === "transcript" ? "active" : ""}" data-mtab="transcript"><span>${esc(t("tab_transcript"))}</span><span class="tab-cnt">${msgCount}</span></div>
    <div class="modal-tab ${MODAL_TAB === "billy" ? "active" : ""}" data-mtab="billy"><span>${esc(t("tab_billy_rec"))}</span><span class="tab-cnt">${billyCount}</span></div>`;
  tabsEl.querySelectorAll("[data-mtab]").forEach(el => {
    el.onclick = () => { MODAL_TAB = el.dataset.mtab; renderSessionModal(); };
  });

  if (subEl) {
    if (subList.length > 0) {
      subEl.style.display = "flex";
      subEl.innerHTML = `<span class="subagent-lbl">${esc(t("subagents_lbl"))} (${subList.length})</span>`
        + `<button type="button" class="sub-pill main ${!d.active_subagent ? "active" : ""}" data-pick-sub="">${esc(t("main_sess"))}</button>`
        + subList.map(s => `<button type="button" class="sub-pill ${d.active_subagent === s.id ? "active" : ""}" data-pick-sub="${esc(s.id)}" title="${esc(s.id + (s.preview ? " — " + s.preview : ""))}">${esc(s.label)} <span class="sub-cnt">${s.message_count}</span></button>`).join("");
      subEl.querySelectorAll("[data-pick-sub]").forEach(btn => {
        btn.onclick = () => {
          const picked = btn.dataset.pickSub || null;
          MODAL_TAB = "transcript";
          openSessionModal(d.sid, d.host, picked, true);
        };
      });
    } else {
      subEl.style.display = "none";
      subEl.innerHTML = "";
    }
  }

  if (MODAL_TAB === "transcript") {
    if (tr.status === "available" && msgCount > 0) {
      const hdr = `<div class="prov-row" style="border-top:none;padding-top:0;margin-top:0">
        <span class="prov">${esc(tr.path || tr.source || "")}</span>
        ${tr.truncated ? `<span class="prov">${msgCount} / ${tr.total_messages}</span>` : ""}
      </div>`;
      const msgs = tr.messages.map(m => {
        const cls = m.role === "user" ? "user" : (m.role === "step" ? "step" : "assistant");
        const roleLbl = m.role === "user"
          ? (d.active_subagent ? "TASK / PROMPT" : "USER")
          : (m.role === "step" ? "ACTION" : (d.host_label || "AGENT"));
        const thinkHtml = m.thinking
          ? `<details class="think-box"><summary>THINK: ${esc(m.thinking.split(/\n/)[0].slice(0, 78))}</summary><pre>${esc(m.thinking)}</pre></details>`
          : "";
        const toolsHtml = (m.tools && m.tools.length)
          ? `<div class="tool-list">${m.tools.map(tc => `<div class="tool-item">
              <div class="tool-head"><span class="tool-name">${esc(tc.name)}</span>${tc.detail ? `<span class="tool-detail">${esc(tc.detail)}</span>` : ""}</div>
              ${tc.body ? `<div class="tool-body">${esc(tc.body)}</div>` : ""}
            </div>`).join("")}</div>`
          : "";
        return `
        <div class="chat-msg ${cls}">
          <div class="chat-meta">
            <span class="chat-role">${esc(roleLbl)}</span>
            <span>${esc((m.ts || "").replace("T", " ").slice(0, 19))}</span>
          </div>
          ${thinkHtml}
          ${toolsHtml}
          ${m.text ? `<div class="chat-text">${esc(m.text)}</div>` : ""}
        </div>`;
      }).join("");
      bodyEl.innerHTML = hdr + msgs;
    } else {
      bodyEl.innerHTML = `<div class="modal-note">
        <div>${esc(t("no_transcript"))}</div>
        <div style="margin-top:8px"><button type="button" class="px-btn gold" id="jump-billy-rec">${esc(t("tab_billy_rec"))} (${billyCount}) →</button></div>
      </div>`;
      const jb = document.getElementById("jump-billy-rec");
      if (jb) jb.onclick = () => { MODAL_TAB = "billy"; renderSessionModal(); };
    }
    return;
  }

  // Billy Record tab inside modal
  const sections = [];
  if (d.actions && d.actions.length) {
    sections.push(`<div class="card"><div class="sec-lbl">${esc(t("sess_actions"))} (${d.actions.length})</div>${d.actions.map(a => `
      <div class="sess-row" style="cursor:default;margin-top:6px">
        <div class="sess-top">
          <button type="button" class="role-link" data-modal-role="${esc(a.role_id)}"><strong>${esc(a.role_name)}</strong></button>
          <span class="prov">${esc(a.turn || "")}</span>
        </div>
        <div class="mem-body">${esc(a.action)}</div>
        ${a.result ? `<div class="mem-cond">↳ ${esc(a.result)}</div>` : ""}
      </div>`).join("")}</div>`);
  } else if (d.turns && d.turns.length) {
    sections.push(`<div class="card"><div class="sec-lbl">${esc(t("sess_turns"))} (${d.turns.length})</div>${d.turns.map(trItem => `
      <div class="sess-row" style="cursor:default;margin-top:6px">
        <div class="sess-top"><strong>${esc(trItem.topic || trItem.turn)}</strong><span class="badge ${trItem.state === "recorded" ? "done" : "pending"}">${esc(trItem.state)}</span></div>
        ${trItem.outcome ? `<div class="mem-cond">↳ ${esc(trItem.outcome)}</div>` : ""}
      </div>`).join("")}</div>`);
  }

  if (d.memories && d.memories.length) {
    const visLabel = v => v === "private" ? t("priv") : (v === "shared" ? t("shared") : t("pub"));
    sections.push(`<div class="card"><div class="sec-lbl">${esc(t("tab_memory"))} (${d.memories.length})</div>${d.memories.map(m => `
      <div class="mem-card" style="margin-top:6px">
        <div class="mem-top">
          <div class="mem-meta">
            <span class="imp">P${m.importance}</span>
            <span class="vis ${esc(m.visibility)}">${esc(visLabel(m.visibility))}</span>
            <span class="chip neutral" style="padding:1px 5px">${esc(m.category)}</span>
          </div>
          <button type="button" class="role-link prov" data-modal-role="${esc(m.owner)}">${esc(m.owner_name)}</button>
        </div>
        <div class="mem-body">${esc(m.conclusion)}</div>
        ${m.conditions ? `<div class="mem-cond">↳ ${esc(m.conditions)}</div>` : ""}
      </div>`).join("")}</div>`);
  }
  if (d.isolated_memories > 0) {
    sections.push(`<div class="modal-note">${renderPixelIconHtml("brain", 2)} ${d.isolated_memories} ${esc(t("exclusive_walled"))}</div>`);
  }

  if (d.handoffs && d.handoffs.length) {
    sections.push(`<div class="card"><div class="sec-lbl">${esc(t("tab_handoffs"))} (${d.handoffs.length})</div>${d.handoffs.map(h => `
      <div class="ho-card" style="margin-top:6px">
        <div class="ho-route">
          <span>#${h.id} · <button type="button" class="role-link" data-modal-role="${esc(h.from_role)}">${esc(h.from_name)}</button> → <button type="button" class="role-link" data-modal-role="${esc(h.to_role)}">${esc(h.to_name)}</button></span>
          <span class="badge ${esc(h.status)}">${esc(h.status)}</span>
        </div>
        <div class="mem-body"><strong>${esc(h.task_title)}</strong> — ${esc(h.summary)}</div>
      </div>`).join("")}</div>`);
  }

  if (d.growth && d.growth.length) {
    sections.push(`<div class="card"><div class="sec-lbl">${esc(t("sess_growth"))}</div><div class="chips">${d.growth.map(g =>
      `<button type="button" class="chip neutral clickable" data-modal-role="${esc(g.role_id)}">${esc(g.role_name)} · ${esc(g.kind)}</button>`
    ).join("")}</div></div>`);
  }

  bodyEl.innerHTML = sections.length ? sections.join("") : `<div class="modal-note">${esc(t("empty_sess"))}</div>`;
  bodyEl.querySelectorAll("[data-modal-role]").forEach(el => {
    el.onclick = () => {
      const rid = el.dataset.modalRole;
      closeSessionModal();
      selectRole(rid, "persona");
    };
  });
}
async function openSessionModal(sid, host, subagent, keepTab){
  if (!sid) return;
  const titleEl = document.getElementById("modal-title");
  if (titleEl && !keepTab) titleEl.innerHTML = `<span class="modal-sid">${esc(sid)}</span>`;
  if (!IS_LIVE || STATE.demo) {
    MODAL_LOADING = false;
    MODAL_DATA = buildLocalSessionDetail(sid, host);
    MODAL_TAB = "billy";
    renderSessionModal();
    return;
  }
  MODAL_LOADING = true;
  renderSessionModal();
  try {
    const qs = new URLSearchParams({ sid, reader: SELECTED_ROLE || "role_billy" });
    if (host) qs.set("host", host);
    if (subagent) qs.set("subagent", subagent);
    const res = await fetch(`${API_BASE}/api/session?${qs.toString()}`, { cache: "no-store" });
    if (res.ok) {
      MODAL_DATA = await res.json();
    } else {
      MODAL_DATA = buildLocalSessionDetail(sid, host);
    }
  } catch (_) {
    MODAL_DATA = buildLocalSessionDetail(sid, host);
  }
  MODAL_LOADING = false;
  if (!keepTab) {
    const hasMsgs = MODAL_DATA && MODAL_DATA.transcript && MODAL_DATA.transcript.status === "available" && (MODAL_DATA.transcript.messages || []).length > 0;
    MODAL_TAB = hasMsgs ? "transcript" : "billy";
  }
  renderSessionModal();
}
function selectRole(roleId, openTab){
  if (!roleId) return;
  if (STATE.roles.some(r => r.id === roleId)) {
    SELECTED_ROLE = roleId;
    REMOTE_SEARCH = null;
    MEM_SID_FILTER = "";
    SELECTED_SKILL_KEY = "";
    if (openTab) ACTIVE_TAB = openTab;
    renderAll();
  }
}
async function refreshLiveState(){
  if (!IS_LIVE || STATE.demo) return;
  try {
    const res = await fetch(`${API_BASE}/api/state`, { cache: "no-store" });
    if (res.ok) {
      STATE = await res.json();
      LAST_STATE_SIG = stateSig(STATE);
      renderAll();
    }
  } catch (_) {}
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
    const res = await fetch(`${API_BASE}/api/handoff/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids: list, status }),
    });
    if (res.ok) await refreshLiveState();
  } catch (_) {}
}
async function toggleRoleStatus(role){
  if (!role || role.is_master) return;
  const next = role.status === "active" ? "dormant" : "active";
  if (!IS_LIVE || STATE.demo) {
    role.status = next;
    STATE.metrics.active_roles = STATE.roles.filter(r => r.status === "active").length;
    STATE.metrics.dormant_roles = STATE.roles.filter(r => r.status !== "active").length;
    renderAll();
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/api/role/state`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: role.id, status: next }),
    });
    if (res.ok) await refreshLiveState();
  } catch (_) {}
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

/* ============================================================================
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
  const raw = Array.isArray(STATE.spotlights) ? STATE.spotlights : [];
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

function visibleMemoriesFor(roleId){
  const src = REMOTE_SEARCH !== null ? REMOTE_SEARCH : STATE.memories;
  return src.filter(m => {
    const allowed = m.owner === roleId || m.visibility === "public" ||
      (m.visibility === "shared" && Array.isArray(m.granted_readers) && m.granted_readers.includes(roleId));
    if (!allowed) return false;
    if (MEM_FILTER !== "all" && m.visibility !== MEM_FILTER) return false;
    if (MEM_SID_FILTER && m.source_sid !== MEM_SID_FILTER) return false;
    if (REMOTE_SEARCH === null && MEM_QUERY.trim()) {
      const hay = `${m.conclusion} ${m.conditions} ${(m.tags||[]).join(" ")} ${m.owner_name} ${m.source_host_label||""} ${m.source_sid||""}`.toLowerCase();
      return MEM_QUERY.trim().toLowerCase().split(/\s+/).every(tok => hay.includes(tok));
    }
    return true;
  });
}

function exclusiveIsolatedCount(roleId){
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
  document.getElementById("k-roles").textContent = String(m.active_roles);
  document.getElementById("k-roles-sub").textContent = m.dormant_roles ? `${m.dormant_roles} zZ` : "";

  document.getElementById("k-budget").textContent = `${sp.estimated_tokens.toLocaleString()} tok`;

  const isolated = exclusiveIsolatedCount(SELECTED_ROLE);
  document.getElementById("k-excl").innerHTML = `${isolated} ${renderPixelIconHtml("brain", 2)}`;

  document.getElementById("k-mem").textContent = `${m.total_memories} / ${m.total_handoffs}`;
  const stageMeta = document.getElementById("stage-meta");
  if (sp.parallel_count && sp.parallel_count >= 2) {
    stageMeta.className = "px-tag demo";
    stageMeta.textContent = `${sp.parallel_count} ${t("on_duty")}`;
  } else {
    stageMeta.className = "px-tag";
    stageMeta.textContent = STATE.project.split_mode.toUpperCase();
  }

  document.getElementById("cnt-mem").textContent = visibleMemoriesFor(SELECTED_ROLE).length;
  const openHoCount = (STATE.handoffs || []).filter(h => h.status === "pending" || h.status === "accepted").length;
  document.getElementById("cnt-ho").textContent = openHoCount > 0 ? `${openHoCount}/${STATE.handoffs.length}` : String(STATE.handoffs.length);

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
  document.getElementById("ticker-text").textContent = sp.caption;
}

function renderArena(){
  const svg = document.getElementById("arena");
  const CX = 380, CY = 240;
  const sp = effectiveSpotlight();
  const activeSpots = effectiveSpotlights();
  const allRoles = STATE.roles || [];

  // ALL active on-duty personas stand together inside the expanding central spotlight
  let mainSpots = [];
  if (activeSpots.length === 0) {
    const fallbackRole = allRoles.find(r => r.id === sp.role_id) || allRoles[0];
    if (fallbackRole) {
      mainSpots = [{
        role_id: fallbackRole.id,
        estimated_tokens: sp.estimated_tokens,
        status: sp.status,
      }];
    }
  } else {
    mainSpots = activeSpots.slice(0, 8);
  }

  const mainSpotMap = {};
  mainSpots.forEach((s, i) => { mainSpotMap[s.role_id] = Object.assign({ slotIdx: i }, s); });
  const spotSig = mainSpots.map(s => s.role_id).join(",");
  const spotChanged = LAST_SPOT_ROLE !== null && LAST_SPOT_ROLE !== spotSig;
  LAST_SPOT_ROLE = spotSig;

  const spotRoles = mainSpots.map(s => allRoles.find(r => r.id === s.role_id)).filter(Boolean);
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
      b.onclick = () => { SELECTED_ROLE = b.dataset.pick; REMOTE_SEARCH = null; renderAll(); };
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
    if (spotRoles[0]) pos[spotRoles[0].id] = { x: CX, y: CY - 14, isSpot: true, pxSize: 5, slotIdx: 0 };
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

    parts.push(`<g class="ho-beam-group" data-ho="${h.id}">`);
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

    parts.push(`<g class="node-group ${isSpot && spotChanged ? "spot-enter" : ""}" data-role="${esc(r.id)}">`);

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
      const tokVal = spotEntry ? spotEntry.estimated_tokens : sp.estimated_tokens;
      const nameFs = pxSize === 5 ? 14.5 : (pxSize === 4 ? 13 : 11.5);
      const tokFs = pxSize === 3 ? 10 : 11;
      const tokGap = pxSize === 3 ? 14 : 18;
      if (spotCount > 1 && isSelected) {
        parts.push(`<rect x="${p.x - nameW/2 - 3}" y="${labelY - 12}" width="${nameW + 6}" height="18" fill="rgba(9,13,26,0.84)" stroke="#ffffff" stroke-width="1.5"/>`);
      }
      parts.push(`<text x="${p.x}" y="${labelY + 1}" text-anchor="middle" fill="#ffffff" font-size="${nameFs}" font-family="ui-monospace,monospace" font-weight="800">${esc(dName)}</text>`);
      parts.push(`<text x="${p.x}" y="${labelY + tokGap}" text-anchor="middle" fill="#ffe484" font-size="${tokFs}" font-family="ui-monospace,monospace" font-weight="700">${tokVal} tok</text>`);
    }

    parts.push(`</g>`);
  });

  svg.innerHTML = parts.join("");
  const tip = document.getElementById("stage-tooltip");
  const wrap = svg.parentElement;
  const hideTip = () => { if (tip) tip.style.display = "none"; };
  const moveTip = (ev) => {
    if (!tip || !wrap) return;
    const rect = wrap.getBoundingClientRect();
    let x = ev.clientX - rect.left + 12;
    let y = ev.clientY - rect.top + 12;
    if (x + 280 > rect.width) x = Math.max(8, ev.clientX - rect.left - 270);
    if (y + 72 > rect.height) y = Math.max(8, ev.clientY - rect.top - 64);
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  };

  svg.querySelectorAll(".node-group").forEach(g => {
    g.onclick = () => { selectRole(g.dataset.role); };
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
      SELECTED_HANDOFF_ID = hid;
      ACTIVE_TAB = "handoffs";
      if (h.status === "done" || h.status === "cancelled") {
        if (HO_FILTER === "open") HO_FILTER = "all";
        EXPANDED_HO_IDS.add(hid);
      }
      renderAll();
      const card = document.querySelector(`.ho-card[data-ho="${hid}"]`);
      if (card) card.scrollIntoView({ behavior: "smooth", block: "nearest" });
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
  const dName = displayName(role);

  if (ACTIVE_TAB === "persona") {
    const abChips = (role.abilities || []).map(a =>
      `<button type="button" class="chip neutral clickable" data-ab="${esc(a)}">${esc(a)}</button>`
    ).join("");
    const hasSkills = role.skills && role.skills.length > 0;
    const skChips = hasSkills ? role.skills.map((s, idx) => {
      const skKey = s.package || s.name || String(idx);
      return `<button type="button" class="chip clickable ${SELECTED_SKILL_KEY === skKey ? "selected" : ""}" data-sk="${esc(skKey)}">${esc(s.name)}</button>`;
    }).join("") : "";
    const activeSkill = hasSkills ? role.skills.find((s, idx) => (s.package || s.name || String(idx)) === SELECTED_SKILL_KEY) : null;
    const hostBadges = (role.agent_hosts || []).map(h => renderHostBadge(h.id, h.label, h.color)).join("");
    const miniSvg = `<svg width="36" height="36" viewBox="0 0 36 36" style="shape-rendering:crispEdges">${renderPixelSprite(role, 18, 18, 2, role.status === "dormant", false)}</svg>`;
    const canToggleStatus = !role.is_master && (IS_LIVE || STATE.demo);
    const sessions = role.sessions || [];
    const sessHtml = sessions.length ? `<div class="sess-list">${sessions.map(s => {
      const counts = [];
      if (s.action_count) counts.push(`${s.action_count} act`);
      if (s.memory_count) counts.push(`${s.memory_count} mem`);
      if (s.handoff_count) counts.push(`${s.handoff_count} ho`);
      if (!counts.length && s.sources && s.sources.length) counts.push(s.sources.join("·"));
      return `<div class="sess-row" data-open-sid="${esc(s.sid)}" data-open-host="${esc(s.host || "")}">
        <div class="sess-top">
          <div class="sess-meta">
            ${renderHostBadge(s.host, s.host_label, s.host_color)}
            ${renderSidPill(s.sid, s.host)}
          </div>
          ${s.memory_count > 0 ? `<button type="button" class="mini-btn" data-filter-sid="${esc(s.sid)}">${s.memory_count} mem →</button>` : ""}
        </div>
        ${s.summary ? `<div class="sess-sum">${esc(s.summary)}</div>` : ""}
        <div class="sess-foot">
          <span>${esc(counts.join(" · "))}</span>
          <span>${esc((s.last_seen || "").replace("T", " ").slice(0, 16))}</span>
        </div>
      </div>`;
    }).join("")}</div>` : `<div class="kpi-sub">${esc(t("empty_sess"))}</div>`;

    body.innerHTML = `
      <div class="card">
        <div class="role-hdr">
          <div class="role-name">
            <span class="avatar-box" style="border-color:${esc(role.accent)}">${miniSvg}</span>
            <span>${esc(dName)}</span>
          </div>
          <span class="badge ${esc(role.status)} ${canToggleStatus ? "clickable" : ""}" id="role-status-toggle" ${canToggleStatus ? 'title="Click to toggle active / dormant"' : ""}>${esc(t(role.status))}</span>
        </div>
        ${hostBadges ? `<div class="chips" style="margin-bottom:8px">${hostBadges}</div>` : ""}
        <div class="mem-body">${esc(role.background || "—")}</div>
        ${role.personality ? `<div class="quote">${esc(role.personality)}</div>` : ""}
        <div class="bound-grid">
          <div class="bound do"><strong>${esc(t("do_lbl"))}</strong><br>${esc(role.scope_do || "—")}</div>
          <div class="bound dont"><strong>${esc(t("dont_lbl"))}</strong><br>${esc(role.scope_dont || "—")}</div>
        </div>
      </div>
      ${(abChips || hasSkills) ? `<div class="card">
        ${abChips ? `<div class="sec-lbl">${esc(t("abilities"))}</div><div class="chips">${abChips}</div>` : ""}
        ${hasSkills ? `<div class="sec-lbl" style="${abChips ? "margin-top:11px" : ""}">${esc(t("skills"))}</div><div class="chips">${skChips}</div>` : ""}
        ${activeSkill ? `<div class="skill-detail"><div><strong>${esc(activeSkill.name)}</strong></div>${activeSkill.description ? `<div style="margin-top:3px">${esc(activeSkill.description)}</div>` : ""}${activeSkill.entry ? `<div style="margin-top:4px"><code>${esc(activeSkill.entry)}</code></div>` : ""}</div>` : ""}
      </div>` : ""}
      <div class="card">
        <div class="sec-lbl">${esc(t("sessions"))} (${sessions.length})</div>
        ${sessHtml}
      </div>`;

    const stToggle = document.getElementById("role-status-toggle");
    if (stToggle && canToggleStatus) {
      stToggle.onclick = () => toggleRoleStatus(role);
    }
    body.querySelectorAll("[data-ab]").forEach(el => {
      el.onclick = () => {
        MEM_QUERY = el.dataset.ab.split(/[、，,\s/]+/)[0] || el.dataset.ab;
        REMOTE_SEARCH = null;
        ACTIVE_TAB = "memory";
        renderAll();
      };
    });
    body.querySelectorAll("[data-sk]").forEach(el => {
      el.onclick = () => {
        SELECTED_SKILL_KEY = SELECTED_SKILL_KEY === el.dataset.sk ? "" : el.dataset.sk;
        renderInspector();
      };
    });
    body.querySelectorAll("[data-copy]").forEach(el => {
      el.onclick = (ev) => { ev.stopPropagation(); copyText(el.dataset.copy); };
    });
    body.querySelectorAll("[data-open-sid]").forEach(el => {
      el.onclick = (ev) => { ev.stopPropagation(); openSessionModal(el.dataset.openSid, el.dataset.openHost); };
    });
    body.querySelectorAll("[data-filter-sid]").forEach(el => {
      el.onclick = (ev) => {
        ev.stopPropagation();
        MEM_SID_FILTER = el.dataset.filterSid;
        MEM_FILTER = "all";
        MEM_QUERY = "";
        REMOTE_SEARCH = null;
        ACTIVE_TAB = "memory";
        renderAll();
      };
    });
    return;
  }

  if (ACTIVE_TAB === "memory") {
    const items = visibleMemoriesFor(role.id);
    const isolated = exclusiveIsolatedCount(role.id);
    const visLabel = v => v === "private" ? t("priv") : (v === "shared" ? t("shared") : t("pub"));
    const cards = items.length ? items.map(m => {
      const tagsHtml = (m.tags && m.tags.length)
        ? `<div class="chips" style="margin-top:2px">${m.tags.map(tg => `<button type="button" class="chip neutral clickable" style="padding:0 5px;font-size:10px" data-tag="${esc(tg)}">#${esc(tg)}</button>`).join("")}</div>`
        : "";
      const hasProv = Boolean(m.source_sid || (m.source_host && m.source_host !== "cli"));
      const provHtml = hasProv
        ? `<div class="prov-row">
            <div class="sess-meta">${renderHostBadge(m.source_host, m.source_host_label, m.source_host_color)}${renderSidPill(m.source_sid, m.source_host)}</div>
            <span class="prov">${esc((m.updated_at || m.created_at || "").replace("T", " ").slice(0, 16))}</span>
          </div>`
        : "";
      return `
      <div class="mem-card">
        <div class="mem-top">
          <div class="mem-meta">
            <span class="imp">P${m.importance}</span>
            <span class="vis ${esc(m.visibility)}">${esc(visLabel(m.visibility))}</span>
            <span class="chip neutral" style="padding:1px 5px">${esc(m.category)}</span>
          </div>
          <button type="button" class="role-link prov" data-jump-role="${esc(m.owner)}">${esc(m.owner_name)}</button>
        </div>
        <div class="mem-body">${esc(m.conclusion)}</div>
        ${m.conditions ? `<div class="mem-cond">↳ ${esc(m.conditions)}</div>` : ""}
        ${tagsHtml}
        ${provHtml}
      </div>`;
    }).join("") : `<div class="kpi-sub">${esc(t("empty_mem"))}</div>`;

    const sidChip = MEM_SID_FILTER
      ? `<div class="filter-row"><span class="chip selected">SID: ${esc(shortSid(MEM_SID_FILTER))}</span><button type="button" class="mini-btn" id="clear-sid-btn">${esc(t("clear_filter"))}</button></div>`
      : "";

    body.innerHTML = `
      <div class="rbac-bar">
        <button type="button" class="role-link" id="rbac-role-btn"><strong>${esc(dName)}</strong></button>
        <span style="display:inline-flex;align-items:center;gap:6px">${renderPixelIconHtml("brain", 2)} <strong>${isolated}</strong></span>
      </div>
      ${sidChip}
      <input id="mem-q" class="search-input" value="${esc(MEM_QUERY)}" placeholder="${esc(t("search_ph"))}">
      <div class="filter-row">
        ${[["all",t("all")],["private",t("priv")],["shared",t("shared")],["public",t("pub")]].map(([k,lbl]) =>
          `<button class="px-btn ${MEM_FILTER === k ? "active" : ""}" data-mf="${k}">${esc(lbl)}</button>`
        ).join("")}
      </div>
      ${cards}`;

    const rbacBtn = document.getElementById("rbac-role-btn");
    if (rbacBtn) rbacBtn.onclick = () => { ACTIVE_TAB = "persona"; renderInspector(); };
    const clrSid = document.getElementById("clear-sid-btn");
    if (clrSid) clrSid.onclick = () => { MEM_SID_FILTER = ""; renderAll(); };

    const inp = document.getElementById("mem-q");
    if (inp) {
      inp.oninput = async () => {
        MEM_QUERY = inp.value;
        if (IS_LIVE && !STATE.demo && MEM_QUERY.trim()) {
          try {
            const res = await fetch(`${API_BASE}/api/search?reader=${encodeURIComponent(role.id)}&q=${encodeURIComponent(MEM_QUERY.trim())}`);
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
      b.onclick = () => { MEM_FILTER = b.dataset.mf; renderAll(); };
    });
    body.querySelectorAll("[data-tag]").forEach(b => {
      b.onclick = () => {
        MEM_QUERY = b.dataset.tag;
        REMOTE_SEARCH = null;
        renderInspector();
      };
    });
    body.querySelectorAll("[data-jump-role]").forEach(b => {
      b.onclick = () => selectRole(b.dataset.jumpRole);
    });
    body.querySelectorAll("[data-copy]").forEach(el => {
      el.onclick = (ev) => { ev.stopPropagation(); copyText(el.dataset.copy); };
    });
    body.querySelectorAll("[data-open-sid]").forEach(el => {
      el.onclick = (ev) => { ev.stopPropagation(); openSessionModal(el.dataset.openSid, el.dataset.openHost); };
    });
    return;
  }

  // Handoffs & Log tab
  const sp = effectiveSpotlight();
  const allHo = STATE.handoffs || [];
  const openHos = allHo.filter(h => h.status === "pending" || h.status === "accepted");
  const doneHos = allHo.filter(h => h.status === "done" || h.status === "cancelled");
  const filteredHo = HO_FILTER === "open" ? openHos : (HO_FILTER === "done" ? doneHos : allHo);
  const canMutate = IS_LIVE || STATE.demo;

  const hoControls = `
    <div class="filter-row" style="justify-content:space-between;align-items:center">
      <div class="filter-row">
        <button class="px-btn ${HO_FILTER === "all" ? "active" : ""}" data-hf="all">${esc(t("all"))} (${allHo.length})</button>
        <button class="px-btn ${HO_FILTER === "open" ? "active" : ""}" data-hf="open">${esc(t("ho_open"))} (${openHos.length})</button>
        <button class="px-btn ${HO_FILTER === "done" ? "active" : ""}" data-hf="done">${esc(t("ho_done"))} (${doneHos.length})</button>
      </div>
      ${(canMutate && openHos.length > 0) ? `<button type="button" class="mini-btn ok" id="close-all-ho-btn">✓ ${esc(t("close_all"))}</button>` : ""}
    </div>`;

  const hoHtml = filteredHo.length ? filteredHo.map(h => {
    const isOpen = h.status === "pending" || h.status === "accepted";
    const isSelected = h.id === SELECTED_HANDOFF_ID || (SELECTED_HANDOFF_ID === null && h.id === sp.active_handoff_id);
    const expanded = isOpen || isSelected || EXPANDED_HO_IDS.has(h.id);
    const hasProv = Boolean(h.source_sid || (h.source_host && h.source_host !== "cli"));
    return `
    <div class="ho-card ${isSelected ? "highlight" : ""} ${!expanded ? "compact" : ""}" data-ho="${h.id}">
      <div class="ho-route ho-head-click" data-toggle-ho="${h.id}">
        <span>#${h.id} · <button type="button" class="role-link" data-jump-role="${esc(h.from_role)}">${esc(h.from_name)}</button> → <button type="button" class="role-link" data-jump-role="${esc(h.to_role)}">${esc(h.to_name)}</button></span>
        <span class="badge ${esc(h.status)}">${esc(h.status)}</span>
      </div>
      <div class="mem-body"><strong>${esc(h.task_title)}</strong>${expanded && h.summary ? ` — ${esc(h.summary)}` : ""}</div>
      ${expanded && h.deliverables && h.deliverables.length ? `<ul class="ho-list">${h.deliverables.map(x=>`<li><code>${esc(x)}</code></li>`).join("")}</ul>` : ""}
      ${expanded && h.risks && h.risks.length ? `<div class="sec-lbl" style="color:#ff9db0">${esc(t("risks"))}</div><ul class="ho-list">${h.risks.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>` : ""}
      ${expanded && h.next_action ? `<div class="mem-cond">→ ${esc(h.next_action)}</div>` : ""}
      ${hasProv ? `<div class="prov-row"><div class="sess-meta">${renderHostBadge(h.source_host, h.source_host_label, h.source_host_color)}${renderSidPill(h.source_sid, h.source_host)}</div><span class="prov">${esc((h.created_at || "").replace("T", " ").slice(0, 16))}</span></div>` : ""}
      ${(canMutate && isOpen) ? `<div class="ho-actions">
        <button type="button" class="mini-btn ok" data-ho-act="done" data-ho-id="${h.id}">✓ ${esc(t("mark_done"))}</button>
        <button type="button" class="mini-btn warn" data-ho-act="cancelled" data-ho-id="${h.id}">✕ ${esc(t("mark_cancel"))}</button>
      </div>` : ""}
    </div>`;
  }).join("") : `<div class="kpi-sub">${esc(t("empty_ho"))}</div>`;

  const feedHtml = (STATE.events || []).slice(0, 14).map(e => {
    const snippet = (e.payload && (e.payload.task || e.payload.reason || e.payload.name)) || "";
    const hoRef = (e.payload && e.payload.handoff_id) ? Number(e.payload.handoff_id) : "";
    return `
    <div class="feed-item clickable" data-ev-role="${esc(e.role_id || "")}" data-ev-ho="${hoRef}">
      <span style="display:flex;align-items:center;gap:5px;min-width:0;flex-wrap:wrap">
        ${e.host && e.host !== "cli" ? renderHostBadge(e.host, e.host_label, e.host_color) : ""}
        <strong>${esc(e.kind.toUpperCase())}</strong> · ${esc(e.role_name)}${snippet ? ` <span style="color:var(--dim)">${esc(snippet.slice(0, 34))}</span>` : ""}
      </span>
      <span style="white-space:nowrap">${esc((e.created_at || "").slice(11, 19))}</span>
    </div>`;
  }).join("");

  body.innerHTML = `${hoControls}${hoHtml}<div class="card"><div class="sec-lbl">${esc(t("feed_hdr"))}</div>${feedHtml || '<div class="kpi-sub">—</div>'}</div>`;

  body.querySelectorAll("[data-hf]").forEach(b => {
    b.onclick = () => { HO_FILTER = b.dataset.hf; renderInspector(); };
  });
  const closeAllBtn = document.getElementById("close-all-ho-btn");
  if (closeAllBtn) {
    closeAllBtn.onclick = () => updateHandoffStatus(openHos.map(h => h.id), "done");
  }
  body.querySelectorAll("[data-toggle-ho]").forEach(el => {
    el.onclick = () => {
      const hid = Number(el.dataset.toggleHo);
      SELECTED_HANDOFF_ID = hid;
      if (EXPANDED_HO_IDS.has(hid)) EXPANDED_HO_IDS.delete(hid);
      else EXPANDED_HO_IDS.add(hid);
      renderAll();
    };
  });
  body.querySelectorAll("[data-ho-act]").forEach(b => {
    b.onclick = (ev) => {
      ev.stopPropagation();
      updateHandoffStatus([Number(b.dataset.hoId)], b.dataset.hoAct);
    };
  });
  body.querySelectorAll("[data-jump-role]").forEach(b => {
    b.onclick = (ev) => { ev.stopPropagation(); selectRole(b.dataset.jumpRole, "persona"); };
  });
  body.querySelectorAll("[data-copy]").forEach(el => {
    el.onclick = (ev) => { ev.stopPropagation(); copyText(el.dataset.copy); };
  });
  body.querySelectorAll("[data-open-sid]").forEach(el => {
    el.onclick = (ev) => { ev.stopPropagation(); openSessionModal(el.dataset.openSid, el.dataset.openHost); };
  });
  body.querySelectorAll("[data-ev-role]").forEach(el => {
    el.onclick = () => {
      const hoRef = Number(el.dataset.evHo);
      if (hoRef) {
        SELECTED_HANDOFF_ID = hoRef;
        EXPANDED_HO_IDS.add(hoRef);
        renderAll();
      } else if (el.dataset.evRole) {
        selectRole(el.dataset.evRole, "persona");
      }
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
  el.onclick = () => { ACTIVE_TAB = el.dataset.tab; renderInspector(); };
});
document.getElementById("lang-sel").onchange = (e) => { LANG = e.target.value; renderAll(); };
document.getElementById("replay-btn").onclick = toggleReplay;
document.getElementById("hist-lines-btn").onclick = () => { SHOW_DONE_BEAMS = !SHOW_DONE_BEAMS; renderAll(); };
document.getElementById("ticker-role").onclick = () => {
  const sp = effectiveSpotlight();
  if (sp && sp.role_id) selectRole(sp.role_id, "persona");
};
document.getElementById("kpi-roles-card").onclick = () => { ACTIVE_TAB = "persona"; renderInspector(); };
document.getElementById("kpi-budget-card").onclick = () => {
  const sp = effectiveSpotlight();
  if (sp && sp.role_id) selectRole(sp.role_id, "persona");
};
document.getElementById("kpi-excl-card").onclick = () => {
  MEM_FILTER = "private";
  ACTIVE_TAB = "memory";
  renderAll();
};
document.getElementById("kpi-mem-card").onclick = () => {
  ACTIVE_TAB = "handoffs";
  renderInspector();
};
document.getElementById("modal-close-btn").onclick = closeSessionModal;
document.getElementById("sess-modal").onclick = (ev) => {
  if (ev.target && ev.target.id === "sess-modal") closeSessionModal();
};
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape") closeSessionModal();
});

const QS = new URLSearchParams(window.location.search);
if (QS.get("lang") && STATE.i18n && STATE.i18n[QS.get("lang")]) LANG = QS.get("lang");
else if (QS.get("lang") === "zh") LANG = "zh-CN";
if (["persona","memory","handoffs"].includes(QS.get("tab"))) ACTIVE_TAB = QS.get("tab");
if (QS.get("step") !== null && STATE.replay_steps && STATE.replay_steps[Number(QS.get("step"))]) {
  REPLAY_IDX = Number(QS.get("step"));
  SELECTED_ROLE = STATE.replay_steps[REPLAY_IDX].role_id;
}

function stateSig(st){
  if (!st) return "";
  return JSON.stringify([st.metrics, st.spotlight, st.spotlights, st.roles, st.handoffs, st.memories, st.events]);
}
let LAST_STATE_SIG = stateSig(STATE);
renderAll();

if (IS_LIVE && !STATE.demo) {
  setInterval(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/state`, { cache: "no-store" });
      if (!res.ok) return;
      const fresh = await res.json();
      const nextSig = stateSig(fresh);
      if (nextSig === LAST_STATE_SIG) return;
      LAST_STATE_SIG = nextSig;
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


def render_html(state: dict, *, live: bool = False, api_base: str = "") -> str:
    """Render a completely offline, self-contained Pixel-Noir Spotlight UI HTML page."""
    safe_json = json.dumps(state, ensure_ascii=False).replace("</", "<\\/")
    return (
        HTML_TEMPLATE
        .replace("__IS_LIVE__", "true" if live else "false")
        .replace("__API_BASE__", json.dumps(api_base, ensure_ascii=False))
        .replace("__INITIAL_STATE__", safe_json)
    )


def _mutate_handoff_status(ctx: scope.Scope, payload: dict) -> dict:
    status = str(payload.get("status") or "").strip()
    if status not in ("accepted", "done", "cancelled"):
        raise scope.Error("invalid_handoff_status")
    raw_ids = payload.get("ids")
    if isinstance(raw_ids, list) and raw_ids:
        ids = [int(x) for x in raw_ids]
    elif payload.get("id") is not None:
        ids = [int(payload["id"])]
    else:
        raise scope.Error("missing_handoff_id")
    updated = []
    with scope.locked(ctx.directory):
        scope.materialize(ctx)
        with store.database(ctx.directory) as db:
            for hid in ids:
                if status == "accepted":
                    res = handoffs.accept(ctx, db, hid)["handoff"]
                elif status == "done":
                    res = handoffs.done(ctx, db, hid)["handoff"]
                else:
                    res = handoffs.cancel(ctx, db, hid)["handoff"]
                updated.append(res)
    return {"updated": updated, "count": len(updated)}


def _mutate_role_state(ctx: scope.Scope, payload: dict) -> dict:
    role_id = str(payload.get("id") or "").strip()
    status = str(payload.get("status") or "").strip()
    if not role_id or status not in ("active", "dormant"):
        raise scope.Error("invalid_status")
    with scope.locked(ctx.directory):
        scope.materialize(ctx)
        return roles.state(ctx, role_id, status)


def _read_json_body(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length") or 0)
    raw = handler.rfile.read(min(length, 65536)).decode("utf8", errors="replace")
    data = json.loads(raw or "{}")
    if not isinstance(data, dict):
        raise ValueError("expected_json_object")
    return data


def _load_session_detail(
    ctx: scope.Scope,
    sid: str,
    host: str | None = None,
    reader: str | None = None,
    subagent: str | None = None,
    *,
    include_transcript: bool = True,
) -> dict:
    with scope.locked(ctx.directory):
        scope.materialize(ctx)
        with store.database(ctx.directory) as db:
            return session_viewer.session_detail(
                ctx,
                db,
                sid,
                host=host,
                reader=reader,
                subagent=subagent,
                include_transcript=include_transcript,
            )


def _hub_meta_path() -> Path:
    return scope.billy_home() / "ui-hub.json"


def _load_hub_meta() -> dict | None:
    p = _hub_meta_path()
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf8"))
        return data if isinstance(data, dict) else None
    except (ValueError, OSError):
        return None


def _save_hub_meta(bind_host: str, port: int) -> None:
    try:
        scope.billy_home().mkdir(parents=True, exist_ok=True, mode=0o700)
        scope.atomic(
            _hub_meta_path(),
            json.dumps({"pid": os.getpid(), "host": bind_host, "port": port}, ensure_ascii=False) + "\n",
        )
    except OSError:
        pass


def _clear_hub_meta(port: int | None = None) -> None:
    p = _hub_meta_path()
    try:
        if port is not None:
            meta = _load_hub_meta()
            if meta and meta.get("port") != port:
                return
        if p.exists():
            p.unlink()
    except OSError:
        pass


def _probe_hub(bind_host: str, port: int, timeout: float = 0.5) -> dict | None:
    url = f"http://{bind_host}:{port}/api/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf8"))
                if isinstance(data, dict) and data.get("app") == "24-billys" and data.get("mode") == "hub":
                    return data
    except (urllib.error.URLError, ValueError, OSError):
        return None
    return None


def _post_json(url: str, payload: dict, timeout: float = 1.5) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf8"))


def _assign_slug(project_path: str, slug_to_path: dict[str, str], path_to_slug: dict[str, str]) -> str:
    resolved = str(Path(project_path).resolve())
    if resolved in path_to_slug:
        return path_to_slug[resolved]
    base = Path(resolved).name.strip() or "project"
    base = base.replace("/", "-")
    if base in ("api", "index.html", "favicon.ico"):
        base = f"{base}-project"
    slug = base
    n = 2
    while slug in slug_to_path and slug_to_path[slug] != resolved:
        slug = f"{base}-{n}"
        n += 1
    slug_to_path[slug] = resolved
    path_to_slug[resolved] = slug
    return slug


def build_hub_server(
    initial_ctx: scope.Scope | None = None,
    *,
    bind_host: str = "127.0.0.1",
    port: int = DEFAULT_PORT,
    strict_port: bool = False,
) -> tuple[ThreadingHTTPServer, str, str]:
    """Create a single-port multi-project Spotlight UI Hub serving /<project-name>."""
    lock = threading.Lock()
    slug_to_path: dict[str, str] = {}
    path_to_slug: dict[str, str] = {}
    default_slug = ""

    # Seed from global registry first, then ensure initial_ctx is registered & set as default
    try:
        for proj_root in scope.registry().get("projects", []):
            p = Path(proj_root)
            if p.is_dir() and (p / ".billy").is_dir():
                _assign_slug(str(p), slug_to_path, path_to_slug)
    except OSError:
        pass

    if initial_ctx is not None and initial_ctx.project and initial_ctx.project != "*":
        default_slug = _assign_slug(initial_ctx.project, slug_to_path, path_to_slug)
    elif slug_to_path:
        default_slug = next(iter(slug_to_path))

    def _ctx_for_slug(slug: str) -> scope.Scope | None:
        with lock:
            proj_path = slug_to_path.get(slug)
        if not proj_path:
            return None
        p = Path(proj_path)
        if not (p / ".billy").is_dir():
            return None
        return scope.Scope(p / ".billy", str(p), False, "cli")

    def _load_state(ctx: scope.Scope) -> dict:
        with scope.locked(ctx.directory):
            scope.materialize(ctx)
            with store.database(ctx.directory) as db:
                return ui_state.collect_state(ctx, db, demo=False)

    def _run_search(ctx: scope.Scope, reader: str, q: str) -> dict:
        with scope.locked(ctx.directory):
            with store.database(ctx.directory) as db:
                return ui_state.search_memories_snapshot(ctx, db, reader, q)

    chosen_port = _pick_port(bind_host, port, strict=strict_port)
    base_url_holder = [f"http://{bind_host}:{chosen_port}"]

    class HubHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            return

        def _send(self, body: bytes, content_type: str, status: int = HTTPStatus.OK, extra_headers: dict | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            raw_path = parsed.path

            if raw_path == "/api/health":
                with lock:
                    projs = [
                        {"slug": s, "path": p, "url": f"{base_url_holder[0]}/{urllib.parse.quote(s)}"}
                        for s, p in slug_to_path.items()
                    ]
                payload = json.dumps({
                    "app": "24-billys",
                    "mode": "hub",
                    "pid": os.getpid(),
                    "port": self.server.server_address[1],
                    "projects": projs,
                }, ensure_ascii=False).encode("utf8")
                self._send(payload, "application/json; charset=utf-8")
                return

            if raw_path in ("/", "/index.html"):
                with lock:
                    target_slug = default_slug or (next(iter(slug_to_path)) if slug_to_path else "")
                if target_slug:
                    loc = "/" + urllib.parse.quote(target_slug)
                    if parsed.query:
                        loc += "?" + parsed.query
                    self._send(b"", "text/plain; charset=utf-8", HTTPStatus.FOUND, {"Location": loc})
                    return
                self._send(b'{"error":"no_projects_registered"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                return

            segs = [urllib.parse.unquote(s) for s in raw_path.strip("/").split("/") if s]
            if not segs:
                self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                return

            slug = segs[0]
            rest = "/" + "/".join(segs[1:]) if len(segs) > 1 else "/"
            ctx = _ctx_for_slug(slug)
            if ctx is None:
                self._send(b'{"error":"project_not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                return

            api_base = "/" + urllib.parse.quote(slug)
            if rest in ("/", "/index.html"):
                html_doc = render_html(_load_state(ctx), live=True, api_base=api_base).encode("utf8")
                self._send(html_doc, "text/html; charset=utf-8")
                return
            if rest == "/api/state":
                payload = json.dumps(_load_state(ctx), ensure_ascii=False).encode("utf8")
                self._send(payload, "application/json; charset=utf-8")
                return
            if rest == "/api/search":
                qs = urllib.parse.parse_qs(parsed.query)
                reader = (qs.get("reader") or ["role_billy"])[0]
                q = (qs.get("q") or [""])[0]
                try:
                    result = _run_search(ctx, reader, q)
                    self._send(json.dumps(result, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                except scope.Error as exc:
                    self._send(json.dumps({"error": str(exc)}).encode("utf8"), "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                return
            if rest == "/api/session":
                qs = urllib.parse.parse_qs(parsed.query)
                sid = (qs.get("sid") or [""])[0]
                host = (qs.get("host") or [None])[0]
                reader = (qs.get("reader") or [None])[0]
                subagent = (qs.get("subagent") or [None])[0]
                try:
                    result = _load_session_detail(
                        ctx, sid, host=host, reader=reader, subagent=subagent, include_transcript=True
                    )
                    self._send(json.dumps(result, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                except scope.Error as exc:
                    status = HTTPStatus.NOT_FOUND if str(exc) == "not_found" else HTTPStatus.BAD_REQUEST
                    self._send(json.dumps({"error": str(exc)}).encode("utf8"), "application/json; charset=utf-8", status)
                return

            self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/api/shutdown":
                self._send(b'{"stopping":true}', "application/json; charset=utf-8")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if parsed.path == "/api/register":
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(min(length, 65536)).decode("utf8", errors="replace")
                try:
                    body = json.loads(raw or "{}")
                    proj = str(Path(body.get("project") or "").resolve())
                except (ValueError, OSError):
                    self._send(b'{"error":"invalid_project"}', "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                    return
                if not (Path(proj) / ".billy").is_dir():
                    self._send(b'{"error":"not_initialized"}', "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                    return
                with lock:
                    slug = _assign_slug(proj, slug_to_path, path_to_slug)
                url = f"{base_url_holder[0]}/{urllib.parse.quote(slug)}"
                self._send(json.dumps({"slug": slug, "url": url}, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                return
            segs = [urllib.parse.unquote(s) for s in parsed.path.strip("/").split("/") if s]
            if len(segs) >= 3:
                slug = segs[0]
                rest = "/" + "/".join(segs[1:])
                ctx = _ctx_for_slug(slug)
                if ctx is None:
                    self._send(b'{"error":"project_not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)
                    return
                if rest in ("/api/handoff/status", "/api/role/state"):
                    try:
                        body = _read_json_body(self)
                        res = _mutate_handoff_status(ctx, body) if rest == "/api/handoff/status" else _mutate_role_state(ctx, body)
                        self._send(json.dumps(res, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                    except (ValueError, scope.Error) as exc:
                        self._send(json.dumps({"error": str(exc)}).encode("utf8"), "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                    return
            self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)

    server = ThreadingHTTPServer((bind_host, chosen_port), HubHandler)
    actual_port = server.server_address[1]
    base_url = f"http://{bind_host}:{actual_port}"
    base_url_holder[0] = base_url
    project_url = f"{base_url}/{urllib.parse.quote(default_slug)}" if default_slug else base_url
    return server, base_url, project_url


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
    port: int = DEFAULT_PORT,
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
            if parsed.path == "/api/session":
                qs = urllib.parse.parse_qs(parsed.query)
                sid = (qs.get("sid") or [""])[0]
                host = (qs.get("host") or [None])[0]
                reader = (qs.get("reader") or [None])[0]
                subagent = (qs.get("subagent") or [None])[0]
                try:
                    result = _load_session_detail(
                        ctx, sid, host=host, reader=reader, subagent=subagent, include_transcript=not demo
                    )
                    self._send(json.dumps(result, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                except scope.Error as exc:
                    status = HTTPStatus.NOT_FOUND if str(exc) == "not_found" else HTTPStatus.BAD_REQUEST
                    self._send(json.dumps({"error": str(exc)}).encode("utf8"), "application/json; charset=utf-8", status)
                return
            self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if not demo and parsed.path in ("/api/handoff/status", "/api/role/state"):
                try:
                    body = _read_json_body(self)
                    res = _mutate_handoff_status(ctx, body) if parsed.path == "/api/handoff/status" else _mutate_role_state(ctx, body)
                    self._send(json.dumps(res, ensure_ascii=False).encode("utf8"), "application/json; charset=utf-8")
                except (ValueError, scope.Error) as exc:
                    self._send(json.dumps({"error": str(exc)}).encode("utf8"), "application/json; charset=utf-8", HTTPStatus.BAD_REQUEST)
                return
            self._send(b'{"error":"not_found"}', "application/json; charset=utf-8", HTTPStatus.NOT_FOUND)

    chosen_port = _pick_port(bind_host, port, strict=strict_port)
    server = ThreadingHTTPServer((bind_host, chosen_port), Handler)
    actual_port = server.server_address[1]
    url = f"http://{bind_host}:{actual_port}"
    return server, url


def stop_hub(*, bind_host: str = "127.0.0.1", port: int | None = None) -> int:
    """Stop a running background 24 Billys UI Hub cleanly via /api/shutdown."""
    candidates: list[tuple[str, int]] = []
    if port is not None:
        candidates.append((bind_host, port))
    else:
        meta = _load_hub_meta()
        if meta and meta.get("port"):
            candidates.append((meta.get("host") or bind_host, int(meta["port"])))
        if (bind_host, DEFAULT_PORT) not in candidates:
            candidates.append((bind_host, DEFAULT_PORT))

    for h, p in candidates:
        if _probe_hub(h, p):
            try:
                _post_json(f"http://{h}:{p}/api/shutdown", {})
            except (urllib.error.URLError, OSError):
                pass
            _clear_hub_meta(port=p)
            print(f"Stopped 24 Billys Spotlight UI Hub at http://{h}:{p}")
            return 0

    _clear_hub_meta()
    print("No running 24 Billys Spotlight UI Hub found.")
    return 0


def serve(
    *,
    cwd: str | None = None,
    host: str | None = None,
    bind_host: str = "127.0.0.1",
    port: int = DEFAULT_PORT,
    strict_port: bool = False,
    demo: bool = False,
    open_browser: bool = True,
    foreground: bool = False,
    stop: bool = False,
    on_ready: Callable[[str], None] | None = None,
) -> int:
    """Start or reuse the single-port multi-project Pixel-Noir Spotlight UI Hub (default :9871/<project>)."""
    if stop:
        return stop_hub(bind_host=bind_host, port=port if strict_port else None)

    if demo:
        tmp_ctx = None
        try:
            tmp_ctx, ctx, replay_steps = ui_state.create_demo_workspace()
            server, url = build_server(
                ctx,
                bind_host=bind_host,
                port=port,
                strict_port=strict_port,
                demo=True,
                replay_steps=replay_steps,
            )
            if on_ready:
                on_ready(url)
            else:
                print(f"24 Billys Spotlight UI [DEMO] running at {url}")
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

    ctx = scope.resolve(cwd=cwd, host=host)

    # 1. Check if a 24 Billys Hub is already running on the target port (or recorded hub port)
    probe_ports = [port]
    if not strict_port:
        meta = _load_hub_meta()
        if meta and meta.get("port") and int(meta["port"]) not in probe_ports:
            probe_ports.append(int(meta["port"]))

    for cand_port in probe_ports:
        if _probe_hub(bind_host, cand_port):
            try:
                reg = _post_json(f"http://{bind_host}:{cand_port}/api/register", {"project": ctx.project})
                url = reg["url"]
                if on_ready:
                    on_ready(url)
                else:
                    print(f"24 Billys Spotlight UI [HUB] → {url}")
                if open_browser:
                    webbrowser.open(url)
                return 0
            except (urllib.error.URLError, KeyError, OSError):
                pass

    # 2. Foreground mode (also used by the spawned background daemon process)
    if foreground or on_ready is not None:
        server, base_url, project_url = build_hub_server(
            ctx,
            bind_host=bind_host,
            port=port,
            strict_port=strict_port,
        )
        actual_port = server.server_address[1]
        _save_hub_meta(bind_host, actual_port)
        if on_ready:
            on_ready(project_url)
        else:
            print(f"24 Billys Spotlight UI [HUB] running at {project_url}")
            print("Press Ctrl+C to stop.")
        if open_browser:
            threading.Timer(0.25, lambda: webbrowser.open(project_url)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
            _clear_hub_meta(port=actual_port)
        return 0

    # 3. Default lightweight background daemon mode: spawn once, share across all projects!
    cli_path = Path(__file__).resolve().parent / "billy_cli.py"
    cmd = [
        sys.executable,
        str(cli_path),
        "--project",
        ctx.project,
        "ui",
        "--foreground",
        "--no-open",
        "--host-addr",
        bind_host,
    ]
    if strict_port:
        cmd.extend(["--port", str(port)])

    popen_kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **popen_kwargs)

    # Wait briefly for the background Hub to bind and answer /api/health
    deadline = time.monotonic() + 4.0
    ready_port = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        check_ports = [port]
        if not strict_port:
            meta = _load_hub_meta()
            if meta and meta.get("port") and int(meta["port"]) not in check_ports:
                check_ports.insert(0, int(meta["port"]))
        for cp in check_ports:
            if _probe_hub(bind_host, cp, timeout=0.25):
                ready_port = cp
                break
        if ready_port is not None:
            break
        time.sleep(0.08)

    if ready_port is None:
        print(f"24 Billys error: failed to start Spotlight UI Hub on {bind_host}:{port}", file=sys.stderr)
        return 1

    reg = _post_json(f"http://{bind_host}:{ready_port}/api/register", {"project": ctx.project})
    project_url = reg["url"]
    print(f"24 Billys Spotlight UI [HUB] running at {project_url}")
    print("Run `billy ui --stop` to stop the background server.")
    if open_browser:
        webbrowser.open(project_url)
    return 0
