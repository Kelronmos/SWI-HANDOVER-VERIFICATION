import os
import sys
import json
import hmac
import uuid
import hashlib
import secrets
import sqlite3
from contextlib import contextmanager
import tempfile
from pathlib import Path
from datetime import datetime, timezone

def utc(value):
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("Timezone required")
    return d.astimezone(timezone.utc)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))

class HandoverEngine:
    def __init__(self, database, keyfile):
        self.db = Path(database)
        self.keyfile = Path(keyfile)
        self.db.parent.mkdir(parents=True, exist_ok=True)
        self.keyfile.parent.mkdir(parents=True, exist_ok=True)

        if not self.keyfile.exists():
            fd = os.open(str(self.keyfile), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(secrets.token_bytes(32))

        self.key = self.keyfile.read_bytes()
        if len(self.key) < 32:
            raise ValueError("Audit key is invalid")

        self.initialize()

    def connect(self):
        c = sqlite3.connect(str(self.db), timeout=15)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=15000")
        return c

    @contextmanager
    def managed_connection(self):
        c = self.connect()
        try:
            with c:
                yield c
        finally:
            c.close()

    def initialize(self):
        with self.managed_connection() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript("""
            CREATE TABLE IF NOT EXISTS authorizations (
                grant_id TEXT PRIMARY KEY,
                facts_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS decisions (
                decision_id TEXT PRIMARY KEY,
                grant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                scope TEXT NOT NULL,
                decision TEXT NOT NULL,
                checks_json TEXT NOT NULL,
                decision_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS consumed_nonces (
                nonce_hash TEXT PRIMARY KEY,
                decision_id TEXT NOT NULL,
                consumed_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS execution_intents (
                intent_id TEXT PRIMARY KEY,
                decision_id TEXT NOT NULL,
                nonce_hash TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS audit_events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                event_json TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS device_runtime_bindings (
                decision_id TEXT PRIMARY KEY,
                binding_json TEXT NOT NULL,
                binding_hash TEXT NOT NULL,
                binding_mac TEXT NOT NULL,
                captured_at TEXT NOT NULL
            );
            """)

    def audit(self, c, event):
        row = c.execute(
            "SELECT seq,event_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        seq = (row["seq"] + 1) if row else 1
        previous = row["event_hash"] if row else "GENESIS"
        payload = canonical(event)
        message = f"{seq}|{previous}|{payload}".encode()
        digest = hmac.new(self.key, message, hashlib.sha256).hexdigest()
        c.execute(
            "INSERT INTO audit_events(seq,event_json,previous_hash,event_hash) VALUES(?,?,?,?)",
            (seq, payload, previous, digest)
        )

    def installation_identity(self):
        """Stable installation identifier derived from the protected key."""
        return hmac.new(
            self.key,
            b"SWI-INSTALLATION-IDENTITY-V1",
            hashlib.sha256
        ).hexdigest()

    def capture_runtime_binding(self):
        """Capture observable device and runtime properties."""
        import platform
        import subprocess

        def prop(name):
            try:
                return subprocess.check_output(
                    ["getprop", name],
                    text=True,
                    stderr=subprocess.DEVNULL,
                    timeout=3
                ).strip()
            except Exception:
                return "UNKNOWN"

        root = Path(__file__).resolve().parent

        def file_hash(path):
            if not path.is_file():
                return "MISSING"
            digest = hashlib.sha256()
            with path.open("rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    digest.update(chunk)
            return digest.hexdigest()

        return {
            "schema": "SWI-DEVICE-RUNTIME-BINDING-1",
            "installation_id": self.installation_identity(),
            "device": {
                "manufacturer": prop("ro.product.manufacturer"),
                "model": prop("ro.product.model"),
                "android_release": prop("ro.build.version.release"),
                "android_sdk": prop("ro.build.version.sdk"),
                "abi": prop("ro.product.cpu.abi"),
                "build_fingerprint_sha256": hashlib.sha256(
                    prop("ro.build.fingerprint").encode()
                ).hexdigest()
            },
            "runtime": {
                "platform": platform.platform(),
                "machine": platform.machine(),
                "python_version": platform.python_version(),
                "python_implementation": platform.python_implementation(),
                "engine_sha256": file_hash(root / "swi_engine_v1_3.py"),
                "cek_sha256": file_hash(
                    root / "modules" / "cek" / "drift_scorer.py"
                )
            }
        }

    def _runtime_binding_key(self):
        return hmac.new(
            self.key,
            b"SWI-RUNTIME-BINDING-KEY-V1",
            hashlib.sha256
        ).digest()

    def _decision_binding_envelope(self, c, decision_id):
        """Build the exact decision, grant and runtime evidence envelope."""
        row = c.execute(
            """SELECT d.decision_id,d.grant_id,d.actor,d.action,d.scope,
                      d.decision,d.checks_json,d.decision_at,a.facts_json
               FROM decisions d
               JOIN authorizations a ON a.grant_id=d.grant_id
               WHERE d.decision_id=?""",
            (decision_id,)
        ).fetchone()

        if row is None:
            raise ValueError("Decision or authorization record missing")

        facts_json = row["facts_json"]
        try:
            facts = json.loads(facts_json)
            checks = json.loads(row["checks_json"])
        except (TypeError, ValueError):
            raise ValueError("Decision or authorization record malformed")

        if not isinstance(facts, dict) or not isinstance(checks, dict):
            raise ValueError("Decision evidence has invalid structure")

        return {
            "schema": "SWI-DECISION-RUNTIME-ENVELOPE-1",
            "runtime": self.capture_runtime_binding(),
            "decision": {
                "decision_id": row["decision_id"],
                "grant_id": row["grant_id"],
                "actor": row["actor"],
                "action": row["action"],
                "scope": row["scope"],
                "decision": row["decision"],
                "checks": checks,
                "decision_at": row["decision_at"]
            },
            "authorization_facts_sha256": hashlib.sha256(
                facts_json.encode()
            ).hexdigest()
        }

    def create_decision_binding(self, decision_id):
        """Authenticate runtime, decision fields and authorization facts."""
        if not isinstance(decision_id, str) or not decision_id:
            raise ValueError("Invalid decision ID")

        captured_at = datetime.now(timezone.utc).isoformat()

        with self.managed_connection() as c:
            c.execute("BEGIN IMMEDIATE")

            row = c.execute(
                "SELECT decision FROM decisions WHERE decision_id=?",
                (decision_id,)
            ).fetchone()

            if row is None:
                raise ValueError("Decision does not exist")

            if row["decision"] != "PERMIT":
                raise ValueError("Only PERMIT decisions can be bound")

            existing = c.execute(
                "SELECT 1 FROM device_runtime_bindings WHERE decision_id=?",
                (decision_id,)
            ).fetchone()

            if existing is not None:
                raise ValueError("Decision already has a runtime binding")

            envelope = self._decision_binding_envelope(c, decision_id)
            payload = canonical(envelope)
            digest = hashlib.sha256(payload.encode()).hexdigest()

            message = (
                "SWI-DECISION-BINDING-V2|"
                + decision_id + "|" + digest
            ).encode()

            mac = hmac.new(
                self._runtime_binding_key(),
                message,
                hashlib.sha256
            ).hexdigest()

            c.execute(
                """INSERT INTO device_runtime_bindings
                (decision_id,binding_json,binding_hash,binding_mac,captured_at)
                VALUES(?,?,?,?,?)""",
                (decision_id, payload, digest, mac, captured_at)
            )

            self.audit(c, {
                "type": "DECISION_RUNTIME_ENVELOPE_CREATED",
                "decision_id": decision_id,
                "binding_hash": digest,
                "captured_at": captured_at
            })

            c.commit()

        return {
            "decision_id": decision_id,
            "binding_hash": digest,
            "status": "BOUND"
        }

    def verify_decision_binding(self, decision_id, connection=None):
        """Verify envelope integrity against current DB and runtime state."""
        if connection is None:
            c = self.connect()
            try:
                return self.verify_decision_binding(decision_id, c)
            finally:
                c.close()

        row = connection.execute(
            """SELECT binding_json,binding_hash,binding_mac
               FROM device_runtime_bindings WHERE decision_id=?""",
            (decision_id,)
        ).fetchone()

        if row is None:
            return {"valid": False, "reason": "BINDING_MISSING"}

        try:
            current = self._decision_binding_envelope(
                connection, decision_id
            )
            stored = json.loads(row["binding_json"])
        except Exception:
            return {"valid": False, "reason": "BINDING_READ_ERROR"}

        payload = row["binding_json"]
        digest = hashlib.sha256(payload.encode()).hexdigest()

        if not hmac.compare_digest(digest, row["binding_hash"]):
            return {"valid": False, "reason": "BINDING_HASH_MISMATCH"}

        message = (
            "SWI-DECISION-BINDING-V2|"
            + decision_id + "|" + digest
        ).encode()

        expected = hmac.new(
            self._runtime_binding_key(),
            message,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected, row["binding_mac"]):
            return {"valid": False, "reason": "BINDING_MAC_INVALID"}

        if canonical(stored) != canonical(current):
            return {"valid": False, "reason": "DECISION_OR_RUNTIME_CHANGED"}

        return {
            "valid": True,
            "reason": "MATCH",
            "binding_hash": digest
        }

    def register_authorization(self, grant_id, facts):
        required = (
            "issuer_authorized", "actor", "action", "scope",
            "issued_at", "available_at", "not_before", "expires_at",
            "evidence_verified", "human_approved", "approver"
        )
        if not grant_id or any(k not in facts for k in required):
            raise ValueError("Incomplete authorization record")
        for k in ("issued_at", "available_at", "not_before", "expires_at"):
            utc(facts[k])
        if facts.get("revoked_at") is not None:
            utc(facts["revoked_at"])

        with self.managed_connection() as c:
            c.execute(
                "INSERT INTO authorizations VALUES(?,?)",
                (grant_id, canonical(facts))
            )
            self.audit(c, {
                "type": "AUTHORIZATION_REGISTERED",
                "grant_id": grant_id,
                "facts_digest": hashlib.sha256(canonical(facts).encode()).hexdigest()
            })

    def decide(self, grant_id, actor, action, scope, decision_at):
        at = utc(decision_at)
        with self.managed_connection() as c:
            row = c.execute(
                "SELECT facts_json FROM authorizations WHERE grant_id=?",
                (grant_id,)
            ).fetchone()

            facts = json.loads(row["facts_json"]) if row else {}
            checks = {}

            def check(name, result):
                checks[name] = result is True

            check("grant_exists", row is not None)
            check("issuer_authorized", facts.get("issuer_authorized"))
            check("actor_match", facts.get("actor") == actor)
            check("action_match", facts.get("action") == action)
            check("scope_match", facts.get("scope") == scope)
            check("evidence_verified", facts.get("evidence_verified"))
            check("joe_human_approval", facts.get("human_approved"))
            check(
                "independent_approver",
                bool(facts.get("approver"))
                and facts.get("approver") != actor
            )

            try:
                check("issued_before_decision", utc(facts["issued_at"]) <= at)
                check("available_before_decision", utc(facts["available_at"]) <= at)
                check("within_validity_window", (
                    utc(facts["not_before"]) <= at < utc(facts["expires_at"])
                ))
                revoked = facts.get("revoked_at")
                check("not_revoked_at_decision", (
                    revoked is None or utc(revoked) > at
                ))
            except (KeyError, TypeError, ValueError):
                for name in (
                    "issued_before_decision", "available_before_decision",
                    "within_validity_window", "not_revoked_at_decision"
                ):
                    checks[name] = False

            result = "PERMIT" if all(checks.values()) else "HOLD"
            decision_id = str(uuid.uuid4())

            c.execute(
                """INSERT INTO decisions
                VALUES(?,?,?,?,?,?,?,?)""",
                (
                    decision_id, grant_id, actor, action, scope,
                    result, canonical(checks), decision_at
                )
            )
            self.audit(c, {
                "type": "AUTHORIZATION_DECISION",
                "decision_id": decision_id,
                "grant_id": grant_id,
                "actor": actor,
                "action": action,
                "scope": scope,
                "decision": result,
                "checks": checks,
                "decision_at": decision_at
            })

            return {
                "decision_id": decision_id,
                "decision": result,
                "checks": checks
            }

    def admit_execution(self, decision_id, actor, nonce):
        """Revalidate the complete grant before consuming a one-time nonce."""
        if not isinstance(nonce, str) or len(nonce) < 32:
            raise ValueError("Nonce must contain at least 32 characters")

        nonce_hash = hashlib.sha256(nonce.encode()).hexdigest()
        now = datetime.now(timezone.utc).isoformat()
        now_dt = utc(now)

        required_checks = {
            "grant_exists",
            "issuer_authorized",
            "actor_match",
            "action_match",
            "scope_match",
            "evidence_verified",
            "joe_human_approval",
            "independent_approver",
            "issued_before_decision",
            "available_before_decision",
            "within_validity_window",
            "not_revoked_at_decision",
        }

        c = self.connect()
        try:
            c.execute("BEGIN IMMEDIATE")

            row = c.execute(
                "SELECT * FROM decisions WHERE decision_id=?",
                (decision_id,)
            ).fetchone()

            if row is None or row["decision"] != "PERMIT":
                raise ValueError("No valid PERMIT decision")

            if row["actor"] != actor:
                raise ValueError("Execution actor mismatch")

            try:
                stored_checks = json.loads(row["checks_json"])
            except (TypeError, ValueError, KeyError):
                raise ValueError("Decision evidence is malformed")

            if (
                not isinstance(stored_checks, dict)
                or set(stored_checks) != required_checks
                or any(value is not True for value in stored_checks.values())
            ):
                raise ValueError("Original decision checks are incomplete")

            grant = c.execute(
                "SELECT facts_json FROM authorizations WHERE grant_id=?",
                (row["grant_id"],)
            ).fetchone()

            if grant is None:
                raise ValueError("Authorization grant no longer exists")

            try:
                facts = json.loads(grant["facts_json"])
                decision_dt = utc(row["decision_at"])

                issued = utc(facts["issued_at"])
                available = utc(facts["available_at"])
                not_before = utc(facts["not_before"])
                expires = utc(facts["expires_at"])

                revoked_value = facts.get("revoked_at")
                revoked = utc(revoked_value) if revoked_value else None
            except (KeyError, TypeError, ValueError):
                raise ValueError("Current authorization facts are invalid")

            # Revalidate the original decision against the current grant.
            if facts.get("issuer_authorized") is not True:
                raise ValueError("Issuer authority is not valid")

            if facts.get("actor") != row["actor"]:
                raise ValueError("Authorization actor changed")

            if facts.get("action") != row["action"]:
                raise ValueError("Authorization action changed")

            if facts.get("scope") != row["scope"]:
                raise ValueError("Authorization scope changed")

            if facts.get("evidence_verified") is not True:
                raise ValueError("Evidence is no longer verified")

            if facts.get("human_approved") is not True:
                raise ValueError("JOE human approval is not valid")

            approver = facts.get("approver")
            if not approver or approver == row["actor"]:
                raise ValueError("Independent approver is invalid")

            if not (issued <= decision_dt):
                raise ValueError("Grant was issued after the decision")

            if not (available <= decision_dt):
                raise ValueError("Grant was unavailable at decision time")

            if not (not_before <= decision_dt < expires):
                raise ValueError("Decision was outside grant validity")

            if revoked is not None and revoked <= decision_dt:
                raise ValueError("Grant was revoked at decision time")

            # Revalidate authority at the moment of admission.
            if not (issued <= now_dt and available <= now_dt):
                raise ValueError("Grant is not yet available")

            if not (not_before <= now_dt < expires):
                raise ValueError("Grant is not currently valid")

            if revoked is not None and revoked <= now_dt:
                raise ValueError("Authorization revoked before admission")

            # The exact decision binding must still match the grant.
            if (
                row["actor"] != facts["actor"]
                or row["action"] != facts["action"]
                or row["scope"] != facts["scope"]
            ):
                raise ValueError("Decision no longer matches authorization")

            binding_result = self.verify_decision_binding(decision_id, c)
            if not binding_result['valid']:
                raise ValueError(
                    'Decision runtime binding rejected: '
                    + binding_result['reason']
                )

            # Unique nonce hash prevents replay. All following writes are
            # inside this transaction and roll back together on failure.
            c.execute(
                "INSERT INTO consumed_nonces VALUES(?,?,?)",
                (nonce_hash, decision_id, now)
            )

            intent_id = str(uuid.uuid4())
            c.execute(
                "INSERT INTO execution_intents VALUES(?,?,?,?,?)",
                (
                    intent_id,
                    decision_id,
                    nonce_hash,
                    "ADMISSION_RECORDED_NO_EXECUTION",
                    now
                )
            )

            self.audit(c, {
                "type": "EXECUTION_INTENT_ADMITTED",
                "intent_id": intent_id,
                "decision_id": decision_id,
                "nonce_hash": nonce_hash,
                "status": "ADMISSION_RECORDED_NO_EXECUTION",
                "authorization_revalidated": True
            })

            c.commit()

            return {
                "intent_id": intent_id,
                "status": "ADMISSION_RECORDED_NO_EXECUTION",
                "authorization_revalidated": True,
                "external_execution": "NOT_PERFORMED"
            }

        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def verify_audit(self):
        with self.managed_connection() as c:
            rows = c.execute(
                "SELECT * FROM audit_events ORDER BY seq"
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

    def production_adapter_status(self):
        return {
            "connected": False,
            "status": "NOT_CONNECTED",
            "execution_enabled": False
        }


def self_test(output):
    import shutil

    results = []

    def record(name, passed, detail=""):
        results.append({
            "test": name,
            "result": "PASS" if passed else "FAIL",
            "detail": detail
        })

    temp = Path(tempfile.mkdtemp(prefix="swi-engine-test-"))
    try:
        db = temp / "test.sqlite"
        key = temp / "audit.key"
        engine = HandoverEngine(db, key)

        valid = {
            "issuer_authorized": True,
            "actor": "team-A",
            "action": "RELEASE",
            "scope": "PAYROLL-001",
            "issued_at": "2026-12-23T15:00:00Z",
            "available_at": "2026-12-23T15:10:00Z",
            "not_before": "2026-12-23T15:00:00Z",
            "expires_at": "2099-01-01T00:00:00Z",
            "revoked_at": None,
            "evidence_verified": True,
            "human_approved": True,
            "approver": "supervisor-B"
        }

        engine.register_authorization("G-001", valid)
        good = engine.decide(
            "G-001", "team-A", "RELEASE", "PAYROLL-001",
            "2026-12-23T16:15:00Z"
        )
        record("Valid independently approved authorization",
               good["decision"] == "PERMIT")

        engine.register_authorization(
            "G-002",
            {**valid, "available_at": "2026-12-23T16:18:00Z"}
        )
        late = engine.decide(
            "G-002", "team-A", "RELEASE", "PAYROLL-001",
            "2026-12-23T16:15:00Z"
        )
        record("Late evidence cannot authorize earlier decision",
               late["decision"] == "HOLD"
               and not late["checks"]["available_before_decision"])

        engine.register_authorization(
            "G-003", {**valid, "issuer_authorized": False}
        )
        bad_issuer = engine.decide(
            "G-003", "team-A", "RELEASE", "PAYROLL-001",
            "2026-12-23T16:15:00Z"
        )
        record("Unauthorized issuer rejected",
               bad_issuer["decision"] == "HOLD")

        engine.register_authorization(
            "G-004", {**valid, "scope": "PAYROLL-OTHER"}
        )
        bad_scope = engine.decide(
            "G-004", "team-A", "RELEASE", "PAYROLL-001",
            "2026-12-23T16:15:00Z"
        )
        record("Scope mismatch rejected",
               bad_scope["decision"] == "HOLD")

        engine.register_authorization(
            "G-005", {**valid, "human_approved": False}
        )
        no_joe = engine.decide(
            "G-005", "team-A", "RELEASE", "PAYROLL-001",
            "2026-12-23T16:15:00Z"
        )
        record("JOE human approval required",
               no_joe["decision"] == "HOLD")

        engine.create_decision_binding(good['decision_id'])
        record('PERMIT decision receives authenticated runtime envelope',
               engine.verify_decision_binding(good['decision_id'])['valid'])
        nonce = secrets.token_urlsafe(32)
        intent = engine.admit_execution(
            good["decision_id"], "team-A", nonce
        )
        record("ALITA admits one execution intent",
               intent["status"] == "ADMISSION_RECORDED_NO_EXECUTION")

        replay_rejected = False
        try:
            engine.admit_execution(
                good["decision_id"], "team-A", nonce
            )
        except sqlite3.IntegrityError:
            replay_rejected = True
        record("Nonce replay rejected", replay_rejected)

        restarted = HandoverEngine(db, key)
        record("Records survive engine restart",
               restarted.verify_audit())

        status = restarted.production_adapter_status()
        record("Production adapter fails closed",
               status["connected"] is False
               and status["execution_enabled"] is False)

        before = restarted.verify_audit()
        with restarted.connect() as c:
            c.execute(
                "UPDATE audit_events SET event_hash=? WHERE seq=1",
                ("0" * 64,)
            )
        after = restarted.verify_audit()
        record("Audit tampering detected",
               before is True and after is False)

    finally:
        shutil.rmtree(temp, ignore_errors=True)

    passed = sum(x["result"] == "PASS" for x in results)
    failed = len(results) - passed

    report = {
        "system": "SWI-HANDOVER-ENGINE",
        "version": "1.0.0-reference",
        "mode": "LOCAL_VERIFICATION",
        "tests": results,
        "passed": passed,
        "failed": failed,
        "implemented": "REFERENCE_ENGINE_CREATED",
        "production_integration": "NOT_CONNECTED",
        "production_authorized": "NO",
        "sealed": "NO"
    }

    output.mkdir(parents=True, exist_ok=True)
    report_file = output / "ENGINE-VERIFICATION.json"
    report_file.write_text(json.dumps(report, indent=2) + "\n")

    lines = [
        "# SWI Handover Engine — Verification Report",
        "",
        f"Version: {report['version']}",
        "Mode: LOCAL_VERIFICATION",
        "",
        f"Tests passed: {passed}",
        f"Tests failed: {failed}",
        "",
        "## Test results"
    ]

    for item in results:
        lines.append(
            f"- {item['result']}: {item['test']} — {item['detail']}"
        )

    lines += [
        "",
        "## Governance status",
        "- Reference engine: CREATED",
        "- Production integration: NOT_CONNECTED",
        "- Production authorization: NO",
        "- Sealed: NO",
        "",
        "## Limitations",
        "This verifies a local reference implementation only.",
        "Issuer identity and human approval facts require a trusted",
        "identity and approval integration before production use.",
        "The audit chain is HMAC-protected using a local key.",
        "Key compromise or privileged host compromise is outside",
        "the guarantees of this local verification.",
        "Execution intents are recorded; external actions are not run."
    ]

    (output / "ENGINE-VERIFICATION.md").write_text(
        "\n".join(lines) + "\n"
    )

    digest = hashlib.sha256(report_file.read_bytes()).hexdigest()
    (output / "ENGINE-VERIFICATION.sha256").write_text(
        f"{digest}  ENGINE-VERIFICATION.json\n"
    )

    print(json.dumps(report, indent=2))
    return failed == 0


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = root / "evidence" / "engine-v1.3"

    if "--self-test" in sys.argv:
        sys.exit(0 if self_test(out) else 1)

    db = Path.home() / ".config" / "swi-handover" / "swi_handover.sqlite3"
    key = Path.home() / ".config" / "swi-handover" / "audit.key"
    engine = HandoverEngine(db, key)
    print("ENGINE_INITIALIZED=PASS")
    print("DATABASE=", db)
    print("AUDIT_CHAIN_VALID=", engine.verify_audit())
    print("PRODUCTION_ADAPTER=", engine.production_adapter_status())
