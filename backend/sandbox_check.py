"""Check Daytona creation, Python execution and deletion independently of the agent."""


from daytona import Daytona, DaytonaConfig
from daytona.v0 import CreateSandboxFromSnapshotParams
from .config import get_api_key


def main() -> None:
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
            timeout=60,
        )
        print(f"Sandbox created: {sandbox.id}", flush=True)
        try:
            response = sandbox.process.code_run(
                'print("Hello from Daytona!")',
                timeout=15,
            )
            print(response.result, flush=True)
            print(f"Exit code: {response.exit_code}", flush=True)
            if response.exit_code != 0:
                raise RuntimeError("Sandbox Python check failed")
        finally:
            daytona.v0.delete(sandbox, wait=True, timeout=60)
            print("Sandbox deleted", flush=True)

if __name__ == "__main__":
    main()
