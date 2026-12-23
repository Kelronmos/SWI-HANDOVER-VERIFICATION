"""SWI CEK drift scorer — local reference implementation."""

import hashlib
import json
from datetime import datetime, timezone


WEIGHTS = {
    "authorization_validity": 15,
    "issuer_authority": 10,
    "action_scope": 15,
    "system_integrity": 15,
    "module_integrity": 10,
    "nonce_replay_protection": 10,
    "time_window": 10,
    "policy_configuration": 5,
    "system_state": 10,
}

CRITICAL = {
    "authorization_validity",
    "issuer_authority",
    "action_scope",
    "system_integrity",
    "nonce_replay_protection",
    "time_window",
}


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":")
    )


def assess_drift(observations):
    """
    Each required dimension must contain:
      expected, observed, verified

    Missing or unverified observations produce UNKNOWN.
    No missing observation is treated as zero drift.
    """

    missing = []
    mismatches = []
    dimension_results = {}

    for name, weight in WEIGHTS.items():
        item = observations.get(name)

        if not isinstance(item, dict):
            missing.append(name)
            continue

        if (
            "expected" not in item
            or "observed" not in item
            or item.get("verified") is not True
        ):
            missing.append(name)
            continue

        matched = canonical(item["expected"]) == canonical(item["observed"])
        drift = 0 if matched else 100

        dimension_results[name] = {
            "weight": weight,
            "matched": matched,
            "drift": drift,
            "critical": name in CRITICAL,
        }

        if not matched:
            mismatches.append(name)

    timestamp = datetime.now(timezone.utc).isoformat()

    if missing:
        assessment = {
            "assessment_timestamp": timestamp,
            "assessment_status": "UNKNOWN",
            "cek_score": None,
            "risk_level": "UNKNOWN",
            "missing_or_unverified": sorted(missing),
            "drift_reasons": sorted(mismatches),
            "dimensions": dimension_results,
            "admission_decision": "HOLD",
        }
    else:
        score = round(
            sum(
                result["weight"] * result["drift"]
                for result in dimension_results.values()
            ) / 100,
            2,
        )

        critical_mismatch = any(
            name in CRITICAL for name in mismatches
        )

        if score == 0:
            risk = "LOW"
        elif score <= 20:
            risk = "LOW"
        elif score <= 40:
            risk = "MODERATE"
        elif score <= 60:
            risk = "HIGH"
        else:
            risk = "CRITICAL"

        if critical_mismatch or score >= 41:
            decision = "HOLD"
        elif score > 20:
            decision = "POLICY_REVIEW"
        else:
            decision = "CONTINUE_POLICY_CHECKS"

        assessment = {
            "assessment_timestamp": timestamp,
            "assessment_status": "ASSESSED",
            "cek_score": score,
            "risk_level": risk,
            "missing_or_unverified": [],
            "drift_reasons": sorted(mismatches),
            "critical_mismatch": critical_mismatch,
            "dimensions": dimension_results,
            "admission_decision": decision,
        }

    assessment["scoring_version"] = "CEK-DRIFT-1.0"
    assessment["evidence_hash"] = hashlib.sha256(
        canonical(assessment).encode()
    ).hexdigest()

    return assessment


if __name__ == "__main__":
    print("CEK_DRIFT_SCORER=READY")
    print("DIMENSIONS=", len(WEIGHTS))
    print("WEIGHT_TOTAL=", sum(WEIGHTS.values()))
    print("CRITICAL_DIMENSIONS=", len(CRITICAL))


def verify_assessment_hash(assessment):
    """Verify assessment integrity without trusting its stored hash."""
    if not isinstance(assessment, dict):
        return False

    supplied = assessment.get("evidence_hash")
    if not isinstance(supplied, str) or len(supplied) != 64:
        return False

    payload = dict(assessment)
    payload.pop("evidence_hash", None)

    expected = hashlib.sha256(
        canonical(payload).encode()
    ).hexdigest()

    return hmac_compare(expected, supplied)


def hmac_compare(expected, supplied):
    import hmac
    return hmac.compare_digest(expected, supplied)
