"""Persistent configuration and one-time provisioning of TEST keys.

Nothing important lives in temporary directories or shell variables: every path comes from
`<DG_HOME>/config.json` (default ~/DroneGuard-V5-Data). The checkpoint server has its own
home (default ~/DroneGuard-V5-Server) so that it can be moved to another machine unchanged.
"""
from __future__ import annotations

import json
import os
import secrets
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .core import keys as K
from .core import policy as P

REPO = Path(__file__).resolve().parent.parent


def now_ms() -> int:
    return time.time_ns() // 1_000_000


@dataclass
class Config:
    home: str = ""
    server_home: str = ""
    ardupilot_dir: str = "~/ardupilot"
    param_file: str = str(REPO / "DroneGuard_Baseline_4.6.3.param")
    overlay_param_file: str = str(REPO / "configurations" / "droneguard_v5_overlay.parm")
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    server_url: str = "http://127.0.0.1:8787"
    server_port: int = 8787
    checkpoint_interval_s: int = 60        # approved V5 default
    block_interval_ms: int = 2000          # continuous-commitment block length
    monitor_interval_ms: int = 1000        # how often committed bytes are re-verified on disk
    control_port: int = 5760               # SERIAL0: orchestration link (MAVLink channel 0)
    recorder_port: int = 5762              # SERIAL1: C1 read-only evidence link (signing enforced)
    home_location: str = "-35.363261,149.165230,584,353"
    mavlink_signing: bool = True
    sim_speedup: int = 1
    ready_timeout_s: int = 150
    # ---- simulation backend ("sitl" = ArduCopter SITL only, the fallback; "gazebo" = Gazebo Harmonic + SITL)
    sim_backend: str = "sitl"
    gazebo_plugin_dir: str = "~/DroneGuard-V5-Gazebo/ardupilot_gazebo"   # checkout with build/ (plugin), models/, worlds/
    gazebo_world: str = "iris_runway.sdf"
    gazebo_gui: bool = True                 # open the Gazebo 3D window next to the DroneGuard interface
    gazebo_headless_rendering: bool = False  # EGL rendering without a display (no 3D window)
    gz_command: str = "gz"
    gz_python: str = "/usr/bin/python3"     # interpreter with the Gazebo bindings (python3-gz-transport13)
    gazebo_env: dict = field(default_factory=lambda: {"GALLIUM_DRIVER": "d3d12",
                                                      "MESA_D3D12_DEFAULT_ADAPTER_NAME": "NVIDIA"})
    gazebo_param_file: str = str(REPO / "configurations" / "droneguard_v5_gazebo.parm")
    gazebo_ready_timeout_s: int = 300
    camera_topic: str = ""                  # empty = the first Gazebo topic ending in /image
    video_bridge_port: int = 5611
    video_max_fps: int = 15
    video_jpeg_quality: int = 80
    extra: dict = field(default_factory=dict)

    # ---- derived paths -------------------------------------------------
    @property
    def home_path(self) -> Path:
        return Path(self.home).expanduser()

    @property
    def server_path(self) -> Path:
        return Path(self.server_home).expanduser()

    @property
    def sitl_binary(self) -> Path:
        return Path(self.ardupilot_dir).expanduser() / "build" / "sitl" / "bin" / "arducopter"

    @property
    def copter_defaults(self) -> Path:
        return Path(self.ardupilot_dir).expanduser() / "Tools" / "autotest" / "default_params" / "copter.parm"

    def flight_dir(self, flight_id: str) -> Path:
        return self.home_path / "evidence" / "flights" / flight_id

    def state_dir(self, flight_id: str) -> Path:
        """Collector-protected state (commitment journal); deliberately outside the evidence tree."""
        return self.home_path / "collector_state" / flight_id

    def reference_dir(self, flight_id: str) -> Path:
        """Simulation reference truth. Only droneguard.evaluation may read this."""
        return self.home_path / "evaluation" / "reference" / flight_id

    def run_dir(self, flight_id: str) -> Path:
        return self.home_path / "runs" / flight_id


