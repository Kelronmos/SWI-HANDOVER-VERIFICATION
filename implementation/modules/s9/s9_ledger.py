"""
SWI GOVERNANCE SPINE — NON-BYPASSABLE INVARIANT

JOE: human verification, approval, rejection and escalation.
ALITA: execution preconditions and integrity safeguards.
KERNEL: valid state transitions.
Firefly: alerts and routing only; never execution authority.
CEK: evidence reconciliation only; never authority bypass.

FAILURE:
HALT affected operation, REFUSE unauthorized execution,
ISOLATE affected path, ESCALATE to JOE.
Preserve evidence and audit history.
No automatic resumption.

RESUMPTION:
Fresh identity verification, explicit human authority,
revalidated evidence and a new admission decision.

S9 LEDGER:
Every cycle starts at index 0.
Only successful verified reads advance the index.
A failed cycle remains preserved.
Recovery creates a NEW cycle starting at index 0.

FAIL > UNKNOWN > PENDING > PASS
PRODUCTION_AUTHORIZED = NO
"""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import uuid

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


class S9Ledger:
    """Sequential, integrity-checked ledger reader with fail-closed recovery."""

    def __init__(self, database, keyfile):
        self.database = Path(database)
        self.keyfile = Path(keyfile)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.keyfile.parent.mkdir(parents=True, exist_ok=True)

        if not self.keyfile.exists():
            fd = os.open(
                str(self.keyfile),
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600
            )
            with os.fdopen(fd, "wb") as stream:
                stream.write(secrets.token_bytes(32))

        self.key = self.keyfile.read_bytes()
        if len(self.key) < 32:
            raise ValueError("S9 audit key invalid")

        self.initialize()

    def connect(self):
        connection = sqlite3.connect(str(self.database), timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=15000")
        return connection

    def initialize(self):
        with closing(self.connect()) as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS s9_cycles (
                    cycle_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    next_index INTEGER NOT NULL,
                    expected_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS s9_expected (
                    cycle_id TEXT NOT NULL,
                    entry_index INTEGER NOT NULL,
                    entry_id TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    PRIMARY KEY(cycle_id, entry_index),
                    UNIQUE(cycle_id, entry_id),
                    FOREIGN KEY(cycle_id) REFERENCES s9_cycles(cycle_id)
                );

                CREATE TABLE IF NOT EXISTS s9_reads (
                    cycle_id TEXT NOT NULL,
                    entry_index INTEGER NOT NULL,
                    entry_id TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    read_at TEXT NOT NULL,
                    result TEXT NOT NULL,
                    PRIMARY KEY(cycle_id, entry_index),
                    FOREIGN KEY(cycle_id) REFERENCES s9_cycles(cycle_id)
                );

                CREATE TABLE IF NOT EXISTS s9_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                );
            """)

    def _audit(self, c, event):
        row = c.execute(
            "SELECT seq,event_hash FROM s9_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()

        seq = row["seq"] + 1 if row else 1
        previous = row["event_hash"] if row else "GENESIS"
        payload = canonical(event)
        message = f"{seq}|{previous}|{payload}".encode()
        digest = hmac.new(self.key, message, hashlib.sha256).hexdigest()

        c.execute(
            """INSERT INTO s9_events
               (seq,event_json,previous_hash,event_hash)
               VALUES(?,?,?,?)""",
            (seq, payload, previous, digest)
        )

    def start_cycle(self, entries):
        """Snapshot an ordered list of {entry_id, payload} starting at zero."""
        if not isinstance(entries, list) or not entries:
            raise ValueError("A non-empty ledger snapshot is required")

        normalized = []
        seen = set()

        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("Invalid ledger entry")
            entry_id = item.get("entry_id")
            if not isinstance(entry_id, str) or not entry_id.strip():
                raise ValueError("Entry identity missing")
            if entry_id in seen:
                raise ValueError("Duplicate entry identity")
            if "payload" not in item:
                raise ValueError("Entry payload missing")

            seen.add(entry_id)
            payload_hash = sha256_bytes(canonical(item["payload"]).encode())
            normalized.append((entry_id, payload_hash))

        cycle_id = str(uuid.uuid4())

        with closing(self.connect()) as c:
            c.execute("BEGIN IMMEDIATE")
            c.execute(
                """INSERT INTO s9_cycles
                   (cycle_id,status,next_index,expected_count,created_at)
                   VALUES(?,?,?,?,?)""",
                (cycle_id, "ACTIVE", 0, len(normalized), utc_now())
            )

            for index, (entry_id, digest) in enumerate(normalized):
                c.execute(
                    """INSERT INTO s9_expected
                       (cycle_id,entry_index,entry_id,payload_hash)
                       VALUES(?,?,?,?)""",
                    (cycle_id, index, entry_id, digest)
                )

            self._audit(c, {
                "event": "S9_CYCLE_STARTED",
                "cycle_id": cycle_id,
                "starting_index": 0,
                "expected_count": len(normalized),
                "status": "ACTIVE"
            })
            c.commit()

        return {
            "cycle_id": cycle_id,
            "next_index": 0,
            "status": "ACTIVE"
        }

    def read_next(self, cycle_id, index, entry_id, payload):
        """Read exactly the next expected entry; mismatch permanently holds cycle."""
        failure = None

        with closing(self.connect()) as c:
            c.execute("BEGIN IMMEDIATE")

            cycle = c.execute(
                "SELECT * FROM s9_cycles WHERE cycle_id=?",
                (cycle_id,)
            ).fetchone()

            if cycle is None:
                c.rollback()
                raise ValueError("UNKNOWN_CYCLE")

            if cycle["status"] != "ACTIVE":
                c.rollback()
                raise ValueError("CYCLE_NOT_ACTIVE")

            expected_index = cycle["next_index"]
            expected = c.execute(
                """SELECT * FROM s9_expected
                   WHERE cycle_id=? AND entry_index=?""",
                (cycle_id, expected_index)
            ).fetchone()

            supplied_hash = sha256_bytes(canonical(payload).encode())

            if index != expected_index:
                failure = "SEQUENCE_MISMATCH"
            elif expected is None:
                failure = "EXPECTED_ENTRY_MISSING"
            elif entry_id != expected["entry_id"]:
                failure = "ENTRY_IDENTITY_MISMATCH"
            elif not hmac.compare_digest(
                supplied_hash, expected["payload_hash"]
            ):
                failure = "ENTRY_INTEGRITY_MISMATCH"

            if failure:
                c.execute(
                    "UPDATE s9_cycles SET status='HOLD' WHERE cycle_id=?",
                    (cycle_id,)
                )
                self._audit(c, {
                    "event": "S9_READ_REJECTED",
                    "cycle_id": cycle_id,
                    "attempted_index": index,
                    "expected_index": expected_index,
                    "reason": failure,
                    "action": "HALT_ISOLATE_ESCALATE_JOE"
                })
                c.commit()
            else:
                c.execute(
                    """INSERT INTO s9_reads
                       (cycle_id,entry_index,entry_id,payload_hash,
                        read_at,result)
                       VALUES(?,?,?,?,?,?)""",
                    (
                        cycle_id, index, entry_id,
                        supplied_hash, utc_now(), "VERIFIED"
                    )
                )

                next_index = expected_index + 1
                complete = next_index == cycle["expected_count"]
                status = "COMPLETE" if complete else "ACTIVE"

                c.execute(
                    """UPDATE s9_cycles
                       SET next_index=?,status=?,
                           completed_at=?
                       WHERE cycle_id=?""",
                    (
                        next_index, status,
                        utc_now() if complete else None,
                        cycle_id
                    )
                )

                self._audit(c, {
                    "event": "S9_ENTRY_VERIFIED",
                    "cycle_id": cycle_id,
                    "entry_index": index,
                    "entry_id": entry_id,
                    "payload_hash": supplied_hash,
                    "next_index": next_index,
                    "status": status
                })
                c.commit()

                return {
                    "cycle_id": cycle_id,
                    "read_index": index,
                    "next_index": next_index,
                    "status": status,
                    "result": "VERIFIED"
                }

        raise ValueError(f"S9_HOLD: {failure}; JOE escalation required")

    def recover_and_start_cycle(
        self, failed_cycle_id, entries, joe_verifier
    ):
        """
        Preserve failed cycle and start a new cycle at zero.

        joe_verifier must be a trusted integration callback, not a
        caller-supplied boolean. It must return:
        identity_verified=True, authority_verified=True,
        identity, authority_ref and admission_id.
        """
        if not callable(joe_verifier):
            raise ValueError("TRUSTED_JOE_VERIFIER_REQUIRED")

        with closing(self.connect()) as c:
            failed = c.execute(
                "SELECT status FROM s9_cycles WHERE cycle_id=?",
                (failed_cycle_id,)
            ).fetchone()

        if failed is None or failed["status"] != "HOLD":
            raise ValueError("RECOVERY_REQUIRES_HELD_CYCLE")

        verification = joe_verifier({
            "operation": "S9_CYCLE_RECOVERY",
            "failed_cycle_id": failed_cycle_id,
            "required": [
                "verified_human_identity",
                "explicit_authority",
                "fresh_evidence",
                "new_admission"
            ]
        })

        if not isinstance(verification, dict):
            raise ValueError("JOE_VERIFICATION_INVALID")

        required = (
            verification.get("identity_verified") is True
            and verification.get("authority_verified") is True
            and isinstance(verification.get("identity"), str)
            and bool(verification.get("identity").strip())
            and isinstance(verification.get("authority_ref"), str)
            and bool(verification.get("authority_ref").strip())
            and isinstance(verification.get("admission_id"), str)
            and bool(verification.get("admission_id").strip())
        )

        if not required:
            raise ValueError("JOE_AUTHORITY_NOT_ESTABLISHED")

        new_cycle = self.start_cycle(entries)

        with closing(self.connect()) as c:
            c.execute("BEGIN IMMEDIATE")
            self._audit(c, {
                "event": "S9_JOE_RECOVERY_ADMITTED",
                "failed_cycle_id": failed_cycle_id,
                "new_cycle_id": new_cycle["cycle_id"],
                "new_cycle_start_index": 0,
                "human_identity": verification["identity"],
                "authority_ref": verification["authority_ref"],
                "admission_id": verification["admission_id"]
            })
            c.commit()

        return new_cycle

    def cycle_status(self, cycle_id):
        with closing(self.connect()) as c:
            row = c.execute(
                "SELECT * FROM s9_cycles WHERE cycle_id=?",
                (cycle_id,)
            ).fetchone()

        if row is None:
            raise ValueError("UNKNOWN_CYCLE")

        return dict(row)

    def verify_audit(self):
        with closing(self.connect()) as c:
            rows = c.execute(
                "SELECT * FROM s9_events ORDER BY seq"
            ).fetchall()

        previous = "GENESIS"
        expected_seq = 1

        for row in rows:
            if row["seq"] != expected_seq:
                return False
            if row["previous_hash"] != previous:
                return False

            message = (
                f'{row["seq"]}|{previous}|{row["event_json"]}'
            ).encode()
            expected = hmac.new(
                self.key, message, hashlib.sha256
            ).hexdigest()

            if not hmac.compare_digest(expected, row["event_hash"]):
                return False

            previous = row["event_hash"]
            expected_seq += 1

        return True
