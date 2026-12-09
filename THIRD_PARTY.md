# Third-party software and licences

State described: commit `337032a`. Licence names are given as each project publishes them, as far as
known when this file was written. Confirm every row before the release tag
(`.venv/bin/pip show <package>` prints the licence field of an installed package). Rows marked
**to verify** are not known.

## Project licence

**No licence has been assigned to DroneGuard.** The choice needs the agreement of all six authors
and has not been made. Until it is made, others have no stated permission to reuse the code. This
file records what a choice has to respect; it does not make the choice.

What the choice has to respect:

1. The bundled Leaflet files stay under BSD-2-Clause and keep their copyright notice.
2. `setup/gryphon.patch` contains lines of GRYPHON's source. GRYPHON's licence applies to it
   (**to verify**), whatever the project licence is.
3. pymavlink is LGPL-3.0. DroneGuard imports it unmodified and does not redistribute it. If a copy
   is ever bundled or modified, the LGPL conditions apply to that copy.
4. ArduPilot, Mission Planner and Gazebo are run as separate programs and are not part of this
   repository.
5. Course or university rules on ownership of capstone work: **to be checked by the team**.
6. Every author of a file must agree to the licence of that file, including the members whose A3
   and A4 files are in this tree.

## Bundled in this repository

| Component | Version | Licence | Where | Notes |
|---|---|---|---|---|
| Leaflet | 1.9.4 | BSD-2-Clause | `droneguard/ui/vendor/leaflet/` | Licence text in `droneguard/ui/vendor/leaflet/LICENSE`. Unmodified. |
| `setup/gryphon.patch` | for GRYPHON `d42bbfd7` | GRYPHON's licence, **to verify** | `setup/` | Small patch applied to a GRYPHON checkout for the optional baseline. |
| `DroneGuard_Baseline_4.6.3.param`, `configurations/*.parm` | ArduCopter 4.6.3 | parameter values | repository root, `configurations/` | Parameter sets for ArduPilot SITL. ArduPilot itself is GPL-3.0. |

## Installed by `scripts/setup_v5_env.sh` (not bundled)

Pinned in `requirements-v5.txt`.

| Package | Version | Licence | Used for |
|---|---|---|---|
| fastapi | 0.165.2 | MIT | Application and checkpoint-server HTTP interface |
| uvicorn | 0.55.0 | BSD-3-Clause | HTTP server |
| cryptography | 51.0.1 | Apache-2.0 or BSD-3-Clause | Ed25519 signatures |
| pymavlink | 2.4.50 | LGPL-3.0 | MAVLink parsing, signing checks, onboard log reading |
| pillow | 13.0.0 | MIT-CMU | JPEG encoding of video evidence |
| pytest | 9.2.0 | MIT | Tests |
| httpx | 0.29.0 | BSD-3-Clause | Test client |

Packages that these pull in are not listed. A full list with licences: **to verify** with
`.venv/bin/pip install pip-licenses && .venv/bin/pip-licenses` (development environment only).

## External programs (installed separately, not bundled)

| Program | Version | Licence | Role |
|---|---|---|---|
| ArduPilot (ArduCopter SITL) | 4.6.3, `92b0cd78` | GPL-3.0 | Simulated flight controller |
| Gazebo Harmonic | — | Apache-2.0 | Optional 3D simulation and camera |
| `ardupilot_gazebo` | `f116b035` | LGPL-3.0 | Gazebo plugin for ArduPilot |
| Mission Planner | 1.3.83 | GPL-3.0 | Baseline |
| GRYPHON | `d42bbfd7` | **to verify** | Baseline |

## Online services

| Service | Used by | Notes |
|---|---|---|
| Esri World Imagery tiles (`server.arcgisonline.com`) | `droneguard/ui/satellite.js`, live map | Fetched by the browser at run time; not stored. Display only, never an input to verification or decisions. Attribution shown on the map: "Imagery © Esri and contributors". Esri's terms of use apply: **to verify** for this use. The interface works without it. |

## Local Licence Verification — 9 December 2026

FZ checked the licence metadata of all seven pinned Python
packages in the installed V5 environment.

The bundled Leaflet BSD-2-Clause licence was also checked.

Supporting evidence:
A5_FZ_108_Third_Party_License_Check.txt

External program licences, transitive dependencies, Esri terms,
and the project licence remain pending verification or approval.

## Additional test dependencies - 9 December 2026

| Component | Version | Purpose |
|---|---|---|
| jsonschema | 4.26.0 | C9 schema validation |
| referencing | 0.37.0 | Schema reference resolution |
| tzdata | 2026.6 | Timezone data |
| Node.js | 18.19.1 | UI tests |

Licence verification remains pending.
Python requirements: requirements-v5-sm-test.txt.
Environment evidence: A5_FZ_116_Integrated_Environment.txt.
These dependencies are not bundled in the repository.
