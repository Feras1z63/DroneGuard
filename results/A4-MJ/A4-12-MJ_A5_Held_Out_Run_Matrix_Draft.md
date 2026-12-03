# A4-12-MJ — A5 held-out dataset and run matrix

Mohammed Aljaafari  
3 December 2026 · Draft for review by Mohammed Saad Alqahtani

## Dataset and split

Use the tagged A3 TC1–TC4 flights and the TC5 derivative for development, including parser checks and replay. Keep TC2 and TC5 in the same group under the original TC2 flight ID. The A4-15 baseline demonstration reuses these inputs. Reserve new A5 flight groups for held-out scoring. Assign the split at the parent-flight level and give every related bundle its parent's split. [A3 evidence inventory](https://drive.google.com/file/d/1ODRjmj6MKyL8gS1IToiUNomt-uFbQnor/view)

Use the approved benchmark PC, pinned ArduCopter SITL 4.6.3 (92b0cd78) and the baseline configurations recorded in the protocol. The draft retains the A3 limits of 120 m above Home, a 150 m horizontal radius and 18:00–21:00 Asia/Riyadh. Use the limits, boundary rules and interval definitions approved in the A4 policy freeze for the actual pilot. [Evaluation protocol Rev 3](https://docs.google.com/document/d/17ebBnMolUNE20RboIMesupgm3YJRVHLDjRyKRofRpG4/edit)

## Proposed pilot matrix

The planned categories below describe the target scenarios. The evaluator records the reference labels from the captured evidence before scoring. Eligibility depends on the frozen per-rule requirements and the evidence present in the actual bundle.

| Case ID | Parent flight | Input bundle | Intended scenario and check |
| --- | --- | --- | --- |
| A5-H01 | H01 | Complete original | Normal flight. Check correct conclusive outcomes and coverage. |
| A5-H02 | H02 | Complete original | Second independent normal flight. Repeat the normal check. |
| A5-H03 | H03 | Complete original | Altitude violation. Check the ability to confirm a breach with adequate evidence. |
| A5-H04 | H04 | Complete original | Second independent altitude-violation flight. Repeat the altitude check. |
| A5-H05 | H05 | Complete original | Geofence violation. Check spatial-rule performance with adequate evidence. |
| A5-H06 | H06 | Complete original | Operating-time violation. Use the recorded test-clock interval. |
| A5-H01-COV | H01 | Prelabelled partial evidence bundle | Missing coverage over a required interval. Test the affected rule when remaining evidence is insufficient. |
| A5-H02-REF | H02 | Bundle with the required integrity reference unavailable | Test whether the affected decision remains supported by the other available evidence. |
| A5-H03-DIS | H03 | Simulator fixture with a prelabelled relevant discrepancy | Test whether a material unresolved conflict blocks a conclusive altitude result. |
| A5-H04-SIG | H04 | Bundle with a negative signature-verification fixture | Test evidence eligibility when the input reference fails verification. |

**Counts.** Six fresh simulator flights, ten case bundles, and four variants on each bundle give 40 scheduled internal variant–case executions. Schedule altitude, geofence and time for each internal case, yielding 30 rule instances per variant and 120 across all four variants. Preserve each case ID, rule and output category in scoring. Track the existing external baselines separately by supported capability. The normal and altitude scenarios have two independent flight repetitions each. Geofence and time have one each. A related bundle reuses its parent's flight truth and contributes a separate evidence condition, counted within the same flight group. The Semester 2 core benchmark proposes 33 cases. [Ablation matrix Rev 3](https://docs.google.com/document/d/1vUZk3hGweUoEcafMf3H4v_XSm4Aq-V32wqP3OBz8TRY/edit)

**Timing.** Use the evaluation protocol's ten timing repetitions per fixed input/variant pair. If all 40 pairs are timed, this gives 400 timing measurements. Record timings separately from case executions and flight repetitions. Any reduction in case scope or timing repetitions should be agreed before the held-out set is opened.

## Evaluator-only reference

- **Altitude and geofence.** For each fresh flight, capture the simulator state and the recorded reference Home in an evaluator-only artifact. Derive altitude above Home and horizontal distance using the approved policy and reference frame. Record the maximum, first breach time if applicable, coverage of the assessed interval, and the evaluator's rule label. Preserve the same reference outcomes for related bundles.
- **Operating time.** Capture arm/disarm event times from a documented simulator/test-clock source. Preserve UTC timestamps, timestamp resolution and source, and apply the approved Asia/Riyadh operating window. Record the observed event times and the evaluator's label. A playback timestamp provides replay timing only.
- **Evidence sufficiency.** Use a separate evaluator record to adjudicate the five trust states for the applicable source, rule and interval under the frozen policy. Include material conflict status, which evidence is available, and whether the evidence supports eligibility for a conclusive result. Freeze those judgments before reviewing system outputs. Record the actual rule label and evidence eligibility separately.
- **Separation.** Keep evaluator truth and labels outside all decision inputs. Record the fields each tool uses, and verify that scored decisions do not rely on simulator truth channels even if the raw DataFlash bundle contains such fields. Freeze approved test inputs and attach the evaluator-only reference by ID. Release labels to the scorer after outputs are captured.

## Per-bundle manifest template

Create a bundle record, a row for each input or expected source, and an evaluator-only sidecar. Populate filenames, sizes, hashes and measurements from the run when it occurs.

| Record | Required fields |
| --- | --- |
| Bundle | Case ID, parent flight ID, split, scenario ID, capture date, expected source inventory, policy revision and hash, SITL and tool versions, approved parameter revision and hash, operator and benchmark PC. |
| Evidence file | Case ID, source role, relative file path, bytes, SHA-256, capture time and clock reference when available, source availability, reference or signature ID when applicable, and relation to the parent file. |
| Evaluator sidecar | Case ID, reference flight ID, rule, assessed interval, ground-truth label, breach time if observed, reference path/hash, expected eligibility, applicable trust states and evidence, discrepancy status, reviewer and adjudication date. |
| Execution record | Case ID, tool or variant, rule, attempt number, input bundle hash, actual software/configuration revision, output path/hash, output category and status, and elapsed time for timing repeats. |

Keep original inputs and record hashes around tool execution. For a deliberately unavailable source, retain its manifest row with its availability and reason. Raw and normalised tool outputs preserve the difference between insufficient input, unsupported capability, Inconclusive and execution failure.

## Before held-out scoring

1. Alqahtani and Aljaafari confirm the case list, evaluator labels, rule schedule and denominator policy.
2. The team freezes trust criteria, thresholds, rule eligibility, the four execution variants and the deployment revision. Record the policy and configuration hashes.
3. The evaluator seals the split ledger, input manifests and reference sidecars. Capture raw outputs before joining them to the evaluator labels.
4. Score all attempted frozen cases and record execution failures and any approved scope changes. Claims apply to the pilot and depend on its measured results.

## Text for A4 Section 6

The proposed A5 pilot uses six fresh SITL flights and four related evidence bundles. The four related bundles stay grouped with their parent flights. Tagged A3 evidence supports development. Independent scoring uses simulator state for altitude and geofence, a documented test-clock arm/disarm interval for operating time, and separate rule-level evidence eligibility labels. The team will freeze the split, policy, thresholds, run matrix and software revisions before held-out scoring. Ten planned case bundles give 40 functional case executions across the four internal variants, with timing repetitions reported separately.
