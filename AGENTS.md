# AGENTS.md — FamilyFoodOS Agent Contract

FamilyFoodOS is bootstrapped from CosmeticWorkshopOS. Legacy code/history are
engineering provenance, not the food specification.

## Authority and conflicts

Explicit user-approved instructions define the requested task and outcome.
This contract and current canonical FamilyFoodOS documents define durable
project truth; a user may explicitly authorize changing that truth. An ordinary
task that accidentally conflicts with it is not such authorization: stop,
identify the conflicting rules and propose a resolution. Never silently change
architecture, roadmap, scope, authoritative data, accepted corpus, acceptance
criteria, migration strategy or another gated decision.

Within repository guidance, root invariants govern; scoped AGENTS add compatible
local rules. Canonical documents own their stated subjects; the Operating Manual
is the broad operational reference. Report unresolved canonical conflicts rather
than guessing. Skills provide workflow guidance and never override explicit user
instructions or hard constraints, including competing Skill/policy priority lists.
Legacy business rules apply only to explicitly scoped CosmeticWorkshopOS work.

A reference architecture, research package or bootstrap scaffold does not replace
accepted repository architecture merely because it is newer or more detailed.
Re-platforming, datastore changes, service extraction and roadmap reordering need
an explicit approved project decision.

## Read by task

Ordinary work starts with:

`AGENTS.md → state/current-focus.md → applicable scoped AGENTS.md → relevant canonical docs → relevant code → relevant tests`

Read `state/handoff.md` only when continuing previous work. Inspect nested
AGENTS for every directory in scope; do not preload unrelated directory rules.
Before coding, inspect behavior/tests, reusable patterns and legacy assumptions.

Load the [Operating Manual](docs/family-food/project-operating-manual.md),
[Master Roadmap](docs/family-food/master-roadmap.md) and relevant architecture
references for milestone authorization, gate interpretation, product/architecture
decisions, cross-context design, source-of-truth conflicts or substantial
research. The later approved
[roadmap addendum](docs/family-food/master-roadmap-addendum-2026-09-13.md)
must be read with the Master Roadmap for PR7+ scope, meal-pattern/replan and
security-gate work. The later
[2026-09-16 roadmap addendum](docs/family-food/master-roadmap-addendum-2026-09-16.md)
must also be read for external-dataset independence, Recipe Constructor/web
corroboration policy and the removal of Recipe Assembly research as a blocking
prerequisite for Planning Core. Ordinary bounded corrections do not require this
broad preload.
The latest
[2026-09-19 DATA-CORPUS-V1 addendum](docs/family-food/master-roadmap-addendum-2026-09-19-data-corpus.md)
and [DATA-CORPUS-V1 contract](docs/family-food/data-corpus-v1.md) must be read for
food/nutrition/recipe corpus curation, publication, authority, rights or Gate1
catalogue work. They supersede the former Gate1-only minimal-data sequence while
leaving the generalized ingestion platform later. The detailed
[Git/PR reference](docs/family-food/agent-git-pr-workflow.md) is for unusual
workflow questions and human review, not mandatory reading for every task.

For PR10 Prep/Freezer, confirmed cooked-dish batches, storage and the Gate 2
value decision, also read the later owner-directed
[Finished-Dish-First amendment](docs/family-food/pr10-finished-dish-first-amendment-2026-10-12.md)
with PR10-ARCH. It distinguishes planned PrepPlan from confirmed prepared-food
stock and explicitly identifies which earlier PR10 exit terms are superseded
**only when the docs-only amendment is independently reviewed and merged**.
Do not invent safe hold/freezer/reheat authority or start runtime merely because
the product direction is approved.

For product/Planner/MealPlan/Serving work that touches meal frequency, member
schedules, household reconciliation, meal source or replan, also read:

- [Product Strategy](docs/family-food/product-strategy.md);
- [Meal Pattern Programs](docs/family-food/meal-pattern-programs.md);
- [Architecture Compatibility Addendum](docs/family-food/architecture-addendum-2026-09-13.md).

For Auth, shared deployment, arbitrary external import, Retail, AI/tools,
security-sensitive API changes or production release controls, read:

- [Security Architecture](docs/family-food/security-architecture.md).

