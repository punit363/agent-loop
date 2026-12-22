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

The tests simulate model and sandbox responses. They cover tool calls, approval and rejection, workspace boundaries, search limits and UI behavior. Configure both keys locally before running the suite; the offline suite makes no live provider requests.

## Presentation web app

Run the fixed sample workspace in a browser:

```bash
python -m streamlit run frontend/app.py
```

Open the localhost address printed by Streamlit. Select a bundled `demo_workspace`
file in the sidebar to inspect it in Source preview. Ask a question or select an
example prompt. The app shows model turns, tool activity, the answer, and an
expandable activity history beside the source. On smaller screens, these panes stack.
Use the Light/Dark switch to change appearance without clearing the conversation
or a pending approval. New browser sessions start in Light mode. Each question
starts a fresh agent run. Clear session resets this browser session.

The provider now offers addition, listing, UTF-8 reading and case-sensitive file
search. The sample workspace is fixed and its file tools are read-only. Python
execution runs separately in a temporary Daytona sandbox after you approve the
exact code in the browser. Rejecting a request returns a rejection to the model.
The approval wait expires after five minutes. File path checks alone do not
provide an execution sandbox.

For local use, configure `OPENROUTER_API_KEY` and `DAYTONA_API_KEY` in `.env`. For a future Streamlit
Community Cloud deployment, set it in the deployment's secrets:

```toml
OPENROUTER_API_KEY = "your-openrouter-key"
DAYTONA_API_KEY = "your-daytona-key"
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


## Presentation UI refresh — 22 December 2026

- Replaced the presentation layout with a responsive code-explorer workspace,
  file navigation, source preview and conversation area.
- Added Light and Dark appearances, including readable code, activity panels,
  approval actions and disabled controls in both themes.
- Kept exact-code approval and rejection before Daytona execution. Active runs
  and pending approvals remain above the message composer.
- All 18 offline tests passed. Regression checks cover conversation history,
  file selection and pending approval preservation when changing appearance.
- Both themes were reviewed in Chrome at 1440px, 768px and 390px, with no page
  horizontal overflow. Conversation and approval checks used mocked responses
  without live model requests or sandbox compute.
- Design direction and visual-check limitations are recorded in
  [.taste-skill/notes.md](.taste-skill/notes.md).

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

## Streamlit deployment

Use repository `punit363/agent-loop`, branch `main`, and entry point
`frontend/app.py`. Select Python 3.15 to match the locally tested runtime if it
is available in Advanced settings. If a different runtime is required, verify
the dependency installation and tests for that version before the demo.

Configure both provider keys in Streamlit deployment secrets. The deployment
uses the root `requirements.txt`. Keep the app private for the presentation,
and verify viewer access before enabling the shared provider credentials.
The project owner reported the [hosted app](https://agent-loop-gadrtjarofwm64hrbtbf3f.streamlit.app/)
working. The UI refresh above was verified locally; the hosted result still needs
a check after deployment updates.

Live local checks on 22 December verified that browser approval ran `print(30)`
in Daytona with output 30 and exit code 0, followed by sandbox deletion. Rejecting
a second request returned “It was rejected.” All 18 offline tests passed.
