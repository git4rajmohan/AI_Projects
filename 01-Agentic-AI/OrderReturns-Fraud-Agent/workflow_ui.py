"""Workflow visuals for the Returns Desk UI.

Shared by the Customer, Manager and Pipeline views:

- four workflow paths through the LangGraph state machine
- a compact path strip highlighting the active path and dimming the rest
- a seven-stage return flow rail (Policy → Refund) with explicit per-stage state
- a compact "live workflow" panel for the sidebar

All markup is plain HTML/CSS rendered through ``st.markdown`` — the styling
lives in ``streamlit_app.py`` so every component shares one design system.
"""
from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

# ---------------------------------------------------------------------------
# Workflow catalogue — the 4 paths through the return state machine
# ---------------------------------------------------------------------------
#: key -> (label, short label for chips, one-line description)
WORKFLOWS: Dict[str, Tuple[str, str, str]] = {
    "remorse": (
        "Buyer's remorse",
        "Buyer's remorse",
        "Auto-complete: classified, $5.99 shipping fee, refund paid instantly.",
    ),
    "photo": (
        "Damaged item · photo-proof loop",
        "Photo loop",
        "Damaged or defective claim: the graph pauses until photo proof arrives (max 3 attempts).",
    ),
    "approval": (
        "Manager approval · human gate",
        "Manager gate",
        "Refund above $200 or fraud score at or above 0.70 pauses for a manager decision.",
    ),
    "denial": (
        "Policy denial · auto-reject",
        "Policy denial",
        "Unknown order or older than 30 days: denied immediately, nothing paid.",
    ),
}

WORKFLOW_ORDER = ["remorse", "photo", "approval", "denial"]


def _log_text(r: Dict[str, Any]) -> str:
    """Joined decision_log as one lowercase string for keyword matching."""
    return " | ".join(r.get("decision_log") or []).lower()


def _photo_retries_exhausted(r: Dict[str, Any]) -> bool:
    """True when the photo loop burned all retries without proof."""
    return "retries exhausted" in _log_text(r)


def _denied(r: Dict[str, Any]) -> bool:
    return r.get("status") == "denied_policy"


def _gated(r: Dict[str, Any]) -> bool:
    return "manager approval required" in _log_text(r)


def _needs_photo(r: Dict[str, Any]) -> bool:
    return "photo proof required" in _log_text(r)


def detect_workflow(r: Dict[str, Any]) -> str:
    """Classify one return into one of the 4 workflow paths.

    Priority: policy denial > manager gate > photo loop > remorse. A
    photo-retry exhaustion that ended at the manager gate still reports
    ``approval`` (the gate is where it sits), but keeps the photo flag so the
    stepper can show the exhausted Photo node.
    """
    if _denied(r):
        return "denial"
    if _gated(r):
        return "approval"
    if _needs_photo(r):
        return "photo"
    return "remorse"


