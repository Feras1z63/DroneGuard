"""Live Monitoring Engine - provisional rule observations during flight (not final decisions).

Works on the decoded evidence stream of the C1 recorder. An alert opens after
`min_samples` consecutive samples beyond the limit, tracks its peak while active, and
resolves after the value is back inside the limit minus a hysteresis band, so one breach is
one alert rather than one alert per sample, and a second breach later is a second alert.
Final compliance decisions are produced after landing by C7 from eligible evidence only.
"""
from __future__ import annotations

import itertools

from ..core.policy import window_check
from ..sim.clock_reference import expected_vehicle_time

TRUST = {"valid": "authenticated MAVLink (signature valid)", "unsigned": "unauthenticated (unsigned MAVLink)",
         "bad_signature": "authentication failed", "stale_timestamp": "replayed / stale signature",
         "no_key": "not checked (no key)"}


class RuleMonitor:
    def __init__(self, policy: dict, flight_id: str, clock: dict, emit):
        self.policy, self.flight_id, self.clock, self.emit = policy, flight_id, clock, emit
        self.n = policy["thresholds"]["breach_min_consecutive_samples"]
        self.active: dict[str, dict] = {}
        self.count = {"altitude": [0, 0], "geofence": [0, 0], "operating_time": [0, 0]}   # [beyond, inside]
        self.ids = itertools.count(1)
        self.alerts: list[dict] = []
        self.first_cross: dict[str, int] = {}   # rule -> rx time of the first sample beyond the limit

    def _open(self, rule, rule_id, live, rec, measured, threshold, exceeded, text):
        alert = {"violation_id": f"{self.flight_id}-V{next(self.ids):03d}", "flight_id": self.flight_id,
                 "rule": rule, "rule_id": rule_id, "status": "active", "provisional": True,
                 "detected_utc_ms": rec["rx_utc_ms"], "first_sample_beyond_limit_utc_ms": self.first_cross[rule],
                 "detection_latency_ms": rec["rx_utc_ms"] - self.first_cross[rule],
                 "vehicle_utc_ms": live.get("vehicle_utc_ms"), "measured": measured, "threshold": threshold,
                 "exceeded_by": exceeded, "peak": measured, "text": text,
                 "evidence_source": "live MAVLink telemetry (C1 evidence link)", "record": rec["i"],
                 "evidence_trust": TRUST.get(rec["sig"], rec["sig"]), "duration_ms": 0, "resolved_utc_ms": None}
        self.active[rule] = alert
        self.alerts.append(alert)
        self.emit("rule_alert", dict(alert))

    def _step(self, rule, rule_id, beyond, inside, live, rec, measured, threshold, exceeded, text):
        c = self.count[rule]
        if beyond:
            if c[0] == 0 and rule not in self.active:
                self.first_cross[rule] = rec["rx_utc_ms"]
            c[0], c[1] = c[0] + 1, 0
        elif inside:
            c[0], c[1] = 0, c[1] + 1
        else:
            c[0] = 0
        alert = self.active.get(rule)
        if alert is None:
            if c[0] >= self.n:
                self._open(rule, rule_id, live, rec, measured, threshold, exceeded, text)
            return
        alert["duration_ms"] = rec["rx_utc_ms"] - alert["detected_utc_ms"]
        if beyond and isinstance(measured, int) and measured > alert["peak"]:
            alert["peak"], alert["exceeded_by"] = measured, exceeded
        if c[1] >= self.n:
            alert.update(status="resolved", resolved_utc_ms=rec["rx_utc_ms"])
            del self.active[rule]
            self.emit("rule_alert", dict(alert))

    def update(self, live: dict, rec: dict):
        rules = self.policy["rules"]
        alt, lim = live.get("rel_alt_mm"), rules["altitude"]["limit_mm"]
        if alt is not None:
            self._step("altitude", "R1", alt > lim, alt <= lim - 1000, live, rec, alt, lim, alt - lim,
                       f"ALTITUDE VIOLATION DETECTED - current {alt / 1000:.1f} m, allowed {lim / 1000:.0f} m")
        dist, rad = live.get("dist_home_mm"), rules["geofence"]["radius_mm"]
        if dist is not None:
            self._step("geofence", "R2", dist > rad, dist <= rad - 2000, live, rec, dist, rad, dist - rad,
                       f"GEOFENCE VIOLATION DETECTED - {dist / 1000:.1f} m from Home, allowed {rad / 1000:.0f} m")
        t = live.get("vehicle_utc_ms")
        if t is not None and live.get("armed"):
            w = window_check(self.policy, t, t)
            label = "simulation clock" if self.clock.get("mode") == "simulation" else "real time"
            self._step("operating_time", "R3", not w["inside"], w["inside"], live, rec, w["start_local"],
                       w["window_local"], f"{w['outside_by_ms'] // 1000} s",
                       f"OPERATING-TIME VIOLATION DETECTED - armed at {w['start_local'][11:19]} ({label}), "
                       f"allowed {w['window_local']}")
        elif not live.get("armed") and "operating_time" in self.active:
            alert = self.active.pop("operating_time")
            alert.update(status="resolved", resolved_utc_ms=rec["rx_utc_ms"],
                         duration_ms=rec["rx_utc_ms"] - alert["detected_utc_ms"])
            self.emit("rule_alert", dict(alert))

    def close(self, now_ms: int):
        for alert in list(self.active.values()):
            alert.update(status="ended with flight", resolved_utc_ms=now_ms, duration_ms=now_ms - alert["detected_utc_ms"])
            self.emit("rule_alert", dict(alert))
        self.active.clear()


