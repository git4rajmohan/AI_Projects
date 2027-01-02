"""Streamlit console for the Return & Fraud Prevention Agent.

Drives the FastAPI backend (``app/main.py``) end-to-end:

- **Customer desk** — start a new return (order picker from ``GET /orders``),
  then follow its status, photo-proof gate and outcome.
- **Manager approvals** — pending-approvals queue with approve/reject actions,
  plus the full returns list with a status filter.
- **Pipeline board** — fleet view across the agent's seven-step return flow,
  with the node-by-node audit trail from ``decision_log``.

No auth, no image upload, no auto-polling — manual refresh buttons only,
matching the backend's synchronous request/response style.

Run (from the ``return-agent/`` directory, backend already up on :8765)::

    streamlit run streamlit_app.py
"""
import html
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx
import streamlit as st

from workflow_ui import (
    photo_sub_label,
    render_workflow_selector,
    render_workflow_track,
    render_agent_flow_panel,
    _STAGE_LEGEND,
    detect_workflow,
)

st.set_page_config(
    page_title="Returns Desk · Return & Fraud Prevention Agent",
    page_icon=":material/assignment_return:",
    layout="wide",
    initial_sidebar_state="expanded",
)

_DEFAULT_API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8765")

_STATUS_LABELS: Dict[str, str] = {
    "pending": "Pending",
    "awaiting_photo": "Awaiting photo proof",
    "awaiting_approval": "Awaiting manager approval",
    "approved": "Approved",
    "completed": "Completed",
    "rejected": "Rejected",
    "denied_policy": "Denied by policy",
}

_STATUS_TONES: Dict[str, str] = {
    "pending": "neutral",
    "awaiting_photo": "warn",
    "awaiting_approval": "warn",
    "approved": "ok",
    "completed": "ok",
    "rejected": "bad",
    "denied_policy": "bad",
}

_ALL_STATUSES = [
    "pending",
    "awaiting_photo",
    "awaiting_approval",
    "approved",
    "rejected",
    "completed",
    "denied_policy",
]

_NEXT_ACTION_LABELS = {
    "submit_photo": "Submit photo",
    "await_manager": "Manager review",
    "none": "Complete",
    None: "—",
}

_CONDITION_LABELS: Dict[str, str] = {
    "damaged_defective": "Damaged / defective",
    "buyer_remorse": "Buyer's remorse",
    "unknown": "Not classified yet",
}

#: Fraud flag -> (plain-English rule, weight added to the score).
_FRAUD_RULES: Dict[str, Tuple[str, float]] = {
    "high_return_velocity": ("Customer has 3 or more returns in the last 30 days", 0.4),
    "no_photo_proof": ("Damaged claim with no photo after retries were exhausted", 0.4),
    "high_refund_amount": ("Refund amount above $500", 0.3),
}

