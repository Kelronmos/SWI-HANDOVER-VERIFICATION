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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "implementation"))

from swi_engine_v1_2 import HandoverEngine


class TestAdmissionRevalidation(unittest.TestCase):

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

    def tearDown(self):
        self.temp.cleanup()

    def mutate_grant(self, key, value):
        with self.engine.managed_connection() as c:
            facts = json.loads(c.execute(
                "SELECT facts_json FROM authorizations WHERE grant_id=?",
                ("G-001",)
            ).fetchone()["facts_json"])
            facts[key] = value
            c.execute(
                "UPDATE authorizations SET facts_json=? WHERE grant_id=?",
                (json.dumps(facts, sort_keys=True, separators=(",", ":")),
                 "G-001")
            )

    def assert_rejected_without_side_effects(self):
        with self.assertRaises(ValueError):
            self.engine.admit_execution(
                self.decision["decision_id"],
                "team-A",
                "N" * 48
            )

        with self.engine.managed_connection() as c:
            nonce_count = c.execute(
                "SELECT COUNT(*) FROM consumed_nonces"
            ).fetchone()[0]
            intent_count = c.execute(
                "SELECT COUNT(*) FROM execution_intents"
            ).fetchone()[0]

        self.assertEqual(nonce_count, 0)
        self.assertEqual(intent_count, 0)

    def test_valid_grant_admits_intent(self):
        result = self.engine.admit_execution(
            self.decision["decision_id"], "team-A", "V" * 48
        )
        self.assertEqual(result["status"], "ADMISSION_RECORDED_NO_EXECUTION")
        self.assertTrue(result["authorization_revalidated"])
        self.assertEqual(result["external_execution"], "NOT_PERFORMED")

    def test_revoked_grant_rejected(self):
        self.mutate_grant("revoked_at", "2020-01-02T00:00:00+00:00")
        self.assert_rejected_without_side_effects()

    def test_issuer_authority_withdrawn(self):
        self.mutate_grant("issuer_authorized", False)
        self.assert_rejected_without_side_effects()

    def test_evidence_verification_withdrawn(self):
        self.mutate_grant("evidence_verified", False)
        self.assert_rejected_without_side_effects()

    def test_human_approval_withdrawn(self):
        self.mutate_grant("human_approved", False)
        self.assert_rejected_without_side_effects()

    def test_scope_changed(self):
        self.mutate_grant("scope", "PAYROLL-002")
        self.assert_rejected_without_side_effects()

    def test_actor_changed(self):
        self.mutate_grant("actor", "team-C")
        self.assert_rejected_without_side_effects()

    def test_approver_no_longer_independent(self):
        self.mutate_grant("approver", "team-A")
        self.assert_rejected_without_side_effects()

    def test_expired_grant_rejected(self):
        self.mutate_grant("expires_at", "2020-01-02T00:00:00+00:00")
        self.assert_rejected_without_side_effects()

    def test_nonce_replay_rejected(self):
        nonce = "R" * 48
        self.engine.admit_execution(
            self.decision["decision_id"], "team-A", nonce
        )
        with self.assertRaises(Exception):
            self.engine.admit_execution(
                self.decision["decision_id"], "team-A", nonce
            )

        with self.engine.managed_connection() as c:
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM consumed_nonces").fetchone()[0],
                1
            )
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM execution_intents").fetchone()[0],
                1
            )

    def test_audit_chain_valid_after_rejection(self):
        self.mutate_grant("evidence_verified", False)
        self.assert_rejected_without_side_effects()
        self.assertTrue(self.engine.verify_audit())


if __name__ == "__main__":
    unittest.main(verbosity=2)
