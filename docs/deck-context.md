# Speaker Note Mapping

Source reviewed: `/Users/dustingaspard/Downloads/Revised Speaker Notes.pdf`

The project implements the demo sequence on PDF pages 9-12 and supports the
broader message from the complete notes.

| Speaker-note idea | Project behavior |
| --- | --- |
| Same prompt, dataset, and agent; different contract and answer | `python3 -m app.cli ask` stays constant while `config/data-contract.json` changes. |
| Baseline has raw access and gives an overconfident answer | Contract `0.0.0` returns an answer with outcome `UNCONTROLLED` and runs no checks. |
| Definitions and governance become executable | Contract `1.0.0` defines ownership, classification, and sources, then excludes restricted fields. |
| Quality becomes a runtime health signal | Contract `2.0.0` blocks stale eligibility data and a missing lineage reference. |
| Access is not the same as approved use | Contract `3.0.0` prohibits performance rating, salary, and demographic data for an eligibility decision. |
| Trust requires proof | Contract `4.0.0` creates Markdown and JSON evidence with hashes, checks, fields, and decision. |
| Improve and rerun | The improved stage refreshes the eligibility timestamp and adds lineage, changing `BLOCKED` to `ALLOWED`. |

The assistant is deterministic by design. It demonstrates the runtime control
plane that surrounds an AI-enabled decision without relying on a live model
call during the presentation.
