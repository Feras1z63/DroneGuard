# A4-17-SM — C8 dashboard design and validation proposal

**Owner:** Sultan Almutairi  
**Reviewer:** Abdulaziz Alhashel  
**Status:** Design draft for team review; not operational software.

## Deliverables

| File | Purpose |
|---|---|
| `A5_Static_Report_Mockup.html` | Static report mockup: C7 mission/per-rule decisions, C4–C6 assessments, evidence and C9 baseline outputs. |
| `S2_Live_Dashboard_Mockup.html` | Future live dashboard mockup: telemetry, warning/decision separation, evidence and proposed E17 audit view. |
| `S2_Live_Dashboard_Preview.png` | Illustrative preview of the S2 mockup. |
| `sample_outputs/` | Four reproduced team v0.1 synthetic JSON examples and one proposed S2 UI fixture. |
| `Test_Plan.md` | A5 acceptance tests, E18 dashboard/alert tests and E17 coordination proposals. |

Open both HTML files locally in a browser. Keep them in the same directory so their relative links work. No external service, live telemetry or implemented decision engine is needed. The HTML mockups are static illustrative views; they do not ingest or render the JSON dynamically. Sample outputs describe intended backend inputs, not generated experiment results. The same-run Single-Log example is shown separately from C7 decisions. The S2 mockup uses a different illustrative run; it has no C7 decision. The mockups do not verify evidence, enforce access permissions or produce decisions.

## Architecture and phase boundaries

| Source | C8 presentation |
|---|---|
| C3 evidence bundle | Run identity, evidence files, hashes and references |
| C4–C6 trust state | Integrity, collection time, temporal coverage, measurement quality, pairwise consistency and reasons |
| C7 decision | Per-rule and mission outcomes, reasons, eligible/excluded evidence and references |
| C9 baseline result | Native warning, observation, decision or N/A; not a DroneGuard verdict |
| Future S2 C1/C3/API services | Live telemetry and backend-issued alert signals; no independent UI decisions |
| Future S2 audit service | Authorized evidence access and backend audit events, coordinated with SA |

A5: file-based static report with traceable decisions. S2: live interface and alerts plus audit presentation. Map and connection status are optional proposals. C10 remains responsible for evaluation; C8 does not score or modify results.

## Review and validation status

The samples are based on the pinned interface draft `10f40e56caa649ec2dd7c6bf9bf282c304588116`. Their hashes and synthetic timestamps are placeholders. The S2 event/audit JSON is an illustrative UI fixture only; it is not a team API schema. The acceptance and experimental tests are proposed, not executed. No claim of passed A5 or S2 runtime tests, latency or accuracy is made. Freeze/review of the shared interfaces and coordination with AH/SA/FZ/MQ are pending.