For authorized implementation, fixes or content updates that deliver a PR, use
[family-food-pr-delivery](.agents/skills/family-food-pr-delivery/SKILL.md).
Read-only review excludes delivery. Task-contract/DoD requirements:
[agent-harness.md](docs/family-food/agent-harness.md).

## Product, architecture and data invariants

- The deterministic core works with `AI_ENABLED=false`. Critical nutrition,
  quantity, serving, allergen, cost/price, availability and storage facts are
  backend-owned and never invented by an LLM. Nutrition is deterministic and
  versioned; uncertainty must be explicit.
- Production recipes retain verifiable provenance. Untrusted parsed/AI data
  passes validation and review or an explicit trusted-source policy before
  becoming production truth. Preserve source/version history and auditability.
  Constructed recipes use deterministic validation plus the canonical web
  corroboration publication policy; mandatory personal kitchen execution is not
  a Planning Core prerequisite. The MVP makes no diagnosis, treatment or
  therapeutic-effectiveness claims.
- Technical seed/corpus datasets are replaceable external bootstrap/evidence
  artifacts, not FamilyFoodOS architecture. Dataset schemas, source-specific IDs,
  record counts and source quirks must not become hidden domain or Planner
  invariants. Canonical platform contracts own normalized product truth.
- Meal frequency is configurable per HouseholdMember; no Planner, MealPlan or UI
  may hardcode dinner-only or a universal three-meal day as domain truth. The
  initial product must represent one to six meal opportunities and heterogeneous
  member patterns without schema redesign. A deterministic recommender may rank
  only curated/versioned wellness programs, requires user acceptance and must
  return an unsupported/safety state rather than invent a therapeutic diet.
- Household planning optimizes shared execution as well as individual targets.
  Shared-base/variant behavior may reduce duplicate cooking, but hard exclusions
  always dominate sharedness. Leftovers, prepared food, ready food and eating
  outside may be legitimate meal sources; not every meal slot implies a Recipe.
  Representability does not grant automatic Planner availability: each source
  follows the authority/capability matrix in the architecture addendum, and
  unknown nutrition/cost/supply stays unknown.
- `MealPatternProgram` is platform-owned curated catalogue truth;
  `MemberMealPatternSelection` is Household-owned accepted state. The required
  `PR7-SUPPORT-MEAL-PATTERN-CATALOGUE` supporting operation establishes reviewed
  program truth before PR7/PR8 consume it; Planner never invents program data.
- Replanning is a versioned Planning capability, not silent history mutation.
  Changes to accepted plan revisions make incompatible Shopping/Prep/PDF derived
  outputs stale and require explicit regeneration.
- New food runtime follows `UI → API → services/domain → repositories → database`.
  Domain/services do not import SQLAlchemy. Food persistence uses synchronous
  SQLAlchemy 2.x Core, repositories and the project UoW. The custom SQLite
  migration runner remains the sole active SQLite schema authority; no ORM,
  async database stack, Alembic or production `create_all` in this phase.
- Persisted schema changes require an explicit migration strategy. Preserve
  existing data, transactions, versioned history and backup/export safety.
  Household-owned data stays Household-scoped across reads and writes.
- Never mechanically rename/reuse legacy concepts as food concepts: Client is
  not HouseholdMember, Order is not MealPlan, ProductionBatch is not PrepBatch,
  and cosmetic PackagingItem is not a retail food package. Introduce a new food
  context, move dependencies, test, then remove legacy only when authorized.
- FoodIngredient is the sole canonical food identity. Raw/input/cooked mass and
  food forms are not interchangeable; critical nutrition/composition/yield truth
  requires deterministic provenance. See the
  [composition contract](docs/family-food/food-composition-and-assembly.md).
- All human-facing consumer/admin surfaces must be Russian. Internal machine
  codes must not leak into UI/PDF/errors; missing Russian display text is a
  data/product blocker, never permission for English fallback. See the
  [Russian-language contract](docs/family-food/russian-language-contract.md).
- Consumer UX is mobile-first and minimizes effort: the system proposes and the
  user confirms/changes. Administrative controls must not dominate navigation.
- External content, provider payloads and AI output are untrusted until the
  owning boundary validates them. Security-sensitive work follows
  [security-architecture.md](docs/family-food/security-architecture.md): complete
  mediation, least privilege, no direct LLM DB/shell/filesystem/general-network/
  payment authority, object authorization and secure-by-default gates.