class ClockMonitor:
    """Live C5 timing observation: vehicle clock against the collector clock and the declared offset.

    The custodian-signed run authorisation declares the clock mode and offset. If the vehicle's own
    UTC (GPS-derived; the simulation clock in SITL) differs from collector time + declared offset by
    more than the tolerance, time evidence of this source cannot place the armed period, and a
    TIMESTAMP_INCONSISTENCY security alert is raised once (and resolved if the clocks agree again).
    It is a security alert, never a rule violation.
    """

    def __init__(self, declared_offset_ms: int, tolerance_ms: int, emit,
                 min_samples: int = 3, clock=None, reference_provider=None):
        self.declared, self.tol, self.emit, self.n = declared_offset_ms, tolerance_ms, emit, min_samples
        self.count = [0, 0]
        self.active: dict | None = None
        self.samples = 0
        self.clock = clock or {}
        self.reference_provider = reference_provider
        self.reference_unknown = False
        self.reference_status = "waiting"
        self.simulation_lag_ms = None

    def update(self, live: dict, rec: dict):
        vehicle = live.get("vehicle_utc_ms")
        if vehicle is None:
            return
        self.samples += 1
        observed = vehicle - rec["rx_utc_ms"]
        difference = observed - self.declared
        mechanism = "live clock comparison (vehicle UTC vs collector UTC + declared offset)"

        if self.clock.get("reference") == "gazebo":

            reference = (
                self.reference_provider()
                if self.reference_provider is not None
                else None
            )

            result = expected_vehicle_time(
                reference,
                self.clock.get("simulation_start_utc_ms"),
                rec.get("rx_mono_ms", -1)
            )

            self.reference_status = result["status"]

            if result["status"] != "available":
                self.count = [0, 0]
                self.simulation_lag_ms = None

                if not self.reference_unknown:
                    self.reference_unknown = True

                    self.emit("security_alert", {
                        "alert": "CLOCK_REFERENCE_UNAVAILABLE",
                        "status": "active",
                        "source": "clock",
                        "detected_utc_ms": rec["rx_utc_ms"],
                        "eligible": False,
                        "detail": result["reason"],
                        "record": rec["i"],
                        "effect": "timing evidence cannot currently be assessed"
                    })

                return

            if self.reference_unknown:
                self.reference_unknown = False

                self.emit("security_alert", {
                    "alert": "CLOCK_REFERENCE_UNAVAILABLE",
                    "status": "resolved",
                    "source": "clock",
                    "resolved_utc_ms": rec["rx_utc_ms"]
                })

            self.simulation_lag_ms = result["simulation_lag_ms"]
            difference = vehicle - result["expected_utc_ms"]
            mechanism = "live clock comparison (vehicle UTC vs authorised Gazebo clock)"

        bad = abs(difference) > self.tol
        self.count = [self.count[0] + 1, 0] if bad else [0, self.count[1] + 1]
        if self.active is None and self.count[0] >= self.n:
            self.active = {"alert": "TIMESTAMP_INCONSISTENCY", "status": "active", "detected_utc_ms": rec["rx_utc_ms"],
                           "source": "telemetry", "observed_offset_ms": observed, "declared_offset_ms": self.declared,
                           "difference_ms": difference, "tolerance_ms": self.tol,
                           "phase": "before_checkpoint_submission", "record": rec["i"], "eligible": False,
                           "mechanism": mechanism,
                           "detail": f"vehicle clock is {abs(difference) / 1000:.0f} s away from the "
                                     "authorised clock",
                           "effect": "time evidence is not eligible for the operating-time rule; that rule may "
                                     "become Inconclusive"}
            self.emit("security_alert", dict(self.active))
        elif self.active is not None and self.count[1] >= self.n:
            self.emit("security_alert", dict(self.active, status="resolved", resolved_utc_ms=rec["rx_utc_ms"]))
            self.active = None
