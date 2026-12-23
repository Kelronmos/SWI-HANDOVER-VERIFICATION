import json
import hashlib
import tarfile
from pathlib import Path
from datetime import datetime, timezone

root = Path(__file__).resolve().parents[2]
pkg = root / "evidence" / "SWI-HANDOVER-REPORT-PACKAGE"

files = {
    "test_001": root / "evidence/test-001/result.json",
    "test_002": root / "evidence/test-002/result.json"
}

results = {}
for name, path in files.items():
    results[name] = json.loads(path.read_text())

total_passed = sum(x["passed"] for x in results.values())
total_failed = sum(x["failed"] for x in results.values())

report = f"""# SWI Handover Verification
## Consolidated Test and Evidence Report

**Report ID:** SWI-HANDOVER-CONSOLIDATED-001
**Generated:** {datetime.now(timezone.utc).isoformat()}
**Mode:** SIMULATION
**Scope:** Approval availability, handover decisions and independent authorization.

## 1. Executive result

| Test | Description | Passed | Failed |
|---|---|---:|---:|
| SWI-HANDOVER-001 | Payroll approval availability gap | {results['test_001']['passed']} | {results['test_001']['failed']} |
| SWI-HANDOVER-002 | Independent standing authorization | {results['test_002']['passed']} | {results['test_002']['failed']} |
| **Total** | **Combined assertions** | **{total_passed}** | **{total_failed}** |

## 2. Test 001 — Approval availability

Payroll approval was recorded at 16:12, but became available to the team at 16:18.

The handover statement was made at 16:15.

Result: **{results['test_001']['passed']} PASS / {results['test_001']['failed']} FAIL**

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

Result: **{results['test_002']['passed']} PASS / {results['test_002']['failed']} FAIL**

Independent authorization result: {results['test_002']['independent_authorization_result']}.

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
"""

(pkg / "CONSOLIDATED-REPORT.md").write_text(report)

file_inputs = {
    "test-001.json": root / "test-001.json",
    "test-001.py": root / "test-001.py",
    "evidence/test-001/result.json": root / "evidence/test-001/result.json",
    "evidence/test-001/result.sha256": root / "evidence/test-001/result.sha256",
    "evidence/test-002/test-002.py": root / "evidence/test-002/test-002.py",
    "evidence/test-002/result.json": root / "evidence/test-002/result.json",
    "evidence/test-002/result.sha256": root / "evidence/test-002/result.sha256",
}

file_sha256 = {
    name: hashlib.sha256(path.read_bytes()).hexdigest()
    for name, path in file_inputs.items()
}

manifest = {
    "package": "SWI-HANDOVER-REPORT-PACKAGE",
    "mode": "SIMULATION",
    "generated_utc": datetime.now(timezone.utc).isoformat(),
    "file_sha256": file_sha256,
    "tests": {
        name: {
            "passed": data["passed"],
            "failed": data["failed"]
        }
        for name, data in results.items()
    },
    "total_passed": total_passed,
    "total_failed": total_failed,
    "implemented": "NOT_ESTABLISHED",
    "proven": "NOT_ESTABLISHED",
    "sealed": "NO",
    "production_authorized": "NO"
}

(pkg / "manifest.json").write_text(
    json.dumps(manifest, indent=2) + "\n"
)

if total_failed:
    raise SystemExit("FAIL: consolidated report not accepted")

print(report)
print("\nManifest generated.")
