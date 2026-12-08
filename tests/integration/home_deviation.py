"""Offline, read-only: how far is the Home each source reports from the configured (authorised) Home?

Development data only. Used to justify the P5 tolerances (docs/HOME_REFERENCE_TOLERANCES.md) and to
repeat the measurement on another data home before a freeze. Nothing is flown and nothing is written
except the optional --out file. Do not run it on held-out pilot flights to choose a tolerance.

    .venv/bin/python tests/integration/home_deviation.py                  # flights of the current data home
    .venv/bin/python tests/integration/home_deviation.py DIR [DIR ...] --out home_deviation.json
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from droneguard.config import load_config                                  # noqa: E402
from droneguard.core import policy as P                                    # noqa: E402
from droneguard.trust import sources as S                                  # noqa: E402


def measure(flight_dir: Path, home: dict, thresholds: dict) -> list[dict]:
    try:
        meta = json.loads((flight_dir / "metadata" / "flight.json").read_text())
    except (OSError, ValueError):
        meta = {}
    rows = []
    bins = sorted((flight_dir / "raw" / "onboard").glob("*.BIN"))
    for name, load in (("telemetry", lambda: S.load_telemetry(flight_dir, thresholds)),
                       ("onboard_bin", lambda: S.load_bin(bins[0], thresholds) if bins else None)):
        try:
            src = load()
        except Exception as error:                                         # a damaged development flight: skip it
            rows.append({"flight_id": flight_dir.name, "source": name, "error": str(error)[:100]})
            continue
        if not src or not src.get("home"):
            continue
        ref = S.home_reference(src, home)
        rows.append({"flight_id": flight_dir.name, "backend": meta.get("backend", "sitl"),
                     "lab_session": bool(meta.get("lab_mode")), "source": name,
                     "horizontal_error_mm": ref["horizontal_error_mm"], "vertical_error_mm": ref["vertical_error_mm"]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("flights_dirs", nargs="*", help="folders that contain F-* flight folders (default: this data home)")
    ap.add_argument("--home", help="lat,lon,alt_m (default: home_location of the configuration)")
    ap.add_argument("--out")
    args = ap.parse_args()
    cfg = load_config()
    home = P.authorised_home(args.home or cfg.home_location)
    thresholds = P.default_policy()["thresholds"]
    roots = [Path(p) for p in args.flights_dirs] or [cfg.home_path / "evidence" / "flights"]
    flights = sorted({d.resolve() for root in roots for d in root.glob("F-*") if d.is_dir()})
    rows = [r for d in flights for r in measure(d, home, thresholds)]
    good = [r for r in rows if "error" not in r]
    print(f"configured Home {home['lat_e7'] / 1e7:.6f}, {home['lon_e7'] / 1e7:.6f}, {home['alt_msl_mm'] / 1000:.1f} m; "
          f"{len({r['flight_id'] for r in good})} flights with a reported Home out of {len(flights)}; {len(good)} observations")
    groups = {"all": good}
    for r in good:
        groups.setdefault(f"{r['backend']} / {r['source']}", []).append(r)
    for label, sel in groups.items():
        h = [r["horizontal_error_mm"] for r in sel]
        v = [r["vertical_error_mm"] for r in sel if r["vertical_error_mm"] is not None]
        line = f"{label:24} n={len(sel):3}  horizontal mm: min {min(h)} median {int(statistics.median(h))} max {max(h)}"
        if v:
            line += f"   vertical mm: min {min(v):+d} median {int(statistics.median(v)):+d} max {max(v):+d}"
        print(line)
    tol = P.HOME_TOLERANCE
    beyond = [r for r in good if r["horizontal_error_mm"] > tol["horizontal_tolerance_mm"]
              or (r["vertical_error_mm"] is not None and abs(r["vertical_error_mm"]) > tol["vertical_tolerance_mm"])]
    print(f"tolerances {tol['horizontal_tolerance_mm']} mm horizontal, {tol['vertical_tolerance_mm']} mm vertical: "
          f"{len(beyond)} observation(s) beyond" + "".join(f"\n  {r}" for r in beyond[:10]))
    if args.out:
        Path(args.out).write_text(json.dumps({"home": home, "observations": rows}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
