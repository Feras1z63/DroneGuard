"""Start and stop ArduCopter SITL (simulation only; this module never talks to real hardware).

Each run gets a fresh working directory, so parameters come only from the listed defaults
files (ArduPilot copter defaults, the approved DroneGuard baseline, the V5 overlay) and the
onboard log of the run is the only file in its logs/ folder.
"""
from __future__ import annotations

import datetime as dt
import subprocess
import time
from pathlib import Path
from zoneinfo import ZoneInfo


def start_time_for(local_hhmm: str, tz: str = "Asia/Riyadh") -> tuple[int, int]:
    """Unix start time that places the simulated clock at local_hhmm today, and its offset from real time."""
    now = dt.datetime.now(ZoneInfo(tz))
    hour, minute = map(int, local_hhmm.split(":"))
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return int(target.timestamp()), int(target.timestamp() - now.timestamp())


class Sitl:
    def __init__(self, cfg):
        self.cfg, self.proc, self.run_dir, self.cmd = cfg, None, None, None

    def start(self, run_dir: Path, start_time_unix: int | None = None, extra_defaults=(), model: str = "+") -> list[str]:
        """model "+" = built-in quadcopter physics (SITL only); "JSON" = physics from Gazebo (ArduPilotPlugin)."""
        if not self.cfg.sitl_binary.is_file():
            raise FileNotFoundError(f"SITL binary not found: {self.cfg.sitl_binary}")
        self.stop()
        work = Path(run_dir) / "sitl"
        work.mkdir(parents=True, exist_ok=True)
        defaults = ",".join(str(p) for p in (self.cfg.copter_defaults, Path(self.cfg.param_file),
                                             Path(self.cfg.overlay_param_file), *extra_defaults))
        cmd = [str(self.cfg.sitl_binary), "--model", model, "--speedup", str(self.cfg.sim_speedup), "--slave", "0",
               "--defaults", defaults, "--sim-address=127.0.0.1", "-I0", "--home", self.cfg.home_location]
        if start_time_unix is not None:
            cmd += ["--start-time", str(int(start_time_unix))]
        self.cmd, self.run_dir = cmd, work
        self.log = open(work / "sitl_stdout.log", "wb")
        self.proc = subprocess.Popen(cmd, cwd=work, stdout=self.log, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL)
        return cmd

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def onboard_logs(self) -> list[Path]:
        return sorted((self.run_dir / "logs").glob("*.BIN")) if self.run_dir else []

    def wait_log_stable(self, timeout_s: float = 30.0, stable_s: float = 3.0) -> Path | None:
        """Wait until the newest onboard log stops growing (the controller has flushed it after disarm)."""
        end, last, since = time.monotonic() + timeout_s, None, time.monotonic()
        while time.monotonic() < end:
            logs = self.onboard_logs()
            size = (logs[-1], logs[-1].stat().st_size) if logs else None
            if size != last:
                last, since = size, time.monotonic()
            elif size and time.monotonic() - since >= stable_s:
                return logs[-1]
            time.sleep(0.5)
        return last[0] if last else None

    def stop(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=5)
            self.proc = None
            try:
                self.log.close()
            except Exception:
                pass
