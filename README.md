# Data Contract Control Plane Demo

This repository implements the live demo for Baton Rouge's Day of Data talk:
`AI Made Us Faster. Data Must Make Us Smarter.`

GitHub repository:
[BIASEDFRAMEWORK/DataControlPlane](https://github.com/BIASEDFRAMEWORK/DataControlPlane)

The demo asks the same eligibility question against the same assistant and
dataset while progressively strengthening the active data contract.

| Stage | Contract capability | Visible behavior |
| --- | --- | --- |
| Baseline | No meaningful contract | The assistant gives a confident but uncontrolled answer. |
| Define + Govern | Definitions, ownership, classification, authoritative source | Restricted fields are excluded and the answer names its governing contract. |
| Validate + Observe | Completeness, freshness, source, and lineage checks | The stale record is blocked before the assistant makes a decision. |
| Contextualize | Purpose- and role-specific approved use | A performance rating that exists in the dataset is excluded from eligibility decisions. |
| Prove | JSON and Markdown evidence | The run records the contract, checks, used fields, excluded fields, and decision. |
| Improve | Fresh data and a lineage reference | The same prompt is allowed after the data product is repaired. |

The assistant is deterministic and uses only the Python standard library. That
keeps the stage demo independent of network access, API keys, model changes,
and model latency. The "AI behavior" being demonstrated is the controlled
decision boundary around an assistant, not model training.

## Quick Start

Requires Python 3.11 or newer.

```bash
python3 scripts/set_demo_stage.py baseline
python3 -m app.cli ask
python3 scripts/set_demo_stage.py validation
python3 -m app.cli ask
```

Run the complete rehearsed flow:

```bash
bash scripts/run_full_demo.sh
```

Run it without presenter pauses:

```bash
NO_PAUSE=1 bash scripts/run_full_demo.sh
```

Run the tests and contract validation:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate_contract.py contracts/*.json
```

## Presenter Files

- [Demo commands](docs/demo-commands.txt)
- [Presenter talk track](docs/presenter-talk-track.md)
- [Detailed demo script](docs/demo-script.md)
- [Speaker-note mapping](docs/deck-context.md)

## Project Layout

```text
app/                    Contract-aware assistant and evidence generation
config/data-contract.json
                        Active contract changed during the demo
contracts/              Versioned contract stages
data/people.json        Active dataset used by the assistant
demo/stages/            Stable baseline dataset used to reset the demo
docs/                   Presenter commands, script, and architecture notes
scripts/                Stage control, validation, and full rehearsal
tests/                  Behavioral tests for each contract stage
```
