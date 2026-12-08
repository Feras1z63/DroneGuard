# Home reference tolerances (P5): measurement and justification

Status: values chosen on 8 December 2026 from development data only, under the team lead's
authorisation of P5. They are new parameters. They are not thresholds of the signed mission policy;
they travel inside each signed run authorisation next to the authorised Home
(`home.horizontal_tolerance_mm`, `home.vertical_tolerance_mm`) and are defined once in
`droneguard/core/policy.py` (`HOME_TOLERANCE`). No held-out flight was looked at.

| Parameter | Value | Rule it gates |
|---|---|---|
| Horizontal tolerance | 1000 mm | R2 geofence (distance from Home) |
| Vertical tolerance | 500 mm | R1 altitude (height above Home) |

## What the tolerances decide

The authorised Home is the configured launch point (`home_location`, the value SITL receives as
`--home`), signed by the custodian in the run authorisation. Distances for R2 are measured from it.
Each source also reports a Home of its own: `HOME_POSITION` in telemetry, `ORGN` in the onboard
log. If a source's Home differs from the authorised Home by more than the tolerance, that source is
not eligible in the full variant (B3): horizontally for R2, vertically for R1, because a source's
relative altitude is measured from its own Home altitude.

## Measurement

`tests/integration/home_deviation.py`, read-only, over every development flight in the cloud
development workspace (5 to 8 December; SITL built from ArduPilot `92b0cd78`).

| Group | Observations | Horizontal error (mm) min / median / max | Vertical error (mm) min / median / max |
|---|---|---|---|
| All | 79 (40 flights) | 9 / 9 / 14 | +80 / +80 / +180 |
| SITL, telemetry | 37 | 9 / 9 / 9 | +80 / +80 / +90 |
| SITL, onboard log | 36 | 9 / 9 / 9 | +80 / +80 / +80 |
| Gazebo, telemetry | 3 | 9 / 14 / 14 | +180 / +180 / +180 |
| Gazebo, onboard log | 3 | 9 / 14 / 14 | +180 / +180 / +180 |

The errors are nearly constant, not noise: about 9 mm is the rounding of the configured coordinates
to 1e-7 degree (one step is about 11 mm), +80 mm is the height of the simulated vehicle's origin
above the configured ground altitude in SITL, and +180 mm is the same for the Gazebo model.

Limits of this data: three Gazebo flights only; one machine; no flight from the benchmark PC. The
script should be run on the benchmark PC's development flights before the freeze:

```bash
.venv/bin/python tests/integration/home_deviation.py ~/DroneGuard-V5-Data/evidence/flights --out home_deviation.json
```

If it reports any observation beyond a tolerance, do not widen the tolerance to fit; report the
observation and decide in the team.

## Why 1000 mm and 500 mm

Two conditions bound a tolerance, one from each side.

1. **Upper bound from the rule margin.** A rule reports Compliant at or below its limit and
   Violation only above limit plus margin (R1: 120 m + 1 m; R2: 150 m + 2 m). A tolerated Home
   error shifts what a source reports by at most the tolerance. If the tolerance exceeded the
   margin, a true value beyond limit plus margin could be reported at or below the limit, and a
   real breach would be reported Compliant. The margin itself is therefore the hard upper bound.
   With the tolerance at **half the margin**, such a value is still reported well above the limit:
   it lands in the margin band (Inconclusive, `WITHIN_MARGIN`) and cannot be reported Compliant,
   with as much room again in reserve. That gives 500 mm vertically and 1000 mm horizontally. For R2 the bound is conservative, because R2 distances are measured from the
   authorised Home and do not depend on the reported Home at all.
2. **Lower bound from normal behaviour.** The tolerance must not reject honest flights. The largest
   vertical error observed is 180 mm, so 500 mm leaves a factor of 2.8; the largest horizontal
   error is 14 mm, so 1000 mm leaves a factor of about 70.

Half the rule margin satisfies condition 1 with a safety factor of two and condition 2 on all 79
observations. Tighter values would be supported by the data
horizontally, but would tie the parameter to the exact offsets of today's simulator models; looser
values would violate condition 1.

For comparison, the candidate cross-source discrepancy scales of the policy are 5 m horizontally
and 3 m vertically (`c6_position_discrepancy_mm`, `c6_altitude_discrepancy_mm`). They compare two
moving position streams and include timing error. The Home comparison is between two fixed points
and can be much tighter.

## What is not covered

- The tolerances are for this simulator configuration. A different vehicle model, a launch point
  that is not the configured one, or a real GNSS receiver would need a new measurement.
- A source whose Home is within tolerance is not thereby proven truthful. The check removes one way
  of moving the reference, not every way of falsifying position.
- Flights authorised before P5 carry no Home. They keep their earlier behaviour, labelled
  `observed_legacy`, and are not eligible as official evaluation flights.
