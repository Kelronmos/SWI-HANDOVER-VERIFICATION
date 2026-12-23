# SWI GOVERNANCE SPINE — NON-BYPASSABLE INVARIANT
#
# JOE: human verification, approval, rejection and escalation.
# ALITA: execution preconditions and integrity safeguards.
# KERNEL: valid state transitions.
# FIREFLY: alerts and routing only; no execution authority.
# CEK: evidence reconciliation only; no authority bypass.
#
# CORE DISTINCTIONS:
# DATA != EVIDENCE != ADMISSION != AUTHORIZATION != ACTION
# UNKNOWN != FALSE
# MATCH != PERMIT != EXECUTE
# TESTED != PROVEN
# PROVEN != SEALED
# SEALED != PRODUCTION_AUTHORIZED
#
# FAILURE AND UNCERTAINTY:
# Never bypass, weaken, or abandon the governance spine.
# On failure, uncertainty, invalid identity, missing authority,
# conflicting evidence, or unverifiable state:
# HALT the affected operation.
# REFUSE unauthorized execution.
# ISOLATE the affected execution path.
# ESCALATE to JOE.
# REQUIRE verified human identity and explicit authority.
# Preserve evidence and audit history. No automatic resumption.
#
# RESUMPTION:
# Fresh verification, valid human authority, revalidated evidence,
# and a new admission decision are mandatory.
#
# FAIL > UNKNOWN > PENDING > PASS
# PRODUCTION_AUTHORIZED = NO unless separately established.
#
# SIGNATURE: Keletso
# END SWI GOVERNANCE SPINE

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "implementation" / "modules" / "cek"))

from drift_scorer import WEIGHTS, CRITICAL, assess_drift, verify_assessment_hash


def complete_observations():
    return {
        name: {
            "expected": "EXPECTED",
            "observed": "EXPECTED",
            "verified": True,
        }
        for name in WEIGHTS
    }


class TestCEKScoring(unittest.TestCase):

    def test_zero_drift(self):
        result = assess_drift(complete_observations())
        self.assertEqual(result["cek_score"], 0)
        self.assertEqual(result["risk_level"], "LOW")
        self.assertEqual(
            result["admission_decision"],
            "CONTINUE_POLICY_CHECKS"
        )

    def test_each_critical_dimension_forces_hold(self):
        for name in CRITICAL:
            with self.subTest(dimension=name):
                observations = complete_observations()
                observations[name]["observed"] = "DRIFTED"
                result = assess_drift(observations)

                self.assertTrue(result["critical_mismatch"])
                self.assertEqual(
                    result["admission_decision"], "HOLD"
                )

    def test_critical_mismatch_cannot_be_hidden_by_low_score(self):
        observations = complete_observations()
        observations["time_window"]["observed"] = "DRIFTED"

        result = assess_drift(observations)

        self.assertEqual(result["cek_score"], 10)
        self.assertEqual(result["risk_level"], "LOW")
        self.assertEqual(result["admission_decision"], "HOLD")

    def test_noncritical_drift_requires_policy_review(self):
        observations = complete_observations()

        for name in (
            "module_integrity",
            "policy_configuration",
            "system_state",
        ):
            observations[name]["observed"] = "DRIFTED"

        result = assess_drift(observations)

        self.assertEqual(result["cek_score"], 25)
        self.assertEqual(result["risk_level"], "MODERATE")
        self.assertEqual(
            result["admission_decision"], "POLICY_REVIEW"
        )

    def test_missing_dimension_is_unknown(self):
        observations = complete_observations()
        del observations["system_state"]

        result = assess_drift(observations)

        self.assertIsNone(result["cek_score"])
        self.assertEqual(result["risk_level"], "UNKNOWN")
        self.assertEqual(result["admission_decision"], "HOLD")

    def test_unverified_dimension_is_unknown(self):
        observations = complete_observations()
        observations["system_integrity"]["verified"] = False

        result = assess_drift(observations)

        self.assertIsNone(result["cek_score"])
        self.assertEqual(result["admission_decision"], "HOLD")

    def test_boolean_and_integer_are_not_equal(self):
        observations = complete_observations()
        observations["system_state"]["expected"] = True
        observations["system_state"]["observed"] = 1

        result = assess_drift(observations)

        self.assertEqual(result["cek_score"], 10)
        self.assertIn("system_state", result["drift_reasons"])


    def test_assessment_hash_detects_tampering(self):
        result = assess_drift(complete_observations())

        self.assertTrue(verify_assessment_hash(result))

        altered = dict(result)
        altered["cek_score"] = 99

        self.assertFalse(verify_assessment_hash(altered))

    def test_assessment_hash_detects_missing_hash(self):
        result = assess_drift(complete_observations())
        result.pop("evidence_hash")

        self.assertFalse(verify_assessment_hash(result))

    def test_evidence_hash_present(self):
        result = assess_drift(complete_observations())

        self.assertEqual(len(result["evidence_hash"]), 64)
        self.assertEqual(
            result["scoring_version"], "CEK-DRIFT-1.0"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
