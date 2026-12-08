# B0–B3 controlled comparison: what each variant receives and applies

Reference: A4-14-MQ "Ablation Matrix and Run Plan", Revision 7, and the companion protocol
A4-13-MQ / A4-21-MQ Revision 7. This file describes the implementation in
`droneguard/decisions/engine.py` and is checked by `tests/unit/test_variant_matrix.py`.

Rev7 requirements used here:

- "All variants receive identical frozen case bundles; access to inputs is controlled by the
  variant, not by selecting different cases."
- B0: "Use the same rule evaluator and predefined available rule measurements as B1–B3."
- "An internal rule-only run with insufficient rule data may return Inconclusive for that reason,
  not for disabled trust checks."
- "Verify the approved mission-policy identity, version/hash, signature and mission/run
  authorization in all B0–B3 variants; the experimental integrity switch affects flight-evidence
  protection only."
- The unchanged A3 single-log checker is a separate external comparator, not B0.

## 1. Switch matrix (unchanged, as in Rev7)

| Variant | Rule check | Integrity | Cross-log | Other trust gates |
|---|---|---|---|---|
| B0 rule-only | ON | OFF | OFF | OFF |
| B1 integrity-only | ON | ON | OFF | OFF |
| B2 cross-log-only | ON | OFF | ON | OFF |
| B3 full | ON | ON | ON | ON |

B1 − B0 isolates integrity. B2 − B0 isolates cross-log consistency. B3 − B1 and B3 − B2 measure the
joint addition of the remaining controls and are not single-control effects.

## 2. What was corrected (8 December 2026)

| # | Aspect | Before | After | Why |
|---|---|---|---|---|
| 1 | Sources read by B0 | onboard log only | telemetry and onboard log, like B1–B3 | B1 − B0 mixed two changes: the integrity control and an additional source. With the TC5 pattern (onboard log capped, telemetry showing the breach) B0 said Compliant and B1 Violation although the integrity control rejected nothing. The onboard-only view is what the external A3 single-log comparator already provides. |
| 2 | B0 outcome without rule data | `Insufficient data` | `Inconclusive`, reason code `INSUFFICIENT_EVIDENCE` | Rev7 scores B0 as an internal variant with outcomes C/V/I. `Insufficient data` (D) is the native category of external baselines and would have been counted separately from I for B0 only. |

No switch, threshold, limit, margin or reason code was changed by these two corrections, and B1, B2
and B3 decide exactly as before them. (P5, a separate change of the same day, adds the authorised
Home as a common reference and its agreement check as one more "other" gate; see 3.2.) B0 results from earlier builds are not comparable with B0 results from this build.

## 3. Comparison matrix after the correction

### 3.1 Inputs

| Input | B0 | B1 | B2 | B3 |
|---|---|---|---|---|
| Evidence bundle | same | same | same | same |
| Telemetry (`raw/telemetry`) | read | read | read | read |
| Onboard log (`raw/onboard/*.BIN`) | read | read | read | read |
| Parser, units, message allow-list (no simulator truth) | same | same | same | same |
| Signed mission policy: limits, margins, thresholds | same | same | same | same |
| Authorised Home from the signed run authorisation (reference point for R1 and R2) | same | same | same | same |
| C4 verification document | policy part only | used | policy part only | used |
| Video, simulator reference | never | never | never | never |

### 3.2 Controls

| Control | Switch | B0 | B1 | B2 | B3 |
|---|---|---|---|---|---|
| Policy signature, run authorisation, binding to the run | common | applied | applied | applied | applied |
| Telemetry segments limited to C4 result `VERIFIED` | integrity | – | applied | – | applied |
| Valid MAVLink signature per frame (requirement from the signed authorisation) | integrity | – | applied | – | applied |
| Telemetry must be listed in an anchored checkpoint | integrity | – | applied | – | applied |
| Onboard log must match its committed digest | integrity | – | applied | – | applied |
| Telemetry against onboard log on aligned samples (altitude, position, armed interval) | cross-log | – | – | applied | applied |
| Sensor cross-check inside the onboard log (POS against GPS, barometer, EKF origin), altitude rule only | cross-log | – | – | applied | applied |
| Measurement quality and plausibility per sample | other | – | – | – | applied |
| Coverage of the whole armed period required for Compliant | other | – | – | – | applied |
| Collection time bounded (clock agreement, on-time receipts) for the operating-time rule | other | – | – | – | applied |
| Geofence distance measured from the authorised Home (P5) | common | applied | applied | applied | applied |
| Source's reported Home must agree with the authorised Home: horizontally for R2, vertically for R1 (P5) | other | – | – | – | applied |

