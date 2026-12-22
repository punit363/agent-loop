"""Bridge the blocking agent loop to Streamlit approval controls."""
from queue import Empty, Queue
from threading import Event, Thread
from time import monotonic
from uuid import uuid4

from backend.provider import ask_llm


def start_web_run(prompt, workspace):
    job = {
        "prompt": prompt,
        "started": monotonic(),
        "events": Queue(),
        "requests": Queue(),
        "result": Queue(),
        "pending": None,
        "activity": [],
        "tools": [],
    }

    def approve_code(code):
        request = {
            "id": str(uuid4()),
            "code": code,
            "decision": Queue(maxsize=1),
            "expired": Event(),
        }
        job["requests"].put(request)
        try:
            return request["decision"].get(timeout=300)
        except Empty:
            return False
        finally:
            request["expired"].set()

    def work():
        try:
            answer = ask_llm(
                prompt, workspace, on_event=job["events"].put,
                approve_code=approve_code,
            )
        except Exception:
            answer = "The request could not finish. Please try again."
        job["result"].put(answer)

    job["thread"] = Thread(target=work, daemon=True)
    job["thread"].start()
    return job
