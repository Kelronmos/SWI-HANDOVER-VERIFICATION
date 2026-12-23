import json
import hashlib
from pathlib import Path

OUT = Path(__file__).resolve().parent

# Simulated authorization facts at 16:15.
valid = {
    "issuer_authorized": True,
    "exact_release_match": True,
    "time_window_covers_decision": True,
    "not_expired": True,
    "not_revoked": True,
    "evidence_verified": True
}

def permits(auth):
    required = [
        "issuer_authorized",
        "exact_release_match",
        "time_window_covers_decision",
        "not_expired",
        "not_revoked",
        "evidence_verified"
    ]
    return all(auth.get(k) is True for k in required)

cases = []

def test(name, auth, expected):
    actual = permits(auth)
    cases.append({
        "test": name,
        "expected": expected,
        "actual": actual,
        "result": "PASS" if actual == expected else "FAIL"
    })

test("All independent authorization conditions valid",
     valid, True)

test("Issuer lacks authority",
     {**valid, "issuer_authorized": False}, False)

test("Release does not match",
     {**valid, "exact_release_match": False}, False)

test("Time window does not cover 16:15",
     {**valid, "time_window_covers_decision": False}, False)

test("Authorization expired",
     {**valid, "not_expired": False}, False)

test("Authorization revoked",
     {**valid, "not_revoked": False}, False)

test("Evidence not verified",
     {**valid, "evidence_verified": False}, False)

test("Unknown issuer authority",
     {**valid, "issuer_authorized": None}, False)

test("Unknown revocation status",
     {**valid, "not_revoked": None}, False)

passed = sum(c["result"] == "PASS" for c in cases)
failed = len(cases) - passed

report = {
    "test_id": "SWI-HANDOVER-002",
    "mode": "SIMULATION",
    "decision_time": "16:15",
    "payroll_approval_available": False,
    "independent_authorization_policy":
        "Accept only when every required condition is verified true",
    "cases": cases,
    "passed": passed,
    "failed": failed,
    "independent_authorization_result":
        "PERMIT_IN_SIMULATION" if permits(valid) else "HOLD",
    "unknown_condition_policy": "HOLD",
    "production_authorized": "NO",
    "sealed": "NO"
}

report_text = json.dumps(report, indent=2) + "\n"
result_file = OUT / "result.json"
result_file.write_text(report_text)

# Hash the actual saved file, not an in-memory representation.
digest = hashlib.sha256(result_file.read_bytes()).hexdigest()
(OUT / "result.sha256").write_text(
    f"{digest}  result.json\n"
)

print(json.dumps(report, indent=2))

if failed:
    raise SystemExit(1)
