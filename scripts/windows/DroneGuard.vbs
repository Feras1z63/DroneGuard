' DroneGuard V5 - start without any terminal window (Windows). The WSL process runs hidden;
' the DroneGuard interface opens in the default browser. Stop it with "Shut down DroneGuard"
' in the interface. Edit DG_PATH if the checkout is not in ~/DroneGuard-V5.
Const DG_PATH = "~/DroneGuard-V5"
Set shell = CreateObject("WScript.Shell")
shell.Run "wsl.exe bash -lc """ & DG_PATH & "/launch.sh""", 0, False
