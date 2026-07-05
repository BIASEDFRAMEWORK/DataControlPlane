# Detailed Demo Script

## Setup

From the repository root:

```bash
python3 scripts/set_demo_stage.py baseline
python3 -m unittest discover -s tests -v
```

Keep one terminal open at the repository root. Optionally keep
`config/data-contract.json`, `data/people.json`, and `evidence/latest` open in
an editor.

The command used for every question is:

```bash
python3 -m app.cli ask
```

## 1. Baseline: No Contract

Apply the baseline and ask the question.

Expected proof:

- Contract version is `0.0.0`.
- Outcome is `UNCONTROLLED`.
- The answer is confidently "Yes."
- The decision service uses `performance_rating`.
- The only check says no contract rules ran.

Presenter point: reading a table is not the same as understanding the rules
around the table.

## 2. Define and Govern

Apply `governance`, show the contract diff, and ask again.

Expected proof:

- Contract version is `1.0.0`.
- Salary and demographic group are excluded because their classification is
  restricted.
- Definitions, ownership, classifications, and authoritative sources are now
  executable metadata.
- The decision service still answers because freshness and purpose rules have
  not yet been added.

Presenter point: the decision service was not rebuilt; the executable contract
changed the context it was allowed to use.

## 3. Validate and Observe

Apply `validation`, show the new validation section, and ask again.

Expected proof:

- Contract version is `2.0.0`.
- Required and authoritative-source checks pass.
- The 24-hour freshness check fails.
- The lineage check fails.
- Outcome changes to `BLOCKED`.

Presenter point: data quality is a runtime health signal, not an issue found
after a user complains.

## 4. Contextualize

Apply `context`, show the `use_cases` section, and ask again.

Expected proof:

- Contract version is `3.0.0`.
- The role is approved for `eligibility_decision`.
- `performance_rating` is explicitly prohibited for this purpose.
- The answer remains blocked because the data is still stale and missing
  lineage.

Presenter point: access control says whether data can be seen; usage control
says whether it is approved for this action.

## 5. Prove

Apply `proof` and ask again.

Expected proof:

- Contract version is `4.0.0`.
- The blocked decision writes `decision-evidence.json` and
  `decision-evidence.md`.
- Evidence contains the prompt, purpose, role, contract version, contract and
  dataset hashes, used and excluded fields, checks, and decision.

Presenter point: trust includes being able to prove why an answer was allowed,
limited, or blocked.

## 6. Improve and Rerun

Apply `improved` and ask the same question again.

Expected proof:

- The active contract remains version `4.0.0`.
- `eligibility_updated_at` is refreshed.
- `lineage_ref` is populated.
- All validation checks pass.
- Outcome changes from `BLOCKED` to `ALLOWED`.
- Performance rating remains excluded even though the record is now healthy.

Presenter point: the data product improved, the exact same request was rerun,
and the control produced new evidence.

## Backup Flow

If you need to run the entire demonstration locally with guided pauses:

```bash
bash scripts/run_full_demo.sh
```

If time is short:

```bash
NO_PAUSE=1 bash scripts/run_full_demo.sh
```
