# DroneGuard V5 - Gazebo backend (3D simulation, camera, video evidence)

The application has two simulation backends, chosen in the interface for each session:

| Backend | Physics | 3D view | Camera / video evidence | Status |
|---|---|---|---|---|
| `sitl` (fallback) | ArduCopter SITL built-in model (`--model +`) | none | none | flown many times, see run evidence |
| `gazebo` | Gazebo Harmonic + unchanged ArduPilotPlugin (`--model JSON`, lock-step) | Gazebo window | Gazebo camera, recorded and hashed | see "What has been run" at the end |

Everything else (evidence link, signing, 60 s checkpoints, receipts, C4-C7, alerts, Security Lab)
is the same code for both backends.

## 1. Components and versions

| Item | Version / source | Changed by DroneGuard? |
|---|---|---|
| ArduPilot | Copter 4.6.3, `~/ardupilot` (commit 92b0cd78) | no - same binary as SITL-only |
| Gazebo | Harmonic (gz-sim 8.x), OSRF packages for Ubuntu 24.04 | no |
| ArduPilot Gazebo plugin | `ArduPilot/ardupilot_gazebo` pinned to `f116b035` (2026-10-29), built in `~/DroneGuard-V5-Gazebo` | no source change |
| World / vehicle | upstream `worlds/iris_runway.sdf` with `iris_with_gimbal` (camera 640x480, 10 Hz) | no |
| Parameters | approved baseline + V5 stream overlay + `configurations/droneguard_v5_gazebo.parm` (`FRAME_CLASS 1`, `FRAME_TYPE 1`: the Gazebo Iris is an X frame) | overlay only; baseline file untouched |
| Camera bridge | `droneguard/video/bridge.py`, run with `/usr/bin/python3` and the Gazebo Python bindings | - |

The frame overlay is a deviation from the approved A3 baseline parameters for Gazebo sessions only
(change request CR7, team approval pending); it is recorded in every Gazebo flight's `sitl_command`.

## 2. Install (once, on the benchmark PC)

    cd ~/DroneGuard-V5
    bash scripts/setup_gazebo_harmonic.sh --check     # what is present / missing, changes nothing
    bash scripts/setup_gazebo_harmonic.sh             # installs (asks for sudo), builds the plugin

It adds the OSRF package source, installs `gz-harmonic`, `python3-gz-transport13`,
`python3-gz-msgs10` and the plugin's build dependencies, clones and builds the plugin at the pinned
commit, and installs Pillow into the DroneGuard `.venv`. It does not touch `~/ardupilot`, the other
virtual environments or any evidence folder. Disk: about 2 GB.

## 3. Start (no terminal)

Start DroneGuard as usual (desktop shortcut or `./launch.sh`). In **Live Flight > Simulation**
choose **Backend: Gazebo 3D + camera + ArduCopter SITL** and press **Start simulation** (or run an
automated mission). The application then starts, in this order: Gazebo server (with the world and
the plugin), the Gazebo 3D window, ArduCopter SITL (`--model JSON`), the control link, MAVLink
signing, the evidence recorder, the camera bridge and the video recorder. **Stop / reset** and
**Shut down** stop all of them. The line under the backend selector says whether the Gazebo backend
is ready on this machine and, if not, exactly what is missing.

GPU: `GALLIUM_DRIVER=d3d12` and `MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA` are applied to Gazebo and
the camera bridge (configuration key `gazebo_env`; also exported by `launch.sh` under WSL).

Useful settings (`~/DroneGuard-V5-Data/config.json` or environment):

| Key / variable | Default | Meaning |
|---|---|---|
| `sim_backend` / `DG_BACKEND` | `sitl` | default backend offered by the interface |
| `gazebo_plugin_dir` / `DG_GAZEBO_DIR` | `~/DroneGuard-V5-Gazebo/ardupilot_gazebo` | plugin checkout (`build/`, `models/`, `worlds/`) |
| `gazebo_gui` / `DG_GZ_GUI` | on | open the 3D window |
| `gazebo_headless_rendering` / `DG_GZ_HEADLESS` | off | EGL rendering without a display (no 3D window) |
| `camera_topic` / `DG_CAMERA_TOPIC` | empty | camera image topic; empty = first topic ending in `/image` |
| `video_max_fps`, `video_jpeg_quality` | 15, 80 | recording rate cap and JPEG quality |

## 4. Camera and video evidence pipeline

    Gazebo camera sensor --gz-transport--> bridge.py (system Python) --local TCP, raw frames-->
    VideoRecorder (DroneGuard) --JPEG once--> SegmentWriter --> raw/video/seg_NNNNNN.mjpeg
                                   |                 |
                         live view in the UI   running SHA-256 + block commitment every 2 s
                                                     + on-disk re-verification (evidence monitor)

* A video segment is a Motion-JPEG stream (JPEG images one after another; plays in VLC / ffplay).
  Each frame carries a comment with its index, Gazebo simulation time and collector receive time.
* Video segments rotate together with telemetry segments, so each 60 s checkpoint lists the
  telemetry segment **and** the video segment of the same interval, each with its own SHA-256.
  The checkpoint is signed (Ed25519), chained and receipted exactly as before.
