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
- Supports one tool, `add_numbers`, which accepts integers and floats and rejects booleans and non-numeric inputs.
- Sends tool results or handled tool errors back to the model. OpenRouter API errors are reported as a failure.
- Processes one user prompt per run; it does not persist conversations between runs or edit files.

## Run the local tests

```bash
python -m unittest -v
```

The tests simulate model responses and cover chained addition, calculator argument validation, the turn limit, and a provider failure. They do not require an API key or send network requests.
