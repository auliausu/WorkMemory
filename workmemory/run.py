from __future__ import annotations

import threading
import time

import uvicorn

from .agent import run as run_agent


def main() -> None:
    agent = threading.Thread(target=run_agent, name="workmemory-agent", daemon=True)
    agent.start()
    # Loopback binding prevents other machines on the network from viewing the dashboard.
    uvicorn.run("workmemory.api:app", host="127.0.0.1", port=8765, log_level="info")
    while agent.is_alive():
        time.sleep(1)


if __name__ == "__main__":
    main()
