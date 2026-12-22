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

st.set_page_config(page_title="Loop — Code explorer", page_icon="↳", layout="wide")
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

with st.sidebar:
    st.html('<div class="wordmark">↳ loop<span> / code explorer</span></div>')
    st.caption("PRESENTATION WORKSPACE")
    st.markdown("### Cart example")
    st.caption("A small Python project, ready to explore.")
    selected = st.radio("Files", ["cart.py", "README.md"], label_visibility="collapsed")
    st.caption("FILE PREVIEW")
    content = (WORKSPACE / selected).read_text(encoding="utf-8")
    st.code(content, language="python" if selected.endswith(".py") else "markdown")
    st.divider()
    st.markdown("**Read-only workspace**")
    st.caption("The agent can list, read, and search these sample files.")
    st.caption("Flint 1.1 · Free endpoint\n\nUp to 5 model turns per question")
    if st.button("Clear session", use_container_width=True, disabled=st.session_state.approval_job is not None):
        st.session_state.runs = []
        st.rerun()

st.html('<div class="topline"><span>WORKSPACE / CART EXAMPLE</span><span class="access">READ ONLY</span></div>')
st.html('<div class="intro"><p class="eyebrow">FOLLOW THE CODE.</p><h1>A question.<br>A closer look.</h1><p class="lede">Explore the sample project with an agent that shows its work.</p></div>')

if not st.session_state.runs and st.session_state.approval_job is None:
    st.caption("TRY A QUESTION")
    st.caption("Inspect the sample files or run Python in a temporary Daytona sandbox. Execution requires your approval.")
    left, right = st.columns(2)
    with left:
        first = st.button("Find the cart total function ↗", use_container_width=True)
    with right:
        second = st.button("Explain the sample total ↗", use_container_width=True)
    third = st.button("Run Python in Daytona ↗", use_container_width=True)
else:
    first = second = third = False

for run in st.session_state.runs:
    with st.chat_message("user"):
        st.write(run["prompt"])
    with st.chat_message("assistant"):
        st.markdown(run["answer"])
        with st.expander(f'Activity · {len(run["tools"])} tool calls · {run["elapsed"]:.1f}s'):
            for tool in run["tools"]:
                st.markdown(f'**{tool["name"]}** · {"Error" if tool["error"] else "Completed"}')
                st.code(tool["output"], language="text")


prompt = st.chat_input(
    "Ask about the sample code…", max_chars=2000,
    disabled=st.session_state.approval_job is not None,
)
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

    st.markdown(f'**Your question:** {job["prompt"]}')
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
        st.subheader("Approve Python execution")
        st.caption("This exact code will run in a fresh Daytona sandbox using compute credits.")
        st.code(pending["code"], language="python")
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


render_approval()
st.html('<div class="footnote">Sample files are sent to OpenRouter when requested by the agent. Each question starts a fresh agent run.</div>')