### 3.3 Eligibility of a source for a rule

| Requirement | B0 | B1 | B2 | B3 |
|---|---|---|---|---|
| Source present with position samples | yes | yes | yes | yes |
| Integrity state Satisfied (onboard log) / anchored (telemetry) | – | yes | – | yes |
| Onboard log passes the sensor cross-check (altitude rule) | – | – | yes | yes |
| Only samples with valid estimate and plausible motion | – | – | – | yes |
| Home reference agrees with the authorised Home on the axis of the rule (P5) | – | – | – | yes |
| Operating time: arm and disarm events with a clock mapping | yes | yes | yes | yes |
| Operating time: collection time Satisfied | – | – | – | yes |

### 3.4 Decision logic (one evaluator, same order of checks in every variant)

| Step | Condition | Outcome | Applies in |
|---|---|---|---|
| 1 | Policy or run authorisation not verified | Inconclusive, `POLICY_NOT_TRUSTED` | all |
| 2 | Two eligible sources disagree beyond tolerance | Inconclusive, `SOURCE_CONFLICT` | B2, B3 |
| 3 | An eligible source shows a breach beyond limit + margin for the minimum number of samples | Violation, `RULE_BREACH_CONFIRMED` | all |
| 4 | No eligible source | Inconclusive: `INTEGRITY_FAILED` if a source was excluded for integrity; otherwise `HOME_REFERENCE_MISMATCH` if one was excluded for its Home reference (B3); otherwise `INSUFFICIENT_EVIDENCE` | all |
| 5 | Eligible sources hold no usable measurement | Inconclusive, `INSUFFICIENT_EVIDENCE` | all |
| 6 | All values within the limit and (B3 only) at least one eligible source covers the whole armed period | Compliant, `REQUIREMENTS_SATISFIED` | all; coverage condition in B3 |
| 7 | A value between limit and limit + margin | Inconclusive, `WITHIN_MARGIN` | all |
| 8 | No breach but coverage incomplete | Inconclusive, `COVERAGE_INSUFFICIENT` | B3 |

Consequences that hold by construction:

- A breach confirmed by eligible evidence is a Violation even when coverage is incomplete (step 3
  comes before any coverage condition).
- In B3 a Compliant outcome needs full coverage by an eligible source. B0, B1 and B2 can return a
  Compliant that coverage does not support; Rev7 expects that of them ("may return unsupported C").
- A security finding changes eligibility only. It is never a Violation by itself.
- Cryptographic verification (C4), the compliance decision (C7) and automated test outcomes stay
  separate documents and fields.

## 4. Differences between the implementation and Rev7 that were NOT changed

These need a decision by the protocol owners; changing them here would alter the comparison.

| # | Point | Rev7 | Implementation | Effect |
|---|---|---|---|---|
| E1 | Remote receipts in the core arms | Section 7 proposes remote receipt gating OFF in all four core arms, with post-close manifest integrity in B1/B3 and receipts exercised separately in the P/A experiment. Marked as proposed, not the final frozen switch list. | V5 has no post-close manifest. The integrity control of B1/B3 is the checkpoint chain including server receipts, and B3 uses on-time anchoring for collection time. | B1 − B0 measures integrity as V5 implements it, which includes remote anchoring. A separate P mode would be needed to isolate receipts. |
| E2 | B2 when the comparison cannot be made | "Missing required comparison evidence gives Inconclusive under the proposed variant policy"; the run plan says B2 "may abstain". | With one source missing or too few aligned pairs the cross-source state is Unknown and B2 decides from the available source, as B0 would. | In missing-source cases B2 behaves like B0 instead of abstaining. |
| E3 | Sensor cross-check inside the onboard log | Not named in the matrix; B2 is described as comparing BIN and telemetry. | Attached to the cross-log switch (B2, B3), altitude rule only. | A POS-only edit of the onboard log is caught by B2/B3 even without telemetry. |
| E4 | Coverage edge rule | Candidate maximum gap 750 ms (A5-03-MJ notes that the engine allows up to 1,500 ms at the two edges of the armed interval). | Unchanged: 750 ms inside the interval, 1,500 ms at the edges. | Threshold question for the freeze; not a variant difference. |