# ---------------------------------------------------------------------------
# Workflow path strip
# ---------------------------------------------------------------------------
def render_workflow_selector(r: Dict[str, Any], key_prefix: str = "") -> None:
    """Show the active workflow path as a compact strip; other paths are dimmed."""
    current = detect_workflow(r)
    wf = WORKFLOWS.get(current) or WORKFLOWS["remorse"]
    pills = []
    for wf_key in WORKFLOW_ORDER:
        _label, short, desc = WORKFLOWS[wf_key]
        cls = "wf-pill active" if wf_key == current else "wf-pill"
        pills.append(
            f'<span class="{cls}" title="{html.escape(desc)}">'
            f'<i class="wf-dot"></i>{html.escape(short)}</span>'
        )
    st.markdown(
        (
            '<div class="wf-bar">'
            '<div class="wf-head">'
            '<span class="kicker">WORKFLOW PATH</span>'
            f'<b>{html.escape(wf[0])}</b>'
            "</div>"
            f'<p class="wf-desc">{html.escape(wf[2])}</p>'
            f'<div class="wf-pills">{"".join(pills)}</div>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Seven-stage flow rail
# ---------------------------------------------------------------------------
_STAGE_ACTORS = {
    "Policy": "System",
    "Classify": "AI",
    "Photo": "Customer",
    "Fee": "System",
    "Fraud": "System",
    "Manager": "Company",
    "Refund": "System",
}

_STATE_LABELS = {
    "done": "Done",
    "active": "In progress",
    "pending": "Not reached",
    "skip": "Skipped",
    "fail": "Stopped",
}
_STATE_GLYPHS = {
    "done": "✓",
    "active": "●",
    "pending": "",
    "skip": "–",
    "fail": "✕",
}
_STAGE_LEGEND = (
    '<div class="flow-legend">'
    '<span><i class="lg done"></i>Done</span>'
    '<span><i class="lg active"></i>In progress</span>'
    '<span><i class="lg pending"></i>Not reached</span>'
    '<span><i class="lg skip"></i>Skipped</span>'
    '<span><i class="lg fail"></i>Stopped</span>'
    "</div>"
)


def render_workflow_track(
    stages: List[Tuple[str, str]],
    legend: bool = True,
    subs: Optional[Dict[str, str]] = None,
) -> None:
    """Draw the seven-stage return flow as a numbered rail with state labels.

    ``stages`` is ``[(label, state), ...]`` — state in done / active / pending /
    skip / fail. ``subs`` optionally maps a stage label to a small sub-caption
    (e.g. Photo → "attempt 2/3").
    """
    subs = subs or {}
    parts = ['<div class="flow-wrap"><div class="flow-rail" role="list" aria-label="Return workflow stages">']
    for i, (label, state) in enumerate(stages):
        glyph = _STATE_GLYPHS.get(state, str(i + 1))
        if state in ("pending", "active") and not glyph:
            glyph = str(i + 1)
        sub = subs.get(label) or _STATE_LABELS.get(state, "")
        actor = _STAGE_ACTORS.get(label, "System")
        actor_cls = actor.lower()
        parts.append(
            f'<div class="flow-step {state}" role="listitem" title="{html.escape(label)} ({html.escape(actor)}): {html.escape(sub)}">'
            f'<div class="flow-node">{glyph}</div>'
            f'<div class="flow-label">{html.escape(label)}</div>'
            f'<div class="flow-actor {actor_cls}">{html.escape(actor)}</div>'
            f'<div class="flow-sub">{html.escape(sub)}</div>'
            "</div>"
        )
        if i < len(stages) - 1:
            parts.append(f'<div class="flow-line {state}"></div>')
    parts.append("</div></div>")
    st.markdown("".join(parts), unsafe_allow_html=True)
    if legend:
        st.markdown(_STAGE_LEGEND, unsafe_allow_html=True)


def photo_sub_label(r: Dict[str, Any]) -> str:
    """``attempt 2/3`` under the Photo node when the photo gate is involved."""
    if not _needs_photo(r):
        if r.get("photo_provided"):
            url = str(r.get("photo_url") or "")
            return "proof provided" if not url.startswith("uploaded://") else f"file: {url.split('uploaded://', 1)[1][:18]}"
        return ""
    m = None
    for entry in r.get("decision_log") or []:
        match = re.search(r"attempt (\d+)/(\d+)", entry)
        if match:
            m = match
    return f"attempt {m.group(1)}/{m.group(2)}" if m else ""


# ---------------------------------------------------------------------------
# Sidebar live-workflow panel
# ---------------------------------------------------------------------------
_FLOW_STAGES = [
    ("Policy", '<path d="M12 3l8 3v6c0 5-3.5 8.5-8 9-4.5-.5-8-4-8-9V6l8-3Z"/><path d="M9 12l2 2 4-4"/>', "Order known and inside the 30-day window"),
    ("Classify", '<path d="M3 9a2 2 0 0 0 0 6v3a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-3a2 2 0 0 1 0-6V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v3Z"/><path d="M13 5v2M13 17v2M13 11v2"/>', "LLM classifies the return reason"),
    ("Photo", '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>', "Customer uploads photo proof (max 3 tries)"),
    ("Fee", '<circle cx="12" cy="12" r="8"/><path d="M12 8v8M9 10.5c0-1.4 1.3-2.5 3-2.5s3 .8 3 2.2c0 3-6 1.4-6 4.4 0 1.4 1.3 2.4 3 2.4s3-1.1 3-2.5"/>', "Refund minus the shipping fee"),
    ("Fraud", '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>', "Risk score from three fixed rules"),
    ("Manager", '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>', "Company manager decides on high-value or high-risk refunds"),
    ("Refund", '<rect x="3" y="7" width="18" height="11" rx="2"/><circle cx="12" cy="12.5" r="2.5"/><path d="M6 10.5h.01M18 14.5h.01"/>', "Pays the refund and closes the return"),
]

_FLOW_STATE_LABEL = {
    "done": "Done",
    "active": "Waiting here",
    "pending": "Not reached",
    "skip": "Skipped",
    "fail": "Stopped",
}


def render_agent_flow_panel(r: Optional[Dict[str, Any]] = None) -> None:
    """Compact vertical workflow panel for the sidebar."""
    stages = dict(r["flow_stages"]) if r and "flow_stages" in r else {s: "pending" for s, _svg, _desc in _FLOW_STAGES}

    if r:
        status = r.get("status")
        order = r.get("order_id", "?")
        reason = (r.get("reason_text") or "")[:52]
        trigger_sub = f"{order} · {reason}" if reason else order
        if status == "completed":
            out_sub = "Refund paid · return closed"
        elif status == "denied_policy":
            out_sub = "Denied by policy · nothing paid"
        elif status == "rejected":
            out_sub = "Rejected by manager"
        elif status == "awaiting_photo":
            out_sub = "Waiting for photo proof"
        elif status == "awaiting_approval":
            out_sub = "Waiting for manager decision"
        else:
            out_sub = f"Status: {status}"
        out_state = {
            "completed": "done",
            "approved": "done",
            "denied_policy": "fail",
            "rejected": "fail",
        }.get(status, "active")
    else:
        trigger_sub = "Start or look up a return"
        out_sub = "Shown after the Refund step"
        out_state = "pending"

    rows = []
    for label, svg, desc in _FLOW_STAGES:
        state = stages.get(label, "pending")
        label_txt = _FLOW_STATE_LABEL.get(state, state)
        active_desc = f'<span class="sf-desc">{html.escape(desc)}</span>' if state == "active" else ""
        actor = _STAGE_ACTORS.get(label, "System")
        rows.append(
            f'<div class="sf-row {state}" title="{html.escape(desc)}">'
            f'<span class="sf-dot"></span>'
            f'<svg class="sf-icon" viewBox="0 0 24 24" aria-hidden="true">{svg}</svg>'
            f'<span class="sf-name">{html.escape(label)}'
            f'<em class="sf-actor {actor.lower()}">{html.escape(actor)}</em></span>'
            f'<span class="sf-state">{html.escape(label_txt)}</span>'
            f"{active_desc}"
            "</div>"
        )
    html_out = (
        '<div class="side-flow">'
        '<div class="sf-head"><span class="kicker">LIVE WORKFLOW</span>'
        f'<span class="sf-sub">{html.escape({"awaiting_photo": "awaiting photo", "awaiting_approval": "awaiting approval", "denied_policy": "denied by policy"}.get(r.get("status"), r.get("status", "idle")) if r else "idle")}</span></div>'
        '<div class="sf-trigger">'
        '<span class="sf-mini">TRIGGER</span>'
        '<b>Customer return request</b>'
        f'<span class="sf-trigger-sub">{html.escape(trigger_sub)}</span>'
        "</div>"
        f'<div class="sf-list">{"".join(rows)}</div>'
        f'<div class="sf-output {out_state}">'
        '<span class="sf-mini">OUTPUT</span>'
        '<b>Refund outcome</b>'
        f'<span class="sf-trigger-sub">{html.escape(out_sub)}</span>'
        "</div>"
        "</div>"
    )
    st.markdown(html_out, unsafe_allow_html=True)

