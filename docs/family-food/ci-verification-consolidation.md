# CI-OPT-1 — core regression consolidation

Status: implementation candidate; independent review and merge acceptance pending.
Base: `c54517568f6ed668fb2face51c1d676ef40d198d`. Owner requested CI optimization on 2026-12-11.
Supporting engineering work; no product milestone or scientific decision changes.

## Goal and scope

One owner for the duplicated full backend and launcher suites in Partial
nutrition profiles and Nutrient registry V2. Preserve their focused jobs,
all previous trigger paths, AI-disabled execution, full Git history, and
test coverage. Add a fail-closed regression gate and collect slow-test
durations to inform future balancing. No runtime, schema, data, API or UI
changes. No change to repository protections, approvals or release criteria.

## Baseline and changes

On #380 HEAD 0b696b2808686d9ba41014cfa0132484b2b1b5db, both old workflows
completed identical four-shard backend suites and launcher suites. Example
shard 0 wall times: 11m50s and 12m43s. Launcher example: 6m29s.
The PR's separate sequential retained-catalogue trust-boundary job is
an additional bottleneck; it remains a separate delivery until synchronized
with the accepted core regression workflow.

- Core regression owns eight sorted file shards and one launcher job per
  target, with pip caching, exact checkout SHA verification and full history.
- The old focused jobs and triggers are byte-identical up to removal of
  their duplicated broad jobs. Push coverage is preserved; overlapping push
  and PR events are not deduplicated in this delivery.
- PR trigger paths are the union of both old PR lists and the retained
  catalogue replay list, plus CI configuration, launcher and pytest inputs.
  Push paths include the previous registry push paths and CI inputs.
- On a PR, verify exact head and the integration tree. If trees are equal
  and base is an ancestor of head, the exact-head run covers the same file
  contents and accepted ancestry. Otherwise run both revisions independently.
- File partition uses the previous sorted modulo approach, now eight shards.
  Both default pytest filename patterns are included. Every shard logs its
  file membership and slow-test timings. Duration-based balancing is a
  follow-up, not a measured result yet.
- All specialized historical, data, rights, source replay, migration,
  MealPlan and Shopping workflows remain unchanged. The two latter
  manual-dispatch broad workflows are not consolidated in this PR.
- The new regression gate requires successful preflight, backend matrix,
  and launcher matrix. Skipped, cancelled or failed jobs do not pass it.

## Acceptance and risks

1. Review exact diff: no removed or changed focused command, source pin,
   test assertion, release gate, or trigger path.
2. On final PR HEAD, confirm eight nonempty backend shards per required
   target with disjoint membership and complete union, and full launcher.
   Reconcile test counts and known skips with the accepted baseline; inspect
   all jobs and durations. No coverage reduction is authorized.
3. Exercise equivalent-tree and divergent-tree target selection, including
   stale base. Review cancellation and failure aggregation.
4. Verify current branch protection and required check names against the
   actual new checks. The integration currently cannot read classic branch
   protection (403); do not merge until this is independently verified.
   Do not use skipped jobs or change protection to obtain a merge.
5. Obtain independent final review and measure critical path on a
   representative runtime PR, not only the CI-only candidate. Then adopt
   the central owner in #380; no reliance on a draft or unmerged workflow.

No claim of achieved 8–15 minute CI before measurement. Retain the ability
to revert this CI-only PR without changing any product behavior.
