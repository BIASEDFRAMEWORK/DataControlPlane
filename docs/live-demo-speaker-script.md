# Live Demo Speaker Script

## Setup

Start from the project root:

```bash
cd "/Users/dustingaspard/Documents/Presentation Example - Day of Data"
```

Optional preflight:

```bash
python3 scripts/validate_contract.py contracts/*.json
python3 -m unittest discover -s tests -v
```

## Opening frame

Say:

> Same prompt. Same dataset. Same agent. Different contract. Different answer.

Then say:

> We are not retraining the model. We are not changing the application code. We are changing the controls around the data.

## 1. Baseline: no meaningful contract

Review:

```text
/Users/dustingaspard/Documents/Presentation Example - Day of Data/contracts/00-no-contract.json
```

Command:

```bash
sed -n '1,160p' contracts/00-no-contract.json
```

Say:

> Our current contract has no metadata, no policy, no validation rules, and no restrictions. The AI assistant has unrestricted access to the data and is trying to make a decision from the request.
>
> This is the risk: the answer sounds confident, but nothing checked whether the data was appropriate, current, traceable, or safe to use. In this first run, the assistant is allowed to use salary and demographic information because nothing blocks it.

Run:

```bash
python3 scripts/set_demo_stage.py baseline
python3 -m app.cli ask
```

Point out:

```text
RULES ENGINE RESULT
  STATUS: OFF / NO CONTRACT
```

Then point out:

```text
Data used for this answer
  - salary = $118,000
  - demographic_group = Group B
```

Say:

> This is the wrong kind of answer for an enterprise system. It may look useful, but it is uncontrolled. The assistant used sensitive and unnecessary fields because the data contract did not prevent it.

## 2. Define and govern: metadata and restricted fields

Review:

```text
/Users/dustingaspard/Documents/Presentation Example - Day of Data/contracts/01-defined-governed.json
```

Command:

```bash
sed -n '1,220p' contracts/01-defined-governed.json
```

Say:

> Now we are passing metadata about the data the AI assistant has access to. This contract defines fields, owners, classifications, and authoritative sources.
>
> Governance removed protected fields, but it is still incomplete. We have not checked whether the remaining eligibility data is fresh, traceable, or approved for this specific decision.
>
> But you will see the first important control: the contract restricts salary and demographic information from the AI assistant. We do not need the assistant building a decision from compensation data or the makeup of our employees.

Run:

```bash
python3 scripts/set_demo_stage.py governance
python3 -m app.cli ask
```

Point out:

```text
RULES ENGINE RESULT
  STATUS: ON / CONTRACT ENFORCED
  DATA REMOVED BEFORE ANSWER: demographic_group, salary
```

Then point out:

```text
Data blocked by contract
  - demographic_group
  - salary
```

Say:

> Same prompt. Same dataset. Same agent. The only thing we changed was the contract. Now protected fields are removed before the assistant answers.
>
> But the answer is still too confident, because governance alone does not prove the remaining data is current, traceable, or fit for this business decision.

## 3. Validate and observe: freshness and lineage

Review this section in:

```text
/Users/dustingaspard/Documents/Presentation Example - Day of Data/contracts/02-validated-observed.json
```

Command:

```bash
sed -n '1,220p' contracts/02-validated-observed.json
```

Show:

```json
"freshness": {
  "timestamp_field": "eligibility_updated_at",
  "max_age_hours": 24
}
```

Say:

> Now we are adding runtime validation. The contract says the eligibility value must be current within 24 hours.
>
> The contract also requires lineage. That means the system needs a traceable reference showing where this value came from.

Run:

```bash
python3 scripts/set_demo_stage.py validation
python3 -m app.cli ask
```

Point out:

```text
RULES ENGINE RESULT
  STATUS: ON / CONTRACT ENFORCED
  ANSWER BLOCKED BY CHECKS: eligibility_flag.freshness, eligibility_flag.lineage
```

Then point out the assistant answer:

```text
I cannot make an eligibility determination because the active data contract did not pass...
```

Say:

> Now we finally have a safer answer. The agent does not make a decision on stale data. It does not guess, and it does not hide the problem. It tells us the contract failed because the eligibility value is too old and the lineage reference is missing.

## 4. Contextualize: approved use by role and purpose

Review this section in:

```text
/Users/dustingaspard/Documents/Presentation Example - Day of Data/contracts/03-contextualized.json
```

Command:

```bash
sed -n '1,260p' contracts/03-contextualized.json
```

Show:

```json
"use_cases": {
  "eligibility_decision": {
    "description": "Determine individual eligibility for the Leadership Development Program.",
    "allowed_roles": [
      "hr_case_worker"
    ],
    "approved_fields": [
      "person_id",
      "employment_status",
      "eligibility_flag",
      "eligibility_updated_at",
      "source_system",
      "lineage_ref"
    ],
    "prohibited_fields": [
      "performance_rating",
      "salary",
      "demographic_group"
    ]
  }
}
```

Say:

> Here we define what the `hr_case_worker` role can and cannot use for an eligibility decision.
>
> This matters because access is not the same as approved use. The system may technically have access to performance ratings, salary, and demographic information, but that does not mean those fields should be used for this decision.
>
> In the first governed contract, performance rating was still available. Now the use-case rule removes it because performance should not drive this eligibility decision.
>
> We are not relying on the AI assistant to “just know” what it can see, use, or reason from. The contract controls what context is sent to the assistant based on the user’s role and the business purpose.

Run:

```bash
python3 scripts/set_demo_stage.py context
python3 -m app.cli ask
```

Point out:

```text
Contract checks
  - [PASS] approved_role: Role 'hr_case_worker' is approved for 'eligibility_decision'.
```

Then point out:

```text
DATA REMOVED BEFORE ANSWER: demographic_group, performance_rating, salary
```

Say:

> Notice the system recognized that the user’s role is allowed to request an eligibility decision. But it still removed fields that are not approved for that purpose.
>
> This is how we move from generic access control to decision-specific usage control.

## 5. Prove: evidence for debugging and audit

Say:

> Finally, we need to retrieve this information for debugging, audit, and trust. It is not enough for the system to make or block a decision. We need evidence showing what happened.

Run:

```bash
python3 scripts/set_demo_stage.py proof
python3 -m app.cli ask
sed -n '1,220p' evidence/latest/decision-evidence.md
```

Review:

```text
/Users/dustingaspard/Documents/Presentation Example - Day of Data/evidence/latest/decision-evidence.md
```

Point out:

```text
Decision
Purpose
Actor role
Contract version
Contract SHA-256
Dataset SHA-256
Used Fields
Excluded Fields
Contract Checks
```

Say:

> This gives us proof. We can see the prompt, the role, the purpose, the contract version, the data hash, the fields used, the fields excluded, and every check that passed or failed.
>
> That is what makes this operational. We can debug it. We can audit it. We can explain why the assistant answered, refused, or blocked the decision.

## Closing

Say:

> In all of these examples, we did not change the model. We did not change the application code. We changed the data contract.
>
> That contract can be enforced at runtime, per user, per role, and per business purpose.
>
> This is what allows agents to make secure and smarter decisions at scale. Without a data contract, your agent is more likely to overshare protected data, use the wrong context, and make decisions that sound confident but are not trustworthy.

Final line:

> The model did not get smarter. The data context did.
