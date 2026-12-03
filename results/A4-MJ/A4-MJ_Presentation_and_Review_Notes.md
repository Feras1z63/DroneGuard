# A4 — Mohammed Aljaafari presentation and reviews

3 December 2026 · Preparation for team review

## Presentation slot 7:45–10:00

**On the slide**

- **C5 measurement quality** — GPS fix and EKF status for the field used by the rule.
- **C5 temporal coverage** — Arm/disarm boundaries, missing records, gaps and log truncation.
- **Evaluation** — A3 development evidence, A5 pilot with 6 flights / 10 cases, Semester 2 proposal with 18 parent flights / 33 cases.
- **A5 deliverable** — Implement and check C5 assessments, then collect and label the pilot bundles with the team.

**Speaker notes**

**7:45–8:30.** My part covers two evidence states in C5. Measurement quality tells us whether we can use a reading. For example, a GPS fix alone is insufficient if the estimator status for that position is unavailable. We check the fields for the relevant axis and record the evidence. A known bad measurement gives Failed. A missing status can leave the state Unknown. GPS and EKF warnings are quality signals that explain the evidence state.

**8:30–9:15.** Coverage asks whether the log covers the time needed for the decision. The first TC1 log came from a short ground arming event, while the official airborne trial used the second log. That is why we check the armed interval and the largest gaps before relying on a file for a whole-flight result. A truncated last packet can still leave the required interval covered. We need complete records and an evidenced end before we can make that finding.

**9:15–10:00.** We use A3 for development and reserve new records for held-out testing. The A5 proposal has six simulator flights and ten cases. Semester 2 expands to 33 cases with 18 proposed parent flights, and each derived case keeps its parent ID. The evaluator uses SIM as the reference for altitude and geofence. Verified event times support the time-rule label. We freeze the thresholds before scoring. In A5, I will work on the C5 checks and the pilot evidence bundles.

**Likely questions**

- **Can a GPS warning prove a violation?** It signals a potential quality problem. A rule violation needs eligible evidence of a breach under the frozen rules.
- **Why are 33 cases only 18 flights?** Fifteen cases vary the evidence condition on existing flights. They test additional conditions and keep the parent relationship in the analysis.
- **How did we choose the gap candidate?** The preliminary position stream had a 250 ms observed interval. The proposed 750 ms is three intervals. The team will confirm it for the approved capture profile and rule resolution.
- **Can agreeing logs prove true position?** They can show consistency. Both sources can inherit an error from the flight controller. The evaluator checks simulated reference truth separately.

## A4-14-MQ — Ablation review

The Rev 3 draft keeps a common rule evaluator and uses the same case bundles across B0–B3. B1−B0 and B2−B0 are the single-addition comparisons. The full-variant comparison measures the combined change. The proposed 40 A5 and 132 Semester 2 functional runs match the current matrices. The reference labels, timing repetitions and external baseline capabilities are tracked separately. [Ablation Rev 3](https://docs.google.com/document/d/1vUZk3hGweUoEcafMf3H4v_XSm4Aq-V32wqP3OBz8TRY/edit)

The pinned v0.2 draft lists all four variant names, including `rule_only`. Update the interface citation from the v0.1 limitation to v0.2 draft support. Confirm the actual evaluator switch behavior during A5. Before freeze, agree which mission-policy checks are common to all variants and how B2 handles missing comparison data. List the expected output for a missing required input and a material disagreement for each variant. Keep the fixed input bundle, reference label and rule schedule across variants. The proposed A5 and S2 case ledgers are ready for these checks. [Pinned v0.2 interface](https://github.com/Feras1z63/DroneGuard/tree/25f6f011e3a0c97ae1bf72fac010dbcf9c2cc785/results/A4-FZ/interfaces/v0.2)

## A4-18-SM — C9 baseline adapter review

**Assessment** Ready as an A4 design at PR revision `d0eab03`. The inventory distinguishes Mission Planner readings and native warnings, GRYPHON timeline observations, and explicit Single-Log decisions. It retains source and artifact references, preserves the original verdict, and treats an unsupported formal decision as N/A. The examples label illustrative provenance and document real A3 references separately. The planned adapter implementation belongs to A5. [PR #12](https://github.com/Feras1z63/DroneGuard/pull/12)

**Independent checks** The checked-out design fixtures passed the Python harness’s 6 positive and 5 rejection checks. The 6 examples passed a separate Draft 2020-12 schema validation using PowerShell `Test-Json` and the v0.1 schemas with the shared `$defs` resolved locally. A separate control that attached a verdict to a warning was rejected. The schema run used a local validator because Python `jsonschema` was unavailable in this environment.

**Before A5 integration** Resolve rule attribution for general GRYPHON timeline rows, agree how C10 represents an unavailable execution, and align C9 ownership in the interface README with the tracker. Keep those items visible during the v0.1 interface review.

## Other reviewer assignments

- **A4-16-SM.** The tracker has no deck or rehearsal draft to review. The presentation outline and the C5 speaker notes are available.
- **A4-06-SA.** Review the evidence-type matrix when its draft appears. Check that warnings, signed hashes, measurements sharing a controller, and evaluator-only reference truth have distinct purposes and limits.

### Section 2 · C8 and C9 contribution review

Sultan’s draft separates C8 display from C7 decision logic and C10 evaluation. C9 preserves baseline categories and provenance. The report identifies A5 static output and Semester 2 live features and labels the mockups and UI tests as proposed. These parts are ready to integrate with the architecture draft. [Section 2 contribution at revision `1e5501a`](https://github.com/Feras1z63/DroneGuard/blob/1e5501ae63f83cceb849f376d5c25c42012cbacd/results/A4-W-SM_Report/A4-W-SM_Report_Contribution.docx)

At merge, label the appendix example as pinned v0.1 and show the planned v0.2 evidence scope where the approved contract requires it. For the static example, show which trusted evidence actually supports the Compliant geofence outcome despite an Unknown collection-time finding elsewhere. Reconcile names, figure references and the 0.9-page body allocation with Feras. The assembled C1–C10 section is still pending a full-section review.

### Section 5 · Traceability and design justification review

The current material maps the three mission rules and evidence controls to tests and distinguishes evidence confidence from the three rule outcomes. Before merge, correct the architecture and A5 notes that label F3 as the dashboard. F3 concerns reproducible experiments that measure improvement over the baselines. Map it to the paired benchmark, its metrics and retained evidence. Keep the dashboard as an operator interface with its own tests. [Abdulaziz’s report contribution](https://docs.google.com/document/d/1dz1hgxZM6pXjZYcIEnqYOcM2SEg9sE9C/edit)

Move GPS anomalies out of the mission-rule list and into measurement-quality signals. In the ablation rows, name the shared rule evaluator explicitly for B0–B3, with integrity or cross-log consistency as the selected extra check. Cite MQ’s protocol for the decision-coverage denominator and report unsupported capabilities separately. Map A3 TC1–TC5 to development evidence, and map A5/S2 plans to their held-out case IDs. Describe what would verify each requirement so the traceability table can link to actual evidence later. [Traceability draft](https://docs.google.com/document/d/1ZuQGX_NcNLlW8VRokOnbUJY68pwd_ET9/edit) · [Ablation Rev 3](https://docs.google.com/document/d/1vUZk3hGweUoEcafMf3H4v_XSm4Aq-V32wqP3OBz8TRY/edit)
