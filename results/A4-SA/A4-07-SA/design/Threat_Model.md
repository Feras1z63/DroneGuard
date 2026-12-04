# A4-07-SA - Threat Model

Date: 2026-12-03
Version: Rev2
Architecture: v4 target (d320a1f); v3 retained as historical source
Historical v3 reference commit: 668433b
Status: Revised draft for team review

## Adversary Capabilities

DroneGuard considers flight measurements and
collected logs potentially untrusted.

An adversary may modify evidence before or after
signing, replace reference hashes, provide
signatures generated using an untrusted key,
remove records, manipulate timestamps, alter
mission rules, or substitute evidence from
another flight.

## Proposed Security Controls

The proposed design uses signed manifests,
pinned public keys, evidence preservation,
and trust-aware verification.

Evidence is bound to the approved mission
and specific execution using:

- mission_id
- run_id
- policy_hash

These identifiers are protected by digital
signatures and verified against the expected
trusted mission context.

## Security Limitations

A valid signature and matching hash do not
establish measurement accuracy, evidence
completeness, or verified collection time.

Cross-source comparison may reveal discrepancies
but cannot establish independent physical truth
or identify the manipulated source by itself.

Pre-signing manipulation, coordinated evidence
manipulation, and shared-controller measurement
errors remain important limitations.

## Decision Policy

DroneGuard returns Inconclusive for an affected
mission rule when the available evidence does
not satisfy the relevant trust requirements
for a conclusive decision.

## Security Assumptions

- The trusted signing key is not compromised.
- The pinned public key configuration is trusted.
- The verification environment is not compromised.
- SIM ground truth is reserved for evaluation only.
- SIM ground truth is not an operational decision input.

## Scope

This document describes the proposed A4 design.
It does not claim completed implementation
or experimental validation.

## Reference

https://github.com/Feras1z63/DroneGuard/tree/668433b/results/A4-FZ/architecture

## Current target alignment — proposed Rev 2.2

- C3 validates schema/semantic constraints, authorized path resolution, cross-document identity and references. Include unauthorized path access and missing or mismatched references in R12/R14/R11 treatment; actual enforcement remains planned.
- C2 preserves closed BIN, TLOG and JSONL files. C4 verifies actual hashes and trusted signatures; C7 applies rule-specific eligibility before shared rule evaluation. C8 renders decisions without recalculation. C10 alone receives evaluator-only truth.
- Basic mission/run/policy binding is required in A5, not deferred to Semester 2; S2 extends security and lifecycle testing.

- Architecture v4: https://github.com/Feras1z63/DroneGuard/tree/d320a1f/results/A4-FZ/architecture
- Interfaces v0.3: https://github.com/Feras1z63/DroneGuard/tree/11a84a7/results/A4-FZ/interfaces/v0.3
