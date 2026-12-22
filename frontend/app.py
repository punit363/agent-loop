"""Presentation UI for the fixed, read-only sample workspace."""
import sys
from pathlib import Path
from time import monotonic

import streamlit as st

FRONTEND = Path(__file__).resolve().parent
ROOT = FRONTEND.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
WORKSPACE = ROOT / "demo_workspace"

st.set_page_config(
    page_title="Loop — Code explorer", page_icon="↳", layout="wide",
    initial_sidebar_state="auto",
)
st.session_state.setdefault("appearance", "Light")
st.html(f'<span class="loop-theme-{st.session_state.appearance.lower()}" aria-hidden="true"></span>')
st.html((FRONTEND / "ui.css").read_text())

from backend.config import ConfigurationError, validate_configuration

try:
    validate_configuration()
except ConfigurationError as error:
    st.error(str(error))
    st.stop()

from frontend.approval import start_web_run

st.session_state.setdefault("runs", [])
st.session_state.setdefault("approval_job", None)

# The explorer and conversation share a sheet; on narrow screens they stack.
LOOP_MARK = '<span class="loop-symbol" aria-hidden="true">∞</span>'

with st.sidebar:
    st.html(f'<div class="brand">{LOOP_MARK}<span>loop<span class="brand-sub">Code, in the open.</span></span></div>')
    with st.container(key="project"):
        st.html('<div class="project-name">Cart example<span>Python workspace</span></div>')
    if st.button("Clear session", icon=":material/add:", use_container_width=True,
                 disabled=st.session_state.approval_job is not None):
        st.session_state.runs = []
        st.rerun()
    st.html('<div class="section-label">Explorer</div>')
    selected = st.radio("Files", ["cart.py", "README.md"], label_visibility="collapsed")
    st.html('<div class="workspace-note">Read-only files<span>List, read and search the sample project. Source files stay unchanged.</span></div>')
    with st.container(key="runtime"):
        st.html('<div class="section-label">Runtime</div><div class="runtime-row"><span>Model</span><strong>Flint 1.1</strong></div><div class="runtime-row"><span>Provider</span><strong>OpenRouter</strong></div><div class="runtime-row"><span>Execution</span><strong>Daytona</strong></div><div class="runtime-row"><span>Turn limit</span><strong>5 per question</strong></div>')
        st.caption("Free model endpoint · Python runs require approval.")

with st.container(key="toolbar"):
    header, appearance = st.columns([3, 1], vertical_alignment="center")
    with header:
        st.html('<div class="breadcrumb"><strong>Loop</strong><span>/</span><span>Cart example</span></div>')
    with appearance:
        st.segmented_control("Appearance", ["Light", "Dark"], key="appearance", required=True, label_visibility="collapsed")

