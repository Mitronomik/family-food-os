# FamilyFoodOS — Agent Git / Pull Request Reference

**Status:** canonical human/reference specification for bounded repository PRs.
**Use:** unusual workflow questions, blocker handling and human review. This is
not mandatory reading for every repository task.

## Navigation and ownership

[Root AGENTS](../../AGENTS.md) owns persistent authority, Git and scope boundaries.
[family-food-pr-delivery](../../.agents/skills/family-food-pr-delivery/SKILL.md)
provides the normal executable workflow. The
[verification policy](verification-policy.md) selects sufficient checks;
[agent harness](agent-harness.md) defines routing and the task/DoD contract.
This reference supplies details as needed rather than a second execution script.

## Branch, publication and review semantics

A feature branch normally starts from current accepted `main`; an explicit task
may specify a different base. Record its exact SHA. One PR has one bounded goal.
Preserve unrelated worktree changes and user commits. A push does not create a
PR: explicitly create/update the PR into `main` unless another target is approved.

Routine authorized implementation, correction, commit/push and PR metadata work
is self-service. The user need not drive ordinary Git mechanics. Follow root
boundaries for the target branch, accepted scope and shared history. The delivery
Skill routes the merge decision to the rules below.

Use the same feature branch/PR for requested task-local corrections. Ordinary
correction commits are acceptable; there is no requirement to rewrite pushed
history into one commit. Create a new PR only if the current one cannot safely
continue or a separately authorized scope requires it.

## Delegated Engineering Autonomy

**Activation.** The owner must explicitly authorize the governance PR's merge
after independent final review of its exact HEAD under the previous procedure.
The delegation takes effect on its verified merge into `main`. Changes to the
delegation itself always require explicit post-review owner authorization.

