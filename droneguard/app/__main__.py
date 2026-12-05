"""One-command launcher:  python -m droneguard.app

Starts the checkpoint server as a separate process (simulated trust boundary) unless one is
already answering at `server_url`, then serves the DroneGuard interface.
"""
import atexit
import os
import signal
import subprocess
import sys
import time

import uvicorn

from ..config import load_config, provision
from ..integrity.checkpoint import ServerClient
from .main import create_api


def main():
    cfg = load_config()
    provision(cfg)
    client, server = ServerClient(cfg.server_url, timeout=1.5), None
    try:
        client.call("GET", "/health")
    except ConnectionError:
        server = subprocess.Popen([sys.executable, "-m", "droneguard.server"], env=os.environ)
        atexit.register(server.terminate)
        for _ in range(40):
            try:
                client.call("GET", "/health")
                break
            except ConnectionError:
                time.sleep(0.25)
    print(f"DroneGuard V5  ->  http://{cfg.app_host}:{cfg.app_port}   (checkpoint server: {cfg.server_url}, "
          f"data: {cfg.home_path})")
    def stop_server(*_):
        if server is not None and server.poll() is None:
            server.terminate()

    def on_signal(signum, _frame):          # uvicorn re-raises the signal after its own shutdown: finish cleanly here
        stop_server()
        sys.exit(0)

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    try:
        uvicorn.run(create_api(cfg), host=cfg.app_host, port=cfg.app_port, log_level="warning")
    finally:
        stop_server()


if __name__ == "__main__":
    main()