* The picture in the interface is the newest recorded frame, never a different stream. Without a
  camera source the interface says so; the application has no test pattern or placeholder video.
* C4 re-hashes video segments after the flight like any other evidence. Video is a visual record:
  it is integrity-protected, but it is not an input to the three rule decisions.

Security Lab on video (choose "video" as the evidence source): modify committed bytes, delete a
committed block, delete the open segment, truncate, delete a segment awaiting its receipt, delete an
anchored segment. Offline cases: one byte changed, one frame cut out (file still plays), segment
deleted. Detection comes from the same detectors as for telemetry.

Monitor cost: the open segment is fully re-hashed every second; finalized segments are checked by
size and modification time every second and fully re-hashed in turn (one per second). A change that
keeps size and modification time is therefore found within one second per finalized segment.

## 5. Test plan on the benchmark PC (please report each line)

| # | Step | Expected |
|---|---|---|
| G1 | `bash scripts/setup_gazebo_harmonic.sh --check` | all items `[ok]` |
| G2 | Start a Gazebo session | Gazebo window opens with the Iris on the runway; state reaches READY; header shows signed MAVLink |
| G3 | Camera card | live picture; frame counter rises; "open segment video/seg_...: N frames, K committed blocks" |
| G4 | Arm, take off 30 m, move with the pad, land | drone moves in the Gazebo window, on the map and in the camera picture together |
| G5 | Automated mission "Altitude violation" | live R1 alert; final decision Violation |
| G6 | Evidence Security page after 60 s | each checkpoint lists a telemetry and a video segment with digests, signature and receipt |
| G7 | After landing | C4 table shows video segments VERIFIED; video links open and play |
| G8 | Lab session, source "video": modify committed bytes | EVIDENCE MODIFICATION DETECTED (video), before checkpoint; segment `failed_before_submission` |
| G9 | Lab session, source "video": delete an anchored segment | EVIDENCE SEGMENT MISSING (video), after checkpoint; C4 `MISSING_EVIDENCE` |
| G10 | Offline case "one frame cut out" on a finished Gazebo flight | `HASH_MISMATCH` for that video segment; test outcome PASSED |
| G11 | Stop / reset, then start a SITL-only session | Gazebo closes; SITL-only still works |
| G12 | Simulation clock 21:30 with Gazebo | vehicle clock shows 21:30; R3 alert (checks that `--start-time` works with the JSON model) |

If G2 fails, the message shown in the state banner and `~/DroneGuard-V5-Data/runs/<flight>/gazebo/gazebo_server.log`
contain the reason; send both.

## 6. Known limits

* The camera is the upstream gimbal camera (640x480, 10 Hz); frames faster than `video_max_fps` are not recorded.
* Motion-JPEG is large (about 25-40 MB per minute at these settings); retention needs a decision.
* Frames falsified before the collector (inside Gazebo or the bridge) are committed as received.
* Simulated time follows Gazebo's physics. If Gazebo runs slower than real time, the vehicle clock falls
  behind the collector clock; once the difference exceeds the C5 tolerance (5 s) DroneGuard reports
  TIMESTAMP_INCONSISTENCY and the operating-time rule becomes Inconclusive. This is the intended reaction to a
  vehicle clock that does not keep pace, but it means the real-time factor must stay close to 1 for R3 demos.
  The observed clock offset is shown with the trust states of every flight.

## 7. What has been run, and where

| Part | Development workspace (5 Dec) | Benchmark PC |
|---|---|---|
| Orchestrated start: Gazebo server + SITL `--model JSON` + signing + recorder + camera bridge | run (Gazebo Harmonic 8.10 from conda-forge, plugin commit f116b035, headless software rendering) | not yet |
| Take-off / hover / go-to / land in Gazebo physics through the application | run (flights F-20261205-183033, F-20261205-183606) | not yet |
| Camera topic discovery, frame bridge, live picture in the interface | run (640x480, about 5.6 frames/s on 2 CPU cores without a GPU) | not yet |
| Video segments in the 60 s checkpoints, receipts, C4 | run | not yet |
| Lab and offline video tampering cases | run | not yet |
| `scripts/setup_gazebo_harmonic.sh` (OSRF packages, full plugin build incl. camera plugins) | **not run** (the package source is not reachable from the workspace) | not yet |
| Gazebo 3D window, D3D12 GPU rendering, real-time factor near 1 | **not run** | not yet |
| Simulation clock other than the current time (`--start-time`) with the JSON model | start time 19:00 used; pace was 0.57 of real time here, so the clock check failed as designed | not yet |
| Windows desktop shortcut | **not run** | not yet |

Evidence: `docs/run_evidence/2026-12-05b/` (`gazebo_smoke.json`, `ui_gazebo_live_flight.png`,
`gazebo_recorded_frame_847.jpg`). In the workspace only the ArduPilotPlugin library was built (linked with
`--as-needed`); the plugin's two camera helper libraries were not, and Gazebo logged them as missing without
effect on the camera topic. The setup script builds the complete upstream project.
