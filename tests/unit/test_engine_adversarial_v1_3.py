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

import json
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "implementation"))

from swi_engine_v1_3 import HandoverEngine


class TestV13AdversarialAdmission(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)

        self.engine = HandoverEngine(
            base / "test.sqlite3",
            base / "audit.key"
        )

        now = datetime.now(timezone.utc).isoformat()
        self.facts = {
            "issuer_authorized": True,
            "actor": "team-A",
            "action": "RELEASE",
            "scope": "PAYROLL-001",
            "issued_at": "2020-01-01T00:00:00+00:00",
            "available_at": "2020-01-01T00:00:00+00:00",
            "not_before": "2020-01-01T00:00:00+00:00",
            "expires_at": "2099-01-01T00:00:00+00:00",
            "revoked_at": None,
            "evidence_verified": True,
            "human_approved": True,
            "approver": "supervisor-B"
        }

        self.engine.register_authorization("G-001", self.facts)
        self.decision = self.engine.decide(
            "G-001", "team-A", "RELEASE", "PAYROLL-001", now
        )
        self.assertEqual(self.decision["decision"], "PERMIT")

        self.decision_id = self.decision["decision_id"]
        self.engine.create_decision_binding(self.decision_id)

    def tearDown(self):
        self.temp.cleanup()

    def counts(self):
        with self.engine.managed_connection() as c:
            nonce_count = c.execute(
                "SELECT COUNT(*) FROM consumed_nonces"
            ).fetchone()[0]
            intent_count = c.execute(
                "SELECT COUNT(*) FROM execution_intents"
            ).fetchone()[0]
        return nonce_count, intent_count

    def assert_rejected_without_side_effects(self):
        with self.assertRaises(ValueError):
            self.engine.admit_execution(
                self.decision_id, "team-A", "N" * 48
            )

        self.assertEqual(self.counts(), (0, 0))

    def mutate_decision(self, column, value):
        allowed = {
            "actor", "action", "scope", "decision",
            "checks_json", "decision_at"
        }
        self.assertIn(column, allowed)

        with self.engine.managed_connection() as c:
            c.execute(
                f"UPDATE decisions SET {column}=? WHERE decision_id=?",
                (value, self.decision_id)
            )

    def mutate_grant(self, key, value):
        with self.engine.managed_connection() as c:
            row = c.execute(
                "SELECT facts_json FROM authorizations WHERE grant_id=?",
                ("G-001",)
            ).fetchone()
            facts = json.loads(row["facts_json"])
            facts[key] = value
            c.execute(
                "UPDATE authorizations SET facts_json=? WHERE grant_id=?",
                (
                    json.dumps(facts, sort_keys=True, separators=(",", ":")),
                    "G-001"
                )
            )

    def test_missing_binding_rejected(self):
        with self.engine.managed_connection() as c:
            c.execute(
                "DELETE FROM device_runtime_bindings WHERE decision_id=?",
                (self.decision_id,)
            )
        self.assert_rejected_without_side_effects()

    def test_binding_json_tampering_rejected(self):
        with self.engine.managed_connection() as c:
            c.execute(
                """UPDATE device_runtime_bindings
                   SET binding_json=? WHERE decision_id=?""",
                ('{"tampered":true}', self.decision_id)
            )
        self.assert_rejected_without_side_effects()

    def test_binding_hash_tampering_rejected(self):
        with self.engine.managed_connection() as c:
            c.execute(
                """UPDATE device_runtime_bindings
                   SET binding_hash=? WHERE decision_id=?""",
                ("0" * 64, self.decision_id)
            )
        self.assert_rejected_without_side_effects()

    def test_binding_mac_tampering_rejected(self):
        with self.engine.managed_connection() as c:
            c.execute(
                """UPDATE device_runtime_bindings
                   SET binding_mac=? WHERE decision_id=?""",
                ("0" * 64, self.decision_id)
            )
        self.assert_rejected_without_side_effects()

    def test_decision_actor_tampering_rejected(self):
        self.mutate_decision("actor", "team-C")
        self.assert_rejected_without_side_effects()

    def test_decision_action_tampering_rejected(self):
        self.mutate_decision("action", "DELETE")
        self.assert_rejected_without_side_effects()

    def test_decision_scope_tampering_rejected(self):
        self.mutate_decision("scope", "PAYROLL-002")
        self.assert_rejected_without_side_effects()

    def test_decision_status_tampering_rejected(self):
        self.mutate_decision("decision", "HOLD")
        self.assert_rejected_without_side_effects()

    def test_decision_checks_tampering_rejected(self):
        self.mutate_decision("checks_json", '{"tampered":true}')
        self.assert_rejected_without_side_effects()

    def test_decision_timestamp_tampering_rejected(self):
        self.mutate_decision(
            "decision_at", "2025-01-01T00:00:00+00:00"
        )
        self.assert_rejected_without_side_effects()

    def test_authorization_facts_tampering_rejected(self):
        self.mutate_grant("approver", "supervisor-C")
        self.assert_rejected_without_side_effects()

    def test_runtime_drift_rejected(self):
        original = self.engine.capture_runtime_binding()
        changed = dict(original)
        changed["runtime"] = dict(original["runtime"])
        changed["runtime"]["machine"] = "UNEXPECTED-PLATFORM"

        with patch.object(
            self.engine,
            "capture_runtime_binding",
            return_value=changed
        ):
            self.assert_rejected_without_side_effects()

    def test_binding_cannot_be_substituted_between_decisions(self):
        now = datetime.now(timezone.utc).isoformat()
        second_facts = dict(self.facts)
        second_facts["actor"] = "team-C"
        second_facts["scope"] = "PAYROLL-003"
        second_facts["approver"] = "supervisor-D"

        self.engine.register_authorization("G-002", second_facts)
        second = self.engine.decide(
            "G-002", "team-C", "RELEASE", "PAYROLL-003", now
        )
        self.assertEqual(second["decision"], "PERMIT")
        second_id = second["decision_id"]
        self.engine.create_decision_binding(second_id)

        with self.engine.managed_connection() as c:
            first_binding = c.execute(
                """SELECT binding_json,binding_hash,binding_mac,captured_at
                   FROM device_runtime_bindings WHERE decision_id=?""",
                (self.decision_id,)
            ).fetchone()

            c.execute(
                """UPDATE device_runtime_bindings
                   SET binding_json=?,binding_hash=?,binding_mac=?,captured_at=?
                   WHERE decision_id=?""",
                (
                    first_binding["binding_json"],
                    first_binding["binding_hash"],
                    first_binding["binding_mac"],
                    first_binding["captured_at"],
                    second_id
                )
            )

        with self.assertRaises(ValueError):
            self.engine.admit_execution(
                second_id, "team-C", "X" * 48
            )

        self.assertEqual(self.counts(), (0, 0))

    def test_rejected_admission_preserves_audit_chain(self):
        self.mutate_grant("approver", "supervisor-C")
        self.assert_rejected_without_side_effects()
        self.assertTrue(self.engine.verify_audit())

    def test_valid_admission_is_recorded_without_external_execution(self):
        result = self.engine.admit_execution(
            self.decision_id, "team-A", "V" * 48
        )

        self.assertEqual(result["status"], "ADMISSION_RECORDED_NO_EXECUTION")
        self.assertTrue(result["authorization_revalidated"])
        self.assertEqual(result["external_execution"], "NOT_PERFORMED")
        self.assertEqual(self.counts(), (1, 1))
        self.assertTrue(self.engine.verify_audit())

    def test_nonce_replay_rejected(self):
        nonce = "R" * 48
        self.engine.admit_execution(self.decision_id, "team-A", nonce)

        with self.assertRaises(Exception):
            self.engine.admit_execution(
                self.decision_id, "team-A", nonce
            )

        self.assertEqual(self.counts(), (1, 1))
        self.assertTrue(self.engine.verify_audit())


if __name__ == "__main__":
    unittest.main(verbosity=2)