PIPELINE_STAGES = ["Policy", "Classify", "Photo", "Fee", "Fraud", "Manager", "Refund"]

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,600..900&family=Public+Sans:wght@400;500;600;700&display=swap');
:root{
  --paper:#f3f5f7; --card:#ffffff; --ink:#16202a; --soft:#5c6b77; --muted:#8794a0;
  --line:#d5dde3; --line-soft:#e4eaef; --green:#007a5a; --green-dark:#005f46;
  --yellow:#ffd23f; --amber:#a15c00; --amber-bg:#fff3dc; --red:#b3245a; --red-bg:#fde9ef;
  --blue:#1d4ed8; --blue-bg:#e8efff; --display:'Archivo','Segoe UI',system-ui,sans-serif;
  --body:'Public Sans','Segoe UI',system-ui,sans-serif;
}
html, body, [class*="css"]{font-family:var(--body);}
[data-testid="stAppViewContainer"]{
  background-color:var(--paper);
  background-image:radial-gradient(#dde4ea 1px,transparent 1px);
  background-size:22px 22px; color:var(--ink);
}
[data-testid="stHeader"], [data-testid="stToolbar"]{display:none !important;}
.block-container{max-width:1200px;padding-top:1.4rem;padding-bottom:3rem;}
[data-testid="stSidebar"]{background:#fff;border-right:2px solid var(--ink);}
[data-testid="stSidebar"] > div:first-child{padding-top:1.1rem;}
.side-brand{display:flex;align-items:center;gap:11px;padding:2px 4px 16px;}
.side-mark{width:42px;height:42px;border-radius:11px;background:var(--green);color:#fff;display:flex;align-items:center;justify-content:center;font:900 15px var(--display);font-stretch:115%;flex:none;}
.side-brand b{display:block;font:800 17px var(--display);font-stretch:115%;line-height:1.15;color:var(--ink);}
.side-brand span{display:block;font-size:11px;color:var(--soft);line-height:1.3;margin-top:2px;}
.side-label{font-size:10.5px;font-weight:700;letter-spacing:.12em;color:var(--soft);margin:10px 0 6px;padding:0 2px;}
.side-home{display:inline-flex;align-items:center;gap:6px;margin:10px 2px 0;font-size:12.5px;font-weight:600;color:var(--soft);text-decoration:none;}
.side-home:hover{color:var(--green);}
[data-testid="stSidebar"] .stButton{margin-bottom:-4px;}
[data-testid="stSidebar"] .stButton > button{width:100%;justify-content:flex-start;text-align:left;padding:10px 13px;min-height:42px;border-radius:10px;font-weight:600;}
.stButton > button{border-radius:10px;font-family:var(--body);font-weight:600;min-height:42px;border:2px solid var(--ink);background:#fff;color:var(--ink);}
.stButton > button:hover{border-color:var(--green);color:var(--green);background:#f4fbf8;}
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"]{background:var(--green);border-color:var(--green);color:#fff;}
.stButton > button[kind="primary"]:hover, .stButton > button[data-testid="stBaseButton-primary"]:hover{background:var(--green-dark);border-color:var(--green-dark);color:#fff;}
label[data-testid="stWidgetLabel"] p, .stTextInput label p, .stTextArea label p, .stSelectbox label p, .stCheckbox label p{font-size:12.5px !important;font-weight:600 !important;color:#33414d !important;}
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea{
  border:2px solid var(--line) !important;border-radius:10px !important;background:#fff !important;
  color:var(--ink) !important;font-family:var(--body) !important;
}
[data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus{border-color:var(--green) !important;box-shadow:0 0 0 3px rgba(0,122,90,.14) !important;}
[data-testid="stTextInput"] > div, [data-testid="stTextArea"] > div{border:none !important;background:transparent !important;}
[data-testid="stSelectbox"] input{border:2px solid var(--line) !important;border-radius:10px !important;background:#fff !important;min-height:42px;color:var(--ink) !important;font-family:var(--body) !important;}
[data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]{background:var(--card);border:1.5px solid var(--line) !important;border-radius:16px;padding:16px 18px !important;box-shadow:0 1px 0 rgba(22,32,42,.03);}
[data-testid="stExpander"]{border:1.5px solid var(--line) !important;border-radius:14px !important;background:#fff !important;box-shadow:none !important;}
[data-testid="stExpander"] summary{padding:13px 16px !important;font-weight:600;color:var(--ink);}
[data-testid="stExpander"] summary:hover{color:var(--green);}
[data-testid="stDataFrame"]{border:1.5px solid var(--line);border-radius:12px;overflow:hidden;}
[data-testid="stAlert"]{border-radius:10px;}
hr{border-color:var(--line-soft) !important;}
/* ---------- page header ---------- */
.page-head{margin:2px 0 18px;}
.kicker{display:inline-block;font-size:10.5px;font-weight:700;letter-spacing:.13em;text-transform:uppercase;color:var(--green);}
.page-head h1{font:900 clamp(28px,4vw,40px)/1.05 var(--display);font-stretch:118%;letter-spacing:-.025em;margin:4px 0 6px;color:var(--ink);}
.page-head p{margin:0;color:#4e5d69;font-size:14.5px;max-width:70ch;}
.section-head{display:flex;align-items:baseline;gap:10px;margin:22px 0 10px;}
.section-head h2{font:800 21px var(--display);font-stretch:112%;letter-spacing:-.015em;margin:0;color:var(--ink);}
.section-head .sub{font-size:12.5px;color:var(--soft);}
/* ---------- status badge ---------- */
.status-badge{display:inline-flex;align-items:center;gap:7px;border-radius:999px;padding:5px 11px;font-size:12px;font-weight:700;white-space:nowrap;}
.status-badge i{width:7px;height:7px;border-radius:50%;background:currentColor;flex:none;}
.status-badge.ok{background:#e4f3ee;color:#006b50;}
.status-badge.warn{background:var(--amber-bg);color:#8a5000;}
.status-badge.bad{background:var(--red-bg);color:#96194a;}
.status-badge.neutral{background:#edf1f4;color:#4d5d6a;}
/* ---------- return detail panel ---------- */
.detail-head{display:flex;justify-content:space-between;gap:18px;align-items:flex-start;flex-wrap:wrap;margin-bottom:12px;}
.detail-title{font:800 22px/1.15 var(--display);font-stretch:112%;margin:3px 0 4px;color:var(--ink);}
.detail-meta{font-size:12.5px;color:var(--soft);}
.detail-meta .chip{display:inline-block;background:#f1f5f8;border:1px solid var(--line-soft);border-radius:6px;padding:1px 7px;font-size:11.5px;font-weight:600;color:#3e4e5b;margin-right:6px;}
.detail-right{display:flex;flex-direction:column;align-items:flex-end;gap:6px;}
.thread-id{font-family:ui-monospace,Consolas,monospace;font-size:11px;color:var(--soft);background:#f4f7f9;border:1px solid var(--line-soft);border-radius:6px;padding:3px 8px;}
.message-banner{border-radius:10px;padding:10px 13px;font-size:13.5px;margin:0 0 14px;border:1px solid var(--line);background:#f7f9fa;color:#34424e;}
.message-banner.ok{background:#eaf6f1;border-color:#b7e0cf;color:#005e47;}
.message-banner.warn{background:var(--amber-bg);border-color:#f0d29b;color:#7a4700;}
.message-banner.bad{background:var(--red-bg);border-color:#f1bcd0;color:#8e1845;}
/* ---------- workflow path strip ---------- */
.wf-bar{background:#fff;border:1.5px solid var(--line);border-radius:12px;padding:11px 14px;margin:2px 0 12px;}
.wf-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap;}
.wf-head b{font:700 14px var(--body);color:var(--ink);}
.wf-desc{margin:3px 0 9px;font-size:12.5px;color:var(--soft);}
.wf-pills{display:flex;flex-wrap:wrap;gap:6px;}
.wf-pill{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line-soft);background:#f7f9fa;color:#8794a0;border-radius:999px;padding:4px 10px;font-size:11.5px;font-weight:600;}
.wf-pill .wf-dot{width:6px;height:6px;border-radius:50%;background:currentColor;}
.wf-pill.active{background:var(--ink);border-color:var(--ink);color:#fff;}
.wf-pill.active .wf-dot{background:var(--yellow);}
/* ---------- flow rail ---------- */
.flow-wrap{overflow-x:auto;padding:4px 0 2px;}
.flow-rail{display:flex;align-items:flex-start;min-width:650px;padding:2px 2px 4px;}
.flow-step{flex:0 0 84px;display:flex;flex-direction:column;align-items:center;text-align:center;}
.flow-node{width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;font:700 12.5px var(--display);border:2px solid var(--line);background:#fff;color:#6b7885;}
.flow-step.done .flow-node{background:var(--green);border-color:var(--green);color:#fff;}
.flow-step.active .flow-node{background:var(--yellow);border-color:var(--ink);color:var(--ink);box-shadow:0 0 0 4px rgba(255,210,63,.38);}
.flow-step.fail .flow-node{background:var(--red);border-color:var(--red);color:#fff;}
.flow-step.skip .flow-node{border-style:dashed;color:#9aa7b2;background:#f8fafb;}
.flow-step.pending{opacity:.8;}
.flow-label{font-size:11.5px;font-weight:700;color:var(--ink);margin-top:6px;}
.flow-step.pending .flow-label,.flow-step.skip .flow-label{color:#6f7d89;}
.flow-sub{font-size:10px;color:var(--soft);margin-top:1px;min-height:13px;}
.flow-step.active .flow-sub{color:#8a5000;font-weight:700;}
.flow-line{flex:1 1 18px;min-width:16px;height:3px;border-radius:2px;background:var(--line);margin-top:16px;}
.flow-line.done{background:var(--green);}
.flow-line.fail{background:var(--red);}
.flow-line.active{background:linear-gradient(90deg,var(--green) 50%,var(--line) 50%);}
.flow-legend{display:flex;flex-wrap:wrap;gap:6px 15px;margin:8px 0 4px;font-size:11.5px;color:var(--soft);}
.flow-legend span{display:inline-flex;align-items:center;gap:5px;}
.flow-legend .lg{display:inline-block;width:8px;height:8px;border-radius:50%;}
.flow-legend .lg.done{background:var(--green);} .flow-legend .lg.active{background:var(--yellow);border:1px solid var(--ink);}
.flow-legend .lg.pending{background:#fff;border:1.5px solid var(--line);} .flow-legend .lg.skip{background:#fff;border:1.5px dashed #aab7c1;}
.flow-legend .lg.fail{background:var(--red);}
/* ---------- stat grid ---------- */
.stat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0;}
.stat-grid.three{grid-template-columns:repeat(3,minmax(0,1fr));}
.stat-grid.five{grid-template-columns:repeat(5,minmax(0,1fr));margin:4px 0 18px;}
.stat{border:1.5px solid var(--line);border-radius:12px;padding:10px 12px;background:#fff;}
.stat-label{font-size:10.5px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--soft);}
.stat-value{font:800 19px/1.2 var(--display);font-stretch:112%;color:var(--ink);margin-top:4px;}
.stat-note{font-size:10.5px;color:var(--soft);margin-top:2px;}
.stat.highlight{border-color:var(--ink);box-shadow:3px 3px 0 var(--yellow);}
.stat.warn .stat-value{color:#8a5000;} .stat.bad .stat-value{color:#96194a;} .stat.ok .stat-value{color:var(--green);}
/* ---------- AI / risk / audit panels ---------- */
.ai-panel{border:1.5px solid var(--line);border-radius:12px;padding:11px 14px;background:#fff;margin:10px 0;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline;}
.ai-panel b{font-weight:700;} .ai-panel .muted{font-size:12px;color:var(--soft);}
.risk-panel{border:1.5px solid var(--line);border-radius:12px;padding:13px 15px;background:#fff;margin:10px 0;}
.risk-top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:8px;}
.risk-score{font:800 18px var(--display);font-stretch:112%;}
.risk-meter{position:relative;height:9px;border-radius:999px;background:#edf1f4;overflow:visible;margin:4px 0 8px;}
.risk-fill{height:100%;border-radius:999px;background:var(--green);}
.risk-fill.warn{background:#d58b00;} .risk-fill.bad{background:var(--red);}
.risk-thresh{position:absolute;top:-4px;bottom:-4px;left:70%;width:2px;background:var(--ink);border-radius:2px;}
.risk-rules{margin:6px 0 0;padding:0;list-style:none;font-size:12.5px;color:#3f4d59;}
.risk-rules li{display:flex;justify-content:space-between;gap:12px;padding:5px 0;border-top:1px dashed var(--line-soft);}
.risk-rules .flag{font-family:ui-monospace,Consolas,monospace;font-size:11px;color:var(--soft);}
.risk-foot{font-size:11.5px;color:var(--soft);margin-top:8px;}
.notes-box{border-left:3px solid var(--yellow);padding:7px 12px;background:#fffdf4;border-radius:0 8px 8px 0;font-size:13px;margin:8px 0;}
.callout{border-radius:10px;padding:9px 12px;font-size:13px;margin:10px 0;border:1px solid #f0d29b;background:var(--amber-bg);color:#744400;}
.callout.blue{border-color:#c3d4f8;background:var(--blue-bg);color:#183f8f;}
.audit-title{font-size:11px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--soft);margin:12px 0 6px;}
.audit-list{margin:0;padding:0;list-style:none;}
.audit-list li{display:flex;gap:10px;padding:6px 0;border-top:1px dashed var(--line-soft);font-size:12.5px;color:#34424e;}
.audit-list li:first-child{border-top:none;}
.audit-num{flex:none;width:20px;height:20px;border-radius:50%;background:#eef2f5;color:#4d5d6a;font-size:10.5px;font-weight:700;display:flex;align-items:center;justify-content:center;margin-top:1px;}
.empty-state{border:1.5px dashed var(--line);background:#fff;border-radius:14px;padding:26px 18px;text-align:center;color:var(--soft);font-size:13.5px;}
.empty-state b{display:block;font:800 17px var(--display);color:var(--ink);margin-bottom:4px;}
.order-preview{border:1.5px solid var(--line);border-radius:10px;padding:9px 12px;background:#f8fafb;margin:4px 0 8px;font-size:12.5px;color:#41505c;}
.order-preview b{color:var(--ink);}
.photo-gate{border:1.5px solid #f0d29b;background:#fffaf0;border-radius:12px;padding:12px 14px;margin-top:10px;}
.photo-gate .pg-title{font-weight:700;color:#744400;margin-bottom:2px;}
.photo-gate .pg-sub{font-size:12px;color:#8a6a2a;margin-bottom:6px;}
/* ---------- sidebar live workflow ---------- */
.side-flow{border-top:1.5px solid var(--line-soft);margin-top:14px;padding-top:12px;}
.sf-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;}
.sf-sub{font-size:10.5px;color:var(--soft);font-family:ui-monospace,Consolas,monospace;}
.sf-trigger,.sf-output{border:1.5px solid var(--ink);border-radius:10px;padding:8px 10px;background:#fff;display:flex;flex-direction:column;gap:1px;}
.sf-trigger b,.sf-output b{font-size:12.5px;color:var(--ink);}
.sf-mini{font-size:9px;font-weight:800;letter-spacing:.1em;color:var(--soft);}
.sf-trigger-sub{font-size:10.5px;color:var(--soft);line-height:1.3;word-break:break-word;}
.sf-list{display:flex;flex-direction:column;gap:4px;margin:6px 0;position:relative;}
.sf-row{display:grid;grid-template-columns:10px 16px 1fr auto;gap:6px;align-items:center;border:1px solid var(--line-soft);border-radius:8px;padding:5px 8px;background:#fff;font-size:11.5px;color:#5d6b77;}
.sf-row .sf-dot{width:7px;height:7px;border-radius:50%;background:#c8d2da;justify-self:center;}
.sf-row .sf-icon{width:13px;height:13px;stroke:#8794a0;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;}
.sf-row .sf-name{font-weight:600;}
.sf-row .sf-state{font-size:10px;font-weight:700;color:#8794a0;}
.sf-row .sf-desc{grid-column:1 / -1;font-size:10.5px;font-weight:400;color:#8a6a2a;line-height:1.3;padding-top:1px;}
.sf-row.done{border-color:#b7e0cf;background:#f2fbf7;} .sf-row.done .sf-dot{background:var(--green);} .sf-row.done .sf-icon{stroke:var(--green);} .sf-row.done .sf-state{color:var(--green);}
.sf-row.active{border-color:var(--ink);background:#fffdf2;box-shadow:0 0 0 2px rgba(255,210,63,.45);} .sf-row.active .sf-dot{background:var(--yellow);border:1px solid var(--ink);} .sf-row.active .sf-icon{stroke:var(--ink);} .sf-row.active .sf-state{color:#8a5000;}
.sf-row.fail{border-color:#f1bcd0;background:#fff5f8;} .sf-row.fail .sf-dot{background:var(--red);} .sf-row.fail .sf-icon{stroke:var(--red);} .sf-row.fail .sf-state{color:var(--red);}
.sf-row.skip{opacity:.55;} .sf-row.skip .sf-dot{background:transparent;border:1px dashed #aab7c1;}
.sf-row.pending{opacity:.75;}
.sf-output.done{border-color:var(--green);background:#f2fbf7;} .sf-output.fail{border-color:var(--red);background:#fff5f8;}

/* ---------- owner / actor clarity ---------- */
.flow-step{flex:0 0 94px;}
.flow-rail{min-width:740px;}
.flow-actor{font-size:9px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;margin-top:2px;color:#8794a0;}
.flow-actor.customer{color:#a15c00;} .flow-actor.company{color:#b3245a;} .flow-actor.ai{color:#1d4ed8;}
.flow-step.active .flow-actor{font-weight:900;}
.owner-bar{display:flex;flex-wrap:wrap;align-items:center;gap:7px 10px;border:1.5px solid var(--line);border-radius:11px;padding:10px 13px;background:#fff;margin:0 0 12px;}
.owner-chip{border-radius:999px;padding:3px 10px;font-size:11.5px;font-weight:700;background:#edf1f4;color:#3e4e5b;}
.owner-chip.customer{background:var(--amber-bg);color:#8a5000;}
.owner-chip.company{background:var(--red-bg);color:#96194a;}
.owner-chip.system{background:#edf1f4;color:#3e4e5b;}
.owner-step{font-size:12.5px;color:#3f4d59;flex:1 1 220px;}
.customer-note{background:#f2fbf7;border:1px solid #b7e0cf;border-radius:10px;padding:10px 13px;font-size:13px;color:#005e47;margin:10px 0 2px;}
.side-note{font-size:11px;line-height:1.4;color:var(--soft);padding:2px 2px 6px;}
.sf-actor{font-style:normal;font-size:8.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;margin-left:5px;padding:1px 4px;border-radius:4px;background:#f1f5f8;color:#6f7d89;vertical-align:1px;}
.sf-actor.customer{background:var(--amber-bg);color:#8a5000;}
.sf-actor.company{background:var(--red-bg);color:#96194a;}
.sf-actor.ai{background:var(--blue-bg);color:#1d4ed8;}
.photo-hint{font-size:12px;color:#8a6a2a;margin:-2px 0 6px;}
[class*="st-key-reject_"] button{background:#fff !important;border-color:var(--red) !important;color:#96194a !important;}
[class*="st-key-reject_"] button:hover{background:var(--red) !important;border-color:var(--red) !important;color:#fff !important;}
button:disabled{opacity:.45 !important;cursor:not-allowed !important;}
/* ---------- responsive ---------- */
@media(max-width:900px){
  .stat-grid,.stat-grid.five{grid-template-columns:repeat(3,minmax(0,1fr));}
  .stat-grid.three{grid-template-columns:repeat(2,minmax(0,1fr));}
}
@media(max-width:640px){
  .block-container{padding-left:14px;padding-right:14px;}
  .stat-grid,.stat-grid.three,.stat-grid.five{grid-template-columns:repeat(2,minmax(0,1fr));}
  .flow-rail{min-width:620px;}
}
"""


st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# HTTP helpers — never raise; return None on failure so callers can guard.
# ---------------------------------------------------------------------------
def api_get(path: str) -> Optional[Any]:
    """GET ``{api_base}{path}``; show st.error and return None on failure."""
    base = st.session_state.get("api_base", _DEFAULT_API_BASE).rstrip("/")
    try:
        resp = httpx.get(f"{base}{path}", timeout=30.0)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail", exc.response.text)
        except Exception:
            detail = exc.response.text
        st.error(f"API {path} → HTTP {exc.response.status_code}: {detail}")
        return None
    except Exception as exc:
        st.error(f"API GET {path} failed: {exc}")
        return None


def api_post(path: str, json: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    """POST ``{api_base}{path}``; show st.error and return None on failure."""
    base = st.session_state.get("api_base", _DEFAULT_API_BASE).rstrip("/")
    try:
        resp = httpx.post(f"{base}{path}", json=json or {}, timeout=60.0)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.json().get("detail", exc.response.text)
        st.error(f"API {path} → HTTP {exc.response.status_code}: {detail}")
        return None
    except Exception as exc:
        st.error(f"API POST {path} failed: {exc}")
        return None


def format_money(value: Optional[float]) -> str:
    """``$899.00`` or ``—`` when None."""
    return f"${value:,.2f}" if value is not None else "—"


def status_chip(status: str) -> str:
    """HTML status badge with a human-readable label."""
    label = _STATUS_LABELS.get(status, status)
    tone = _STATUS_TONES.get(status, "neutral")
    return f'<span class="status-badge {tone}"><i></i>{html.escape(label)}</span>'


def _classify_detail(log: List[str]) -> Optional[str]:
    """The '(...)' detail from the newest 'classified as' audit entry."""
    for entry in reversed(log or []):
        if "classified as" in entry:
            start = entry.rfind("(")
            end = entry.rfind(")")
            if start != -1 and end != -1 and end > start:
                return entry[start + 1 : end]
    return None


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-head"><span class="kicker">{html.escape(eyebrow)}</span>'
        f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>",
        unsafe_allow_html=True,
    )


def section_head(title: str, sub: str = "") -> None:
    sub_html = f'<span class="sub">{html.escape(sub)}</span>' if sub else ""
    st.markdown(
        f'<div class="section-head"><h2>{html.escape(title)}</h2>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def render_fraud_math(r: Dict[str, Any]) -> None:
    """Show how the fraud score was built: rule x weight per flag + threshold."""
    score = r.get("fraud_score")
    if score is None:
        st.markdown(
            '<div class="risk-panel"><span class="kicker">FRAUD CHECK</span>'
            '<div class="risk-foot">Not computed yet — the workflow has not reached the fraud step.</div></div>',
            unsafe_allow_html=True,
        )
        return

    flags = r.get("fraud_flags") or []
    if score >= 0.7:
        fill_cls, tone = "risk-fill bad", "bad"
    elif score > 0:
        fill_cls, tone = "risk-fill warn", "warn"
    else:
        fill_cls, tone = "risk-fill", "ok"
    pct = max(0, min(100, int(round(float(score) * 100))))

    if flags:
        items = []
        for flag in flags:
            rule, weight = _FRAUD_RULES.get(flag, (flag, 0.0))
            items.append(
                f'<li><span>{html.escape(rule)} <span class="flag">{html.escape(flag)}</span></span>'
                f"<b>+{weight:.2f}</b></li>"
            )
        rules_html = f'<ul class="risk-rules">{"".join(items)}</ul>'
    else:
        rules_html = '<div class="risk-foot">No fraud rules triggered — score stays at 0.00.</div>'

    st.markdown(
        f'<div class="risk-panel">'
        f'<div class="risk-top"><span class="kicker">FRAUD RISK</span>'
        f'<span class="risk-score">{float(score):.2f}</span></div>'
        f'<div class="risk-meter" role="img" aria-label="Fraud score {pct}% of 1.00">'
        f'<div class="{fill_cls}" style="width:{pct}%"></div><div class="risk-thresh" title="Manager gate at 0.70"></div></div>'
        f"{rules_html}"
        '<div class="risk-foot">Manager gate triggers at score ≥ 0.70 or refund above $200.00.</div>'
        "</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Return detail panel (shared by Customer and Manager)
# ---------------------------------------------------------------------------
def owner_info(r: Dict[str, Any]) -> Tuple[str, str, str]:
    """Who acts next on this return: (owner label, css class, next-step text)."""
    status = r.get("status")
    if status == "awaiting_photo":
        return ("Customer", "customer", "Add a photo of the damaged item so the return can continue.")
    if status == "awaiting_approval":
        return ("Company · Manager", "company", "No action needed from the customer — a manager is reviewing this refund.")
    if status == "pending":
        return ("System", "system", "The workflow is processing this return.")
    if status in ("completed", "approved"):
        return ("Closed", "system", "Refund processed — nothing further is needed.")
    if status == "rejected":
        return ("Closed", "system", "A manager rejected this return — see the note below.")
    if status == "denied_policy":
        return ("Closed", "system", "Denied by policy — no refund is issued.")
    return ("System", "system", "")


def _owner_bar(r: Dict[str, Any], mode: str = "customer") -> str:
    owner, tone, step = owner_info(r)
    status = r.get("status")
    if mode == "manager":
        if status == "awaiting_approval":
            step = "Decision required: approve or reject this refund using the buttons below."
        elif status == "awaiting_photo":
            step = "Waiting for the customer to upload photo proof."
        elif status in ("completed", "approved"):
            step = "Completed — refund processed."
        elif status == "rejected":
            step = "Closed — rejected by a manager."
    return (
        '<div class="owner-bar"><span class="kicker">WHO ACTS NEXT</span>'
        f'<span class="owner-chip {tone}">{html.escape(owner)}</span>'
        f'<span class="owner-step">{html.escape(step)}</span></div>'
    )


def render_return_details(r: Dict[str, Any], mode: str = "customer") -> None:
    """Return detail panel. ``mode='customer'`` hides internal risk/fraud details."""
    status = r.get("status", "pending")
    tid = r.get("thread_id", "")
    order_id = r.get("order_id") or "—"
    item_id = r.get("item_id") or "—"
    reason = r.get("reason_text") or "—"
    tone = _STATUS_TONES.get(status, "neutral")

    st.markdown(
        f'<div class="detail-head"><div>'
        f'<span class="kicker">RETURN REQUEST</span>'
        f'<div class="detail-title">Order {html.escape(str(order_id))} · {html.escape(str(item_id))}</div>'
        f'<div class="detail-meta"><span class="chip">Reason</span>{html.escape(str(reason))}</div>'
        f'</div><div class="detail-right">{status_chip(status)}'
        f'<span class="thread-id" title="Thread ID">{html.escape(str(tid)[:8])}…</span></div></div>',
        unsafe_allow_html=True,
    )
    if r.get("message"):
        st.markdown(
            f'<div class="message-banner {tone}">{html.escape(str(r["message"]))}</div>',
            unsafe_allow_html=True,
        )

    stages = stage_statuses(r)
    render_workflow_track(stages, subs={"Photo": photo_sub_label(r)})
    st.markdown(_owner_bar(r, mode), unsafe_allow_html=True)

    condition = r.get("item_condition")
    detail = _classify_detail(r.get("decision_log") or [])

    if mode == "customer":
        refund_label = "Refund"
        refund_note = "paid" if status in ("completed", "approved") else "after approval"
        st.markdown(
            '<div class="stat-grid three">'
            f'<div class="stat highlight"><div class="stat-label">{refund_label}</div><div class="stat-value">{format_money(r.get("refund_amount"))}</div><div class="stat-note">{refund_note}</div></div>'
            f'<div class="stat"><div class="stat-label">Shipping fee</div><div class="stat-value">{format_money(r.get("shipping_fee"))}</div><div class="stat-note">damaged $0.00 · remorse $5.99</div></div>'
            f'<div class="stat"><div class="stat-label">Issue type</div><div class="stat-value">{html.escape(_CONDITION_LABELS.get(condition, condition or "—"))}</div><div class="stat-note">classified from your description</div></div>'
            "</div>",
            unsafe_allow_html=True,
        )
        if r.get("manager_note"):
            st.markdown(
                f'<div class="notes-box"><b>Note from the review team:</b> {html.escape(str(r["manager_note"]))}</div>',
                unsafe_allow_html=True,
            )
        return

    next_label = _NEXT_ACTION_LABELS.get(r.get("next_action"), r.get("next_action") or "—")
    fraud = r.get("fraud_score")
    fraud_cls = ""
    if fraud is not None:
        fraud_cls = "bad" if fraud >= 0.7 else ("warn" if fraud > 0 else "ok")
    flags = r.get("fraud_flags") or []
    st.markdown(
        '<div class="stat-grid">'
        f'<div class="stat highlight"><div class="stat-label">Refund</div><div class="stat-value">{format_money(r.get("refund_amount"))}</div><div class="stat-note">after shipping fee</div></div>'
        f'<div class="stat"><div class="stat-label">Shipping fee</div><div class="stat-value">{format_money(r.get("shipping_fee"))}</div><div class="stat-note">damaged $0.00 · remorse $5.99</div></div>'
        f'<div class="stat {fraud_cls}"><div class="stat-label">Fraud score</div><div class="stat-value">{f"{fraud:.2f}" if fraud is not None else "—"}</div><div class="stat-note">{"gate at ≥ 0.70" if fraud is not None else "not reached yet"}</div></div>'
        f'<div class="stat"><div class="stat-label">Next action</div><div class="stat-value">{html.escape(str(next_label))}</div><div class="stat-note">{len(flags)} fraud flag(s)</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )

    ai_html = (
        '<div class="ai-panel"><span class="kicker">AI CLASSIFICATION</span>'
        f'<b>{html.escape(_CONDITION_LABELS.get(condition, condition or "—"))}</b>'
    )
    if detail:
        ai_html += f'<span class="muted">via {html.escape(detail)}</span>'
    ai_html += (
        '<span class="muted">Damaged → $0.00 fee + photo proof · Buyer\'s remorse → flat $5.99 fee</span></div>'
    )
    st.markdown(ai_html, unsafe_allow_html=True)

    if fraud is not None:
        render_fraud_math(r)
    if r.get("manager_note"):
        st.markdown(
            f'<div class="notes-box"><b>Manager note:</b> {html.escape(str(r["manager_note"]))}</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Sidebar — brand, navigation, connection
# ---------------------------------------------------------------------------
if "view" not in st.session_state:
    st.session_state["view"] = "Customer"

with st.sidebar:
    st.markdown(
        '<div class="side-brand"><div class="side-mark">RA</div>'
        "<div><b>Returns Desk</b><span>Return &amp; Fraud Prevention Agent</span></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown('<div class="side-label">SWITCH VIEW</div>', unsafe_allow_html=True)
    view = st.session_state["view"]
    for key, label in (("Customer", "Customer desk"), ("Manager", "Manager approvals"), ("Pipeline", "Pipeline board")):
        if st.button(label, key=f"nav_{key}", type="primary" if key == view else "secondary", use_container_width=True):
            st.session_state["view"] = key
            st.rerun()
    st.markdown('<div class="side-note">Customer = their return only · Manager = company decisions · Pipeline = all returns</div>', unsafe_allow_html=True)
    st.markdown('<a class="side-home" href="https://rajmohan.online/">&larr; rajmohan.online</a>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Customer desk
# ---------------------------------------------------------------------------
def customer_view() -> None:
    page_header(
        "CUSTOMER VIEW",
        "Start or track a return",
        "Pick an order, tell us what happened, add a photo if you have one, and follow what happens next.",
    )

    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        with st.container(border=True):
            st.markdown('<span class="kicker">STEP 1 · NEW RETURN</span>', unsafe_allow_html=True)
            orders = st.session_state.get("orders")
            if orders is None:
                orders = api_get("/orders")
                st.session_state["orders"] = orders

            if not orders:
                st.warning("No orders available — check the backend connection.")
            else:
                def order_label(o: Dict[str, Any]) -> str:
                    return f"{o['order_id']} · {o['item_name']} · ${o['item_value']:,.2f}"

                choice = st.selectbox(
                    "Order",
                    orders,
                    format_func=order_label,
                    index=None,
                    placeholder="Select the order to return…",
                )
                if choice is not None:
                    st.markdown(
                        '<div class="order-preview">'
                        f"<b>{html.escape(choice['item_name'])}</b> · {format_money(choice['item_value'])}"
                        f" · ordered {html.escape(str(choice['order_date']))}"
                        f"<br>Item <code>{html.escape(str(choice['item_id']))}</code> · Order <code>{html.escape(str(choice['order_id']))}</code>"
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    reason = st.text_area("What is wrong with the item?", height=100, placeholder="e.g. The screen arrived cracked")
                    photo_choice = st.radio(
                        "Do you have a photo of the damage?",
                        ["No — not right now", "Yes — I have one"],
                        horizontal=True,
                        key="new_photo_choice",
                    )
                    upload = None
                    photo_url = None
                    photo_ok = False
                    if photo_choice.startswith("Yes"):
                        upload = st.file_uploader("Upload a photo", type=["png", "jpg", "jpeg", "webp"], key="new_photo_upload")
                        photo_url = st.text_input(
                            "Or paste an image link",
                            placeholder="https://example.com/damage-photo.jpg",
                            key="new_photo_url",
                        )
                        st.caption("Add a file **or** a link — either one counts as photo proof.")
                        photo_ok = bool(upload or (photo_url or "").strip())
                    else:
                        st.caption("No problem — if the reason is a damaged item, we will pause the return and ask for a photo (up to 3 attempts).")

                    if st.button("Submit return", type="primary", use_container_width=True):
                        if not reason.strip():
                            st.error("Please describe what is wrong with the item.")
                        elif photo_choice.startswith("Yes") and not photo_ok:
                            st.error("Add a photo file or an image link, or choose “No — not right now”.")
                        else:
                            photo_provided = photo_choice.startswith("Yes")
                            photo_value = None
                            if photo_provided:
                                photo_value = f"uploaded://{upload.name}" if upload else (photo_url or "").strip() or None
                            resp = api_post(
                                "/returns",
                                json={
                                    "order_id": choice["order_id"],
                                    "item_id": choice["item_id"],
                                    "reason_text": reason.strip(),
                                    "photo_provided": photo_provided,
                                    "photo_url": photo_value,
                                },
                            )
                            if resp is not None:
                                st.session_state["last_thread_id"] = resp["thread_id"]
                                st.session_state["last_response"] = resp
                                st.session_state["tracked"] = resp
                                st.rerun()

    with right:
        with st.container(border=True):
            st.markdown('<span class="kicker">TRACK A RETURN</span>', unsafe_allow_html=True)
            st.caption("Already started a return? Paste the thread ID shown on your return card to see its latest status.")
            thread_id = st.text_input(
                "Thread ID",
                value=st.session_state.get("last_thread_id", ""),
                placeholder="e.g. 40641b9e-7821-4aa4-b18a-2ce1cd6132e0",
            )
            b1, b2 = st.columns(2)
            lookup = b1.button("Show my return", type="primary", use_container_width=True)
            refresh = b2.button("Refresh status", use_container_width=True)

            if (lookup or refresh) and thread_id.strip():
                current = api_get(f"/returns/{thread_id.strip()}")
                if current is not None:
                    st.session_state["tracked"] = current

    detail = st.session_state.get("tracked") or st.session_state.get("last_response")
    if detail is not None:
        section_head("Your return", "Follow each step and see who acts next")
        with st.container(border=True):
            render_return_details(detail, mode="customer")
            if detail.get("status") == "awaiting_photo":
                attempt = _photo_attempt_detail(detail) or ""
                st.markdown(
                    '<div class="photo-gate">'
                    '<div class="pg-title">Add a photo of the damage</div>'
                    f'<div class="pg-sub">{html.escape(attempt[:1].upper() + attempt[1:] if attempt else "Attempt 1 of 3")} · Upload a photo file or paste an image link, then click <b>Send photo proof</b>. '
                    'If you cannot provide a photo, use the second button — that uses one of your 3 attempts and the return may need manager review.</div>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                p_upload = st.file_uploader("Upload a photo", type=["png", "jpg", "jpeg", "webp"], key="resubmit_photo_upload")
                p_url = st.text_input(
                    "Or paste an image link",
                    placeholder="https://example.com/damage-photo.jpg",
                    key="resubmit_photo_url",
                )
                has_proof = bool(p_upload or p_url.strip())
                if not has_proof:
                    st.markdown('<div class="photo-hint">Add a photo file or an image link to enable <b>Send photo proof</b>.</div>', unsafe_allow_html=True)
                c1, c2 = st.columns([1, 1.25])
                if c1.button("Send photo proof", type="primary", disabled=not has_proof, key="submit_photo_btn", use_container_width=True):
                    value = f"uploaded://{p_upload.name}" if p_upload else p_url.strip()
                    resp = api_post(
                        f"/returns/{detail['thread_id']}/photo",
                        json={"photo_provided": True, "photo_url": value},
                    )
                    if resp is not None:
                        st.session_state["tracked"] = resp
                        if st.session_state.get("last_response", {}).get("thread_id") == resp.get("thread_id"):
                            st.session_state["last_response"] = resp
                        st.rerun()
                if c2.button("I don't have a photo — continue without proof", key="no_photo_btn", use_container_width=True):
                    resp = api_post(
                        f"/returns/{detail['thread_id']}/photo",
                        json={"photo_provided": False, "photo_url": None},
                    )
                    if resp is not None:
                        st.session_state["tracked"] = resp
                        if st.session_state.get("last_response", {}).get("thread_id") == resp.get("thread_id"):
                            st.session_state["last_response"] = resp
                        st.rerun()


# ---------------------------------------------------------------------------
# Manager approvals
# ---------------------------------------------------------------------------
def _invalidate_return_caches() -> None:
    """Drop cached queue/list data so the next render refetches from the API."""
    st.session_state.pop("pending_queue", None)
    st.session_state.pop("pipeline_rows", None)
    for key in list(st.session_state.keys()):
        if key.startswith("all_returns_"):
            del st.session_state[key]


def manager_view() -> None:
    page_header(
        "MANAGER VIEW · COMPANY APPROVALS",
        "Manager approvals",
        "Returns paused at the human gate — high-value refunds or elevated fraud risk.",
    )

    last_result = st.session_state.pop("manager_result", None)
    if last_result:
        st.success(last_result)

    top_l, top_r = st.columns([4, 1])
    if top_r.button("Refresh queue", key="refresh_queue", use_container_width=True):
        st.session_state.pop("pending_queue", None)

    if "pending_queue" not in st.session_state:
        st.session_state["pending_queue"] = api_get("/returns?status=awaiting_approval") or []
    pending = st.session_state["pending_queue"]

    if not pending:
        st.markdown(
            '<div class="empty-state"><b>All clear</b>No returns are waiting for a manager decision.</div>',
            unsafe_allow_html=True,
        )
    else:
        for r in pending:
            with st.container(border=True):
                render_return_details(r, mode="manager")
                note = st.text_input("Manager note (optional)", key=f"note_{r['thread_id']}")
                a, rej = st.columns(2)
                if a.button("Approve refund", type="primary", key=f"approve_{r['thread_id']}", use_container_width=True):
                    resp = api_post(
                        f"/returns/{r['thread_id']}/approve",
                        json={"manager_note": note or None},
                    )
                    if resp is not None:
                        st.session_state["manager_result"] = (
                            f"Approved {r.get('order_id')} ({r['thread_id'][:8]}…) → {resp['status']} · refund {format_money(resp.get('refund_amount'))}"
                        )
                        _invalidate_return_caches()
                        st.rerun()
                if rej.button("Reject refund", key=f"reject_{r['thread_id']}", use_container_width=True):
                    resp = api_post(
                        f"/returns/{r['thread_id']}/reject",
                        json={"manager_note": note or None},
                    )
                    if resp is not None:
                        st.session_state["manager_result"] = (
                            f"Rejected {r.get('order_id')} ({r['thread_id'][:8]}…) → {resp['status']}"
                        )
                        _invalidate_return_caches()
                        st.rerun()

    section_head("All returns", "Full history across every status")
    c1, c2 = st.columns([2, 1])
    with c1:
        filter_status = st.selectbox("Filter by status", ["(all)"] + _ALL_STATUSES, key="all_returns_filter")
    with c2:
        st.write("")
        if st.button("Refresh list", key="refresh_all", use_container_width=True):
            for key in list(st.session_state.keys()):
                if key.startswith("all_returns_"):
                    del st.session_state[key]

    cache_key = f"all_returns_{filter_status}"
    if cache_key not in st.session_state:
        path = "/returns" if filter_status == "(all)" else f"/returns?status={filter_status}"
        st.session_state[cache_key] = api_get(path) or []
    rows = st.session_state[cache_key]

    if rows:
        table = [
            {
                "Thread": r["thread_id"][:8] + "…",
                "Status": _STATUS_LABELS.get(r["status"], r["status"]),
                "Order": r.get("order_id"),
                "Item": r.get("item_id"),
                "Refund": format_money(r.get("refund_amount")),
                "Fraud": r.get("fraud_score") if r.get("fraud_score") is not None else "—",
            }
            for r in rows
        ]
        st.dataframe(table, use_container_width=True, hide_index=True)
    else:
        st.markdown(
            '<div class="empty-state"><b>No matches</b>No returns match this status filter.</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Pipeline board — fleet view across the seven-stage state machine
# ---------------------------------------------------------------------------
def stage_statuses(r: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Derive per-stage state for one return from its status + decision_log.

    Stage states: done / active / pending / skip / fail.
    """
    log = r.get("decision_log") or []
    text = " | ".join(log)
    status = r["status"]

    photo_needed = "photo proof required" in text
    photo_upfront = bool(r.get("photo_provided"))
    gate_needed = "manager approval required" in text
    denied = status == "denied_policy"

    if denied:
        return [(s, "fail" if s == "Policy" else "skip") for s in PIPELINE_STAGES]

    policy = "done" if (
        "validated" in text or "not found" in text or "outside the" in text
    ) else "pending"
    classify = "done" if "classified as" in text else "pending"

    if photo_needed:
        if status == "awaiting_photo":
            photo = "active"
        elif "photo resubmission" in text or "retries exhausted" in text:
            photo = "done"
        else:
            photo = "pending"
    elif photo_upfront:
        photo = "done"
    else:
        photo = "skip"

    fee = "done" if "shipping fee" in text else "pending"
    fraud = "done" if "fraud score" in text else "pending"

    if status == "awaiting_approval":
        manager = "active"
    elif not gate_needed:
        manager = "skip"
    elif status == "rejected":
        manager = "fail"
    else:
        manager = "done"

    if "processed successfully" in text:
        refund = "done"
    elif status == "rejected":
        refund = "skip"
    else:
        refund = "pending"

    return list(zip(
        PIPELINE_STAGES,
        [policy, classify, photo, fee, fraud, manager, refund],
    ))


def _photo_attempt_detail(r: Dict[str, Any]) -> Optional[str]:
    """``attempt 2/3`` from the newest photo log entry, or None."""
    match = None
    for entry in r.get("decision_log") or []:
        match = re.search(r"attempt (\d+)/(\d+)", entry)
    return f"attempt {match.group(1)}/{match.group(2)}" if match else None


def render_pipeline_card(r: Dict[str, Any]) -> None:
    """One return: workflow path, stage rail, active callout and audit trail."""
    tid = r["thread_id"]
    status = r["status"]
    is_active = status in ("awaiting_photo", "awaiting_approval")
    label = (
        f"{_STATUS_LABELS.get(status, status)} · {r.get('order_id')} · "
        f"{format_money(r.get('refund_amount'))} · {tid[:8]}…"
    )
    with st.expander(label, expanded=is_active):
        st.markdown(
            f'<div class="detail-meta"><span class="chip">Item</span>{html.escape(str(r.get("item_id")))}'
            f' &nbsp;<span class="chip">Reason</span>{html.escape(str(r.get("reason_text") or "—"))}</div>',
            unsafe_allow_html=True,
        )
        render_workflow_selector(r)
        stages = stage_statuses(r)
        condition = r.get("item_condition")
        detail = _classify_detail(r.get("decision_log") or [])
        ai_html = (
            '<div class="ai-panel"><span class="kicker">AI CLASSIFICATION</span>'
            f'<b>{html.escape(_CONDITION_LABELS.get(condition, condition or "—"))}</b>'
        )
        if detail:
            ai_html += f'<span class="muted">via {html.escape(detail)}</span>'
        ai_html += "</div>"
        render_workflow_track(stages, subs={"Photo": photo_sub_label(r)})
        st.markdown(ai_html, unsafe_allow_html=True)

        active_stage = next((n for n, s in stages if s == "active"), None)
        if active_stage == "Photo":
            photo_detail = _photo_attempt_detail(r)
            suffix = f" ({photo_detail})" if photo_detail else ""
            st.markdown(
                f'<div class="callout">Now at <b>Photo</b> — waiting for the customer to submit photo proof{suffix}.</div>',
                unsafe_allow_html=True,
            )
        elif active_stage == "Manager":
            st.markdown(
                f'<div class="callout">Now at <b>Manager</b> — waiting for a decision on a refund of '
                f"{format_money(r.get('refund_amount'))}. Resolve it in the <b>Manager approvals</b> view.</div>",
                unsafe_allow_html=True,
            )

        log = r.get("decision_log") or []
        if log:
            items = "".join(
                f'<li><span class="audit-num">{i}</span><span>{html.escape(str(entry))}</span></li>'
                for i, entry in enumerate(log, 1)
            )
            st.markdown(
                f'<div class="audit-title">Audit trail</div><ol class="audit-list">{items}</ol>',
                unsafe_allow_html=True,
            )
        else:
            st.caption("No activity recorded yet.")


def pipeline_view() -> None:
    page_header(
        "PIPELINE VIEW · ALL RETURNS",
        "Pipeline",
        "Every return across the agent's seven stages — what is done, what is waiting, and where a human is needed.",
    )

    if st.button("Refresh board", key="refresh_pipeline"):
        st.session_state.pop("pipeline_rows", None)

    if "pipeline_rows" not in st.session_state:
        st.session_state["pipeline_rows"] = api_get("/returns") or []
    rows = st.session_state["pipeline_rows"]

    if not rows:
        st.markdown(
            '<div class="empty-state"><b>No returns yet</b>Start the first return from the Customer desk.</div>',
            unsafe_allow_html=True,
        )
        return

    active = [r for r in rows if r["status"] in ("awaiting_photo", "awaiting_approval")]
    done = [r for r in rows if r["status"] in ("completed", "approved")]
    closed_bad = [r for r in rows if r["status"] in ("rejected", "denied_policy")]

    counts = [
        ("Awaiting photo", len([r for r in active if r["status"] == "awaiting_photo"]), "warn"),
        ("Awaiting approval", len([r for r in active if r["status"] == "awaiting_approval"]), "warn"),
        ("Completed", len(done), "ok"),
        ("Rejected", len([r for r in closed_bad if r["status"] == "rejected"]), "bad"),
        ("Denied", len([r for r in closed_bad if r["status"] == "denied_policy"]), "bad"),
    ]
    st.markdown(
        '<div class="stat-grid five">'
        + "".join(
            f'<div class="stat {tone}"><div class="stat-label">{label}</div><div class="stat-value">{n}</div></div>'
            for label, n, tone in counts
        )
        + "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(_STAGE_LEGEND, unsafe_allow_html=True)

    for title, group in (
        ("Active — needs a decision", active),
        ("Completed", done),
        ("Rejected / denied", closed_bad),
    ):
        if not group:
            continue
        section_head(title, f"{len(group)} return(s)")
        for r in group:
            render_pipeline_card(r)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
view = st.session_state.get("view", "Customer")
if view == "Customer":
    customer_view()
elif view == "Pipeline":
    pipeline_view()
else:
    manager_view()

# --- Live workflow panel: rendered AFTER the views so it sees this run's state.
_tracked: Optional[Dict[str, Any]] = st.session_state.get("tracked") or st.session_state.get("last_response")
with st.sidebar:
    if _tracked:
        _tracked = dict(_tracked, flow_stages=dict(stage_statuses(_tracked)))
    render_agent_flow_panel(_tracked)

