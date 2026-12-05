@echo off
rem Double-click launcher for Windows (starts DroneGuard inside WSL and opens the browser).
rem Edit the path if the checkout is not in ~/DroneGuard-V5.
wsl.exe bash -lc "~/DroneGuard-V5/launch.sh"