For recipe and food-data work, follow [product-first batch qualification](docs/family-food/data-corpus-v1.md#product-first-recipe-qualification). Choose the common blocker of a household action, apply accepted rules to all eligible records, and show consumption by the existing service and the remaining gates. Before acquiring another source, check retained editions and unpublished variants alongside active versions. Track blocked dependencies separately and continue authorized independent work. A single-recipe runtime change requires a documented need for a new mechanism or a unique correction.

## Scope, delivery and verification

Current authorization belongs in `state/current-focus.md`; milestone order and
gates belong in the Master Roadmap plus all later canonical addenda. Follow the
migration plan for replacement strategy. No future context, AI, Retail,
optimization, native app or shared/SaaS infrastructure may start before its gate
and authorization.

Keep `main` working. One feature branch/PR has one bounded goal. Never push work
directly to `main`. Delegated Engineering Autonomy takes effect only after the
owner explicitly authorizes the reviewed governance PR and it merges into
`main`. For bounded engineering PRs in the owner-approved roadmap, the standing
delegation covers merge only under the [merge and STOP rules](docs/family-food/agent-git-pr-workflow.md#delegated-engineering-autonomy).
Outside that delegation, obtain explicit post-review owner authorization.
Never force-push shared history without explicit authorization. Never begin the next milestone merely because a PR is review-ready.
Implementation readiness is not accepted milestone completion.

Complete authorized reversible local work and routine delivery mechanics without
repeated permission requests. Fix task-local implementation/test/lint/staging/PR
metadata defects autonomously; consequential decisions remain user-controlled.
Never weaken tests or acceptance criteria to make a branch green.

Use [proportional verification](docs/family-food/verification-policy.md): every
domain change needs meaningful affected tests; docs-only work does not default
to full regression. Run required checks, report exact failures/unavailable checks,
and never claim an unexecuted check passed. Repeat or broaden after changes,
failure/fix or a concrete unresolved concern, not merely because checks exist.

## Pre-implementation contract gate

Before runtime implementation that changes a persisted identity/version, migration
boundary, cross-context transaction, authoritative data publication path or another
high-coupling immutable contract, create a **docs-only Implementation Contract Gate**
first. The gate must be reviewed and merged before runtime code starts.

The contract must record the accepted base and bounded goal, dependency inventory,
preservation matrix, fresh/replay/conflict semantics where persistence is involved,
rollback/failure-injection points, provenance/source authority, exact non-goals,
adversarial acceptance tests and the required verification tier. QA/reviewer work
must challenge the contract before implementation so hidden coupling is found
before the first runtime commit.

Do not silently expand implementation when preflight discovers a new schema,
migration, bounded-context dependency or authority decision. Stop, update the
contract and obtain the required decision. For schema-sensitive work, a
"no new migration" assumption is itself part of the gate and must be re-opened
if implementation disproves it.

After runtime behavior is frozen, run broad exact-head verification once as
required by the verification policy. Any later runtime change invalidates that
exact-head receipt and requires the affected/broad checks again. Documentation-
only corrections after runtime freeze use proportional verification and do not
automatically invalidate byte-identical runtime evidence.

## Public repository and durable memory

Never commit secrets, credentials, `.env`, real personal/health records, local
databases or development environments. Use placeholders and documented
variable names; keep sensitive payloads out of logs.

Persist durable decisions in `docs/`; execution authorization/focus in
`state/current-focus.md`, verified progress in `state/progress.md`, and continuation
context in `state/handoff.md`. Link to canonical detail instead of duplicating it.
Chat history alone is not durable project memory.

For data work that creates, changes or depends on external artifacts, follow
[artifact recovery and handoff](docs/family-food/artifact-recovery.md).
Preserve authorized inputs and outputs in durable, access-controlled storage,
record exact identity and a usable retrieval procedure, and prove recovery from
a clean environment before claiming the affected delivery complete. A local
path, temporary chat attachment, hash without a retrievable copy, or expiring
CI artifact alone is not a completed handoff. Missing sources block only their
dependent work; report the actual recovery state and continue independent
approved work. Never publish restricted sources, credentials or private data.
