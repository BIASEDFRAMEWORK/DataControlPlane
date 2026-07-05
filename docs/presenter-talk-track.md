# Presenter Talk Track

## Opening

Say:

> "Same prompt and decision service. First we change the contract; finally, we
> repair the data."

> "The service is deterministic by design. That isolates the control boundary
> and lets us prove what changed."

## Baseline

Say:

> "The decision service can read the fields, but it does not know which source is
> authoritative, which data is stale, which fields are sensitive, or which
> fields are approved for this decision."

After the answer:

> "The confidence is the problem. The system answered, but it proved nothing."

## Define and Govern

Say:

> "Now the contract defines the fields, assigns ownership, identifies
> authoritative sources, and classifies restricted data."

After the answer:

> "We changed the contract around the data, and the system behavior changed.
> This is data governance becoming executable."

## Validate and Observe

Say:

> "Now quality becomes a runtime health signal. The official field must be
> current within 24 hours and carry a lineage reference."

After the blocked answer:

> "The decision service did not confidently act on stale, untraceable context. It
> explained the limitation before the decision reached a user."

## Contextualize

Say:

> "The person has a performance rating, and the system can technically read
> it. But the contract says that field is not approved for an individual
> eligibility decision."

> "AI systems need usage control, not only access control."

## Prove

Say:

> "The evidence shows the prompt, purpose, role, contract version, data and
> contract hashes, fields used, fields excluded, every check, and the final
> decision."

> "This is lineage, quality, governance, and auditability becoming part of
> delivery instead of after-the-fact documentation."

## Improve

Say:

> "We fix the data product by refreshing the official determination and adding
> the missing lineage reference. Then we rerun the exact same question."

After the allowed answer:

> "The decision service did not change. The data context became trustworthy.
> Define. Govern.
> Validate. Contextualize. Observe. Prove. Improve."
