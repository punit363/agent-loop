

from daytona import Daytona, DaytonaConfig
from daytona.v0 import CreateSandboxFromSnapshotParams
from .config import get_api_key

def run_python(code: str):
    
    if not isinstance(code, str):
        raise ValueError("Code must be a string")

    if code.strip() == "":
        raise ValueError("Code is an empty string")

    api_key = get_api_key("DAYTONA_API_KEY")
    with Daytona(DaytonaConfig(api_key=api_key)) as daytona:
        sandbox = daytona.v0.create(
            CreateSandboxFromSnapshotParams(
                language="python",
                ttl_minutes=2,
                auto_stop_interval=1,
                auto_delete_interval=0,
                network_block_all=True,
                public=False,
            ),
            timeout=60 * 5,
        )

        print(f"Sandbox created: {sandbox.id}", flush=True)

        try:
            response = sandbox.process.code_run(code, timeout=15)
            print(response.result, flush=True)
            print(f"Exit code: {response.exit_code}", flush=True)

            return {"output": response.result, "exit_code": response.exit_code}
        finally:
            daytona.v0.delete(sandbox, wait=True, timeout=60)
            print("Sandbox deleted", flush=True)
