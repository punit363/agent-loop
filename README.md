# Agent loop

**[Try the live demo →](https://agent-loop-gadrtjarofwm64hrbtbf3f.streamlit.app/)**

A small Python coding agent that can explore a project, explain code and run Python in a Daytona sandbox. OpenRouter handles the model requests; Streamlit gives you a workspace with file previews, a conversation view and tool activity.

## What it does

### The agent loop

Each question starts a fresh run. The model can request tools, receive their results and make another request before answering. Runs stop after five model turns. Tool errors and rejected actions go back to the model so it can respond to them.

Available tools cover addition, workspace listing, UTF-8 file reading, case-sensitive search, approved file edits in the CLI, and sandboxed Python execution. Search has a match limit, and file paths are checked against the selected workspace.

### The web workspace

The demo uses the bundled `demo_workspace`, a small cart example. Select a file in the sidebar, inspect its source and ask about it. For example:

> Find the function that calculates the cart total and explain how it works.

You can expand each answer's activity history to inspect tool results. Light and Dark modes preserve the conversation and any pending approval. On smaller screens, the conversation and source panes stack. Clear session removes the displayed history; earlier questions aren't passed into new runs.

## Run locally

### Install and configure

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

If `.env` already exists, edit it rather than copying over it. Add your keys:

```dotenv
OPENROUTER_API_KEY=your-openrouter-key
DAYTONA_API_KEY=your-daytona-key
```

The web app requires both keys. Keep `.env` and `.streamlit/secrets.toml` out of Git. Credentials are loaded on the server from environment variables, `.env` or deployment secrets.

### Open the web app

```bash
python -m streamlit run frontend/app.py
```

Open the localhost URL printed by Streamlit. The sample files are read-only; Python execution happens separately in Daytona.

### Use the terminal

```bash
python main.py --workspace ./demo_workspace
```

The CLI also accepts another workspace directory. For an edit, it shows a diff and asks for approval before replacing the file. If the file has changed since the preview, the edit is rejected. The web app does not support file edits.

A simple tool-chain prompt is:

```text
Use the add_numbers tool to add 17 and 25, then add 10 to the result.
```

The expected answer is 52. Watch for `Running tool:` in the terminal: the model decides whether to request a tool.

## Sandbox execution

### Review before running

When the model requests Python execution, the app shows the exact code and waits for approval. Rejecting it returns a rejection without executing anything. Approval requests expire after five minutes.

Approved code runs in a temporary Daytona sandbox with network egress blocked, a two-minute TTL and a 15-second execution timeout. The application requests sandbox deletion in a `finally` block. Daytona execution uses compute credits.

### Check the connection

To test sandbox creation, execution and cleanup without involving the model:

```bash
python -m backend.sandbox_check
```

This runs a short greeting remotely, checks its exit status and requests deletion.

## Development

### Project layout

| File | Responsibility |
| --- | --- |
| `frontend/app.py`, `frontend/ui.css` | Streamlit layout and themes |
| `frontend/approval.py` | Background runs and browser approval |
| `backend/provider.py` | Model loop and tool dispatch |
| `backend/tools.py` | Addition and workspace file tools |
| `backend/sandbox.py` | Daytona execution and cleanup |
| `main.py` | Terminal entry point |

The frontend imports the backend in the same Python process.

### Tests and verified behavior

```bash
python -m unittest -v
```

Configure both keys locally before running the suite. Tests simulate model and sandbox responses, so they make no live provider requests.

On 22 December 2026, all 18 offline tests passed. Coverage includes chained calls, provider failures, workspace boundaries, search limits, approval/rejection and theme changes during pending approval.

Local live checks also confirmed code explanation, missing-file handling and approved Daytona execution returning `30` with exit code 0, followed by deletion. Both themes were reviewed in Chrome at 1440px, 768px and 390px. See the [design notes](.taste-skill/notes.md) for visual-check details and limitations.

## Deploy to Streamlit

Use repository `punit363/agent-loop`, branch `main`, entry point `frontend/app.py` and the root `requirements.txt`. The locally tested Python version is 3.15; verify dependencies and tests before choosing another runtime.

Set both keys in deployment secrets. For a private presentation, configure viewer access before sharing the app. After updates, check the hosted UI and approval flow.

## Limits and next steps

The model is `recursive/flint-v1.1:free`; availability, latency and rate limits vary. Free model access doesn't make Daytona execution free.

The agent cannot run arbitrary shell commands. CLI edits replace an existing UTF-8 file in full after approval; file contents and search output are not yet size-limited. Workspace path and change checks have a race limitation and aren't an execution sandbox. Files read by the agent are sent to OpenRouter, so use non-sensitive demo content.

Original Milestone 2 is still in progress. Next: preserve successful multi-file search results when another file fails, then review output limits, editing and command approvals, retries, cancellation and tool-call limits.