with st.container(key="workbench"):
    st.html('<div class="page-title"><h1>Code explorer</h1><span class="scope-tag">Read-only workspace</span></div>')
    st.html('<p class="page-description">Ask a question. Follow the tools. Review code before it runs.</p>')
    conversation, context = st.columns([1.65, 1], gap="large")
    with context:
        with st.container(key="source", border=True):
            st.html(f'<div class="panel-title"><strong>{selected}</strong><span>Source preview</span></div>')
            content = (WORKSPACE / selected).read_text(encoding="utf-8")
            st.code(content, language="python" if selected.endswith(".py") else "markdown", wrap_lines=True)
            st.caption("demo_workspace / " + selected)
        with st.container(key="execution", border=True):
            st.markdown("**Sandbox execution**")
            st.caption("Python runs in a temporary Daytona environment, separate from the sample workspace.")
            st.html('<div class="execution-rule"><span class="status-dot"></span>Your approval comes first</div>')

    with conversation:
        if not st.session_state.runs and st.session_state.approval_job is None:
            with st.container(key="welcome"):
                st.html(f'<div class="welcome-mark">{LOOP_MARK}</div><h2>Understand your code</h2><p class="welcome-copy">Explore this small Python project with an agent that shows its work.</p>')
                with st.container(key="suggestions"):
                    first = st.button("Find the cart total function", icon=":material/manage_search:", use_container_width=True)
                    second = st.button("Explain the sample total", icon=":material/code:", use_container_width=True)
                    third = st.button("Run Python in Daytona", icon=":material/terminal:", use_container_width=True)
        else:
            first = second = third = False

        for run in st.session_state.runs:
            with st.chat_message("user", avatar=":material/person:"):
                st.write(run["prompt"])
            with st.chat_message("assistant", avatar=":material/all_inclusive:"):
                st.markdown(run["answer"])
                with st.expander(f'Activity · {len(run["tools"])} tool call{"s" if len(run["tools"]) != 1 else ""} · {run["elapsed"]:.1f}s'):
                    for tool in run["tools"]:
                        st.markdown(f'**{tool["name"]}** · {"Error" if tool["error"] else "Completed"}')
                        st.code(tool["output"], language="text", wrap_lines=True)

        # Created here and filled below so active runs and approvals stay above the composer.
        active_run = st.container()
        prompt = st.chat_input(
            "Waiting for this run to finish…" if st.session_state.approval_job is not None else "Ask about the sample code…",
            max_chars=2000,
            disabled=st.session_state.approval_job is not None,
        )
        st.html('<div class="composer-note">OpenRouter receives files the agent reads. Each question starts a fresh run.</div>')

if first:
    prompt = "Find the function that calculates the cart total and explain how it works. Inspect the sample files."
if second:
    prompt = "What total does the sample give for prices 10, 15, and 5? Inspect the sample files."
if third:
    prompt = "Use run_python to calculate and print the sum of [10, 15, 5]."
if prompt:
    st.session_state.approval_job = start_web_run(prompt, WORKSPACE)
    st.rerun()


@st.fragment(run_every=1)
def render_approval():
    job = st.session_state.approval_job
    if job is None:
        return

    with st.chat_message("user", avatar=":material/person:"):
        st.write(job["prompt"])
    waiting = job["pending"] is not None or not job["requests"].empty()
    status = "Waiting for your approval" if waiting else "Agent running · waiting for the next result"
    st.html(f'<div class="run-status" role="status"><span class="status-dot"></span>{status}</div>')
    while not job["events"].empty():
        event = job["events"].get_nowait()
        job["activity"].append(event)
        if event["type"] == "tool_finished":
            job["tools"].append(event)
    with st.expander("Tool activity", expanded=True):
        for event in job["activity"]:
            if event["type"] == "model":
                st.caption(f'Model turn {event["turn"]} / 5')
            elif event["type"] == "tool_started":
                st.write(f'↳ {event["name"]}')
            elif event["type"] == "tool_finished":
                st.caption("Tool error" if event["error"] else "Tool completed")

    if job["pending"] is None and not job["requests"].empty():
        job["pending"] = job["requests"].get_nowait()
    pending = job["pending"]
    if pending is not None:
        st.subheader("Review Python execution")
        st.caption("This exact code will run in a fresh Daytona sandbox using compute credits.")
        st.code(pending["code"], language="python", wrap_lines=True)
        if pending["decision"].empty() and not pending["expired"].is_set():
            approve, reject = st.columns(2)
            decision = None
            if approve.button("Approve and run", key=f'approve-{pending["id"]}', type="primary"):
                decision = True
            if reject.button("Reject", key=f'reject-{pending["id"]}'):
                decision = False
            if decision is not None:
                pending["decision"].put_nowait(decision)
                job["pending"] = None
                st.rerun()
        else:
            job["pending"] = None

    if not job["result"].empty():
        answer = job["result"].get_nowait()
        st.session_state.runs.append({
            "prompt": job["prompt"], "answer": answer,
            "tools": job["tools"], "elapsed": monotonic() - job["started"],
        })
        st.session_state.approval_job = None
        st.rerun()


with active_run:
    render_approval()
