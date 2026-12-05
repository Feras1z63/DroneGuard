"""Start and stop Gazebo Harmonic for the Gazebo simulation backend (simulation only).

Gazebo provides the physics, the 3D scene and the camera; ArduCopter SITL runs with
`--model JSON` and exchanges servo outputs and vehicle state with the unchanged upstream
ArduPilotPlugin (UDP 9002, lock-step). The upstream world `iris_runway.sdf` and its
`iris_with_gimbal` model are used as they are; no model or plugin source is modified.

The server is started with rendering so that the camera sensor produces frames; the 3D
window is a separate GUI process that can be left out. Environment variables for the GPU
(WSL2: GALLIUM_DRIVER=d3d12, MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA) come from the
configuration and are applied to Gazebo and to the camera bridge.
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
from pathlib import Path


class Gazebo:
    def __init__(self, cfg):
        self.cfg, self.server, self.gui, self.cmd, self.logs = cfg, None, None, None, []

    @property
    def root(self) -> Path:
        return Path(self.cfg.gazebo_plugin_dir).expanduser()

    def world(self) -> Path:
        world = Path(self.cfg.gazebo_world).expanduser()
        return world if world.is_absolute() else self.root / "worlds" / self.cfg.gazebo_world

    def env(self) -> dict:
        env = dict(os.environ)
        env.update({k: str(v) for k, v in (self.cfg.gazebo_env or {}).items()})
        env["GZ_VERSION"] = "harmonic"
        join = lambda new, old: os.pathsep.join([new] + ([old] if old else []))
        env["GZ_SIM_SYSTEM_PLUGIN_PATH"] = join(str(self.root / "build"), env.get("GZ_SIM_SYSTEM_PLUGIN_PATH"))
        env["GZ_SIM_RESOURCE_PATH"] = join(os.pathsep.join([str(self.root / "models"), str(self.root / "worlds")]),
                                           env.get("GZ_SIM_RESOURCE_PATH"))
        return env

    def preflight(self) -> list[str]:
        """Everything that must exist before a Gazebo session can start; an empty list means ready."""
        problems = []
        if shutil.which(self.cfg.gz_command) is None and not Path(self.cfg.gz_command).is_file():
            problems.append(f"Gazebo command '{self.cfg.gz_command}' not found (install Gazebo Harmonic)")
        if not (self.root / "build" / "libArduPilotPlugin.so").is_file():
            problems.append(f"ArduPilot Gazebo plugin not built: {self.root / 'build' / 'libArduPilotPlugin.so'}")
        if not self.world().is_file():
            problems.append(f"world file not found: {self.world()}")
        if not Path(self.cfg.gazebo_param_file).is_file():
            problems.append(f"Gazebo parameter overlay not found: {self.cfg.gazebo_param_file}")
        if shutil.which(self.cfg.gz_python) is None and not Path(self.cfg.gz_python).is_file():
            problems.append(f"camera bridge interpreter not found: {self.cfg.gz_python}")
        else:
            bridge = Path(__file__).resolve().parent.parent / "video" / "bridge.py"
            try:
                probe = subprocess.run([self.cfg.gz_python, "-c",
                                        "import importlib,sys\nfor t,m in((13,10),(14,11),(12,9)):\n"
                                        "    try:\n        importlib.import_module(f'gz.transport{t}');"
                                        "importlib.import_module(f'gz.msgs{m}.image_pb2');sys.exit(0)\n"
                                        "    except ImportError: pass\nsys.exit(3)"],
                                       capture_output=True, timeout=20, env=self.env())
                if probe.returncode != 0:
                    problems.append(f"{self.cfg.gz_python} has no Gazebo Python bindings "
                                    "(python3-gz-transport13, python3-gz-msgs10): the camera cannot be recorded")
            except (OSError, subprocess.TimeoutExpired) as error:
                problems.append(f"camera bridge interpreter failed: {error}")
            if not bridge.is_file():
                problems.append("droneguard/video/bridge.py is missing")
        try:
            import PIL  # noqa: F401
        except ImportError:
            problems.append("Pillow is not installed in the DroneGuard environment (pip install -r requirements-v5.txt)")
        return problems

    def start(self, run_dir: Path) -> list[str]:
        self.stop()
        work = Path(run_dir) / "gazebo"
        work.mkdir(parents=True, exist_ok=True)
        gz, env = self.cfg.gz_command, self.env()
        cmd = [gz, "sim", "-r", "-s", "-v", "3"]
        if self.cfg.gazebo_headless_rendering:
            cmd.append("--headless-rendering")
        cmd.append(str(self.world()))
        self.cmd = cmd
        log = open(work / "gazebo_server.log", "wb")
        self.logs = [log]
        self.server = subprocess.Popen(cmd, cwd=work, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       env=env, start_new_session=True)
        if self.cfg.gazebo_gui and not self.cfg.gazebo_headless_rendering:
            gui_log = open(work / "gazebo_gui.log", "wb")
            self.logs.append(gui_log)
            self.gui = subprocess.Popen([gz, "sim", "-g", "-v", "2"], cwd=work, stdout=gui_log, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL, env=env, start_new_session=True)
        return cmd

    def alive(self) -> bool:
        return self.server is not None and self.server.poll() is None

    def log_tail(self, lines: int = 8) -> str:
        try:
            text = Path(self.logs[0].name).read_text(errors="replace") if self.logs else ""
            return " | ".join(text.splitlines()[-lines:])
        except OSError:
            return ""

    def stop(self):
        for proc in (self.gui, self.server):
            if proc is not None and proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)       # `gz sim` starts child processes
                    proc.wait(timeout=6)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
        self.server = self.gui = None
        for log in self.logs:
            try:
                log.close()
            except OSError:
                pass
        self.logs = []
