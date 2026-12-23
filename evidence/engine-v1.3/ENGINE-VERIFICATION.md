# SWI Handover Engine — Verification Report

Version: 1.0.0-reference
Mode: LOCAL_VERIFICATION

Tests passed: 11
Tests failed: 0

## Test results
- PASS: Valid independently approved authorization —
- PASS: Late evidence cannot authorize earlier decision —
- PASS: Unauthorized issuer rejected —
- PASS: Scope mismatch rejected —
- PASS: JOE human approval required —
- PASS: PERMIT decision receives authenticated runtime envelope —
- PASS: ALITA admits one execution intent —
- PASS: Nonce replay rejected —
- PASS: Records survive engine restart —
- PASS: Production adapter fails closed —
- PASS: Audit tampering detected —

## Governance status
- Reference engine: CREATED
- Production integration: NOT_CONNECTED
- Production authorization: NO
- Sealed: NO

## Limitations
This verifies a local reference implementation only.
Issuer identity and human approval facts require a trusted
identity and approval integration before production use.
The audit chain is HMAC-protected using a local key.
Key compromise or privileged host compromise is outside
the guarantees of this local verification.
Execution intents are recorded; external actions are not run.
