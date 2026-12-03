# DroneGuard - Design Review Gate

Meeting: 4 December 2026
Target trust-state gate: 12:00 Riyadh
Coordinator: Feras Alzahrani
Status: Pending team decisions

## Decision Register

| ID | Decision required | Coordination | Status |
|---|---|---|---|
| D01 | Five trust-state definitions | FZ/SA/MJ/AH | Pending |
| D02 | Integrity requirements and trusted keys | SA/FZ | Pending |
| D03 | Mission/run/policy binding | SA/FZ/AH | Pending |
| D04 | Collection-time reference and uncertainty | FZ/SA/MJ | Pending |
| D05 | Position coverage gap candidate 750 ms | MJ/FZ/AH | Pending |
| D06 | GPS/EKF status age candidate 3 s | MJ/FZ/AH | Pending |
| D07 | GPS fix types and EKF field mapping | MJ/FZ | Pending |
| D08 | C6 alignment candidate 150 ms | FZ/MJ | Pending |
| D09 | Minimum overlap and discrepancy limits | FZ/MJ/AH | Pending |
| D10 | Rule-specific outcome eligibility | AH/FZ/SA/MJ | Pending |
| D11 | Mission aggregation and reason codes | AH/FZ | Pending |
| D12 | Interface version and migration | All | Pending |
| D13 | G17 unscoped observations | SM/FZ/MQ | Pending |
| D14 | G18 execution failure status | SM/FZ/MQ | Pending |
| D15 | B0-B3 operational switch definitions | AH/MQ/FZ | Pending |
| D16 | Common mission-policy verification | SA/AH/MQ/FZ | Pending |
| D17 | A5 pilot: 6 flights and 10 cases | MJ/MQ/FZ | Pending |
| D18 | S2 benchmark: 18 flights and 33 cases | MJ/MQ/FZ | Pending |
| D19 | Metric formulas and denominators | MQ/SM/AH | Pending |
| D20 | Coverage and success criteria | All | Pending |
| D21 | Timing repetitions and stopping rules | MQ/MJ/FZ | Pending |
| D22 | A5 and S2 interface acceptance tests | SM/FZ/SA | Pending |
| D23 | Architecture figure and editable source | FZ/AH | Pending |
| D24 | Shared implementation responsibilities | All | Pending |

## Proposed Review Order

### Gate 1 - Trust and eligibility

Resolve trust definitions, evidence requirements,
scope, reason codes and rule eligibility first.

### Gate 2 - Interfaces and integration

Resolve interface gaps, configuration references,
baseline mappings and variant switches.

### Gate 3 - Experimental protocol

Confirm case allocation, repetitions, scoring
labels, denominators and acceptance targets.

### Gate 4 - Delivery and presentation

Confirm component responsibilities, A5 schedule,
Semester 2 priorities and presentation changes.

## Decision Recording

For each decision record:
- Approved, revised or deferred.
- Exact agreed requirement.
- Supporting evidence and rationale.
- Responsible contributor and reviewer.
- Affected files and implementation tasks.
- Approval date and configuration revision.

Do not mark deferred decisions as approved.

Do not freeze unsupported numeric thresholds.

The A4 review gate may approve the design
and calibration procedure without claiming
that operational validation is complete.

Final experimental thresholds and policy
must be frozen before held-out evaluation.
