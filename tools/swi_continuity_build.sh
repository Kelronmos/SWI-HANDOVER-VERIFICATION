#!/data/data/com.termux/files/usr/bin/bash

# SWI CONTINUITY BUILD PACK
# Build -> collect errors -> safe checks -> final report
# Never authorizes production execution.

set +e

ROOT="$(pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$ROOT/evidence/continuity-build/$STAMP"
LOG="$OUT/build.log"
REPORT="$OUT/FINAL-REPORT.md"

mkdir -p "$OUT"
touch "$LOG"

PASS=0
FAIL=0
WARN=0

record() {
    printf '%s\n' "$*" | tee -a "$LOG"
}

run_check() {
    NAME="$1"
    shift

    record ""
    record "===== $NAME ====="

    "$@" >>"$LOG" 2>&1
    RC=$?

    if [ "$RC" -eq 0 ]; then
        PASS=$((PASS + 1))
        record "RESULT: PASS"
    else
        FAIL=$((FAIL + 1))
        record "RESULT: FAIL (exit=$RC)"
    fi
}

# Capture environment without exposing secrets.
{
    echo "SWI CONTINUITY BUILD"
    echo "UTC=$STAMP"
    echo "ROOT=$ROOT"
    echo "PYTHON=$(python --version 2>&1)"
    echo "PLATFORM=$(uname -a)"
    echo "GIT_BRANCH=$(git branch --show-current 2>/dev/null)"
    echo "GIT_HEAD=$(git rev-parse HEAD 2>/dev/null)"
} | tee "$OUT/environment.txt"

# 1. Source syntax
run_check "PYTHON SYNTAX" \
    python -m py_compile implementation/swi_engine_v1_3.py

# 2. Existing v1.3 self-test
run_check "V1.3 ENGINE SELF-TEST" \
    python implementation/swi_engine_v1_3.py --self-test

# 3. Unit test discovery
if [ -d tests ]; then
    run_check "UNIT TEST DISCOVERY" \
        python -m unittest discover -s tests -p 'test*.py'
else
    WARN=$((WARN + 1))
    record "UNIT TEST DISCOVERY: NOT AVAILABLE"
fi

# 4. CEK test
if [ -f tests/unit/test_cek_scoring.py ]; then
    run_check "CEK SCORING TESTS" \
        python tests/unit/test_cek_scoring.py
else
    WARN=$((WARN + 1))
    record "CEK TEST: NOT FOUND"
fi

# 5. Git whitespace check
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    run_check "GIT DIFF CHECK" git diff --check
else
    WARN=$((WARN + 1))
    record "GIT CHECK: NOT A GIT WORKTREE"
fi

# 6. Security gate inventory.
python - <<'PY' > "$OUT/security-gate-inventory.txt"
from pathlib import Path

p = Path("implementation/swi_engine_v1_3.py")
s = p.read_text() if p.exists() else ""

checks = {
    "runtime_binding_method":
        "def create_decision_binding" in s,
    "binding_verification_method":
        "def verify_decision_binding" in s,
    "admission_binding_gate":
        "binding_result = self.verify_decision_binding(decision_id, c)" in s,
    "nonce_consumption":
        "INSERT INTO consumed_nonces" in s,
    "production_adapter_status":
        "def production_adapter_status" in s,
}

for name, value in checks.items():
    print(f"{name}={'PRESENT' if value else 'MISSING'}")

# These require independent evidence; source-code presence is insufficient.
gates = {
    "ADVERSARIAL_ENVELOPE_TESTS": "NOT_ESTABLISHED",
    "TRUSTED_HUMAN_IDENTITY": "NOT_ESTABLISHED",
    "HARDWARE_BACKED_ATTESTATION": "NOT_ESTABLISHED",
    "PRODUCTION_ADAPTER": "NOT_CONNECTED",
    "PROVEN": "NOT_ESTABLISHED",
    "SEALED": "NO",
    "PRODUCTION_AUTHORIZED": "NO",
}

print()
for name, value in gates.items():
    print(f"{name}={value}")
PY

# 7. Source hashes for reproducibility.
{
    echo "===== SOURCE HASHES ====="
    sha256sum \
        implementation/swi_engine_v1_3.py \
        implementation/swi_engine_v1_2.py \
        implementation/modules/cek/drift_scorer.py \
        2>&1
} > "$OUT/source-hashes.txt"

# 8. Extract test report if produced.
ENGINE_REPORT="evidence/engine-v1.3/ENGINE-VERIFICATION.json"

if [ -f "$ENGINE_REPORT" ]; then
    cp "$ENGINE_REPORT" "$OUT/"
else
    WARN=$((WARN + 1))
    record "WARNING: ENGINE REPORT NOT FOUND"
fi

# 9. Final report.
{
    echo "# SWI Continuity Build Report"
    echo
    echo "- Build ID: $STAMP"
    echo "- Workspace: $ROOT"
    echo "- Passed checks: $PASS"
    echo "- Failed checks: $FAIL"
    echo "- Warnings: $WARN"
    echo
    echo "## Security gate status"
    echo
    cat "$OUT/security-gate-inventory.txt"
    echo
    echo "## Build results"
    echo
    echo "PASS=$PASS"
    echo "FAIL=$FAIL"
    echo "WARN=$WARN"
    echo
    echo "## Outstanding mandatory gates"
    echo
    echo "- Adversarial envelope tests: NOT ESTABLISHED"
    echo "- Trusted human identity: NOT ESTABLISHED"
    echo "- Hardware-backed attestation: NOT ESTABLISHED"
    echo "- Production adapter: NOT CONNECTED"
    echo "- PROVEN: NOT ESTABLISHED"
    echo "- SEALED: NO"
    echo "- PRODUCTION_AUTHORIZED: NO"
    echo
    echo "## Repair policy"
    echo
    echo "This build collects errors and identifies failed checks."
    echo "It does not rewrite security-sensitive source code automatically."
    echo "Repairs must be reviewed, applied, and retested."
    echo
    echo "## Execution boundary"
    echo
    echo "External execution: NOT PERFORMED"
    echo "Production authorization: NO"
    echo "Seal: NO"
    echo
    echo "## Artifacts"
    echo
    echo "- build.log"
    echo "- environment.txt"
    echo "- security-gate-inventory.txt"
    echo "- source-hashes.txt"
    echo "- ENGINE-VERIFICATION.json, if generated"
} > "$REPORT"

sha256sum "$REPORT" > "$OUT/FINAL-REPORT.sha256"

echo
echo "======================================"
echo "SWI CONTINUITY BUILD COMPLETE"
echo "======================================"
echo "PASS=$PASS"
echo "FAIL=$FAIL"
echo "WARN=$WARN"
echo "REPORT=$REPORT"
echo "LOG=$LOG"
echo "======================================"

if [ "$FAIL" -gt 0 ]; then
    exit 1
fi

exit 0
