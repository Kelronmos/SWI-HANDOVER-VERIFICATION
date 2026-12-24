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

import tempfile
from contextlib import closing
import unittest
from pathlib import Path

from implementation.modules.s9.s9_ledger import S9Ledger


class TestS9Ledger(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.ledger = S9Ledger(root / "s9.db", root / "s9.key")
        self.entries = [
            {"entry_id": "A", "payload": {"value": 10}},
            {"entry_id": "B", "payload": {"value": 20}},
            {"entry_id": "C", "payload": {"value": 30}},
        ]
        self.cycle = self.ledger.start_cycle(self.entries)
        self.cid = self.cycle["cycle_id"]

    def tearDown(self):
        self.temp.cleanup()

    def test_cycle_starts_at_zero(self):
        self.assertEqual(self.cycle["next_index"], 0)
        self.assertEqual(self.ledger.cycle_status(self.cid)["next_index"], 0)

    def test_sequential_reads_increment_one(self):
        for index, entry in enumerate(self.entries):
            result = self.ledger.read_next(
                self.cid, index, entry["entry_id"], entry["payload"]
            )
            self.assertEqual(result["read_index"], index)
            self.assertEqual(result["next_index"], index + 1)

        self.assertEqual(
            self.ledger.cycle_status(self.cid)["status"], "COMPLETE"
        )

    def test_skip_index_holds_cycle(self):
        with self.assertRaisesRegex(ValueError, "SEQUENCE_MISMATCH"):
            self.ledger.read_next(
                self.cid, 1, "B", self.entries[1]["payload"]
            )
        self.assertEqual(
            self.ledger.cycle_status(self.cid)["status"], "HOLD"
        )

    def test_wrong_identity_holds_cycle(self):
        with self.assertRaisesRegex(ValueError, "ENTRY_IDENTITY_MISMATCH"):
            self.ledger.read_next(
                self.cid, 0, "B", self.entries[0]["payload"]
            )

    def test_altered_payload_holds_cycle(self):
        with self.assertRaisesRegex(ValueError, "ENTRY_INTEGRITY_MISMATCH"):
            self.ledger.read_next(
                self.cid, 0, "A", {"value": 999}
            )

    def test_duplicate_read_holds_cycle(self):
        self.ledger.read_next(self.cid, 0, "A", {"value": 10})
        with self.assertRaisesRegex(ValueError, "SEQUENCE_MISMATCH"):
            self.ledger.read_next(self.cid, 0, "A", {"value": 10})

    def test_completed_cycle_cannot_be_read_again(self):
        for index, entry in enumerate(self.entries):
            self.ledger.read_next(
                self.cid, index, entry["entry_id"], entry["payload"]
            )
        with self.assertRaisesRegex(ValueError, "CYCLE_NOT_ACTIVE"):
            self.ledger.read_next(self.cid, 3, "D", {"value": 40})

    def test_recovery_requires_joe_verifier(self):
        self.ledger.read_next(self.cid, 1, "B", {"value": 20}) if False else None
        with self.assertRaisesRegex(ValueError, "SEQUENCE_MISMATCH"):
            self.ledger.read_next(self.cid, 1, "B", {"value": 20})

        with self.assertRaisesRegex(ValueError, "TRUSTED_JOE_VERIFIER_REQUIRED"):
            self.ledger.recover_and_start_cycle(
                self.cid, self.entries, True
            )

    def test_recovery_requires_verified_identity_and_authority(self):
        with self.assertRaisesRegex(ValueError, "SEQUENCE_MISMATCH"):
            self.ledger.read_next(self.cid, 2, "C", {"value": 30})

        def unverified(_request):
            return {
                "identity_verified": False,
                "authority_verified": False,
                "identity": "",
                "authority_ref": "",
                "admission_id": ""
            }

        with self.assertRaisesRegex(ValueError, "JOE_AUTHORITY_NOT_ESTABLISHED"):
            self.ledger.recover_and_start_cycle(
                self.cid, self.entries, unverified
            )

        self.assertEqual(
            self.ledger.cycle_status(self.cid)["status"], "HOLD"
        )

    def test_authorized_recovery_starts_new_cycle_at_zero(self):
        with self.assertRaisesRegex(ValueError, "SEQUENCE_MISMATCH"):
            self.ledger.read_next(self.cid, 2, "C", {"value": 30})

        def verified(_request):
            return {
                "identity_verified": True,
                "authority_verified": True,
                "identity": "test-human",
                "authority_ref": "test-authority",
                "admission_id": "test-admission"
            }

        new_cycle = self.ledger.recover_and_start_cycle(
            self.cid, self.entries, verified
        )

        self.assertNotEqual(new_cycle["cycle_id"], self.cid)
        self.assertEqual(new_cycle["next_index"], 0)
        self.assertEqual(
            self.ledger.cycle_status(new_cycle["cycle_id"])["status"],
            "ACTIVE"
        )
        self.assertEqual(
            self.ledger.cycle_status(self.cid)["status"], "HOLD"
        )

    def test_audit_chain_verifies(self):
        self.ledger.read_next(self.cid, 0, "A", {"value": 10})
        self.assertTrue(self.ledger.verify_audit())

    def test_audit_tampering_detected(self):
        with closing(self.ledger.connect()) as c:
            with c:
                c.execute(
                    "UPDATE s9_events SET event_json='{}' WHERE seq=1"
                )
        self.assertFalse(self.ledger.verify_audit())


if __name__ == "__main__":
    unittest.main()