def load_config(home: str | None = None) -> Config:
    home_path = Path(home or os.environ.get("DG_HOME", "~/DroneGuard-V5-Data")).expanduser()
    cfg = Config(home=str(home_path),
                 server_home=os.environ.get("DG_SERVER_HOME", str(home_path.parent / "DroneGuard-V5-Server")))
    if os.environ.get("DG_ARDUPILOT"):
        cfg.ardupilot_dir = os.environ["DG_ARDUPILOT"]
    path = home_path / "config.json"
    if path.is_file():
        for key, value in json.loads(path.read_text()).items():
            if hasattr(cfg, key):
                setattr(cfg, key, value)
    for env, attr in (("DG_INTERVAL_S", "checkpoint_interval_s"), ("DG_APP_PORT", "app_port"),
                      ("DG_SERVER_PORT", "server_port"), ("DG_SPEEDUP", "sim_speedup")):
        if os.environ.get(env):
            setattr(cfg, attr, int(os.environ[env]))
    if os.environ.get("DG_SERVER_PORT"):
        cfg.server_url = f"http://127.0.0.1:{cfg.server_port}"
    for env, attr in (("DG_BACKEND", "sim_backend"), ("DG_GAZEBO_DIR", "gazebo_plugin_dir"), ("DG_GZ_CMD", "gz_command"),
                      ("DG_GZ_PYTHON", "gz_python"), ("DG_GZ_WORLD", "gazebo_world"), ("DG_CAMERA_TOPIC", "camera_topic")):
        if os.environ.get(env):
            setattr(cfg, attr, os.environ[env])
    for env, attr in (("DG_GZ_GUI", "gazebo_gui"), ("DG_GZ_HEADLESS", "gazebo_headless_rendering")):
        if os.environ.get(env) is not None:
            setattr(cfg, attr, os.environ[env] not in ("0", "", "false", "no"))
    if os.environ.get("DG_GZ_ENV") is not None:          # JSON object; "{}" removes the WSL2 GPU variables
        cfg.gazebo_env = json.loads(os.environ["DG_GZ_ENV"] or "{}")
    return cfg


def save_config(cfg: Config) -> None:
    cfg.home_path.mkdir(parents=True, exist_ok=True)
    (cfg.home_path / "config.json").write_text(json.dumps(asdict(cfg), indent=2, sort_keys=True))


class Materials:
    """Keys and trust documents each role needs. Loaded by role so that roles stay separable."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        k = cfg.home_path / "keys"
        self.collector = K.SigningKey.load(k / "collector" / "private.pem")
        self.custodian = K.SigningKey.load(k / "custodian" / "private.pem")  # TEST key on the same machine in A5
        self.mavlink_secret = bytes.fromhex((k / "mavlink" / "secret.hex").read_text().strip())
        t = cfg.home_path / "trust"
        self.verifier_trust = K.TrustStore.load(t / "verifier_trust.json")
        self.enrolment = json.loads((t / "collector_enrolment.json").read_text())
        self.policy_signed = json.loads((t / "mission_rules.signed.json").read_text())

    @property
    def policy(self) -> dict:
        return self.policy_signed["payload"]


def provision(cfg: Config, force: bool = False) -> dict:
    """Create TEST keys, trust stores and the signed policy if they do not exist yet.

    A5 uses test keys only. In this single-machine setup the custodian key sits next to the
    collector key; that is a simulation of the custodian role, documented as such.
    """
    home, srv = cfg.home_path, cfg.server_path
    done = home / "trust" / "verifier_trust.json"
    if done.is_file() and not force:
        return {"provisioned": False}
    custodian, collector, server = K.SigningKey.generate(), K.SigningKey.generate(), K.SigningKey.generate()
    custodian.save(home / "keys" / "custodian" / "private.pem")
    collector.save(home / "keys" / "collector" / "private.pem")
    server.save(srv / "keys" / "private.pem")
    mav = home / "keys" / "mavlink"
    mav.mkdir(parents=True, exist_ok=True)
    os.chmod(mav, 0o700)
    fd = os.open(mav / "secret.hex", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(secrets.token_hex(32))  # random 32 bytes, never a passphrase
    verifier = K.TrustStore()
    verifier.pin("custodian", custodian)
    verifier.pin("server", server)
    verifier.save(home / "trust" / "verifier_trust.json")
    server_trust = K.TrustStore()
    server_trust.pin("custodian", custodian)
    server_trust.save(srv / "trust.json")
    t = now_ms()
    (home / "trust" / "collector_enrolment.json").write_text(json.dumps(K.enrolment(custodian, collector, t)))
    (home / "trust" / "mission_rules.signed.json").write_text(json.dumps(custodian.sign(P.default_policy())))
    save_config(cfg)
    return {"provisioned": True, "custodian": custodian.key_id, "collector": collector.key_id,
            "server": server.key_id, "key_class": "test"}
