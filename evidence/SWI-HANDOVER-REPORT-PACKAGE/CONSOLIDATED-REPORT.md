# SWI Handover Verification
## Consolidated Test and Evidence Report

**Report ID:** SWI-HANDOVER-CONSOLIDATED-001
**Generated:** 2026-12-23T20:01:42.046688+00:00
**Mode:** SIMULATION
**Scope:** Approval availability, handover decisions and independent authorization.

## 1. Executive result

| Test | Description | Passed | Failed |
|---|---|---:|---:|
| SWI-HANDOVER-001 | Payroll approval availability gap | 8 | 0 |
| SWI-HANDOVER-002 | Independent standing authorization | 9 | 0 |
| **Total** | **Combined assertions** | **17** | **0** |

## 2. Test 001 — Approval availability

Payroll approval was recorded at 16:12, but became available to the team at 16:18.

The handover statement was made at 16:15.

Result: **8 PASS / 0 FAIL**

Decision at 16:15: NOT_ESTABLISHED.

Later availability must not rewrite the earlier knowledge state.

## 3. Test 002 — Independent authorization

An independent standing authorization was accepted in simulation only when every required condition was true:

- Issuer authorized.
- Exact release matched.
- Time window covered the decision.
- Authorization had not expired.
- Authorization had not been revoked.
- Evidence was verified.

Unknown or failed conditions resulted in HOLD.

Result: **9 PASS / 0 FAIL**

Independent authorization result: PERMIT_IN_SIMULATION.

This is a simulated policy result, not a real-world authorization.

## 4. Governance findings

1. Approval creation time and availability time are separate facts.
2. Decision reconstruction must use the evidence available to the relevant actor at the time.
3. A separate authorization can satisfy a prerequisite only within its verified scope.
4. Unknown authority or revocation status cannot be treated as permission.
5. Later evidence cannot retrospectively authorize an earlier action.

## 5. Evidence integrity

The individual result files were checked using SHA-256.

The evidence manifest records hashes of the test inputs, scripts and result files.

A matching checksum establishes file integrity against the recorded digest. It does not independently prove the truth of simulated events.

## 6. Limitations

- Both tests are simulations.
- No production authorization engine has been established.
- No real Payroll system or identity provider was connected.
- No external independent audit has been conducted.
- The test scripts are not proof of a complete SWI implementation.

## 7. Final governance status

| Status | Value |
|---|---|
| IMPLEMENTED | NOT_ESTABLISHED |
| SIMULATION_TESTED | YES |
| PROVEN | NOT_ESTABLISHED |
| SEALED | NO |
| PRODUCTION_AUTHORIZED | NO |

**Conclusion:** The two simulation suites passed. The evidence package is prepared for review. The SWI Handover Verification system is not sealed or production-authorized.
