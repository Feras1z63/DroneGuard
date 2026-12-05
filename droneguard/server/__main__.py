"""Run the checkpoint server:  python -m droneguard.server  (its own process and home directory)."""
import uvicorn

from ..config import load_config, provision
from .app import create_app


def main():
    cfg = load_config()
    provision(cfg)
    app = create_app(cfg.server_path, grace_ms=15_000)
    uvicorn.run(app, host="127.0.0.1", port=cfg.server_port, log_level="warning")


if __name__ == "__main__":
    main()