**Scope.** The owner's standing instruction of 2026-12-01 covers one bounded
engineering step at a time on the approved [#320 roadmap](master-roadmap-addendum-2026-11-30-core-recovery.md).
For this delegation, the owner selected the following order:

1. Composition Admission Contract → its bounded implementation → internal Shopping
   V2 integration → Weekly Quality Baseline.
2. Remaining PR10-A2/D3 → PR10-B → PR10-C → PR10-PDF → technical Gate 2.
3. Consumer PR11–PR15 on frontend-next → Gate 3 → Product Release Readiness
   (SAFE_BATCH_READY, PORTION_RELEASE_READY, supported members and Data Readiness).
4. SHARED-1 → SHARED-2 → SHARED-3 → Gate 4 → beta preparation. Report BETA_READY
   only with the required evidence. Operating the actual beta and declaring its
   completion require separate authorization and evidence of actual use.

Evidence Registry expansion, full catalogue automation, Retail, optional AI and
commercial work are outside this delegation. Preserve any owner decision point
in the roadmap, including disposition of a blocked integration or baseline.

Record the step, authorization, accepted base, acceptance criteria and applicable
contract in current focus or its linked issue before work. Apply any narrower
owner instruction or later revocation. A roadmap listing alone grants no authority.
For the [Implementation Contract Gate](../../AGENTS.md#pre-implementation-contract-gate),
deliver a separate docs-only contract, independently reviewed and merged before
runtime begins. A contract applying decisions already within scope can itself
use this procedure. A proposed change to a reserved decision goes to the owner.

**Merge decision.** Record evidence on the PR for each condition:

1. Verify the approved task, concrete contract, complete diff against the accepted
   base and evidence for every acceptance criterion. Runtime requires the applicable
   accepted contract on the target branch.
2. Before opening the PR, give an independent reviewer the base, HEAD, diff,
   contract, local results and criteria. After successful CI, obtain fresh
   independent final review of the entire current diff and artifacts. Record
   reviewer, reviewed revisions, findings and dispositions. An agent in a separate
   context can review engineering work. Required human, expert and GitHub approvals
   must come from the designated authorities.
3. Re-read the live base, HEAD, required jobs, reviews and mergeability. All
   applicable task and repository checks must have succeeded for the candidate,
   all required approvals must be valid and all blocking findings resolved.
   Missing, pending, skipped, cancelled or failed required checks block merge.
   On a new HEAD, reverify and obtain final review for that HEAD. On a changed base,
   reassess the integration diff and refresh affected checks and review before merge.
4. With a compatible target, no conflicts and repository rules satisfied, merge
   through GitHub using the accepted strategy and expected head SHA where supported.
   Queue or auto-merge is eligible only when configured and all conditions continue
   to hold for the version merged. Never bypass protections, forge approval,
   push directly to main, or change rulesets, checks or approval requirements
   to enable merge.
5. Verify merged PR, merge SHA, expected contents on live main and applicable
   post-merge checks. Record evidence and blockers in the issue/PR and branch-local
   state. On regression, hold the next step for a bounded fix-forward or authorized
   revert. Advance only after the owning gate is satisfied and the next step is
   covered by the standing instruction. A merge alone cannot close a milestone.

**STOP.** Hold the dependent step and record the gate, evidence, attempts, smallest
unblock and specific decision or input needed when any of these applies:

- A change to approved architecture, roadmap, acceptance criteria, an unplanned
  migration or new data authority requires a separate decision.
- A qualified medical, nutrition, food-safety, legal/rights or other subject
  decision, verified source or recipe publication permission is missing.
- Required evidence, independent review, approval, tool, authorized access or
  execution environment is unavailable after in-scope recovery.
- Work would weaken security/privacy, expose secrets or use private data outside
  its approved boundary.
- Spending, public deployment, personal data processing or enrolling real families
  requires its own authorization and all applicable release gates. Preserve
  SAFE_BATCH_READY, PORTION_RELEASE_READY, Data Readiness, Gates 2–4 and actual
  beta evidence. An engineering review cannot supply a qualified safety decision.

Continue only independently authorized work consistent with the approved sequence.
Record correctable failures on the existing PR, fix them and reverify.

## Local defects versus decisions

Implementation/test/lint/format defects, missing tests, authorized migration
registration, transaction cleanup, staging mistakes and PR metadata may be fixed
autonomously inside the task. Reverify the affected surface under the policy.

Stop if the proposed remedy changes an accepted architecture/ADR, milestone order,
scope, migration authority, authoritative data/approved corpus, rights/licensing,
medical boundary or acceptance criterion without explicit authorization. Do not
invent facts, bypass tests or resolve canonical conflicts by guessing. A future
Retail, AI, Auth, PostgreSQL or consumer milestone is not an implementation fix.

For a consequential blocker report:

- FACT: observed behavior and applicable contract/evidence;
- ASSUMPTION, if any;
- BLOCKER: why the authorized outcome cannot be completed as specified;
- OPTIONS and RECOMMENDED DECISION, with consequences.

Complete unaffected authorized work first. Prepare a concrete reviewable result
before asking for the final consequential approval. Do not implement an option
that requires a new project decision before that decision is authorized.

## Staging and verification detail

Before commit, inspect the staged diff and at minimum:

```text
git status --short
git diff --check
git diff --cached --check
git diff --cached --stat
```

Use explicit paths or a fully reviewed staged diff. Exclude local databases,
`.env`, credentials, private personal/health records, environments, editor junk,
unrelated user edits and generated artifacts outside the task. Check staged
content, not only filenames. Equivalent API tooling is acceptable.

The task and verification policy determine focused tests, integration, migration,
UoW failure paths, data/import idempotency, frontend type/build/smoke or broader
backend/launcher gates. Report exact environment restrictions and authorized
alternatives; never turn unavailable evidence into a pass.

## Human PR contract

Lead with the concrete problem and resulting behavior. Include, as applicable:

- Goal, Scope and Non-goals;
- architecture constraints/impact;
- data model, migrations, backend, API and frontend impact;
- executed checks and exact results, or reused evidence with its revision;
- acceptance criteria and whether each is satisfied;
- risks/limitations and follow-up;
- final review status.

Use N/A for required fields that do not apply. Scale explanation to the change
and respect an existing PR template. Preserve actual newlines when submitting
bodies; when using `gh`, prefer a file supplied through `--body-file` for multiline
text. Correct task-local title/body omissions without requesting fresh approval.

## State and completion

`IN PROGRESS`, `READY FOR REVIEW` and `COMPLETE` describe different states.
Implementation agents may record readiness after required evidence is complete;
commit/push/PR creation alone cannot mark a milestone COMPLETE. Completion
requires accepted review/merge evidence under that milestone's contract.

A supporting governance/curation PR does not acquire a product milestone number
or advance the next product milestone. Update only relevant execution state and
link to durable decisions. Readiness never authorizes future scope.

The final report includes base branch/SHA, feature branch/head SHA, PR URL/number,
changed scope/outcome, exact verification results, migration/data/seed evidence
where relevant, risks/limitations, current state and confirmation that forbidden
future scope did not start. For a review-only handoff, report
`READY FOR <TASK> FINAL REVIEW`. For delegated delivery, report the verified
post-merge outcome or the specific blocking condition.
