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

from backend.provider import ask_llm

st.session_state.setdefault("runs", [])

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
    if st.button("Clear session", use_container_width=True):
        st.session_state.runs = []
        st.rerun()

st.html('<div class="topline"><span>WORKSPACE / CART EXAMPLE</span><span class="access">READ ONLY</span></div>')
st.html('<div class="intro"><p class="eyebrow">FOLLOW THE CODE.</p><h1>A question.<br>A closer look.</h1><p class="lede">Explore the sample project with an agent that shows its work.</p></div>')

if not st.session_state.runs:
    st.caption("TRY A QUESTION")
    left, right = st.columns(2)
    with left:
        first = st.button("Find the cart total function ↗", use_container_width=True)
    with right:
        second = st.button("Explain the sample total ↗", use_container_width=True)
else:
    first = second = False

for run in st.session_state.runs:
    with st.chat_message("user"):
        st.write(run["prompt"])
    with st.chat_message("assistant"):
        st.markdown(run["answer"])
        with st.expander(f'Activity · {len(run["tools"])} tool calls · {run["elapsed"]:.1f}s'):
            for tool in run["tools"]:
                st.markdown(f'**{tool["name"]}** · {"Error" if tool["error"] else "Completed"}')
                st.code(tool["output"], language="text")

prompt = st.chat_input("Ask about the sample code…", max_chars=2000)
if first:
    prompt = "Find the function that calculates the cart total and explain how it works. Inspect the sample files."
if second:
    prompt = "What total does the sample give for prices 10, 15, and 5? Inspect the sample files."
if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    tools = []
    started = monotonic()
    with st.chat_message("assistant"):
        with st.status("Inspecting the workspace…", expanded=True) as status:
            def activity(event):
                if event["type"] == "model":
                    st.caption(f'Model turn {event["turn"]} / 5')
                elif event["type"] == "tool_started":
                    st.write(f'↳ {event["name"]}')
                elif event["type"] == "tool_finished":
                    tools.append(event)
                    st.caption("Tool error" if event["error"] else "Tool completed")

            try:
                answer = ask_llm(prompt, WORKSPACE, on_event=activity)
            except Exception:
                answer = "The request could not finish. Please try again."
            failed = answer.startswith(("Model request failed:", "STOPPED", "The request could not"))
            status.update(label="Request stopped" if failed else "Answer ready",
                          state="error" if failed else "complete", expanded=failed)
        st.markdown(answer)
        st.caption(f'{len(tools)} tool calls · {monotonic() - started:.1f}s')
    st.session_state.runs.append({
        "prompt": prompt, "answer": answer, "tools": tools, "elapsed": monotonic() - started,
    })

st.html('<div class="footnote">Sample files are sent to OpenRouter when requested by the agent. Each question starts a fresh agent run.</div>')
