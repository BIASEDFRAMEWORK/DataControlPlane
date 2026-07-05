#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON_BIN="${PYTHON:-python3}"

cd "${REPO_ROOT}"

section() {
  printf '\n'
  printf '========================================================================\n'
  printf '%s\n' "$1"
  printf '========================================================================\n'
}

pause() {
  if [[ "${NO_PAUSE:-}" == "1" ]]; then
    return
  fi
  printf '\nPress Enter to continue...'
  read -r _
}

apply_and_ask() {
  local stage="$1"
  "${PYTHON_BIN}" scripts/set_demo_stage.py "${stage}"
  printf '\n$ python3 -m app.cli ask\n\n'
  "${PYTHON_BIN}" -m app.cli ask
}

restore_baseline() {
  "${PYTHON_BIN}" scripts/set_demo_stage.py baseline >/dev/null
}

trap restore_baseline EXIT

section "Demo framing"
printf '%s\n' "Same prompt and decision service. First we change the contract; finally, we repair the data."
printf '%s\n' "The service is deterministic so the contract enforcement boundary stays visible."
pause

section "1. Baseline: no meaningful contract"
apply_and_ask baseline
pause

section "2. Define and govern"
apply_and_ask governance
pause

section "3. Validate and observe"
apply_and_ask validation
pause

section "4. Contextualize the approved use"
apply_and_ask context
pause

section "5. Prove what happened"
apply_and_ask proof
printf '\nEvidence preview:\n\n'
sed -n '1,220p' evidence/latest/decision-evidence.md
pause

section "6. Improve the data product and rerun"
apply_and_ask improved
printf '\nUpdated data fields:\n\n'
grep -E 'eligibility_updated_at|lineage_ref' data/people.json

section "Demo complete"
printf '%s\n' "Define. Govern. Validate. Contextualize. Observe. Prove. Improve."
printf '%s\n' "The tracked demo state will be reset to baseline when this script exits."
