# Agent loop

A beginner Python agent that sends a prompt to OpenRouter, executes a requested addition tool, and returns tool results to the model. The model can request tools across multiple turns; the application stops after five model turns.

## Setup

From the project directory, create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Copy the example configuration and add your OpenRouter API key to `.env`:

```bash
cp .env.example .env
```

If `.env` already exists, edit it instead of overwriting it. Keep your key private and do not commit `.env`.

## Run

```bash
python main.py
```

Example prompt:

```text
Use the add_numbers tool to add 17 and 25, then add 10 to the result.
```

The agent prints `Running tool: add_numbers` before it attempts the tool. The expected final result is 52; the model controls whether it requests the tool.

## Current scope and limits

- Uses OpenRouter's `recursive/flint-v1.1:free` model. Free model availability and rate limits can vary.
- Supports addition, workspace listing, UTF-8 file reading, and bounded case-sensitive search. The addition tool rejects booleans and non-numeric inputs.
- Sends tool results or handled tool errors back to the model. OpenRouter API errors are reported as a failure.
- Processes one user prompt per run; it does not persist conversations between runs or edit files.

## Run the local tests

```bash
python -m unittest -v
```

The tests simulate model responses and cover chained addition, calculator argument validation, the turn limit, and a provider failure. They do not require an API key or send network requests.

## Presentation web app

Run the fixed sample workspace in a browser:

```bash
python -m streamlit run frontend/app.py
```

Open the localhost address printed by Streamlit. The sidebar previews the bundled
`demo_workspace` files. Ask a question or select an example prompt. The app shows
model turns, tool activity, the answer, and an expandable activity history.
Each question starts a fresh agent run. Clear session resets this browser session.

The provider now offers addition, listing, UTF-8 reading and case-sensitive file
search. The web workspace is fixed by the application. Its tools are read-only.
Path containment checks do not provide a hardened execution sandbox.

For local use, configure `OPENROUTER_API_KEY` in `.env`. For a future Streamlit
Community Cloud deployment, set it in the deployment's secrets:

```toml
OPENROUTER_API_KEY = "your-key"
```

Do not commit the real key or `.streamlit/secrets.toml`. Hosting and private viewer
access are the presentation plan's deployment milestone and remain separate from
this local web-interface milestone. Free model availability and latency vary.

## Milestone 2 verification — 22 December 2026

- 15 automated offline tests passed, including Streamlit UI success, reset,
  activity history and provider-failure display.
- Chrome end-to-end request through the real OpenRouter model identified and
  explained `calculate_total`, after three real tool calls in 60.8 seconds.
- A live missing-file request displayed the tool error and produced an explanation
  in 68.8 seconds.
- File preview switching, clear-session behavior, desktop layout and a 390px mobile
  viewport were checked in Chrome.
- Dependency consistency, motion audit, component coherence and diff whitespace
  checks passed.
- The local app was verified. Online hosting and private viewer configuration
  remain the presentation plan's Milestone 3.


## Code organization

- `frontend/app.py` and `frontend/ui.css` contain the Streamlit interface.
- `backend/provider.py` owns the model loop and tool dispatch.
- `backend/tools.py` contains the workspace file tools.
- `main.py` remains the terminal entry point.
- `backend/sandbox_check.py` checks the Daytona connection independently.

Streamlit imports the backend Python package in the same application process.

## Daytona connection check

Add `DAYTONA_API_KEY` to your local `.env` and run:

```bash
python -m backend.sandbox_check
```

The check creates a Python sandbox with a two-minute TTL, blocks sandbox network
egress, prints a message remotely, checks the exit status, and requests deletion
in a finally block. It uses Daytona compute credits. The sandbox SDK is pinned in
`requirements.txt`. Keep both provider keys on the application server.
