## 30 декабря 2026 · PC2 · Скорость Preview

После слияния [#431](https://github.com/Mitronomik/family-food-os/pull/431) в `29ba5c33` ветка `codex/pc2-preview-performance` уменьшает повторную обработку подтверждений и объём передачи с gzip. Контрольные значения и полные ответы после декодирования сравниваются с предыдущей версией. [Регрессии](../backend/app/tests/test_family_pc2_review.py) и [передача работы](handoff.md). Без новых полномочий, миграций и изменений решателя.

## 30 декабря 2026 · PC2-B · Правка автоматического меню

[#430](https://github.com/Mitronomik/family-food-os/pull/430) слит в `67069e03`. Обе проверки на main успешны. В `codex/pc2-b-components` добавлены точечные правки по полным серверным предложениям, явные получатели перед подтверждением и отложенное построение списка сочетаний. В [проверке Chromium](../scripts/family_week_browser.py) затронуты мобильный режим 3/2 и десктоп 2/2 с пересчётом КБЖУ и покупок. Расчёт, допуски и хранение не менялись. [Передача работы](handoff.md).

## 30 декабря 2026 · #430 · Manual recipients and early settlement

Reproduced both directions in Chromium on parent `2ba6703f`. A quarter batch for A alone became two portions, moving B’s lunch from 291 to 452 kcal and demand from one to two tubers. The reverse change assigned B another quarter batch. UI conversions now retain zero assignments. Local Chromium and SQLite verified event, day and week nutrients including unknown values, exact Shopping, explicit reassignment and removal. A separate early close changed two of 65 lots and applied the new 14-event schedule after rollover. No change to solver, data, API or persistence. [PR #430](https://github.com/Mitronomik/family-food-os/pull/430) tracks final CI.

## 30 декабря 2026 · #430 · Nutrition after rotation

[Additional profiles and bounded retry](../docs/family-food/pc2-household-work.md#additional-profile-checks-and-v6). Starting from `51121042`, the 85/55 mixed regression exposed a 1211.536 kcal gap. V6 reopened compact choices and reduced it to 225.926, preserving the original 80/60 weeks. Six SQLite scenarios now have seven primary day combinations each and lower combined energy gaps, peaks, bread, juice and kitchen batches than v4. Full weeks have zero comparable macro distances. Mixed weeks cover 90% energy only. Shopping rows fell on five of six, increasing 131→133 on mixed 85/55. Individual errors can rise and some components still repeat. Check exact-head CI and independent review in #430. No release or merge approval.

## 30 декабря 2026 · #430 · Household workload and serving mass

[PR #430](https://github.com/Mitronomik/family-food-os/pull/430) on parent `501f905fe797738c0a8ef71679203ce21da78fed`. [V5 decisions, source evidence, method and replay](../docs/family-food/pc2-household-work.md). 905 public cards, 43 local native revisions, 2164 decisions preserving the previous 1594. Two ready-to-eat cooked rice measures, no dry conversion. Automatic menu ranking accounts for relative mass, previous menus, repeated sides, new ingredient lines and batch work. Manual shapes, saved permissions and solver versions v1–v4 retained. No SQL, strict policy, AI or release change.

Fresh disposable SQLite replay 3/3 and 3/2 respectively. Peak 995→872 and 944→809 g. Bread sides 11→6 and 12→8, juice 6→2 and 5→1, Shopping rows 179→153 and 125→122, kitchen batches 50→42 and 44→38. Aggregate absolute weekly kcal gaps 4668.79 PC1 vs 333.79 PC2 on 3/3 with zero comparable macro distances. Partial 3/2 gaps 354.251→265.251 with no matched PC1 or whole-week macro comparison. More ready measures and ingredient occurrences on 3/2, repeated rice, salad and chocolate milk remain. Check exact-head CI in the PR and independently assess household feasibility before acceptance. No merge or release authorization. Earlier entries below are historical.

## 30 декабря 2026 · #430 · Compact meals and component rotation

[PR #430](https://github.com/Mitronomik/family-food-os/pull/430) on parent `a18165c7d6a070e8e7ce95acf3069813909d35db`. [Source records, scoring, reproduction and comparisons](../docs/family-food/pc2-compact-meals.md). 903 public cards, 41 local native revisions, 1594 decisions including all previous 621. Automatic v4 ranks complete meals by individual energy and comparable macros, relative mass and rotation. Preserves prior solver tokens and exact receipt checks. Manual roles unchanged. The UI shows total mass per person including beverages. No SQL, strict policy, AI or release changes.

Local SQLite with reference fixtures, 3/3 and 3/2 respectively. Peak individual mass 1227→995 g and 1252→944 g. Apple smoothie 7→2 in each week, large potato 11→1 and 13→2. Seven distinct solo lunches. Sum of absolute weekly energy gaps on 3/3 is 4668.79 kcal PC1, 1212.79 prior PC2, 918.79 current PC2. All comparable macro distances zero. Planned-energy gaps on mixed schedules fell from 696.251 to 354.251 kcal, no matched PC1 or whole-week macro comparison. Local preview medians fell on both schedules. More shopping lines and frequent bread remain. Check exact-head CI and review evidence in the PR before any decision. No family suitability or merge approval. Earlier entries are historical.

## 30 декабря 2026 · PC2-A · #430 review regressions

[PR #430](https://github.com/Mitronomik/family-food-os/pull/430) follow-up to `c3ef019244976e24b7a720e3711c64339197b8f0`. These IDs refer to the latest review. Historical cards remain bound to event, position, supplied status and per-member ceilings. Reductions still obey preparation rules and an active replacement remains possible (P1-01). Open profiles are normalized by pinned member ID, including previously reordered settings on read, with pending schedules intact (P2-01). Profile and future schedule drafts survive either save order and buying preserves the schedule draft (P2-02). Preview and State distinguish unsupported participant contexts from missing evidence, with event-level explanations where a schedule resolves (P2-03). Exact receipt verification is unchanged (P2-04).

Reproduced original SQLite failures for withdrawn assignments, reordered profiles and automatic qualification. Targeted regression tests passed locally. Node with live SQLite/API passed both draft orders and purchase. Run the Family week workflow for packaged Chromium, the full family suite and matched energy replay. Check the PR for exact-head results and review. No changes to data, solver objectives, schema, release or main. Repeated smoothies, potatoes and solo lunches, 1252 g meals and generation latency remain product follow-ups. Earlier entries are historical.

## 29 декабря 2026 · PC2-A · curated adult recipes and rotation

[#430](https://github.com/Mitronomik/family-food-os/pull/430) on parent `2a535f73dd86feb76123611f73b892395fed7aed`. [Source audit, assignments, algorithm and reproduction](../docs/family-food/pc2-rotation-evidence.md). Added 20 adult source cards, 32 local revisions and 621 whole-event decisions in total. Preserved all 86 original decisions, exact receipt checks and historical solver tokens. Full 3/3 comparison on the same 894 cards reduced absolute weekly gaps from 3004.69/1664.10 to 946.09/266.70 kcal. All daily and weekly macro distances zero. Three breakfast and seven lunch/dinner mains across seven distinct days. Mixed 3/2 covers 21/14 opportunities, B's weekly gap grew by 148 kcal versus previous PC2, no comparable PC1. Repeated sides, mixed breakfasts and large combined masses remain. Local household proposals only. No strict publication, clinical acceptance, migration, release or merge. Verify current-head CI and independent review before any further decision. Earlier entries are historical.

## 29 декабря 2026 · PC2 — native amount weeks

[#430](https://github.com/Mitronomik/family-food-os/pull/430) · PC2-A candidate on parent `12a4bf6f8e84389c5cdf31194ea7a8e16167c601`. [Source facts, local class decisions and measured results](../docs/family-food/pc2-native-week-evidence.md). Supersedes earlier zero-offer status. Added 12 native revisions and 6 finite classes (86 decisions) under #429 §3. Automatic API weeks with real public data and synthetic profiles cover 21/21 events in both 3/3 and 3/2. Preview, save, reopen, buy, close and next preview exercised. P1-01 addressed for this scope. P2-03 same full schedule, 874 cards, both improve in absolute weekly kcal from 3006.39/1662.40 to 1084.09/854.70 (aggregate −58.47%). Mixed is coverage only. P2-04 exact saved receipt retained. Limits: repeated mains, A carbohydrate range gap −305.762625 g/week, exclusions hold this edition, commercial rights not established. Continue on this PR with exact-head CI and independent data/engineering review. No clinical validation, merge, strict admission or release change. Earlier notes below are historical.

## 29 декабря 2026 · PC2 — batch qualification and unchanged resave

[#430](https://github.com/Mitronomik/family-food-os/pull/430) partial batch qualification on parent `a24dd3edc79d32180bf9ce35953757227258cee4`: reusable reviewed class expansion, shared technical audit and date/role/recipient coverage, exact pinned receipt retained for unchanged fresh-token resaves. Independent data review and real public SQLite/Preview probe: 862 active, 365 numeric-complete, 330 technical-ready only, 0 reviewed/admitted; same 21-event PC1 signed gaps -3001.59/+1667.20 kcal, PC2 0/21 covered and HTTP 409 MISSING_EVIDENCE (no quality metric). See [full evidence](../docs/family-food/pc2-public-runtime-qualification-2026-12-29.md). P1-01/P2-03 remain OPEN; do not treat empty registries as failure of all source cards, or synthetic tests as real authority. No strict gate or main changes. Continue #430, draft; full exact-head CI and independent final review still required.

## 29 декабря 2026 · PC2 — exact saved offer verification

[#430](https://github.com/Mitronomik/family-food-os/pull/430) P2-04: verify the exact saved whole-event evidence receipt among currently valid matching offers, instead of reselecting the smallest pin. Local full real API/SQLite probe on exact recovered artifact 18152153191 from `b22beba6e013f15c8af76d23bb52151339863faa` (28/28 CI PASS, Family week 69 passed/1 skip, PC2 mobile and desktop PASS): expand registry with equivalent lower pin, saved history unchanged, buy succeeds; revoke original only, hold, restore original, normal close and next week PASS. Test-only rules for this lifecycle probe, not production admission. Added repository regression with those assertions. Full exact-head CI required. Source-based pool and actual quality comparison remain OPEN; continue #430, no new migration or strict authority change.

## 29 декабря 2026 · PC2-A — review corrections, source authority remains open

[#430](https://github.com/Mitronomik/family-food-os/pull/430) review corrections from `c6cc8ace82dcd2621cb3213996d82bab7fe14088` (28/28 CI PASS, Family week 62 passed/1 skip, mobile manual dated generation 1116.9 ms single observation). P1-02: new reusable server-owned complete-meal decision resolver, exact current card/recipient/context/source/scale/partition and batch arithmetic, atomic combination admission, offer-set pin in candidate token, solver v2 score version, deterministic server search trace and chosen evidence receipts saved; automatic buy/normal close revalidate selected authority, revoked plan enters held recovery. No arbitrary single-component edits in automatic UI. P1-03: fixed out-of-home positions tied to exact accepted selection ID; changed version requires explicit confirmation, stale positions omitted in UI, old open week remains pinned, rejected partial or all-row updates atomic. Historical v3 default request digest retained; v1/v2 parsers unchanged. P2-01: actual-recipient preferences break equal scores. P2-02: seven new tests passed in separate local invocations on recovered exact public artifact 18146354165 (SHA-256 48b77dc7cf6ad3ab8a8793c35b48cb859fd4c9b5924433012f70c33e26f06ac0); complete single rerun exceeded local timeout. Verified 10 exact v1/v2 profile/save/stock/buy/close receipts after v3 transition and restart, stale canonical/lot/future tokens, concurrent writes, rollback before receipt and after Pantry movement, competing close/settlement, old history retained, synthetic complete-combination oracle and revocation tests. Existing oracle adapted to explicit finite whole-menu evidence, equivalent assertions locally PASS; Python compile and JS syntax PASS. Added actual packaged PC2 desktop scenario; browser/full exact-head CI pending, no local desktop PASS claimed.
OPEN P1-01/P2-03: audited public source classes (862 cards, 365 with four macros/output/buy: MR2019 295, School2022 38, FNS430 30, DC4 1, Seed 1); numeric completeness not adult quantity/scale authority. FNS native status research only, MR/School/Seed childcare source context, DC4 whole chicken portion is not verified household batch partition. Retrieved private v20 master exact expected digest via read-only audit; adult raw/net or missing prepared nutrition facts are not sufficient automatic offers; no private bytes published. New resolver is connected, but reviewed local registry is empty until specific source-backed applicable combinations/amount decisions established. Do not equate no approved offer found with all catalogue ineligible; no synthetic factors or new authority published. A real admitted whole-week automatic case remains blocking. Same two adults, same 862 catalogue, date 2027-01-06, all 21 home events and full shares .3/.4/.3: engineering-only injected test decisions measured PC1 weekly signed energy -3001.590000/+1667.200000 vs synthetic PC2 -12529.090000/-10758.300000 kcal; not improvement, not product quality/physical admission. Fair production comparison remains OPEN. Retain manual fallback, continue same PC2-A, no next milestone/merge acceptance. No schema migration, strict source/authority or release-gate change.

## 29 декабря 2026 · PC2-A — CI source integrity correction

[#430](https://github.com/Mitronomik/family-food-os/pull/430) CI fix: previous HEAD `8a77b7d4e59875f5409aa25d118be1ccb3f6d857` 28/30 workflows PASS, Family week 55 passed/1 skip/1 warning and real PC2 Chromium PASS. [Member exclusions](https://github.com/Mitronomik/family-food-os/actions/runs/52518594091/job/162481980414) and [Core shard 6](https://github.com/Mitronomik/family-food-os/actions/runs/52518594498/job/162482935307) fail closed on changed historical domain/planner.py blob (9 failed, 18 setup errors in Core; regression-gate cascades). Restored exact accepted strict blob `7793e6d55f475b06b15e01e902e3144e3f5d1944`; local family_events adapter bijectively maps real dates to Monday-relative weekday coordinates, calls original _ordered_slots_v05, restores dates and chronological order without another sorting algorithm or changing strict pins/allowlists/fixtures. All 37 protected source paths checked against accepted main, only this file differed before fix. Exact prior public artifact SHA-256 verified; local seven calendar-start cases (including cross-year, repeated roles, incompatible order) 7/7 PASS, actual SQLite/API parity against the previous ordering function 1/1 PASS (full Preview JSON identical, 21 events, 93 shopping rows, no preview writes, save receipt replay no additional writes). Python compile, Node syntax and changed-file whitespace PASS. Full historical A/B and weekly two-process proof requires repository checkout/CI; not claimed executed locally. New exact-head CI and independent review remain required; real automatic offer pool still not established, PC2-A incomplete, no authority or release change.

## 29 декабря 2026 · PC2-A runtime candidate

PC2-A implementation candidate, not acceptance. [#429 MERGED](https://github.com/Mitronomik/family-food-os/pull/429), main `59aa1a34784b9c75485ace1d952a176b1a7d439f`, accepted HEAD `8d5afdd8e467b4a5902686dc063e5e36736f8823`, identical tree, 24/24 workflows SUCCESS. Existing local solver extension: real canonical dated schedule, event attendance and exact allocation, finite component/amount search, manual v3 with PC1 references, deferred schedule and actual-lot settlement, UI and package seed integration. No schema migration, no third planner, AI_ENABLED=false. Ten focused new tests passed across local invocations on recovered #428 public package (Python 3.13); Python compile and JS syntax PASS. Final combined rerun exceeded local timeout; no claim of complete exact-head suite. Full legacy/backend/launcher and real Chromium CI, independent reviews and source-backed positive automatic case remain required. First FNS430 native class is RESEARCH_ONLY_NOT_PRODUCTION (41 source rows, 39 projected source cards, 30 numeric-complete); no independently admitted automatic amount offer for that class, no production synthetic factors, automatic missing evidence must remain explicit. This is not a conclusion that all 862 public cards are ineligible. Continue the same PC2-A candidate: obtain first source-backed permitted joint amount class and measurable supported household-week coverage, complete review and all acceptance; keep v1/v2 history and receipts, constraints and release gates. Local browser loopback and direct clone unavailable; draft only, no claim of merge readiness.

## 29 декабря 2026 · PC2 — review corrections to contract

[#429](https://github.com/Mitronomik/family-food-os/pull/429) same docs-only gate: P1-01 accepted per-event Decimal allocation and planned-scope day/week target, fixed/outside shares and partial macro limitations; P1-02 default next-week schedule activation, external canonical deferral, explicit early actual-lot settlement preserving pinned history and normal close; P1-03 independent PC1 nutrition and v3 serving modes, explicit manual quantities without downgrade and atomic failed upgrade; P2-01 [Owner decision, 29 December 2026](https://github.com/Mitronomik/family-food-os/pull/429#issuecomment-8179712801) recorded in canonical contract and state. First real offer pool and week sufficiency to be measured in PC2-A; no full-catalogue prerequisite. Prior exact HEAD `a0872d3d155ac44a7f64547c5ce61e9c7ed76e7e` 24/24 workflows SUCCESS. New acceptance cases specified, not runtime tests executed. Decimal arithmetic example checked: 600/700/500, planned day 1800, week 12600, fixed lunch leaves recipe 1100. No runtime, schema, release or roadmap-stage changes. Fresh exact-head CI and independent review remain required.

## 29 декабря 2026 · PC1 принят / PC2 preflight

[#428](https://github.com/Mitronomik/family-food-os/pull/428) MERGED, main `94dabb6656f0f7bf7cc3796f5963cfd132c0a6fb`, final HEAD `bc64c0d9be1cd6ceae85da33b7cc76fb82abb9e8`, tree identical `f5be87e6ec1794db28bd16e2b0adf1afba960e9f`, 27/27 CI SUCCESS. Actual Family week final 45/1 skip/1 warning, mobile/desktop PASS. PC1 COMPLETE in local supported scope, release gates unchanged.

[PC2 probe](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-8176769550): actual accepted public package and synthetic SQLite, 14 matching blobs, baseline 862 cards/21 slots/56 components and energy deviations -3001.59/+1667.20, numeric coverage 365 (not qualified servings). Test-only finite offer sensitivity gives -31.715/-146.25, 54 differing components, no writes. Canonical 21/14 schedule ignored by PC1 (21/21). [PC2 gate](../docs/family-food/pc2-joint-planner-contract.md) proposes dated events, canonical schedule, finite evidence-backed joint quantities/structures, preserved v1/v2 history and one first runtime delivery after accepted contract/owner decision. No runtime, data authority or migration change now.

## 28 декабря 2026 · PC1 — P2-03 acceptance evidence

[#428](https://github.com/Mitronomik/family-food-os/pull/428) P2-03 acceptance-only follow-up: previous exact HEAD `8f90545a15147e72e7225a2a15102a23b692b74f` 27/27 CI SUCCESS. Expanded existing real browser script with measured legacy/mobile automatic/mobile explicit manual/desktop reference scenarios, unsupported confirmation/goal refusal, manual save/reload and desktop 1440x900 re-entry; metrics log click-to-visible-week milliseconds, visible/required/filled manual fields, per-member objective count, known/evaluated day-nutrient pairs, zero-deviation counts and weekly deviations. No guessed time or coverage, no replacement of browser actions with direct API calls. Added one existing-suite integration test for actual foreign Household lot, duplicate lot, wrong unit and over-withdrawal. On recovered public CI package (artifact 18062061117, SHA-256 verified), new API test passed twice (6.39s/8.29s) using existing fixture helpers, all four expected rejections 409/422/409/409, unchanged tables and foreign lot, valid same unused key succeeds once and replays without effects. New browser script compiles and whitespace passes; local system Chromium again rejects loopback navigation ERR_BLOCKED_BY_ADMINISTRATOR, so the added browser scenarios and actual metrics require exact-head CI. No production code, SQL schema, workflow or accepted contract changed. Do not mark PC1 complete until CI and independent review/authorization.

## 28 декабря 2026 · PC1 — review corrections

[#428](https://github.com/Mitronomik/family-food-os/pull/428) review corrections P1-01/P1-02/P1-03/P2-01/P2-02. Previous HEAD `115e7a4e39f32f5cea4635153a6272f59ae11511`: 27/27 workflows SUCCESS, [Family week](https://github.com/Mitronomik/family-food-os/actions/runs/52319495268/job/161810284603) 36 passed/1 skipped, package and real Chromium legacy + PC1 (automatic targets, edit, settlement, next week) PASS. Current changes: local allergy/text-exclusion conflict with pinned open plan becomes a held week, actual settlement preserves restrictions and advances calendar; cannot omit affected pinned member to hide staged local hold. Inactive historical editions may be retained only at their exact pinned slot/position of an open week; new assignments via preview/save and replacement options use active cards. Point objectives use original per-dish normalized Decimal arithmetic, interval objectives still use range distance. Added API tests for local holds (both kinds), real catalogue edition update and forged ID, external member/Pantry edit without family revision, concurrent writes (one success/one conflict), changed-body settlement replay, failure before receipt, exact v1/v2 manual plan/results; added deterministic tie fixture. Four new regression cases failed on previous code, then passed on corrected code. Actual local final focused tests: reference 13/13, PC1 API/SQLite 5/5 + 7/7 = 12/12, total 25/25 PASS; Python compile and JS syntax, incremental whitespace PASS. No new SQL migration, no weakened tests or browser skip. New exact HEAD still requires full CI/browser and independent review. Public package, synthetic DB only; full checkout unavailable; local loopback Chromium policy remains. No release or merge claim.

## 28 декабря 2026 · PC1 — Family week CI correction

[#428 Family week CI](https://github.com/Mitronomik/family-food-os/actions/runs/52316432711) on `08f4908785a7e2b5315d91d533e116ce1e10803f`: 26/27 workflows SUCCESS, failing workflow passed 36 backend tests (1 skipped, 1 warning), packaging and two legacy Chromium weeks; PC1 Chromium timed out at exact label «Активность». Wrapping label text includes select options in Playwright label lookup. Fixed shared selectField accessible name (`aria-label=title`) without changing API, solver, tests or options. Local real Chromium DOM probe on the exact helper: two member rows × six select labels, pre-fix 12/12 expected misses, post-fix 12/12 exact-label matches and selected values; Node syntax and changed-line whitespace check passed. Full loopback browser acceptance remains CI-only in this environment. Fresh exact-head CI and independent review required; no release or merge claim.

## 28 декабря 2026 · PC1 runtime candidate

[#428](https://github.com/Mitronomik/family-food-os/pull/428) runtime candidate: canonical member linking, atomic profile writes, server-monotonic v2 preview/save and snapshots, explicit applicability confirmation, range-aware solver, Russian family UI, held-week settlement with actual Pantry reconciliation and distinct terminal history. No new SQL migration. Local public-package tests: reference targets 12/12, PC1 API/SQLite 5/5, separate actual #425 database upgrade replay 5/5 original receipts with historical/stock/movement rows unchanged; synthetic data only. JavaScript syntax and browser script compile pass. Local Chromium loopback blocked by environment policy; real browser, full backend/launcher CI and independent review remain required. Do not mark PC1 accepted before gates. AI_ENABLED=false. No PC2/PC3 scope.

## 28 декабря 2026 · PC1 runtime начат

[#427](https://github.com/Mitronomik/family-food-os/pull/427) merged, base `fe1b561e577525fc438ff9dec7f897b963653db8`, final HEAD `3b1a9c9f47f0f6b2588ceb44491057ac021420a1`, same tree, CI 24/24 SUCCESS. Implemented the first runtime seam: existing canonical reference calculation, explicit confirmation/mode, Decimal interval loss and daily/weekly distance in existing solver. Actual focused `AI_ENABLED=false PYTHONPATH=backend:. python -m pytest -q backend/app/tests/test_family_reference_targets.py` on recovered public package: 11 passed (3.74s), including SQLite canonical members, actual public catalogue selection and read-only state. New API/persistence/held-week/UI not yet wired; no new user feature or completion claim. Continue same runtime PR. No migration or private data changes.

## 28 декабря 2026 · PC0 принят / PC1 Contract Gate

Review corrections to the proposed [PC1 gate](../docs/family-food/pc1-member-reference-targets-contract.md): P1-01 server-version/preview and mixed-envelope rejection; P1-02 held-week actual Pantry reconciliation and distinct terminal outcome (no full-week debit); P2-01 explicit versioned applicability confirmation, freshness and snapshot. Added adversarial acceptance cases in the same contract. Docs-only, no execution of future runtime tests, no new migration or PC3 scope; independent review and CI pending.

[#426](https://github.com/Mitronomik/family-food-os/pull/426) MERGED, accepted main `16e2c845c59c398126b7edfa0137b5b3b6cb5599`, final HEAD `47cecd1a45cd8b016c2b1ec9417cb55cd691a66b`, identical tree `a89e60dc3142ba56d1ecf1233d37f8378b0dcb92`; 24/24 workflows SUCCESS, directly verified. PC0 closed, no runtime changes.

PC1 actual baseline diagnostic on public #425 package: 18 key files matched Git blob SHAs, two synthetic adults, 862 cards and 21 slots, distinct canonical EER 2617.870000 / 1950.900000, first weight change to 90 kg → 2758.870000 while second unchanged; no automatic use in existing family preview, manual energy control differed in 21/21 slots. Shared UoW rollback, foreign scope, restart and original profile/save 2/2 exact replay passed. Browser navigation blocked locally, no browser pass claimed. [PC1 gate](../docs/family-food/pc1-member-reference-targets-contract.md) proposes existing canonical profile, explicit versioned JSON, preserved v1 digest, scoped atomic writes, range-aware objective and one runtime PR after gate acceptance. No runtime, real family data or schema changed; release gates remain open.

## 24 декабря 2026 · Product Core Completion / PC0

[#425](https://github.com/Mitronomik/family-food-os/pull/425) слит: live main `d33eca62e73a9b31602b34995a44667dfb773d79`, финальный HEAD `3e9409d7e121fcfc4d6e0bf41b4ac6fc131fb977`, дерево совпало. Через GitHub подтверждены 31/31 workflows SUCCESS. Принятый отчёт PR: 6 526 тестов, 3 пропуска, 1 предупреждение; две недели Chromium. Частная сверка: 5 783 варианта, 662 с четырьмя значениями КБЖУ готового блюда; это не числа независимо допущенных рецептов. Рабочая БД, частные источники и runtime не менялись.

Владелец утвердил [PC0–PC8](../docs/family-food/master-roadmap-addendum-2026-12-24-product-core-completion.md) в рамках BETA_READY. PC0 — синхронизация документации; её приёмка требует review/merge. PC1 — использование существующего расчёта индивидуальных ориентиров без ручного КБЖУ. Строгие и release gates не закрыты этим изменением. Прежние записи ниже — исторические результаты.

## 23 декабря 2026 · [Даты расхода и исключения](../docs/family-food/family-week.md)

Проверены на временных базах даты покупки и использования, запрет ретроспективного покрытия, исключения и расчёт выхода из проверенного CSV. Уточнено округление дробных порций. Схема 0048 и редакции сохранены.

## 23 декабря 2026 · [Редакции семейной недели](../docs/family-food/family-week.md)

В #425 воспроизведена подмена редакции при прямом импорте. Общий расчёт идентификатора сохраняет прежний формат полной поставки. Повторная загрузка 5 783 карточек в изолированную базу с версии 96f6f18 не изменила редакции.

## 23 декабря 2026 · [Исправления семейной недели](../docs/family-food/family-week.md)

В #425 разделены вклад сырья и КБЖУ блюда, сохранены расходящиеся декларации, уточнены совместимость остатков и сравнение индивидуальных целей.

## 23 декабря 2026 · [Семейная неделя](../docs/family-food/family-week.md)

Проверены 8 тестов с локальными архивами и повторным импортом. В браузере на временной SQLite сохранены две недели для двух составов семьи. Проверены замена, блокировка по аллергии, вычет 40 г из 96 г, покупка 56 г и расход.

## 22 декабря 2026 · Реализация семейной недели

[Прогон 51135571969](https://github.com/Mitronomik/family-food-os/actions/runs/51135571969) прошёл на изолированной SQLite. В Chromium проверены неделя на двоих, замена, сохранение, покупки, подтверждение расхода и следующая неделя на одного. После прогона выявлена дополнительная поставка PR70 из 991 строки. Прежняя классификация всех 68 номеров как повторов неверна. Добавлен импорт исходных вариантов с раздельным учётом редакций.

## 22 декабря 2026 · [Семейная неделя](../docs/family-food/family-week.md)

#424 слит в main на 272e8c8. Владелец заменил исследовательскую последовательность полным пользовательским циклом. Критерий готовности включает реальный браузер, проверку базы и повторных действий.

## 22 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, исходные карты завтрака

#423 в main на 197939d. [Оригинал и другие публикации](../docs/family-food/m1-breakfast-pilot.md) подтверждают 10 строк пары и уточняют границы переноса. На тестовой DC4 одно совпадение, взрослых назначений 0. Два предлагаемых правила охватывают шесть рыбных карт только в расчёте. Для D3 подтверждено пшено, выпуск 0/2.

## 22 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, раздача готовых блюд

#422 объединён в main на 31bd603. В [96 приёмах сборника](../docs/family-food/m1-school-serving.md) найдено два наблюдения одной пары 54-1к и 54-1о v2 с точным распределением выходов. При исключении яйца или кукурузной крупы совпадений нет. 115 тестов прошли. D3 воспроизведён двумя процессами, 0/2. Подтверждённых назначений 0.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, первичные источники

[#421](https://github.com/Mitronomik/family-food-os/pull/421) в main на a3a22d2. [Методическое дополнение](../docs/family-food/m1-primary-methods.md) фиксирует решение владельца. Сверены 21 строка и 16 итогов КБЖУ четырёх неактивных карт, выписаны восемь справочных значений Б и У. В рабочем каталоге изменений нет. Новых назначений 0, D3 0/2.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1 и D3, методики

На базе a852e2fb [пакет методик](../docs/family-food/m1-methods.md) охватывает 8 обеденных и 13 утренних версий, 4 неактивных дополнения и 36 профилей продуктов. Из 21 строки дополнений у 17 совпали признаки справочника форм. Применений #420 к ним нет. Повторены оба процесса PR10-FF. Автоматических назначений 0, D3 0/2.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, оценка общего обеда

Контракт #419 проверен на main 6634dded23a3d04a3491cc7f152d8944f91a20aa. Реализована [пакетная проверка](../docs/family-food/m1-canonical-results.md). После трёх публикаций на одноразовой DC4 закрыты 193 строки по 33 продуктам из очереди #413. Непересечение по составу у 21 версии, в очереди 16, исключено 14. Новых назначений нет.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, канонические продукты

От #418 на чистой базе после трёх публикаций воспроизведены 51 версия и очередь #413. Оформлено [правило для базовых продуктов](../docs/family-food/m1-canonical-food.md) по решению владельца. Изменений расчёта и назначений в этом PR нет.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, порции и партия

После #417 добавлена [сверка фактических закладок и порций](../docs/family-food/m1-batch-review.md) для 54-21м v2. Проверены пропуски, перепутанная выдача, нехватка мяса, раздельный перенос бульона и отказ при смене технологии. Контрольные массы синтетические. Подтверждённых порций, замеров реальной партии и полного комплекта спецификаций пока нет. Новых назначений нет.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, состав 54-21м v2

После #416 [проверены исключения](../docs/family-food/m1-supplier-fragments.md#проверка-исключений-по-пяти-продуктам-после-416) на 70 открытых строках в 34 версиях. Исключение йодированной соли затрагивает 47 версий, включая 33 из очереди. При исключении обычной соли эти 33 остаются в очереди. Повторно сверены пять товарных позиций. Полного комплекта спецификаций нет. Базовый результат остаётся прежним, 14 версий исключены, 36 требуют проверки, автоматических назначений нет.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, сведения изготовителей

После #415 сопоставлены [шесть фрагментов](../docs/family-food/m1-supplier-fragments.md) с пятью строками 54-21м v2 на тестовой копии. Для лука подтверждён вход ФИЦ 1186, для воды обнаружено различие форм. Для альтернативной соли 10 мкг йода до обработки, в строке карты 16 мкг. По пяти кодам остаётся 70 открытых строк в 34 версиях. Полного комплекта и новых назначений нет.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, формы продуктов

После #414 для 54-21м v2 владелец разрешил узкое основание по составу после независимой сверки. [Проверка](../docs/family-food/m1-product-review.md) связала пять строк версии с очередью. По тем же кодам ещё 65 строк у 33 других версий без переноса решения. Реального подтверждённого комплекта пока нет. На тестовой копии проверены смена редакции, отзыв, индивидуальные исключения и баланс с возвратом бульона. Назначений 0.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, исходные обеды

[Сверка School2022](../docs/family-food/m1-school-lunch-source-audit.md) на базе #413 охватила 38 карт, 48 опубликованных обедов и 51 вход R3-C. Из шести совпавших карт пять пересекаются с исключением. У 54-21м v2 подтверждены пять строк и процесс, полнота состава остаётся открытой. Две подачи по 60 г в одном издании дают одно наблюдение. Назначений 0.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · Общий обед M1

После обновления ветки #413 на базе #412 (`ff7bb56`) проверка общей подачи на [двух взрослых](../docs/family-food/m1-shared-lunch-membership.md) выявила у 36 версий 219 строк по 49 продуктам. Ещё 14 версий пересекаются с исключением. Только 303/III проходит проверку состава. Квалифицированных обедов нет.

## 20 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7894038427) · Версии DC4

[Проверка DC4](../docs/family-food/dc4-version-reference.md) связала 312 строк с 51 версией. На той же выборке 76 → 104 строки с минимум одним справочным значением в 48 → 50 картах. Из 16 логических нулей 15 уже имели подтверждение по другому маршруту. Новых назначений нет.

## 18 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7849875620) · Согласование источников

После #410 на ccb7f5b [две или три линии источников](../docs/family-food/source-agreement.md) сопоставлены для 89 из 312 строк. На 76 строках 48 рецептов принято минимум одно справочное значение. Банан отдельно. Натрий и йод рассмотрены раздельно. Публикаций и новых назначений нет.

## 18 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7848405246) · Масса до подготовки

После #409 на e9d6025 в [справочном расчёте](../docs/family-food/preparation-reference.md) для 24 из 69 строк МР с пропущенным брутто доступны 45 условных вариантов. Для №303/III разделены выход тушки, субпродукты, жир и технические отходы. Режим только для проверки. Новых назначений нет.

## 18 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7840412280) · M1 и D3

После #408 на 55c29a0 два повтора с сохранёнными исключениями дали 36 из 58 полных составов по пяти полям, 33 без прямого конфликта для обоих. Для 16 из 27 дополнительных продуктов найдено 32 справочные меры. Три удержаны из-за несовпадения помола. У 22 неполных профилей 44 пробела. [Замеры](../docs/family-food/m1-d3-measurements.md) отделены от справочных данных. Подтверждённых M1, M2, M3 по-прежнему 0, D3 доступно 0/2. BETA_READY не достигнут.

## 17 декабря 2026 · #407 влит · 51 из 51 проверены по источникам

База ec2ca66. Для [оставшихся 41 карты](../docs/family-food/dc4-source-losses.md) сопоставлены 251 строка закладки, 182 пары брутто и нетто и 13 переходов от полуфабриката к выходу. Справочные КБЖУ доступны по 139 из 164 полей этой группы. Результат предназначен для проверки. Новых назначений нет.

## 17 декабря 2026 · #406 влит · сверка технологии

Main 054b784 совпал по дереву с 6dd80ff. [26 успешных запусков и повтор на main](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7810653755). Из 25 карт каш в 20 прямо указано упаривание. Сверены две версии каждой из десяти каш DC4. [Заполнено пять фрагментов для проверки](../docs/family-food/school2022-porridge-process-review.md), без пересмотра истории или выдачи. Для 54-24к и 54-2к подтверждены контрольные версии, шаги и массы. Исполнимых действий D3 по-прежнему 0 из 2.

## 17 декабря 2026 · [#405 влит](https://github.com/Mitronomik/family-food-os/pull/405) · M1

Main 0389d026 совпал по дереву с bf9aeb1, 28 проверок PR и 65 локальных тестов main прошли. На двух независимых копиях DC4 [пакет чтения](../docs/family-food/fic-ingredient-inputs.md) добавил 28 строк и 504 известных значения. Все 1 512 полей совпали с расчётом по снимку ФИЦ. С парой #405 и без неё, при наличии и отсутствии v8, прежние данные после удаления новых строк совпали с базой. Идентификаторы повторно созданных публикаций сверялись по содержимому. Новых готовых порций нет.

## 17 декабря 2026 · #320 · [Закладка молока и говядины](../docs/family-food/fic-milk-beef-input-contract.md)

На 61966b7 воспроизведена запись двух профилей до публикации порций. В исправлении #405 исходный файл открывается только для чтения. Публикация привязана к создаваемой SQLite копии и проверяет все действующие порции с их происхождением до записи. Контракт #404 принят в main на a74ff6f. В двух каталогах DC4 с разными идентификаторами продуктов проверены 91 строка сырья и 1 601 значение в 46 рецептах. Все 1 944 поля новых строк совпали с расчётом. Повтор старых публикаций и два режима FoodOS v8 сохранили прежние результаты.

## 17 декабря 2026 · #320 · [Молоко и говядина](../docs/family-food/fic-milk-beef-input-contract.md)

После слияния #403 дерево ee63c2c совпало с проверенной веткой. Прошли [реестр V2](https://github.com/Mitronomik/family-food-os/actions/runs/50043357488) и [регрессия](https://github.com/Mitronomik/family-food-os/actions/runs/50043357500), 6 474 теста прошли и 2 пропущены. Для молока и говядины независимо сверены 36 строк и 13 изменений массы.

## 17 декабря 2026 · #320 · [Масло и лук](../docs/family-food/fic-ingredient-inputs.md)

На двух проверочных копиях DC4 совпали 55 строк с независимым расчётом до обработки в 46 рецептах, из них 37 строк масла и 18 строк лука. Всего проверено 2 970 полей на копию. Сохранились 491 известное значение на 51 порцию и исходные файлы БД.

## 16 декабря 2026 · #320 · [51 порция и FoodOS v8](../docs/family-food/declared-macros-and-foodos-v8.md)

На проверочном каталоге 44 полных справочных набора, один частичный и шесть удержанных. У 104 из 312 строк есть текущий профиль. Полных независимо подтверждённых готовых блюд нет. Вектор V2 остался прежним. Команды, происхождение и ограничения зафиксированы в контракте.

## 16 декабря 2026 · #320 · [КБЖУ и FoodOS v8](../docs/family-food/declared-macros-and-foodos-v8.md)

На контрольной базе 51 выход и энергия, 43 значения жиров, 0 полных канонических КБЖУ. В 37 картах проверены 148 итогов. Изменений runtime пока нет.

## 16 декабря 2026 · #320 · Внутренний выбор готового продукта

[Контракт #399](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7766304305) принят на c99b3bd1. Внутренний выбор на копии учитывает разные массы и исключения двух получателей. Реальные подтверждённые готовые компоненты 0 → 0. Отдельно проверены все 227 продуктов контрольной DC4 и 36 полных наборов пяти полей.

## 16 декабря 2026 · #320 · [Готовый компонент обеда](../docs/family-food/ready-product-selection-contract.md)

Владелец разрешил внутренний выбор готовой неизменённой формы из существующего каталога. Подготовлена граница приёмки. Новых готовых продуктов и назначений нет. [#398](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7765745457) проверен на main, четыре целевых сценария прошли.

## 16 декабря 2026 · #320 · Вклад компонентов в питание участника

[Контракт #397](https://github.com/Mitronomik/family-food-os/pull/397#issuecomment-7761993578) принят на main `825f1118`. На #327 вместо отказа получены 12 обычных и четыре компонентных вклада, 14 сумм по датам и две по неделе. Отдельно проверена первичная неделя 0047 с архивом и отказ без него. Подтверждённые рационы, дни и недели 0 → 0.

## 16 декабря 2026 · #320 · Контракт чтения питания составной недели

[#396](https://github.com/Mitronomik/family-food-os/pull/396#issuecomment-7761711610) проверен на main `664f175a`. На сохранённой неделе #327 воспроизведён отказ всего расчёта при наличии восьми точных версий и известных вкладов обоих компонентов. Новый расчёт и положительный день пока не доказаны.

## 16 декабря 2026 · #320 · От продукта к суточному балансу

[#395](https://github.com/Mitronomik/family-food-os/pull/395#issuecomment-7759513548) слит в `8a92b8a5`, дерево совпало, 21 проверка на main прошла. [Сверка данных](../docs/family-food/master-roadmap-addendum-2026-12-15-daily-balance.md#проверка-наличных-данных-и-выбор-первого-пула) разделяет входы, готовые порции и реальный допуск. Участники с подтверждённым назначением, приёмы, дни и недели 0 → 0.

## 15 декабря 2026 · #320 · Проверка активности при вставке MealPlan

[Контракт #394](https://github.com/Mitronomik/family-food-os/pull/394#issuecomment-7744360281) слит с совпадающим деревом `dc293574`. В трёх состояниях тестового источника #393 прямая запись неактивной версии на одноразовых копиях добавляла 26 строк, теперь 0. Активный контроль 26 → 26. На финальном ревью воспроизведено расхождение сравнения UUID и его записи у подкласса. Проверка точного типа до удаления повторов исключает подмену последней версии. Проверены конфликт с деактивацией, отказ до вставки, откат после событий, история и точный прежний пин при новой версии. Реальные назначения 0 → 0, обеды 0 → 0, недели 0 → 0. Новых прав на использование рецептов нет.

## 15 декабря 2026 · #320 · Защита прямой записи COOK_RECIPE

[Слияние и проверка #393](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7743516139) дали базу `858e20dc4c05ad4f68ac3c9d8367e97bda49a006`. Общая вставка трёх путей даёт единую границу проверки. [Решение № 6](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7743672203) позволяет устранить обход независимо от предметного пакета. До реализации прямая запись неактивной версии добавляет 26 строк. Реальные назначения 0 → 0, обеды 0 → 0, недели 0 → 0.

## 15 декабря 2026 · #320 · Изолированный Preview двух версий

[Проверен merge #392](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7742699843). В тесте на версиях 303/III и 54-11г@1 селектор сравнивает два искусственно разрешённых варианта. Раздача 225 и 300 г даёт 307,1 и 376,8 ккал, остальные 53 поля целого обеда неизвестны. Для второго варианта контроль по карте даёт картофель 428,5 г брутто и 315 г нетто. Это проверка размерности без списка покупок. На записываемой копии оба составных пути отклоняют неактивный SIDE. Прежняя прямая запись даёт те же 26 строк в каждом контроле. На отдельной копии SQLite блокирует запись. Реальные назначения 0 → 0, обеды 0 → 0, недели 0 → 0.

## 15 декабря 2026 · #320 · Проверка ролей второго класса обеда

[Контракт #391 с P2 принят](https://github.com/Mitronomik/family-food-os/pull/391#issuecomment-7741949613). Дерево слияния `a83b1456` совпало с `620dfad1`. Класс курицы и пюре проверяется по отдельным основаниям прав, совместимости, форм, редакций и профилей получателей. Подключение фактического источника пока закрыто. [Проверены пять строк и 13 значений](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7741095770). Для двух исходных единиц пюре нужно различать 342,8 г брутто и 252 г нетто картофеля. Общая поправка 25% занизила бы брутто на 6,8 г. Подтверждённых обедов 0 → 0.

## 15 декабря 2026 · #320 · Отварная курица 303/III и пюре 54-11г

[Слияние #390 проверено](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7738992898). Дерево main `08cb8a2e` совпало с `c000f669`. Из 51 активной и четырёх неактивных версий выделена одна пара для проверки. Одна исходная единица каждого блюда даёт 307,1 ккал при расчётных целях 827,673 и 961,331 ккал. Подтверждённых назначений по-прежнему 0. [Проект контракта](../docs/family-food/chicken-potato-lunch-contract-2026-12-15.md) не меняет каталог и условия записи.

## 15 декабря 2026 · #320 · Составной обед после #389

[Ревью и слияние #389](https://github.com/Mitronomik/family-food-os/pull/389#issuecomment-7738281079) подтверждены. Родители main `f2efe73c` — `223ee498` и `a8b86c0d`, дерево совпало с HEAD. Локально 29 проверок preview, отбора DC4 и Shopping прошли. Сопоставлены 51 активная и четыре неактивные версии. Одна проходит проверку непересечения с исключением говядины. Подтверждённых пар пока 0.

## 15 декабря 2026 · #320 · Внутренний предварительный подбор обеда

Реализация по [контракту #388](../docs/family-food/single-lunch-preview-contract-2026-12-14.md) предназначена для одной записи расписания. Внутренний сборщик открывает один срез SQLite и принимает только поставщика с атомарным неблокирующим захватом редакции. На занятости срез освобождается до возврата временного отказа. По умолчанию поставщика нет.

Сервис сверяет исходные закреплённые материалы двух стадий: область политики, полный и допустимый наборы кандидатов и отдельный набор решений для точного результата. Материалы решений связывают версию и редакцию со всеми назначениями, партиями и исходными проверенными документами. Это временные материалы чтения, не запись плана, не архивная квитанция и не разрешение на использование реальных меню.

Проверки этой ветки используют одноразовые базы и искусственные решения. Сценарии включают повторяемые четыре назначения, отказ до селектора, неверную область с корректным хешем, неполное основание одного назначения, повторный обед в день, ошибку освобождения редакции и параллельность с обеими реальными операциями записи. Реальные назначения, выпуск данных, публичный интерфейс, критерий E и Gate 2 не меняются.

## 14 декабря 2026 · #320 · [Предварительный подбор одного обеда](../docs/family-food/single-lunch-preview-contract-2026-12-14.md)

После слияния #387 сверено совпадение проверенной версии с main. Согласован расчёт одного обеда без создания плана. Описаны выбор по позиции в расписании, независимая проверка исходных вариантов и назначений, повтор без записи и отрицательные сценарии. Изменены только документы. Новых версий рецептов и реальных назначений — 0.

## 14 декабря 2026 · #320 · [Покрытие расписания после #386](../docs/family-food/lunch-admission-coverage-2026-12-14.md)

В первичной генерации и при повторной проверке для Shopping теперь видны дата, позиция и причина отказа селектора. Проверены пропуски после одного и шести обедов и неполное архивное подтверждение последней порции. Во всех трёх случаях 12 таблиц остались пустыми. Два дополнительных сценария подтвердили отказ на позиции №2 одного дня без частичной записи. Из 1 039 архивных записей хеш указан у 358, у 681 он отсутствует. Прямых совпадений с тремя хешами FSS среди 358 записей и отдельно 55 версий нет. Реальных назначений не добавлено.

## 14 декабря 2026 · #320 · [Обед двух взрослых](../docs/family-food/adult-lunch-readiness-2026-12-14.md)

На базе #380 проверены 51 активная версия до и после четырёх неактивных публикаций School2022 V2. У участника с исключением говядины 14 пересечений, 36 неполных составов и одна подходящая по этому признаку версия. Автоматических предложений нет. В отдельной диагностической БД три назначения прошли до Shopping V2, доступные 140 г учтены ровно один раз, повтор сохранил оба снимка и запасы. 86 профильных тестов и Ruff 0.16.8 прошли локально.

## 14 декабря 2026 · #380 · Сверка корпуса завершена

В рамках [поручения владельца](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7697407232) пакетно сохранены 1 039 из 1 039 записей. Каждая учтена один раз, ошибок импорта нет. Не расширять корпус и не возобновлять поштучную квалификацию ради хранения. [Квитанция и воспроизведение](../docs/family-food/retained-source-catalogue-v1-2026-12-14.md) · [CI, независимые проверки и подтверждение слияния](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7698116056).

На ветке поставки до слияния разрешено только завершение проверки и доставки #380. На `main` после проверенного слияния эта поставка закрыта. Прежние указания о продолжении перебора карточек ниже относятся к истории. [#320](https://github.com/Mitronomik/family-food-os/issues/320) остаётся открытой. Никаких назначений семье, активации Planner или развёртывания не было.

Точное дерево выпуска до обновления документации — `13490bbf7625c048993b10e92e13dadc4596ad10`, коммит `1beb683bf0037d2f2ff5a8d89caa213abd56756f`. Входы и восстановление описаны в [реестре](../docs/family-food/retained-source-catalogue-v1-2026-12-14.md). Проверка из чистой копии — `AI_ENABLED=false python3 -m scripts.build_retained_source_catalogue --check`. Сохранены 222 исходные карточки или фрагмента, 229 структурированных записей, 568 индексов, 14 ссылок и 6 записей с недоступными байтами. Для всех записей назначение в Planner выключено.

[Контракт #385](https://github.com/Mitronomik/family-food-os/pull/385#issuecomment-7697878658) принят коммитом `2d49f3a8a4e763334da567daa33c9241554b625c`, 4/4 CI. На `b8bdf39526b54f6383dba4de70c0ad0cce283cf1` [повторное исполнение](https://github.com/Mitronomik/family-food-os/actions/runs/49282240380/job/151627770470) подтвердило 4/4 точных повтора V2, 0 активаций. [PR10](https://github.com/Mitronomik/family-food-os/actions/runs/49282240374/job/151627770321) сохранил оба эталона. В уточнённом выпуске сверены 77 входов, 214 карточек МР, 41 карточка FNS, 370 строк ингредиентов. Две чистые сборки совпали, `EXACT_REPLAY` и `CHECK_PASS`. Локально 27 тестов импорта и 327 профильных тестов прошли. Итоги хранения — 450 без квалификации, 588 справочных, одна подтверждённая связь. Состояние [#320](https://github.com/Mitronomik/family-food-os/issues/320) по-прежнему открыто.

- SHA-256 records.jsonl — `6d6e95927348a1fcb277f532cbd018f5216a5755e23c76bc567fbeba9df8d43c`
- SHA-256 reconciliation.json — `4e534bf5661a0f3c734f09ed7b0b3b2c447481afc4e6950a5916e8d8b8fe6d22`
- SHA-256 manifest.json — `86b138a6a828e26c1f27f0d515fd6edff7d13f7a8337aaf192abd993749e2ace`

## Предыдущие этапы

## 12 декабря — #380: bulgur + cabbage R2 ordinary writer PASS

Exact installed HEAD `71132082ea3dfe007d2af0a4f771f1722ea5336f`: **32/32 workflows SUCCESS**. Actual [ordinary production-policy writer receipt](https://github.com/Mitronomik/family-food-os/actions/runs/48921002928/job/150459918913) in disposable nonpersonal DC4, `AI_ENABLED=false`: 4 FRESH / 4 EXACT_REPLAY / 48 available fields / 0 activation; School2022 V2 36 passed, legacy 233 passed; Core 11/11 SUCCESS; PR10 and Docs SUCCESS. Stable version IDs and exact positive ordinary path. Relative to accepted potato+beet: +2 inactive roots, +2 RecipeVersions, +2 prepared profiles, +24 available fields; cumulative 4 / 48 / 168 UNKNOWN. This is a disposable CI database, not deployed production or household release. [R2 acceptance + actual execution evidence](../docs/family-food/school2022-bulgur-cabbage-form-resource-r2-2026-12-12.md#actual-ordinary-publication-receipt--installed-head-2026-12-12). Exact R2 authority/pins unchanged. No activation, household assignment, deployment or merge. Full #320 retained-corpus qualification and independent final PR QA remain open; rice and all unaccepted candidates remain HOLD. #380 remains Draft.

## 12 декабря — #380: bulgur + cabbage R2 ACCEPTED, exact combined pins installed

[Independent Data ACCEPTED](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7640477410) exact reviewed HEAD `88ac0d86981a03d3f6350b07b785aded08d259b8`, now 32/32 workflows SUCCESS. [R2 acceptance and installation](../docs/family-food/school2022-bulgur-cabbage-form-resource-r2-2026-12-12.md#combined-acceptance-and-installation-checkpoint): all four SHA-256 digests independently matched, combined policy 3318bcaec7b4f346abb3f05f96c11497a93b9ced, PR10 compatibility 0ee58d00919cfd2bfee3bb1ee47277c4f8139bb7 installed unchanged with actual review in both anchors. Potato/beet manifests and all R1/R2 bytes preserved; current/historical pins only four accepted roots. Prior actual ordinary disposable DC4 2 FRESH/2 EXACT_REPLAY/24 available/0 activation, V2 36, legacy 233, PR10 33 and A/B MATCH. Next verify installed exact HEAD ordinary AI_ENABLED=false fresh/replay 4/4, 48 available /168 UNKNOWN, six-table deltas 4/4/21/14/4/48, stable IDs, cold current/historical, zero replay writes, old rows unchanged, rice absent, activation 0, rollback/revocation/tamper, A/B and full CI. Increment over proven potato+beet +2 roots/+24 fields only after actual receipt. No new science review required unless bytes change. No activation/household use, no merge, #380 Draft, full #320 open; continue independently eligible remaining families after receipt.

## 12 декабря — #380: bounded beet authority accepted and installed

Input `505037a1e26112eb3c43a44c35d0293da2c2eced` 32/32 SUCCESS; [review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7638244957) accepted only beet. [Beet acceptance and execution](../docs/family-food/school2022-next-authority-batch-2026-12-12.md#beet-acceptance). Recomputed manifest a8624f334887ec96c93a27456f6d790928277115 / 48afb9ef8babe723501f1521adc86ff0c6b5052bdf688b4f4ef53458a548f1db, exact policy 84b63122d5de3875063f3ebc345ba6712e87a71a / f0bce0d3426ccf01310a51347dc2164ed57d7412620c8415b18e6baa4c16a8bf, compatibility a2efea8349adabf8cf2bc1513f555399fc7ebf2b / c366936d6e657958a430ff9769d277b60997f9618e141cfed27db788cf662494; all match. Original manifests unchanged; actual installed policy only potato+beet; cabbage and bulgur decisions recorded HOLD. Prior actual ordinary delta +1/12, V2 36 no skip, 233 legacy; new CI/ordinary receipt pending. No new infrastructure or activation.

## 12 декабря — #380: exact target receipts and three authority proposals

`946e584910002d8d74701d5a7965aaf329eb5bfe` 32/32 PASS. Actual V2 receipt 36 tests, ordinary potato 1/1/12/0, next candidate group 17/17 identity hashes and 13 distinct active UUID owners, no source duplicate, zero writes. [Точные предложения пакетного допуска](../docs/family-food/school2022-next-authority-batch-2026-12-12.md): three exact unpinned proposals and all seven subset policy/compatibility hashes. Primary PDF pp14/73/81 and archived card/process/row hashes rechecked; new evidence clarifications only, scientific numbers unchanged. Candidate and accepted potato bytes unchanged. No new approval, no publication beyond potato, new docs/data CI pending.

## 12 декабря — #380: next simple side candidate batch

[Simple sides batch and readback](../docs/family-food/school2022-simple-sides-and-shared-form-batch-2026-12-12.md): verified retained PDF/member and qualification ZIP, visual pp14/81/135, source facts/digests checked; two independent candidate-only records SHA-256 `d835e8219596f028d561473d711bb193dc5dc04f4c7f4e50050cd61950dfb0d2`, 7 source rows and 24 positive fields, 84 UNKNOWN. Target readback test added for cabbage/beet/bulgur, no runtime or policy changes, CI pending. Apple role and chicken branch/process held. No new ordinary publication beyond accepted potato. Full #320 remains open.

## 12 декабря — #380: first actual ordinary disposable DC4 publication

`f39c3dd0abf910ff9ef5ef8d0dbbfdaf6997082b` green 32/32. [Первая штатная публикация](../docs/family-food/school2022-v2-potato-publication-authority-2026-12-11.md#ordinary-production-policy-receipt--2026-12-12): actual ordinary-policy log fresh 1/replay 1/available 12/activated 0, positive test 35 passed no skip; exact 6-table deltas, stable IDs, cold current+historical, 42 UNKNOWN, legacy 233/37+1/407 unchanged; 5671 backend, 643 launcher +2 skip, PR10 33 and A/B identical. [Следующая группа и кандидат капусты](../docs/family-food/school2022-carrot-next-batch-qualification-2026-12-12.md): exact cabbage source/candidate and proposed 10 bindings, 13 route dispositions. No policy change; 0 new publications beyond potato, no activation, no household DB. New candidate data/docs CI pending.

## 11 декабря — #380: exact reviewed potato authority installed

[ACCEPTED](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7634336093) reviewed `aa3a59542bc362bc174e885b34208e513417dc5e`, 32/32 SUCCESS. [Potato authority acceptance](../docs/family-food/school2022-v2-potato-publication-authority-2026-12-11.md). Recomputed and matched manifest SHA-256 0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7, accepted policy SHA-256 eed6489551e9c7d1720916b6af6a51c915698e648b95c2f0c756accf76e0fe07 and compatibility SHA-256 85da75cd8eec84b800612e9cd53be7bbe7c001f840a1df30225b284de54878d7. Only reviewed policy block and exact compatibility dependency changed; manifest/candidates unchanged. Runtime CI and ordinary publication result pending; no activation, no consumer assignment, no merge.

## 11 декабря — #380: Data review P1 artifact preparation

[Data review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632629145) at `f235b1d094c9815184a3261dc04ce085ef6fc28d`: source facts PASS, final authority REQUEST_CHANGES. [Exact potato publication authority proposal](../docs/family-food/school2022-v2-potato-publication-authority-2026-12-11.md): new manifest blob `be80d31530aa0d01fcc1c9f8769c7fe503b9d3e3`, SHA-256 `0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7`, exact 8 marker/locator substitutions, original candidate immutable, 54-code partition and four identity hashes checked. Original acquisition 2026-09-20 and method clarification recorded. Prospective policy blob `5adb4963bdda29947e281c6b15839c966cfb8d43` only proposed; final acceptance pending, actual policy/compatibility unchanged. No ordinary publication, production 0. Input CI {"success":31,"in_progress":1} at inspection; new exact-head CI pending.

## 11 декабря — #380: повторное инженерное ревью и P3

`08f48607683ccdcc9fc6a958435dd6c1e7c43af8`: 32/32 workflows, Core 11/11, backend 5670 passed + 1 skipped / 284 distinct files, launcher 643 passed + 2 skips; 34 V2 + 1 NOT_RUN, 233 legacy, 11 ledger, PR10 33 and A/B unchanged. [P1/P2 accepted](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632309849); [Production-policy test readiness](../docs/family-food/school2022-v2-production-policy-test-readiness-2026-12-11.md). P3 exact table delta and absent unapproved rice assertions added, new CI pending. Production publication NOT_RUN, new production 0, final Data approval HOLD. No runtime or authority change.

## 11 декабря — #380: production-policy test correction

Input `c2c65eba5353113741fc9f95991b115534a49b3a`: 32/32 workflows SUCCESS. [Исправление тестов production-policy](../docs/family-food/school2022-v2-production-policy-test-readiness-2026-12-11.md). Removed dependence of two negative tests and synthetic predecessor setup on permanently empty live policy; added ordinary reviewed-root test with exact cold reads, replay and before/after, skip reason visible in CI. Historical PR body archived. Runtime/authority/manifests unchanged; actual production publication NOT_RUN, new CI pending, independent acceptance still open.

## 11 декабря — #380: shared carrot source-fact review

`2bc933e92bd19d52142f52f0c2f8983a88a20a81`: все 32 workflows SUCCESS. [Пакетная сверка моркови](../docs/family-food/school2022-carrot-shared-form-review-2026-12-11.md): exact retained PDF/ZIP verification; 139/139 matches, 135 routes, 59 cards, 61 distinct rows, including 23 priority occurrences / 22 cards. Candidate generic CARROT supported by R3-B/R3-C and p264; not global equivalence. 13 routes / 5 cards candidate-only reduction of label ambiguity; 54-27з butter process gap, 54-3т sugar process gap, 54-8г further qualification. No independent final approval or new publications; production 0. Docs/state only.

## 11 декабря — #380: exact runtime CI и source-fact checkpoint

`60c22cccbeb09e8f6d3a1e56e68399dafd2b4aa8`: 32/32 workflows SUCCESS, Core 11/11 jobs, Ruff PASS, 34 V2 + 233 legacy tests PASS, #379 37 fresh/replay + 1 held / 407 fields, 33 PR10 tests и неизменные A/B. [Квитанция CI и предметной проверки](../docs/family-food/school2022-v2-review-checkpoint-2026-12-11.md). Повторное получение exact School2022 PDF/ZIP: SHA/CRC PASS, 66/66 лексемы 6 карт, 12 row/6 card/6 process digests, 4/4 creation refs пюре. Повторно сверены две FNS карты и их варианты. Не получено отдельное окончательное independent multi-reviewer acceptance: ordinary publication NOT_RUN, new production 0, activation HOLD. Остальные группы открыты. Только docs/state изменены.

## 11 декабря — #380: независимый кандидат пюре; рис HOLD по форме

Исходный FIC HTML и raw JSON code 66 восстановлены/сверены с Step4 SHA; запись не задаёт шлифовку. Rice 54-6г HOLD_EXACT_FORM_REVIEW: прежние exact-edition R3-B/C связи — evidence для узкой повторной проверки, не универсальная эквивалентность. Пюре 54-11г: 4 исходные формы/существующие identity references сверены; подготовлен отдельный candidate-only manifest revision-2026-12-11-potato-only.json и тест независимой публикации под TEST_ONLY pins. [Доказательства и следующий шаг](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#source-form-resolution-and-independent-potato-candidate). Независимое принятие и новый CI pending; allowlists пусты, production 0, activation HOLD. Не принимать совместный и отдельный manifest для одного ключа; scope #380 unchanged.

## 11 декабря — #380: adversarial restore PASS, Ruff correction

HEAD `5c22b4925cb7e9ae66ef11fdd78f47dafe895ee0`: 31/32 workflows SUCCESS, Core and PR10 A/B workflow SUCCESS. Actual retained replay job 150111638199: 33 V2 + 233 legacy tests PASS, 11 ledger tests, 6/6 identity fingerprints, 0 writes. Only focused-format job 150111638881 failed SIM117 (nested with); combine contexts without changing assertions. New exact-head CI pending. No runtime, data or authority change. Next independent form/manifest review, ordinary publication only after approval. Keep Draft/full scope.

## 11 декабря — #380: DC4 identity receipt 6/6; исправление adversarial fixture

Вход `f93296c4edf9740ebc5e2dbb7f70eb09ad057acb`: actual DC4 6/6 fingerprints, 0 writes; 32/33 V2 tests PASS, один fixture setup rejected by immutable trigger. Исправление только теста и handoff; новая регрессия ожидается. [Квитанция](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#actual-disposable-dc4-readback-and-adversarial-fixture-correction). Production 0.

## 11 декабря — #380: guard точной идентичности ингредиентов (candidate)

Вход `8bd30ac73f3267fcf4feb2449ab10ff2eb8130cb` 32/32 SUCCESS, 284 уникальных файла, 5659 backend, 643 launcher/2 skips, 11/23/233 tests и PR10 A/B PASS. Подготовлены шесть кандидатных identity seals, V2 guard и отрицательные тесты; новый CI pending, подтверждённой production authority нет. [Детали](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#exact-ingredient-identity-guard--continuation-candidate).

## 11 декабря — #380: CI-OPT-1 PASS и проверка двух первичных карт

#383 и его post-merge CI приняты; #380 синхронизирован, на `b1c9b4d528ae73c1aa6f51f511d5bbc0eddcfbdd` CI 32/32 SUCCESS, Core 5659 backend/643 launcher + 2 skips, 284 файла, 11/23/233 focused и 33 PR10 tests, A/B прежние. [Фактическая сверка](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#independent-source-recovery-and-factual-check--2026-12-11-continuation): exact PDF, 24 поля/8 ингредиентных строк подтверждены, исправлена транскрипция процесса, 6 зависимостей дают 818 leads, не новые привязки. Новых production записей и взрослых назначений 0; финальное согласование и текущий CI остаются открыты.

## 11 декабря — решение владельца и продолжение #380

Пакетная квалификация всех соответствующих School2022 утверждена [в #320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521). [Gate #382](https://github.com/Mitronomik/family-food-os/pull/382) ещё требует независимого review и merge. [Результаты](../docs/family-food/retained-source-recovery-audit-2026-12-11.md): 265 карт, 471 ветвь; 84 новых карты / 85 ветвей приоритетной очереди, 6 с однозначными прежними поисковыми связями по всем строкам, не готовые bindings. Пакеты сохранены приватно. Оригинальный FNS430 PDF SHA совпал; 533 значения, 41 порция, исправлено 370 строк ингредиентов. Повторный запуск принятого #379 writer CI PASS. Новых production записей по #380 пока 0; продолжать независимую проверку других семейств и фактическую публикацию после необходимых допусков.

## 11 декабря — проверка восстановленных исходников #380

[Квитанция и 265 dispositions](../docs/family-food/retained-source-recovery-audit-2026-12-11.md). Exact School2022 PDF, 38 проекций #379, 244 уникальные пары, 350 USSR82 IDs / 6179 строк, 214 retained MR IDs и FNS curation ZIP. Новый production результат 0. Запущена проверка штатного принятого writer на изолированной CI базе; review pending.

## 10 декабря — пакетная сверка всех доступных индексов

В review-пакете обработаны 479 v0.3 карт и 1473 ветви, 350 USSR82 IDs, 68 исторических ссылок, 60 PR4 memberships, 39 донорских review references, 2 иных DC4, 41 FNS-430 с 533 показателями и 369 строками. [Результаты и ограничения](../docs/family-food/full-retained-recipe-catalogue-qualification-2026-12-10.md). 1039 записей не являются уникальными блюдами. Локальная сверка первичных архивов и runtime публикация ещё не выполнены, независимое ревью ожидается.

## 10 декабря — пакетная публикация готовых порций School2022

На тех же 51 активных рецептах чтение готовых профилей дало 84 → 491 известных значений. Созданы версии 37 блюд, карта 54-1т удержана. Холодный повтор подтвердил те же ID, полный КБЖУ 0 → 0. [Потребление Nutrition, Planner и Shopping](../docs/family-food/school2022-prepared-nutrition-contract.md#оператор-и-фактическое-потребление).

## 10 декабря — расширение выборки рецептов

Принят контракт [#377](https://github.com/Mitronomik/family-food-os/pull/377), main `47ec4b5891fa31c2b181aae6c6957b736d10934f`. Проверены размеры и SHA всех 1 320 файлов manifest v0.3 и девять закреплённых входов reconciliation. 214 карт МР совпали с ранее сохранённой копией по приложению, номеру и SHA текста. Остальные 265 карт относятся к School2022. Сам аудит новых принятых индивидуальных назначений не дал. [План интеграции v0.3](../docs/family-food/corpus-v03-integration-plan.md)

## 10 декабря — проверка корпуса на main после #376

Два раздельных прохода на 51 и 30 активных версиях воспроизвели прежние результаты побайтно. У 51 есть энергия готовой порции, у шести также другие нутриенты. Полных КБЖУ 0. На сохранённой неделе Shopping V2 воспроизвёл 25 позиций; принятых взрослых обедов 0. [Построчный аудит](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7585616571)

## 10 декабря — точка отсчёта для пакетной квалификации

[#375](https://github.com/Mitronomik/family-food-os/pull/375) доставил чтение пяти строк сырья в трёх рецептах FNS через Recipe Nutrition. По 54 кодам на строку подтверждены 90 количеств, 180 остались UNKNOWN. Прирост полных профилей готовых блюд и новых допущенных взрослых обедов от этого изменения равен нулю. [Границы правила](../docs/family-food/recipe-raw-input-contribution-contract.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7584618395)

## 10 декабря — вклад сырья по #374

На неперсональной базе PR4/PR6 действующий Recipe Nutrition подтвердил пять строк трёх рецептов по двум выпускам Foundation. Два холодных вызова вернули одинаковые квитанции и сохранили байты БД. [Результаты и воспроизведение](../docs/family-food/recipe-raw-input-contribution-contract.md#воспроизведение-внутреннего-чтения)

# 2026-12-10 — жиры и тиамин готовых порций (#320)

На копии с 51 рецептом штатный оператор #372 добавил шесть готовых v3 с шестью значениями жиров и пятью B1. Обе прежние версии доступны по своим пинам. [Проверка и воспроизведение](../docs/family-food/mr-prepared-fat-thiamin-contract.md#воспроизведение-на-неперсональном-каталоге)

# 2026-12-05 — Категории FoodOS и методы USDA (#320)

В копии с 51 активным рецептом проверены шесть новых версий и 22 значения готовой Nutrition. [Минералы готовой порции](../docs/family-food/mr-prepared-minerals-contract.md)

На двух копиях #367 опубликованы три проверенных профиля и 61 значение. Сохранены 96 исторических таблиц и проекции 30/51 рецептов. [Измеренные исходные формы зерна и муки](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#измеренные-исходные-формы-зерна-и-муки)

Внутренний Recipe Nutrition прочитал запечатанный результат штатного оператора USDA на двух синтетических сценариях. Проверены воспроизведение после открытия БД, конкурентное появление binding и отдельной готовой Nutrition. В реальных диагностических наборах 312 и 189 строк просмотрены раздельно, совпадений сырого FDC с 19 кандидатами нет. [Проверки и ограничения](../docs/family-food/recipe-expected-hot-yield-contract.md#реализация-внутреннего-чтения)

Штатный FoodOS-оператор на двух копиях #365 добавил отдельные редакции молока 2% и греческого натурального обезжиренного йогурта. Холодное чтение подтвердило 58 значений и две собственные измеренные порции. Прирост пригодных RecipeVersion равен нулю. [Результаты молочного пакета](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#измеренные-порции-молочных-продуктов-в-foundation)

На двух копиях с #361 подтверждены четыре профиля сухих продуктов, 65 значений и новый код STARCH. Холодный расчёт проверил вклад булгура; энергетическая сверка целого блюда открыта. [Результаты по сухим продуктам](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#сухие-крупы-и-бобовые-как-измеренный-вход-рецепта)

Для 19 кандидатов сверены первичные строки USDA Release 2, методы, проценты и число образцов. Политика источника принята в #362. Для чтения результата в Recipe Nutrition проверены границы 0038, 0039 и 0042; подготовлен проект отдельного контракта. [Контракт потребления ожидаемого выхода](../docs/family-food/recipe-expected-hot-yield-contract.md) · [Контракт USDA Release 2](../docs/family-food/foodos-usda-cooking-yields-release-2.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7438840545)

После #357 подтверждены main и 6/6 post-merge jobs. Для двух групп исключений сверены 538 918 наблюдений. Подробный результат независимых расчётов по первичным выпискам совпал для 8 291 карточки. [Границы и приёмка](../docs/family-food/foodos-category-methods-2026-12-05.md)

Принят контракт #358; #359 увеличил рабочий каталог до 33 FoodOS V2-профилей и 594 значений. На двух копиях #359 проверен пакетный научный проход SR Legacy ASCII, включая 22 395 новых прямых компонентов и 353 научных пересчёта фторида. [Результаты](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

Пакетная запись доказанных пар на двух неперсональных копиях #359 дала пять новых UUID и семь раздельных профилей со 125 значениями при первом чтении с закреплённым SR Legacy ASCII (124 без дополнительного архива). Все 39 квитанций воспроизведены. [Категории и проверка истории](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

На двух копиях после #363 воспроизведены один новый профиль, 25 значений и 44 квитанции. Проверено появление рабочего кода CHOLINE_TOTAL и вклад в три строки реальных рецептов. [Результаты по классу яйца](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#измеренные-порции-съедобных-частей-яйца-в-foundation)

# 2026-12-04 — Пакетная публикация FoodOS V2 (#320)

На двух инициализированных каталогах обработаны 8 291 карточка и 670 858 наблюдений. Получены 29 новых профилей, 544 значения, 2 новых FoodIngredient. Холодное чтение и replay воспроизвели все квитанции для 29 профилей. У салата USDA измерен вклад трёх сырых ингредиентных строк, полный результат готового блюда открыт. [Результат пакетной публикации](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

**Дополнение от 5 декабря 2026 года.** Класс первичных Foundation образцов дал на копии каталога #357 три новых профиля и 45 значений по 15 кодам. На рецептурной копии сохранились 51 исходная проекция и 96 таблиц. [Результаты и источник](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

# 2026-12-04 — Пакетное расширение каталога FoodOS (#320)

#355 слит на main@0c0019b1. Шесть проверок на merge-коммите прошли, второй эксплуатационный запуск восстановил checkpoint. До пакетной записи 8 291 карточка, 183 канонические привязки, 184 профиля в проверенной БД, вклад FoodOS — 5 значений V2 одного профиля. Прирост применимых маршрутов, рецептов с выросшим покрытием/новым выходом и допустимых составных приёмов пищи от #355 — 0. Распределение исключений и основания первой группы приведены в контракте. [Контракт](../docs/family-food/foodos-batch-catalogue-contract-2026-12-04.md)

---

# 2026-12-04 — Обновления официальных выпусков USDA (#320)

На закреплённых полных архивах Foundation и SR Legacy обработчик различает принятые наблюдения, отсутствие строк и исключения. На двух тестовых выпусках изменённое значение калия и новая строка жира допущены автоматически, неизвестный метод белка изолирован. Проверены replay, конкурентные вызовы и сбой замены текущего указателя. При живой проверке ответ Foundation под прежним URL однажды имел SHA-256 `e396b1ffc3ea05d1bdccbcddbfd2a4fcb42f64d37fabdacdd9c35158c4ced817`; соответствующий новый допуск отсутствовал. Сохранён принятый архив `c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a`. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — Публикация профиля FoodOS в каталоге (#320)

Принятый в #353 импорт использован для публикации профиля CUCUMBER / FDC 2346406 в отдельно инициализированном рабочем каталоге. Число профилей выросло со 183 до 184. Штатный V2-калькулятор после повторного открытия БД вернул 169,600000 мг калия на 100 г. Клетчатка имеет статус UNKNOWN. Повторный запуск в другом процессе вернул те же UUID. Исторический current 2026-04-30 сохранён. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — Адаптер SQLite FoodOS v7 (#320)

Адаптер прочитал закреплённый ZIP без сети и CSV USDA. Получены 8 291 карточка, 670 858 числовых наблюдений, 169 маршрутов и 276 направленных связей. В области существующих сопоставлений сырых продуктов 326 полей для 77 продуктов прошли нормализацию. Для курицы, картофеля и моркови воспроизведены 3, 4 и 5 полей. Среди исключений — 10 некорректных чисел и 30 отсутствующих определений. За пределами проверенного сопоставления исходные факты доступны для дальнейшей обработки. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — FoodOS-first (#320)

#351 принят в main@8d2b763b. Проверены ключи трёх представлений и двух таблиц FoodOS. 276 связей карточка–маршрут разрешаются по направлению; 44 из 169 маршрутов содержат retention_code. Числовая сверка #351 применима к закреплённым байтам. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — Научные источники и автоматическая интеграция (#320)

На базе #350 выполнен read-only аудит научных источников. У 8 291 продуктов совпали ID и английские названия с первоисточником; 670 858 числовых величин совпали по проверенным ключам. Применимость остальных слоёв FoodOS и производственная публикация требуют отдельных проверок. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-03 — Предложение Original Recipe Pilot (#320)

Проверены три исходных профиля и действующие границы DATA-CORPUS-V1, Menu-first, допуска карты 303/III и записи основания в миграции 0047. Подготовлен [план одного прогона](../docs/family-food/original-recipe-pilot-2026-12-03.md). Собственные рецептурные измерения, заключения и права на будущие материалы пока отсутствуют.

---

# 2026-12-03 — Принят локальный просмотр Pantry (#320)

Контракт [#343](https://github.com/Mitronomik/family-food-os/pull/343) реализован в [#345](https://github.com/Mitronomik/family-food-os/pull/345). База `e7b5df581495d4a37a60dba690e3da5532c4d7aa`, проверенный HEAD `6557a47f3b4707ea0b109792e1553895745adbfa`, merge `31e5521937b49c605232024de755f43e41eb2cf2`. Дерево main совпало с HEAD. Локально прошли 14 модульных тестов интерфейса, 112 затронутых тестов backend и 28 браузерных сценариев. В PR завершились успешно 24 процесса CI, 35 проверок, ручная пересборка пропущена по условию workflow. Архитектурное и adversarial ревью пройдены до PR и после CI. После слияния на дереве main прошли все 6 браузерных сценариев Pantry. [JUnit и снимки интерфейса](https://github.com/Mitronomik/family-food-os/actions/runs/47071087323/artifacts/15702200568)

---

# 2026-12-03 — Локальный просмотр партий «Дома» (#320)

Приняты #342 с единым заданием для предметной проверки и #343 с контрактом локального чтения Pantry. После независимых ревью прошли 13 проверок задания и 35 проверок контракта, ручной rebuild пропущен по условию workflow. Merge #342 `83e5d8acd3a6b122feed77d211b2fe83e0c3a2e0`, merge #343 `3eaafc4641a89e015035b9cff63443183f1a0e20`. Фактическое дерево main совпало с проверенным объединением. Приёмка взрослого обеда и недели E открыта. [Задание](../docs/family-food/menu-first-expert-brief-2026-12-03.md) · [Контракт](../docs/family-food/early-pantry-read-contract-2026-12-03.md)

---

# 2026-12-03 — Проверены покупки по первичному составному плану (#320)

Внутренняя генерация Shopping V2 по первичной составной неделе принята в #341. HEAD `ff0da247a539d1ffdd8fe66a80e168063c83c42f`, merge `af5eb2eb63f6821ef866b604e15b91ed3e256d45`. Локально прошли 4 887 backend и 645 launcher тестов. Все 28 PR workflows завершились успешно, оба независимых ревью одобрили проверенную версию после CI. Дерево main совпало с HEAD. Фильтры push-проверок не включают эти пути, на коде main повторно прошли все 16 тестов изменения. Положительная приёмка взрослого обеда остаётся открытой. [PR #341](https://github.com/Mitronomik/family-food-os/pull/341)

### Параллельное исследование правил питания · 03.12.2026

Подготовлена публикационная редакция [Rulebook v0.1](../docs/research/nutrition-culinary-rulebook-v0.1/README.md). Матрица содержит 25 правил с одной категорией решения для каждого. Область оставшихся десяти жёстких условий указана в карточках. Для специалистов выделены вопросы технического Gate 2, критерия E и потребительского допуска.

После #347 владелец утвердил ограниченное полномочие по обычной подаче. [Поправка и контракт реализации](../docs/family-food/cmp-02-lunch-implementation-contract.md) сохраняют самостоятельные основания по другим осям.

[Контракт #349](https://github.com/Mitronomik/family-food-os/pull/349) принят в `7fc902df4cfda7a8702edb1d64a90e4928255584`. Проверены 23 процесса CI и совпадение дерева main. Внутренний Planner проверяет закреплённый комплект CMP-02 и независимые основания версий до подбора. В изолированной SQLite проверены новая неделя, точный повтор, конфликт двух редакций, покупки и отказ при отзыве подтверждения выбранной версии. Историческое чтение использует исходный комплект. Полномочия и формы в тестовой фикстуре синтетические.

---

# 2026-12-03 — Принята первичная запись составной недели (#320)

В #340 принят внутренний писатель первой диагностической недели. Проверены действующие основания каждого назначения, точные нутриентные и технологические источники, повтор, конфликт и откат при отказе на COMMIT. HEAD `0f7a28366cdb3671a3ff6f06144d41d32c52c996`, merge `3a61c805df4b9acf5142229b6d5726dfd0517ead`. Прошли 4 871 тест backend, 645 тестов launcher, последние запуски всех 28 процессов CI и два независимых ревью до и после CI. Дерево main совпало с проверенной веткой, все шесть проверок после слияния прошли. [PR #340](https://github.com/Mitronomik/family-food-os/pull/340) · [Проверки main](https://github.com/Mitronomik/family-food-os/actions/runs/46992602030)

---

# 2026-12-02 — Принято историческое чтение по 0047

В #339 приняты проверка основания первой составной недели при повторном открытии базы и восстановление из резервной копии. Проверены обе редакции при одинаковых назначениях, потеря физической родительской записи и сохранение истории после изменения профиля. Для HEAD `2bbb4ef22bc1ebc8f3ae02e909d67b83db6d3430` прошли 4813 тестов backend, 645 тестов launcher и 27 процессов CI. Два независимых контекста одобрили проверенный diff до и после CI. Дерево merge `03017e6b6f6ddc67a867b56a9f9381dad313dfcd` совпало с HEAD, на main прошли все 6 проверок. [PR #339](https://github.com/Mitronomik/family-food-os/pull/339) · [Проверки main](https://github.com/Mitronomik/family-food-os/actions/runs/46912492409)

---

# 2026-12-02 — Чтение исторического основания (#320)

Миграция 0047 принята в ce13f8ef044d197b280d513899bb664770d2e578. Для проверенного 5f267b9c04e27a5ab92617e842adaae2a738e7c5 прошли 4732 backend и 645 launcher тестов и 32 процесса CI для PR. Оба независимых ревью одобрили слияние. Дерево main сверено, все шесть проверок после слияния прошли. [PR #338](https://github.com/Mitronomik/family-food-os/pull/338) · [Проверки main](https://github.com/Mitronomik/family-food-os/actions/runs/46886013518).

---

# 2026-12-02 — Хранение основания допуска (#320)

Проект миграции #337 принят в c2d319115c24ecaab648951eb5603442e3695dc7. Владелец разрешил реализацию в пределах принятого контракта и поиск альтернативного опубликованного обеда. [Контракт #337](../docs/family-food/menu-first-admission-receipt-migration-2026-12-02.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7343640171).

На искусственной копии 0046 проверены перенос истории MealPlan и Shopping V1/V2, нулевой backfill и восстановление штатных резервных копий до и после обновления. В независимом ревью воспроизведено обновление между чтением маркера и схемы. Согласованный снимок и повторная проверка под блокировкой писателя покрыты отдельными тестами на двух соединениях. Полная приёмка первичной недели дополнительно требует записи и проверки оснований конкретных назначений.

---

# 2026-12-02 — Проект миграции основания допуска (#320)

#336 слит в ef9e326dbcd7750c5f72776e0b2494a2268beb10. Два независимых контекста одобрили актуальный HEAD после 23 успешных прогонов, состав merge и дерево main сверены. Владелец разрешил проектирование миграции. [Контракт миграции](../docs/family-food/menu-first-admission-receipt-migration-2026-12-02.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7341180819).

---

# 2026-12-02 — Первичная запись составной недели (#320)

Пакет #335 слит в 40939db6a8578e4dd0e7f855c2756e9627cbb41b. Все 23 прогона CI успешны, два финальных независимых ревью одобрили проверенный HEAD 98a958bcd0a60db889a70dafd51aa2dba64313ef. Дерево и родители main проверены. [Контракт](../docs/family-food/menu-first-fresh-boundary-2026-12-02.md).

---

# 2026-12-02 — Пакет одного взрослого обеда (#320)

#334 принят в ce50d9728a9e48575a7b9a4b59b385cf7badbe78. Зафиксирован пятничный обед для взрослого, расчётная порция 229 г. В двух каталогах #333 найдено 0 из 4 точных RecipeVersion. [Пакет](../docs/family-food/menu-first-adult-lunch-pack-2026-12-02.md).

---

# 2026-12-02 — Menu-first Data Recovery (#320)

После #333 подтверждён main `1db98ac67b23cb4dd6f4738fd1ff0bc8c7f138c7`. Приёмка E открыта. Новый маршрут исследования зарегистрирован в [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7336822684). [Контракт](../docs/family-food/menu-first-qualification-contract-2026-12-02.md).

---

# 2026-12-02 — Отдельная диагностическая неделя (#320)

[Этап D, #332](https://github.com/Mitronomik/family-food-os/pull/332) слит в `5d3c6fd4ab722fe3dce2200de9a49c51495a72eb`. Два независимых контекста одобрили исправленный отчёт после CI, все 23 проверки прошли. Сверены идентификаторы источников и версии рецептов; новых нутриентных значений в каталог внесено 0. [Отчёт недели](../docs/family-food/composite-week-diagnostic-2026-12-02.md).

---

# 2026-12-02 — Нутриентное покрытие двух компонентов (#320)

#331 слит в `7914f0d46085bfe9d04ccadda95650620dad867d`. Все 27 проверок CI прошли, полная регрессия — 5363 passed, 2 skipped. Оба независимых финальных ревью одобрили проверенный HEAD. В двух картах найдены исходные БЖУ. В опубликованных профилях каждой версии известна только энергия. [Отчёт этапа D](../docs/family-food/composite-nutrition-coverage-2026-12-02.md).

---

# 2026-12-02 — Joint member portions (#320)

[B1 #330](https://github.com/Mitronomik/family-food-os/pull/330) merged at `db28b3a049fa138903d3f33acdff601b7c112ef0` with the reviewed tree of `450b08af65a2922888dc5dc9225629db56fa29ea`. All 27 PR workflows succeeded, full backend/launcher CI reported 5,341 passed and two skipped. The [real catalogue receipt](https://github.com/Mitronomik/family-food-os/actions/runs/46773536607) matched local bytes. Technical selection controls passed and real adult portion/role evidence remains open. [Acceptance](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7330794697).

---

# 2026-12-02 — Composite lunch selection (#320)

[Composite Meal Planning contract #329](https://github.com/Mitronomik/family-food-os/pull/329) merged as `9e3033cc20ad116ef0062ab2dc6b5ad84e9a94b5`. Its tree matches reviewed `8d48078076c8da895d5d99444962b9a330f15615`. All 23 PR workflows passed. Separate architectural and adversarial reviews verified event attendance and the handling of optional unknowns on the final candidate.

---

# 2026-12-02 — Composite Meal Planning (#320)

[Weekly Quality Baseline #328](https://github.com/Mitronomik/family-food-os/pull/328) merged at `03b8a3c956380e82f996f86d56d68a9518401982` after 25/25 workflows. The [owner decision](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7329088679) inserts stages A–E before returning to PR10.

---

# 2026-12-02 — Weekly quality baseline (#320)

[Shopping V2 #327](https://github.com/Mitronomik/family-food-os/pull/327) merged as `d44ec91018bf9a789eca2c1e97673e2a1ec40aa4` with the tree reviewed on `56f65c9e311b4e922bfa9c05ea7ed92a10af37a9`. All 25 workflows passed. Independent post-CI review verified the real-source artifact, dated demand, cold replay and FEFO. [Acceptance](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7326866849).

---

# 2026-12-02 — Real-source Shopping V2 integration (#320)

[Composition Admission #326](https://github.com/Mitronomik/family-food-os/pull/326) merged at `c813e96f599f700f5c6fd8b11f4f27b35a0c20ed`. Its tree matches reviewed `f2581e7c3bb39bd042eaed1df316891e3c82f3ab`. All 5,314 local backend and launcher tests, 28 PR workflows and the [main regression](https://github.com/Mitronomik/family-food-os/actions/runs/46747427854) passed. Independent architecture and adversarial reviews approved the corrected UUID check. See the [acceptance record](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7326333012).

---

# 2026-12-01 — Composition Admission implementation (#320)

[PR #325](https://github.com/Mitronomik/family-food-os/pull/325) merged as `db75bfe73b8fa67a5ab6a574ca2eb2e85c71b5cb`. Its tree matches independently reviewed `548976402920201ee34a94d40fc85e507120e52c`; all 23 PR workflows passed. The [historical Phase 1 report](../docs/family-food/core-integration-recovery-phase1.md) preserves the pre-fix behavior of #322.

---

# 2026-12-01 — Composition Admission source addendum (#320)

[PR #324](https://github.com/Mitronomik/family-food-os/pull/324) merged as `b8412d560a132dd14b0e327431888939613eb724` after both final reviews and 23 successful workflows on `f59ad8ae3339957ab89f03d7cc2867eb0721918b`. The public R1-F card 303, variant III and its accepted catalogue row support review of one bounded source rule. Runtime acceptance and Shopping V2 remain pending.

---

# 2026-12-01 — Composition Admission Contract ([#320](https://github.com/Mitronomik/family-food-os/issues/320))

[Governance PR #323](https://github.com/Mitronomik/family-food-os/pull/323) merged with explicit post-review owner authorization. Main tree matches reviewed `1d0958d20e527b7e3995951a49de54fc19d8ad0e` (23/23 PR workflows successful). In a disposable DC4-A3 fixture, the [composition contract preflight](../docs/family-food/composition-admission-contract-2026-12-01.md#evidence-and-implementation-disposition) found 58 active recipe versions with ingredient rows and zero versions with row-specific composition bindings. Persisted-set guarding fits the existing UoW. The proposed real positive uses authoritatively empty member preferences and preserves UNKNOWN nested coverage. Actual persistence of that case awaits implementation.

---

# 2026-12-01 — Delegated Engineering Autonomy ([#320](https://github.com/Mitronomik/family-food-os/issues/320))

[Phase 1 PR #322](https://github.com/Mitronomik/family-food-os/pull/322) merged as `7b0ab82197e36712393b0bca25bf4cb93171999b`. Its final HEAD `b4657fce6e4b26a69dea11a1e13f1a72dac53bb2` had 25 successful pull-request workflows. [#317 pilot acceptance](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7307055500) rests on the local operator report. Qualified decisions remain NOT_PROVIDED and NO_GO_TO_CORRECTION_PUBLICATION holds. Proposed [governance rules](../docs/family-food/agent-git-pr-workflow.md#delegated-engineering-autonomy) await independent review, CI and owner-authorized merge.

---

# 2026-12-01 — Core Integration Recovery phase 1 (Issue #320)

Accepted main `fbf5c4d1352da8566f70a0273de060e7aeb41fea` (#321 merged). Owner requested next bounded diagnostic. [PR #322](https://github.com/Mitronomik/family-food-os/pull/322) adds developer-only disposable assessment, tests, CI and [report](../docs/family-food/core-integration-recovery-phase1.md); no production/runtime changes. [Actual focused execution](https://github.com/Mitronomik/family-food-os/actions/runs/46629634757/job/142580444680) on `300f668b0af1b95826393537f327bac28e5855b3`: 2 PASS, JSON artifact uploaded; Ruff I001 import formatting only failed, corrected, new exact-head CI pending. Actual 7/14 real Planner week; persisted beef exclusion applied to A in replan; legacy composition blocked by unreviewed allergens (14 rows / 12 foods). Separate synthetic control exposes missing authoritative persisted exclusion read (empty caller map reaches guarded insert boundary, explicit code rejects, no write). No real Shopping V2 run. Both source recipes have prepared energy only (1/54 nutrients); no reviewed course/physical/full Nutrition readiness. All assessment DB bytes and dump unchanged. Evidence Registry #317 closed; NO_GO_TO_CORRECTION_PUBLICATION and all release gates unchanged.

Stop at diagnostic review. Proposed next step is ONE bounded docs-only cross-context admission contract after owner acceptance: authoritative UUID sets plus commit-time guard and exact ingredient resolution, no blanket allergen flags, preserve independent four-axis evidence and V1 public isolation. No runtime, public composed admission, weekly quality baseline or further milestone authorized by this report.

---

# 2026-12-01 — Evidence Registry technical acceptance / next Core Integration Recovery (Issues #317 / #320)

Accepted main: `8ce40610e20023d0fec53aa7f1e98af5e6ab8e4d` ([#319 merged](https://github.com/Mitronomik/family-food-os/pull/319)), reviewed HEAD `4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8`, [31/31 workflows](https://github.com/Mitronomik/family-food-os/commit/4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8/checks), [307 tests / Ruff / AI_ENABLED=false](https://github.com/Mitronomik/family-food-os/actions/runs/46453657465/job/141970640893) PASS. [Simplified pilot approval](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7286155502); [actual local pilot TECHNICAL ACCEPTED](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7307055500) per operator report, Issue #317 closed. 7/7 original files verified/unchanged, FRESH, EXACT_REPLAY zero-write byte-identical DB, read-only COMMITTED and file_verification=VERIFIED, full graph/seals/IDs/times, SQLite Online Backup API and separate local restore with all 7 files and original binding/graph verified. Same disk/account self-check only; no independent private-byte/source verification, no physical-device-loss protection. Independent verification and optional source retrieval NOT_PERFORMED; qualified decisions NOT_PROVIDED; NO_GO_TO_CORRECTION_PUBLICATION. No source DB, production code or catalogue changes reported.

[Core Recovery #320](https://github.com/Mitronomik/family-food-os/issues/320) is next. After reviewed merge of [roadmap PR #321](https://github.com/Mitronomik/family-food-os/pull/321), perform only the bounded read-only source-backed composed-meal / persisted exclusions / Shopping V2 diagnostic in [addendum §3](../docs/family-food/master-roadmap-addendum-2026-11-30-core-recovery.md#3-core-integration-recovery--bounded-after-pilot-acceptance). Use disposable seeded DB, inspect actual current admission predicates, record exact blockers, no blind allergen flag changes, no runtime/persistence/authority/public API changes. Preserve independent four-axis evidence, legacy V1 and historical fixtures. Weekly quality baseline follows separately; then PR10 → PR10-PDF → Gate2. No further Registry automation unless specifically justified and approved.

---

# 2026-11-30 — Evidence Registry pilot and product-first core recovery (Issues #317 / #320)

Accepted main: `8ce40610e20023d0fec53aa7f1e98af5e6ab8e4d` ([#319 merged](https://github.com/Mitronomik/family-food-os/pull/319)), reviewed HEAD `4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8`, identical tree; [31/31 CI](https://github.com/Mitronomik/family-food-os/commit/4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8/checks), [307 tests / Ruff / AI_ENABLED=false](https://github.com/Mitronomik/family-food-os/actions/runs/46453657465/job/141970640893) PASS. Implementation accepted; actual private registration NOT EXECUTED. Owner approved revised route [#320](https://github.com/Mitronomik/family-food-os/issues/320); [roadmap addendum](../docs/family-food/master-roadmap-addendum-2026-11-30-core-recovery.md) documents narrow ordering, pending reviewed docs merge. [Private pilot authorization / task](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7284897224) follows accepted [operator guide](../docs/family-food/pr10-evidence-registry-v1-operation.md).

Only next operational task: actual Candidate A 0045 receipt/proposal/Diff registration in separate 0046 target-scope workspace after approved private storage/access/retention/backup runbook. FRESH/EXACT_REPLAY, read-only reconcile and trace; no original input/app DB mutation, private bytes remain local. Missing prerequisites => BLOCKED. No invented subject decisions, NO_GO_TO_CORRECTION_PUBLICATION. After pilot acceptance, bounded core integration assessment and weekly quality baseline per addendum; then remaining PR10 → PR10-PDF → Gate2. No parallel runtime or release authorization. Future registry automation deferred unless separately justified.

---

# 2026-11-30 — PR10-DATA-EVIDENCE-1 (Issue #317)

На `feat/pr10-evidence-registry-v1` добавлены пять таблиц миграцией `0046_evidence_registry_v1`, выделенная инициализация с тремя маркерами, проверка файлов Candidate A, два отпечатка регистрации и неизменяемая история заявлений. Привязки канонических данных сохранены. Экспортёр и Diff сопоставлены с принятой базой побайтно.

Исторический контур выполнен на `f7c60c4cbdb582136602759978f1395da3d2718f`, Python 3.12.13, SQLAlchemy 2.0.58, FastAPI 0.115.14 и pytest 8.4.2. В отдельной копии синтетическая SQLite и экспорт дали квитанцию 0045. Проверены изменённый и неизменённый проекты, две раздельные области квитанций и 44 существующих теста Diff. Синтетическая приёмка проверяет `FRESH` и повтор через час с байтово неизменившейся БД, подмену входов, атомарность, неопределённый commit, точные ссылки и изоляцию. Локально прошли 155 тестов реестра, исторического Diff и текущего экспортёра с `AI_ENABLED=false`, а также Ruff 0.16.8 для проверяемых файлов. Полная локальная регрессия выявила гонку удаления временного журнала SQLite в конкурентном сценарии. Исчезнувший журнал теперь обрабатывается отдельно от файловых алиасов. Результаты повторной регрессии и GitHub CI фиксируются по HEAD [PR #319](https://github.com/Mitronomik/family-food-os/pull/319).

P2 review correction: CLI reconcile now reconstructs declaration/withdrawal intent from the original private manifest and operation key via the same read-only reference resolution and graph builders as write commands. No lost response/attempt file required; existing transaction service and migration unchanged. Added regressions for both commands, committed/not committed lost acknowledgement, read-only recovery, intent conflict and byte/row preservation. Exact-head tests and CI pending; no actual private pilot or publication authorization.

---

# 2026-11-30 — Evidence Registry v1 contract (Issue #317)

Accepted main: `f7c60c4cbdb582136602759978f1395da3d2718f` (#316 merged). [Real target Diff technical acceptance](https://github.com/Mitronomik/family-food-os/issues/315#issuecomment-7278462225) is operator-reported: two exit-0 identical CHANGES_DETECTED outputs; private bytes and target identity not independently inspected. [Owner agreed bounded scope](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7278663757). Current authorized operation: docs-only [Evidence Registry v1 Implementation Contract Gate](../docs/family-food/pr10-evidence-registry-v1-contract.md), proposed five-table additive registry, private isolated workspace, unverified declaration history, strict scoped identities and registration replay. Independent review, exact-head Docs CI and owner merge required; no runtime until separately authorized. Actual private pilot separate. NO_GO_TO_CORRECTION_PUBLICATION, subject approvals NOT_PROVIDED; no D3, Prep, publication, historical replay or release gate change. PR10 → PR10-PDF → Gate 2.

Review corrections P1/P2 (owner requested): contract now pins historical 0045 fixture generation to #316 merge in isolated checkout/process, separates it from current registry migration, reserves three insert-only app_settings identity keys for explicit new private workspace setup, distinguishes immutable observation times from transient retry checks using intent/manifest seals, and requires exact scoped registration/record identity + digest for references and nullable optional-source gap metadata. Predicted migration incompatibility is not yet executed. These are docs-only changes; fresh exact-head Docs CI and independent review required; no runtime or migration authorized by this PR.

---

# 2026-11-30 — Recipe Diff Candidate A pilot (Issue #315)

Accepted base: `main@8c22d7300eac9436f62dce400e207caad7785ad6` (PR #314 merged, 23/23 CI). Owner authorized [Issue #315](https://github.com/Mitronomik/family-food-os/issues/315). Branch `feat/pr10-recipe-diff-pilot`: offline Candidate A receipt V2 + review-only proposal V1 comparison, private JSON/Markdown/checksum artifacts, pure byte-exact step diff, strict pinned source/Decimal/lineage/authority validation and synthetic regression tests. Owner considers the two Step 4 formulations technologically equivalent; the tool reports text change only and does not infer equivalence or disagreement. See [operator instructions](../docs/family-food/pr10-candidate-a-recipe-diff-operation.md). Exact-head verification and independent review pending; no merge. Target receipt remains CAPTURED_VERIFIED per operator, private; no real target comparison performed. No publication, no successor authority, no migration, no Planner/Prep/other release gate change. Recipe Diff is the only authorized slice. PR10 → PR10-PDF → Gate 2 remains.

PR #316 review correction P2: human-readable review.md explicitly distinguishes disposable synthetic and operator-declared target snapshot context (without independently authenticating provenance); blocked reports do not claim a context. Regression checks both statuses and contexts, unchanged comparison seal and Markdown artifact digest. Prior HEAD `625f9493d8452236c515b1dea0836ff38810db90`: 24/24 workflows, 235 focused tests PASS. New exact-head CI and independent review required. No runtime comparison, publication or authority change.

---

# 2026-11-30 — Первое проверенное свидетельство Candidate A и приёмка экспортёра

По [отчёту оператора](https://github.com/Mitronomik/family-food-os/issues/313#issuecomment-7271479479) на назначенной владельцем цели выполнен экспорт свежего закрытого снимка: `CAPTURED_VERIFIED`, `PREDECESSOR_MATCH`, код 0, схема `0045_household_member_food_exclusions`. Подтверждены текущая `SOURCE_VERIFIED` v1 и привязанная к ней запись о пищевой ценности; оператор проверил `complete.json`, SHA-256 обоих файлов и `content_sha256`. Снимок и полный отчёт хранятся в приватной среде и независимо в GitHub не перепроверялись.

Экспорт выполнен из `dcad57d4b57e1872121261a3792eb63c2f284207`, merge-коммита [PR #312](https://github.com/Mitronomik/family-food-os/pull/312). [Техническая AI-приёмка по поручению владельца](https://github.com/Mitronomik/family-food-os/issues/313#issuecomment-7271880619): GO / ACCEPTED, [24/24 CI workflows](https://github.com/Mitronomik/family-food-os/commit/644864658375f514fdceca7b672565e37558d6a1/checks) SUCCESS, [194 теста R2-C](https://github.com/Mitronomik/family-food-os/actions/runs/46034484138), Ruff, scope/whitespace, Docs verification PASS. Git tree проверенного HEAD и merge одинаков. Локальные тесты в ходе этой приёмки повторно не запускались. [Issue #313](https://github.com/Mitronomik/family-food-os/issues/313) закрыт как completed.

Независимое человеческое предметное заключение этим не заменяется. Публикация преемника — `NO_GO_TO_CORRECTION_PUBLICATION`, предметные решения — `NOT_PROVIDED`. Recipe Diff — следующий отдельный scope для согласования после приёмки docs-only PR #314; runtime не начат. Все остальные PR10 и release gates сохранены.

---

# 2026-11-27 — Регрессия удаления неизвестного продукта в PR #311

Проверены два случая. При недоступных сведениях и отсутствующем русском
названии строки защищены от удаления, остальные правки сохраняются вместе
с исходными ID. Повторная загрузка открывает удаление только для опознанных
строк и сама запись не выполняет. После конфликта можно явно отменить
неуточнённые новые добавления, сохранив остальные правки и прежние ID.

6 тестов Node.js, 22 Playwright-теста, typecheck, lint и сборка прошли
локально. [Порядок проверки](../frontend-next/README.md).

---

# 2026-11-27 — Исправления по независимому ревью PR #311

Регрессии воспроизводят потерю ответа после реального PUT 200 и деактивацию
участника с реальным 422. После согласования редактор сохраняет отмену
исключения отдельным CAS-запросом. При подтверждённой деактивации черновик
остаётся доступен для просмотра, черновики остальных участников сохраняются.
При недоступности проверки статуса повторный PUT блокируется.

Отключение телеметрии проверено в отдельном тесте запуска и production build
без внешней переменной отключения. Оба браузерных сценария прошли после
исправления. Общий локальный результат — 21 Playwright, 5 тестов Node.js и
50 backend-регрессий. [Порядок проверки](../frontend-next/README.md).

---

# 2026-11-27 — Локальная проверка Consumer PWA для PR #311

В [PR #311](https://github.com/Mitronomik/family-food-os/pull/311) обновлены
производственные зависимости и восстановление редактора после гонок и
конфликтов. При повторном чтении проверяется доступность новых продуктов,
а сохранённые исключения с недоступными карточками остаются в выборе.
Действующие backend, миграции, legacy frontend и ADR 0033 сохранены.

Локально прошли 4 unit-теста, 19 Playwright-тестов (включая настоящую
запись в FastAPI/SQLite) и 50 backend-регрессий. `npm ci`, типы, lint и
production build прошли, оба npm-аудита показали 0 уязвимостей.
Chromium проверил 375, 390, 430, 768, 1024 и 1440 px, клавиатурный фокус и
состояния редактора. Сняты настольный и эмулированный телефонный скриншоты.
[README](../frontend-next/README.md) описывает запуск и артефакты CI.

---

# 2026-11-26 — Owner-approved early consumer UI exception

Accepted base: `main@e7cd319d238a4a759ed6a594623079123f255fbf` (PR #309 merged). Owner approved Option B: one internal target PWA shell and adaptive member food exclusions editor before Gate 2, followed by strict return to backend roadmap. See [ADR 0033](../docs/decisions/0033-early-consumer-exclusions-ui-development.md). Current operation is governance documentation only; independent review and owner merge required before runtime. No gate pass, no release, no backend change. After governance acceptance, implement only the approved slice in `frontend-next/`; after its acceptance resume PR10/PR10-PDF/Gate2. No autonomous merge.

---

# 2026-11-26 — Retain inactive member exclusions during edits

Accepted base: main@ec1edce5a1f0baa1c86e184dda89b307cdc83802 (PR #308 merged). Owner authorized the deferred P2 correction before selector UI. Branch `fix/retain-inactive-member-food-exclusions` validates only newly added IDs after the existing scoped CAS check, permitting retained inactive selections without allowing new/re-added inactive IDs. Same migration 0045, UoW, full-set replacement, API and Planner. Regression covers retained inactive editing, replay, stale/unknown/other-member rejection, removal/re-addition, rollback with retained inactive ID. Exact-head focused/broad backend and launcher verification and independent review pending. No autonomous merge. ABA and shared deployment authorization remain open; UI follows only after acceptance.

---

# 2026-11-26 — PR #308 second CI correction

PR #308 second CI correction: 5e0de59 passed focused 49+23 tests, import lint and Shopping API workflow; remaining Ruff diff consists of two assert formatting changes. Partial nutrition broad shard 0: 918 passed, one obsolete catalogue architecture guard rejected existence of the newly authorized read-only API module. Replace file-absence proxy with exact mounted GET-only route allowlist and service read-call/adapter-import guards, retaining prohibition of catalogue mutation. No runtime behavior change, no test deletion, no CI bypass. Exact-head rerun required.

---

# 2026-11-26 — PR #308 CI formatting correction

PR #308 CI correction: on 3c942bdfdda50a5d6a30539cbf64a4271b9f75e2, Household exclusions workflow passed 49 focused and 23 migration/source tests before Ruff I001; Shopping API workflow passed 12 + 42 + 81 tests before Ruff format main.py. Correct import order and formatting only, no changed business behavior or weakened tests. Exact-head rerun required.

---

# 2026-11-26 — PR #308 P2 review correction

PR #308 P2 correction: GET/PUT map typed non-conflict HouseholdPersistenceError to a safe Russian 503 (no-store), with reread-before-retry guidance; conflicts remain 409. Tests inject a DBAPI commit failure in the real write UoW and assert rollback/readback, plus typed read failure. Unexpected exceptions are not caught as CAS conflicts. Retaining inactive IDs while adding active IDs remains a proposed separately authorized persistence follow-up (validate selected minus existing); do not change #307 semantics in this API PR. Exact-head verification pending.

---

# 2026-11-26 — Member Food Exclusions API after #307

Accepted base: `main@634d193a161b2b678102b7075eb58bba1223b813` ([#307](https://github.com/Mitronomik/family-food-os/pull/307) merged). Owner authorized the thin API slice. Branch `feat/member-food-exclusions-api` adds scoped GET/PUT member exclusions and read-only canonical food search/detail, explicit expected-set CAS, bounded UUIDv4 arrays and safe Russian errors. Existing migration 0045, Household service, repository and Planner unchanged. API integration tests cover real persisted selection and next-week RecipeVersion checks, previous-plan preservation, validation, cross-Household scope and rollback. CI and independent review pending; not release-ready. Local no-auth only; shared deployment authorization and ABA limitation remain. No UI, new schema or composed-meal release.

---

# 2026-11-23 — owner expands allergen remediation to entire canonical catalogue

- Owner explicitly rejected a never-ending sequence of 12-food fixes and approved a **systemic complete-catalogue + future-ingestion allergen readiness capability**. Root architecture requires a separate reviewed contract before any new durable attestation identity/migration or publication/revocation behavior; avoid silent source authority updates.
- Phase 1 runtime PR implements **read-only full FoodIngredient inventory**, ALL historical RecipeVersion dependencies and active recipe blocker index with a stable report SHA and review backlog (not capped by list_active). For future proposed review batches, adds generic deterministic **structural preflight** of exact source/form/version/SHA/reviewer scope, but produces `STRUCTURALLY_CHECKED_NOT_APPROVED` and never publishes. On every relevant data/seed change, CI generates a research-only whole-catalogue JSON receipt.
- #299 remains unmerged and its 12 observed blockers are only a subset of the catalogue debt. A reviewed versioned attestation/publisher contract, source-specific review, trust policy, revocation and batch apply are still necessary to actually resolve the problem. No automatic allergen-free claims, no permission to bypass composed MealPlan admission.

---

# 2026-11-19 — PR #298 reviewer P2: School2022 internal kcal discrepancy recorded

- Verified through publicly searchable text of the same School2022 collection: the exact `54-2м` 80 g goulash **recipe card** reports `185.6` kcal, while its **typical-menu tables** report `185.7` kcal. Record `SOURCE_INTERNAL_DISCREPANCY` with `0.1` kcal difference, cause/reconciliation `NOT_DETERMINED`; preserve existing frozen R1-G `185.6` and do not publish Nutrition change or declare a recipe error.
- Source-check CLI/witness and dedicated CI now explicitly state `LOCAL_PINNED_MANIFEST_AND_RESEARCH_WITNESS_ONLY`, external PDF fetched/hashed/visually verified = false and external source authority proven by CI = false. Independent fresh full-PDF hash and visual comparison remain a **separate optional evidence operation**, not silently assumed from local CI. Negative tests block erasure/relabeling of discrepancy or false source authority.
- No schema, public API, recipe publication, physical/role/Prep authorization or nutrition values modified. Await exact-head focused tests/Ruff and independent review of PR #298.

---

# 2026-11-19 — #297 merged; one actual School2022 goulash primary-card check underway

- GitHub confirms [PR #297](https://github.com/Mitronomik/family-food-os/pull/297) merged into `main@73b1628bf2c8cc824cd991e366016f0a38301d7d`. The complete-week evidence inventory remains diagnostic-only.
- Next bounded source/data implementation compares `SCHOOL2022_54_2M_BEEF_GOULASH` R1-G pinned manifest with the published primary School2022 card `54-2м` (printed page 115) using seven actual net ingredient amounts, beef+sauce 80 g output and 185.6 kcal. Includes explicit primary-PDF text provenance, tests against drift/false readiness and reproducible JSON receipt. No rehash of newly downloaded PDF was possible; original PDF/card SHA are prior accepted archive evidence, not newly independently verified bytes.
- Positive numeric crosscheck, if CI confirms it, does not prove scaled family servings, course suitability, safe freezer/Prep or complete 54-code Nutrition; those remain explicit follow-up source/policy gaps. No new production code/schema, source publication, retained PDF, consumer UX or Gate2 authority.

---

# 2026-11-19 — PR #297 review P2 corrections: full week ledger and Nutrition reasons

- Added per-event `non_composition_events` with immutable event ID/date/role/source kind/RecipeVersion pin/actual legacy member Servings, explicitly `NOT_IN_SCOPE` for detailed source/physical/Nutrition assessment; added by-kind counts and full-week accounting. Tests cover 6/7 legacy events, 20/21 heterogeneous legacy events and a genuine persisted `LEFTOVER` obligation.
- Nutrition V2 `UNAVAILABLE` now carries stable `unavailable_reason` codes, distinguishing missing/partial Composition bindings, Prepared-only authority, prepared+composition conflicts and bound authority that is invalid/inapplicable. The conflicting-authority category also blocks a superficially successful Composition calculation. Unexpected repository/data errors still fail closed; no exception string parsing or invented availability. New failure/positive controls.
- Independent external RecipeVersion/source applicability comparison remains `NOT_PERFORMED` and is **deliberately out of scope** here; complete it as next separately bounded data/evidence task after review and owner merge. Tests and exact-head CI re-run required; no source publication or family readiness claim.

---

# 2026-11-19 — merged #296; executable four-axis evidence inventory underway

- GitHub confirmed [PR #296](https://github.com/Mitronomik/family-food-os/pull/296) merged at `main@6885c0ee90c97be6f24fe771c2d0a7962525d256`. No consumer activation; local HTML preview and immutable Shopping V2 arithmetic remain internal diagnostics.
- Current bounded runtime change adds **read-only CLI JSON evidence inventory** of an immutable composed week: source verification/rights/allergen metadata, course-rule structure vs suitability gap, source output mass applicability vs final edible portion unknown, actual RecipeNutrition V2 status/missing nutrient set and exact Shopping provenance. Integration tests include 7-event and 21-event persisted weeks, subprocess replay, household isolation, immutable database and fake-complete-nutrition rejection.
- No real externally reviewed composed week was available in the repository fixture; synthetic tests do not change `NO_GO_TO_CONSUMER_COMPOSED_MEALS`. Await exact-head CI and independent PR review, then owner merge decision; next source remediation must follow the actual inventory evidence, not assumptions.

---

# 2026-11-19 — Option A approved for PR #296; internal UX before inventory

- **Owner decision:** explicitly selected **Option A** after P2-2 review. [PR #296](https://github.com/Mitronomik/family-food-os/pull/296) is permitted as an internal/offline composed-week UX proof before the four-axis read-only evidence inventory defined in merged [#295](https://github.com/Mitronomik/family-food-os/pull/295). The inventory and independent review/owner merge authorization are **not waived**. No public API, real-family admission, new portion/nutrition/Prep authority or product release is authorized.
- P2-1 database-overwrite risk fixed on the same PR branch; direct/relative/symlink/hardlink `--out` collisions fail closed and HTML publication uses temp+fsync+atomic replace. Security/adversarial tests and Ruff passed on runtime-frozen `2fe8b74930d38ac62d6f6c1f399d292ee7c1fafc` (88 focused PASS); broad CI status must be checked before review-ready. No independent review or merge is claimed.

---

# 2026-11-19 — #295 merged; runnable multi-course internal week UX PR #296

- Confirmed [#295](https://github.com/Mitronomik/family-food-os/pull/295) merged into `main@b6af6a851cf1b56aa10a84a5347160574d0f96b7`; docs-only assessment phase complete. Owner directs concrete implementation PRs instead of serial assessment/gate paperwork.
- [#296](https://github.com/Mitronomik/family-food-os/pull/296) implements an executable internal Russian mobile week HTML preview from true persisted 0044 composed MealPlan source and deterministic Shopping V2 quantities, preserving V1 public read isolation. Synthetic 7-day fixture demonstrates ingredient reconciliation and cross-process replay; no real-family source/portion/nutrition claims.
- Focused test/run and broad CI pending at final HEAD; independently review before owner merge. Missing role/physical/complete Nutrition still NO_GO for consumer activation; do not reinterpret preview as accepted full meal week.

---

# 2026-11-19 — PR #294 merged; source/role/physical admission preflight proposed

- GitHub confirms [#294](https://github.com/Mitronomik/family-food-os/pull/294) merged 2026-11-18T20:46:28Z; accepted `main@af501e60911be3a393fa0eb3e2c611dc86b4fa28`. Composition-aware Shopping v1b immutable diagnostic source/Decimal/Pantry/FEFO readback and public V1a isolation are implemented. **No consumer or Prep/physical/Nutrition release is established.**
- Opened bounded docs-only preflight [composed-meal admission readiness](../docs/family-food/composed-meal-admission-readiness-preflight-2026-11-19.md) for independent review: evidence criteria and adversarial tests for pinned source/rights, role/structure, individual physical feasibility, complete Nutrition/downstream contracts. Proposed next operation is **read-only evidence inventory**, not executable activation or source publication; NO_GO unless independent proof exists.
- Historical accepted source/MealPlan/Shopping, PR10 status and roadmap order unchanged. Review and owner merge separately; do not start the proposed inventory or downstream runtime as an implicit side effect.

---

# 2026-11-18 — PR #293 merged; Shopping v1b diagnostic runtime underway

- Confirmed [PR #293](https://github.com/Mitronomik/family-food-os/pull/293) merged at `main@d6fb30fdaed4babc4019dc7b0d007ab947479337`; its V2 provenance/public isolation contract authorizes a separately scoped Shopping runtime PR.
- Draft [PR #294](https://github.com/Mitronomik/family-food-os/pull/294): composed RecipeVersion×exact per-member Serving ingredient scaling, shared-date FEFO and one-time rounding, V2 source/contribution/aggregate ledger, separate guarded diagnostic writer/readback. No migration or production API enablement. Legacy Shopping v1a computation untouched; standard reads and API projectors gate V2 rows.
- Focused seven-day and 21-event SQLite demonstrations, fault rollback, API public read isolation and independent-process replay added. **Exact-head focused/broad/backend+launcher and independent code review remain required; no PASS claimed before final CI.**

---

# 2026-11-18 — #292 merged; next Shopping composition contract gate proposed

- Confirmed GitHub `PR #292 merged`, `main@44adc9bf5cc0013c42d05a43fa1f3ed916f4d47e`; accepted 0044 MealPlan source remains synthetic/diagnostic-only.
- Started **docs-only** next gate for Shopping member-component demand, exact deterministic scaling, V1a historical Shopping preservation, no duplicate Pantry allocation and versioned source provenance. Must be reviewed and merged before runtime.
- Proposed no new migration, no public API/consumer enablement, no financial/nutrition/physical/Prep authority. If schema parity fails, return to contract review.
- PR #293 independent review P2s are reflected in the docs: all public reads and stale fallbacks isolate `shopping-v1b-composition`; existing historical V1 reads remain available. A strict V2 provenance schema requires source/recipe/ingredient/member pins, exact Decimal contribution ledger and deterministic event/item reconciliation. This is docs-only; implementation and final independent review remain pending.

---

# 2026-11-18 — PR #292: composed-readback completeness and validation layering P2 corrections

- A persisted composed DRAFT readback now validates pinned seven-day MealPattern coverage and exact semantic preservation against the prior immutable revision. Corruption regressions delete both an unrelated event and its Servings: a missing entire day (7-event week) or one missing slot while all seven dates remain (21-event week) must fail closed on reread; historical legacy plans keep their previous read behavior.
- Diagnostic admission is now a service use case, `persist_diagnostic_composition_revision(uow, ...)` in `services/meal_plan_composition_revisions.py`. The adapter provides typed source/ingredient/allergen facts and stored rule hashes through driver-independent contracts, and performs a private guarded insert in the same transaction. Domain/service owns source, member selection, rule drift, allergen and hard-exclusion decisions; no SQL imports in services/domain.
- Internal synthetic UoW capability stays default-off; Shopping, Nutrition, Prep, consumer API/UI, and historical frozen Planner evidence are unchanged. Exact-head CI and independent PR review still gate merge; do not merge automatically.

---

# 2026-11-16 — #291 merged; implementation of MealPlan 0044 underway

- Contract gate [#291](https://github.com/Mitronomik/family-food-os/pull/291) merged as `main@4f2a1fbc4b14e336b1bbb44d19183301f0798113`.
- Implementing exactly MealPlan persistence: append 0044, full weekly immutable revision with independent member-component Servings and complete rule snapshot, typed household-scoped UoW readback. No application/API/consumer writer is enabled by default, no physical portion or recipe-role PASS.
- Shopping remains **separate later PR**; old Shopping must not count primary-only recipe or generate an incomplete basket for composed events.
- Verify fresh/replay migration and crash rollback, semantic old-week preservation, exact-head broad tests, then independent review; stop before merge.

---

# 2026-11-16 — PR #291 review P2s resolved in docs gate (not yet merged)

- P2: require immutable **complete** course rule snapshot, canonical JSON, schema version, digest, readback in a different process and rejection of same code/version content drift.
- P2: require new composed DRAFT plan revision to be a **full seven-day immutable week**, remapping every unaffected event/Serving/pin, preserving already-composed untargeted events or failing closed, and changing only the selected lunch.
- Acceptance tests are specified for the future MealPlan runtime PR; this contract PR adds no executable migration, persistence tests or Shopping implementation.

---

# 2026-11-16 — merged #290; persistence contract gate drafted

- [PR #290](https://github.com/Mitronomik/family-food-os/pull/290) confirmed merged to `main@e32ae5ef07937ed4ef545e7f9d77801a6757f7b9`. The model remains non-persistent.
- User requested **one MealPlan persistence PR then separate Shopping PR**, but the current repository `AGENTS.md` requires a separate **docs-only pre-implementation contract gate** before runtime changes to persistent identities/migrations. Drafted `docs/family-food/mealplan-multicourse-persistence-implementation-contract-2026-11-16.md`, proposing new `COOK_COMPOSITION` source kind, immutable child tables, new diagnostic DRAFT plan revision and hard fail-closed Shopping until later integration.
- This step changes only documentation/state; no runtime/migrations, existing fixture/Serving/Shopping quantities or release gates.

---

# 2026-11-16 — #289 merged; first MealPlan-owned draft component model

- [PR #289](https://github.com/Mitronomik/family-food-os/pull/289) merged at c364eb3f5241bb0b7a3af97108ebe1c5d6f0c448.
- New bounded implementation: developer-only, non-persistent typed MealComponent/ComponentServing proposal and version-labelled prototype course rule; validates actual at-home participants/source MealEvent, no replacement of legacy persisted Serving.
- Production multi-component MealPlan, role-suitability, physical portion authority, source Shopping and Gate2 remain explicitly NOT READY; evidence-only bridge from the existing 3-course lunch. No AI or real-family release.

---

# 2026-11-11 — merged #286 and portion feasibility product blocker

- [PR #286](https://github.com/Mitronomik/family-food-os/pull/286) merged to `main@c0bd92d2e671acd6ec5f839b2ca6c769b964acf1`: the water choice remains a local-only prototype, not Pantry/purchase authority.
- Actual accepted technical week has 42 individual recipe-scaling factors (about ×2.03–×6.16); all complete physical Serving feasibility claims remain **NOT_PROVEN** regardless of the technically reproducible energy-only Planner output.
- Scoped next work: **actual source-based portion review artifact**, code/tests/CI only plus status synchronization; no physical serving policy, source recipe mutation, Planner tuning, Gate2 or release transition.
- Next product decision after review should target one specific missing/invalid final-edible-output source and independently applicable portion evidence.

---

# 2026-11-11 — merged #285; local decision for recipe water vs purchase

- [PR #285](https://github.com/Mitronomik/family-food-os/pull/285) merged to `main@7873e1329f0b05a81d2b1dcd2925bd1762561c4b` with source-attributed Shopping and visible WATER warning.
- Next bounded non-release UX change: do not silently treat `WATER=19925.989 g` as a mandatory bottled-water purchase. User must explicitly decide on a *local-only checklist action*. The reported canonical quantity and original empty Pantry remain unchanged; safe suitability/availability is not verified.
- No schema/API, Shopping quantity/service modification, real-family permission or Prep/Gate2 promotion. Exact-head CI/QA required.

---

# 2026-11-11 — post-#284 product-first shopping explainability

- [#284](https://github.com/Mitronomik/family-food-os/pull/284) merged at `main@2c52e8acb3e32c602b4b27155a45b477b40edd97`.
- Read actual process-1 accepted product preview: 37 Shopping items, including `WATER=19925.989 g` from structured source ingredients; purchases currently include water because generic Shopping has no accepted household water-supply policy.
- Scope: retain existing amounts/engine, expose per-event source attribution in read-only synthetic HTML; strict Decimal gross reconciliation, explicit event-level explanatory rounding, water purchase uncertainty. No source publication/Prep/Gate2 changes.

---

# 2026-11-11 — merged #283, first mobile-view internal prototype

- [PR #283](https://github.com/Mitronomik/family-food-os/pull/283) merged to `main@c6b0976a1d75a86a6ca8da84e7341df53b3817f9`. Original technical synthetic Planner/Shopping week remains 7 days, 21 MealEvents, 42 Decimal recipe-sharing factors and 37 Shopping rows, with price/Nutrition/Prep gaps explicit.
- Bounded next product step is an offline, self-contained HTML view for human evaluation: mobile cards, week/purchases sections, local-only checkboxes/search and source-preserving upward shopping display rounding, exact raw quantity appendix. No new household/recipe/stock truth, API, database, real-family authorization or Gate2.
- Pending exact-head CI and independent review/owner merge.

---

# 2026-11-11 — PR #282 closed; internal product preview work

- Owner-directed [PR #282](https://github.com/Mitronomik/family-food-os/pull/282) closure: SUPERSEDED / NOT MERGED. Product-first prioritization chosen over further generation-context preflight.
- New bounded implementation derives a **human-readable seven-day menu + actual generic Shopping quantities** from the same persisted, accepted synthetic PR10-FF source week. Must preserve frozen A/B and V1 semantics, complete 42 Serving factors, UNKNOWN price/complete Nutrition, empty Pantry, non-executable Prep, and fail closed on mismatched readback. CI artifact / independent review required before merge.
- No Gate2 or real-family promotion; source/process/Step approval and storage authority remain missing.

---

# 2026-11-03 — PR10-A1 persisted read-only integration proof (PR #281)

- [PR #280](https://github.com/Mitronomik/family-food-os/pull/280) merged: accepted `main@fb1840edf7391aeb97261b03949ff8510080c02b`; Candidate A immutable correction contract remains a separate `NO_GO_TO_CORRECTION_PUBLICATION` data-quality task, not a blocker for read-only A1 integration.
- [PR #281](https://github.com/Mitronomik/family-food-os/pull/281) introduces **synthetic isolated SQLite integration tests** exercising authoritative Planner v0.5, persisted MealPlan/Servings, read-only repository snapshots, Shopping gross/FEFO Pantry net, and pure Prep A1 with unresolved/zero tasks. All fixture writes occur *before* read-only proof; relevant SQLite tables' dump before and after calculation must match.
- **Authority limit:** member exclusion sets and semantic ordinals originate from explicitly captured test-generation context and are checked against PlannerTrace and Household/member/plan revision. They are **not inferred from random UUID, profiles or reconstructed from persisted MealPlan**. The general production service still lacks independently durable generation-context/ordinal readback; no new authority or persistence is added in this task. Final acceptance depends on exact-head CI.
- Runtime/fixture gates unchanged: `APPROVED_IMMEDIATE=0`, executable/persistent `NO_GO_TO_PR10_CORE_RUNTIME`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`; accepted 3/7/21/42 fixture remains technical kcal-only. No D3/PrepTask/confirmed stock or retailer/UI changes.

---

# 2026-11-03 — Candidate A successor implementation contract gate (proposal only)

- [PR #279](https://github.com/Mitronomik/family-food-os/pull/279) confirmed merged at `main@f7193dd6c66f11fae82fe874de971f5945b9a1c9`; its `IMMUTABLE_CORRECTION_REQUIRED` decision is accepted as a **recommendation to develop a reviewed successor**, not permission to publish one.
- New [bounded implementation contract gate](../docs/family-food/pr10-candidate-a-successor-publication-contract-gate-2026-11-03.md) specifies exact v1 preservation, real target readback, explicit independent source/nutrition/output basis reviews, atomic one-recipe append + new prepared authority, current-version selection, strict zero-write replay/conflict/rollback, and R2-C historical post-successor adversarial tests.
- **Evidence status:** `CONTRACT_PROPOSED / IMPLEMENTATION_NOT_READY`. No actual target SQLite readback or signed professional/owner correction publication approval supplied. The R2-C replay risk is **code-path inference, not reproduced**. No runtime tests, source publication, recipe data, migration, A/B fixture or production changes.
- `APPROVED_IMMEDIATE=0`, executable Prep `NO_GO_TO_PR10_CORE_RUNTIME`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`; technical energy-only `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` unchanged. Await independent docs review and owner's separate merge decision.

---

# 2026-11-03 — PR #279 Candidate A docs-only correction decision (review pending)

- Accepted base `1b7d307c7de1bb298611e019cc7e233dfa21040b` includes merged [PR #278](https://github.com/Mitronomik/family-food-os/pull/278); prior A1 unmerged labels below are historical.
- [One docs-only decision](../docs/family-food/pr10-core-candidate-a-immutable-correction-decision-2026-11-03.md) records verified PDF/source and four-step hashes, introduction in R2-C commit `a88ccda5c7cb0472ef663be3ce835836b0d0d7aa` / PR #132, minimal review-only Step 4 restoration, preservation matrix and future atomicity/replay requirements. No supported equivalence rationale was found.
- Recommended `IMMUTABLE_CORRECTION_REQUIRED`; future publication **NOT_READY**. Existing append/prepared-authority UoW mechanisms are available, but old language-only approvals cannot authorize process restoration or automatic nutrition carryover. R2-C post-successor replay has a documented, unexecuted code-path concern requiring no-repair tests.
- Review checkpoint: [PR #279](https://github.com/Mitronomik/family-food-os/pull/279) is **open, not merged**; independently recalculated both Step 4 and two ordered-process SHA-256 hashes match its proposed correction witness. The R2-C replay concern is confirmed as a plausible **code-path inference**, not a tested defect. Candidate A remains `NO_GO` on frozen v1, Candidate B remains `INSUFFICIENT_EVIDENCE` outside this change; no human culinary or nutrition sign-off is claimed.
- Only documentation/state changed. v1, frozen fixture, all runtime gates and accepted pure A1 scope remain unchanged. Source/household/D3 approval is not granted; exact target Step readback remains absent. This decision awaits independent PR review and owner merge; no automatic next phase.

---

# 2026-11-03 — PR10-A1 pure non-executable diagnostic foundation (implementation PR)

- **FACT:** [PR #277](https://github.com/Mitronomik/family-food-os/pull/277) merged at `main@17e9a7b844f9e1709d04d8d2603b8c6827a0ee2d`. Owner subsequently requested bounded implementation of **PR10-A1**; no D3/executable Prep/DB/API/PDF authorization.
- Added pure domain calculator `backend/app/domain/prep_diagnostic.py`: validates MealPlan/member selections and explicit per-member exclusions, verified original RecipeVersion, immutable FoodIngredient/unit/form, computes exact `Decimal` source quantities per real MealEvent, Step hash-only diagnostic references, missing approval/supply as explicit unresolved, stable source/content SHA256, **zero executable_tasks** and `INCOMPLETE` status unconditionally. No mutable Pantry/Shopping/stock state touched.
- Added `backend/app/tests/test_prep_diagnostic.py` and task-scoped `.github/workflows/pr10-a1-pure-prep-diagnostic.yml` to verify heterogeneity, noninteger/base Serving factors, repeated/shared events, unsupported sources, fail-closed rights/unit/quantity/exclusions, no-digit/forged approval not promoting, stable replay and no persistence/network imports. Exact-head GitHub CI receipt should be read before any PASS claim.
- `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` remains energy-only technical fixture; **`APPROVED_IMMEDIATE=0`**, `NO_GO_TO_PR10_CORE_RUNTIME` for executable/persistent Prep, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. D3 and genuine Gate2 source-positive/negative proof remain blockers. Current work is PR only, not merged.

---

# 2026-11-02 — proposed PR10 Product Value / PR10-A1 sequencing amendment

- [PR #276](https://github.com/Mitronomik/family-food-os/pull/276) confirmed merged, accepted `main@ff7a42cb132327177c15e9ea850d8bbc69e5077a`. Owner instructed **docs-only** narrow sequencing change; new [amendment](../docs/family-food/pr10-pure-calculation-sequencing-amendment-2026-11-02.md) reconciles Option B §4–5, PR10-ARCH §4/§9 and accepted forward positive preflight **without** changing Gate2/release authority or Master Roadmap order.
- Proposed after independent review and owner-authorized merge: future **PR10-A1** pure source-backed Decimal diagnostic calculator can be separately authorized **before** `APPROVED_IMMEDIATE`/D3 executable approvals. It may return per-event quantities, trace and explicit unresolved data, but **zero executable tasks**, no stock, schema, API, PDF or consumer instructions. Future A2/D3/PR10-B/C/Gate2 and finished cooked-batch/release keep their own prerequisites; accepted 3/7/21/42 energy-only fixture unchanged.
- Status: **PROPOSED CONTRACT ONLY**, no new runtime implemented or approved. `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`; two-positive-event Gate2 plus negative/all-UNKNOWN rejection unchanged. Next only docs review/merge decision; separately request A1 implementation permission.

---

# 2026-11-02 — current two-Step source/process evidence review (Issue #275)

- [PR #274](https://github.com/Mitronomik/family-food-os/pull/274) merged into `main@1297393a86f020b86a8b3ddbf7b8754e68d99318`; accepted current-week 3/7/21/42 energy-only Planner fixture unchanged.
- Bounded [two-Step review report](../docs/family-food/pr10-core-forward-two-step-source-review-2026-11-02.md) and [machine evidence](../docs/family-food/pr10-core-forward-two-step-review-evidence-2026-11-02.json) cross-check two real selected events' immutable Russian Step1 SHA, expected typed test-only Step UUIDs and real raw-receipt RecipeVersion IDs, source rights and per-member Decimal grain projections. Buckwheat 312.193218 g on 11-03 and corn groats 304.762641 g on 11-08; rinsing water UNKNOWN and not substituted from cooking water.
- **Unproven:** actual independently persisted Step FK readback (derived test-only ID is not readback), original public PDF binary/current-page recheck (fetch timed out), qualified named source/process reviewer, household applicability and distinct practical prep value, D3 signed eligibility publisher/reader and rollback-independent status. **No `APPROVED_IMMEDIATE` authorized**. `GO_TO_QUALIFIED_INDEPENDENT_SOURCE_PROCESS_REVIEW_ONLY` and `NO_GO_TO_PR10_A_RUNTIME`; `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN` unchanged.
- This is only a docs/evidence branch pending independent review/merge. Runtime, source A/B, nutrition, Planner, Prep, schema, Shopping/PDF, historical receipts and safety gates untouched.

---

# 2026-11-02 — PR10-CORE forward positive-data preflight against accepted fixture

- **Accepted main:** `418756bfc16af4b6786226725438d075f7ddd609` after [PR #272 merged](https://github.com/Mitronomik/family-food-os/pull/272). Owner-approved exact technical kcal-only `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` is effective **for that fixture alone**; 51 candidates nutrient-INCOMPLETE and all separate PR10/Prep/Gate2/release NO_GO intact.
- **New bounded [Issue #273](https://github.com/Mitronomik/family-food-os/issues/273):** [actual 21-event forward preflight](../docs/family-food/pr10-core-forward-positive-preflight-2026-11-02.md) reuses original [#269 raw artifact](https://github.com/Mitronomik/family-food-os/actions/runs/41309700338/artifacts/13084512933) and exact frozen A, inventories 21 current RecipeVersion/process hashes, selects exactly two source-reviewed but eligibility-UNKNOWN Step 1 events on 11-03 and 11-08. Decimal projections: buckwheat `8.215611 × 38 = 312.193218 g`; corn groats `5.346713 × 57 = 304.762641 g`. Additional rinsing water is UNKNOWN and **not** derived from cooking water.
- **Result:** `GO_TO_INDEPENDENT_SOURCE_STEP_REVIEW_ONLY`, **not** runtime GO; D3 independently reviewed and revocation-safe eligibility reader/publisher, real current Step binding, kitchen-scale applicability and 3-table Prep migration/UoW are absent. `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. No production code/seed/Planner/schema/AI/Shopping/PDF modifications or invented food facts. Await independent docs PR review/merge.

---

# 2026-11-02 — Owner Acceptance Gate #271: precise PR10-FF technical fixture (docs-only)

- **FACT:** [PR #270](https://github.com/Mitronomik/family-food-os/pull/270) merged at `1880c76b5891dba6bd8138d0c2a0e64460eb645d`; its [independent review](../docs/family-food/pr10-ff-final-evidence-review-2026-11-02.md) is `PR10_FF_FIXTURE_REPRODUCIBILITY_REVIEW=PASS` (no new Planner run here).
- **OWNER DECISION:** separately and explicitly accepted in project conversation on 2026-11-02, [Issue #271](https://github.com/Mitronomik/family-food-os/issues/271), only the immutable technical energy-only `PR10_FF_FORWARD_3M_7D_V1`, A SHA `d160b995...`, B SHA `9a9260a4...`, V1 semantic SHA `45c8773b6bd51fdb9f69f8c887dc2c66ae8a7674756b4787e72995a6d84df5e2`, normalized-input SHA `5f812e41...` and provenance SHA `6e03e038...`; see [full owner decision/pins](../docs/family-food/pr10-ff-owner-fixture-acceptance-2026-11-02.md).
- **PROPOSED effective state after reviewed docs PR merge:** `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` solely for this frozen, synthetic 3/7/21/42 kcal-only evidence. Accepted main is still `NOT_PROVEN` before that merge. All separate `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN` preserved. No PR10-A/D3/Prep/Gate2/release authorization or code/source modification.

---

# 2026-11-02 — independent final review of accepted PR #269, docs-only reconciliation

- [PR #269](https://github.com/Mitronomik/family-food-os/pull/269) **merged** into `main@366f40d9dc3a69b44e2262e18d6a4b407b0371de` (2026-11-02T09:36:45Z); Issue #268 closed. Frozen input PR #267 remains accepted and byte-unchanged.
- Independently downloaded [raw workflow artifact #13084512933](https://github.com/Mitronomik/family-food-os/actions/runs/41309700338/artifacts/13084512933), independently validated original ZIP SHA, process-1/2 raw hashes, 3/7/21/42 authentic persisted FK/portion/RecipeVersion/roles/exclusion facts and SHA256 of the **V1 semantic week** `45c8773b...`, **V2 working normalized input** `5f812e41...`, **V2 provenance** `6e03e038...` across separate processes. Confirmed 26/26 exact-PR-head workflows SUCCESS and 17 focused tests, Ruff pass. Distinct raw request/trace fingerprints reflect run-local Food/Selection UUID/snapshot fields and do not cause semantic divergence; raw-object byte-identical equality was not asserted.
- [Independent final report](../docs/family-food/pr10-ff-final-evidence-review-2026-11-02.md) records `PR10_FF_FIXTURE_REPRODUCIBILITY_REVIEW=PASS` for energy-only technical fixture, **not** an automatic project gate or permission for PR10/Prep/Gate2/release. Explicit owner fixture acceptance remains pending. This task changes only docs/state, not runtime/schema/seed/frozen A/B.

---

# 2026-11-01 — PR #269 reviewer corrections: direct PlannerRequest and provenance witness

- [PR #267](https://github.com/Mitronomik/family-food-os/pull/267) **merged** as `58e7752733c66d6acaf020c43ec62b1557614a85`; A/B raw frozen input SHA remain authoritative and immutable.
- [PR #269](https://github.com/Mitronomik/family-food-os/pull/269) exact pre-review HEAD `5125b2ac`: 3/3 CI PASS; two fresh real Planner calls produced 21 events / 42 Decimal Servings and identical **V1** semantic SHA `45c8773b6bd51fdb9f69f8c887dc2c66ae8a7674756b4787e72995a6d84df5e2`. Reviewer found nonidentical opaque raw request/trace hashes and incomplete input/provenance proof; **REQUEST CHANGES**, not accepted fixture.
- On #269 branch, added independent same-working-DB B parity before execution, UUID tie-order and run-local mapping witness, versioned provenance + real FK/roles/exclusions checks, cross-process normalized input/provenance comparisons, structured failure report and adversarial mutations. Focused runtime proof on [41309392588](https://github.com/Mitronomik/family-food-os/actions/runs/41309392588) at `e1762568` **PASS** (17 tests, Ruff, true two-process persisted real Planner). V1 semantic SHA unchanged `45c8773b...`; V2 normalized B parity SHA `5f812e41...` and provenance SHA `6e03e038...` match. Raw request/trace fingerprints still differ; per-run selection/Food UUID differences documented, stable candidate tie/member ordering confirmed. This is review evidence, NOT automatic fixture acceptance or authorization to merge. Nothing merged, A/B/Planner untouched.

---

# 2026-10-30 — synchronized PR #267 with accepted main after #266 merge

- Verified [PR #266 merged](https://github.com/Mitronomik/family-food-os/pull/266) into `main@8368c7bdf74037afaf02b53b561935e29ecb0304`; kept all its source/materializer/test/workflow changes. Integrated [PR #267](https://github.com/Mitronomik/family-food-os/pull/267) as a **two-parent merge commit**, rather than replacing main's implementation or state history.
- Reconciled three overlapping `state/*` documents by adding this current #267 sync note atop **all** main content; retained exact A (blob `27f6ea82...`) and B (blob `d2dd9398...`) raw JSON, independent freeze pin-record and scoped owner-decision bytes. No source/Planner/runtime changes introduced by #267.
- Next: exact-head CI / raw SHA verification, independent #267 merge decision. No real 3/7/21/42 Planner generation, Prep or Gate2 permission.

---

# 2026-10-30 — PR #266 follow-up P1/P2 semantic/authority review corrections

- Against prior HEAD `5d7ed1ac`, corrected [PR #266](https://github.com/Mitronomik/family-food-os/pull/266) validator with full PlannerConfig/calendar, member reference-energy truth, all candidate ordered source/rights/nutrition/kcal rows and admissions via **independent fresh SQLite RecipeNutritionV2**; source A fully checked against source stages.
- Added **actual Git blob SHA verification** for 30 accepted critical seed, Recipe, Planner, nutrition, target-energy, source/identity paths; `SOURCE_COMMIT` text alone cannot pass. Expanded fail-closed tests to **17**, including modified B + newly matching B SHA, source drift, reordering, hidden pantry/history, changing reference energy/roles/weights.
- [Focused CI #41068645092](https://github.com/Mitronomik/family-food-os/actions/runs/41068645092), runtime HEAD `20de7b412b06`: **17 PASS, Ruff lint and format PASS**; two input-only CLI processes produce unchanged byte-identical raw A/B, [artifact #12984476386](https://github.com/Mitronomik/family-food-os/actions/runs/41068645092/artifacts/12984476386). Observed SHA A/B remain **not independently approved**. No Planner output or gate escalation.

---

# 2026-10-30 — PR #266 repeatable source/input A+B proposals, no Planner week

- [PR #265](https://github.com/Mitronomik/family-food-os/pull/265) merged as `0d390bdf0d620f711916287cf0d656aa9c8a6844`. [PR #266](https://github.com/Mitronomik/family-food-os/pull/266) implements test-only 12-stage 51-v1/7-v2 A and full source-backed B with synthetic 3 members, 42 accepted role opportunities, 51 current eligible candidates, live reference-energy and nutrition/rights/Step truth, separately recorded ephemeral UUID witness.
- [Independent pre-generation repeated CI 41062669466](https://github.com/Mitronomik/family-food-os/actions/runs/41062669466): two Python processes/fresh SQLite databases, raw A `d160b995b680d11cf9e04f3f97c0d01cd1c65ecd2518e685b8e3cfa783e0a885` and B `9a9260a4a8d849fa4284ff64b861d8c2db74d15777b04ca5d3741d25f1f0089f` exactly equal across runs. 2 focused tests, Ruff lint/format PASS; [artifact #12981151175](https://github.com/Mitronomik/family-food-os/actions/runs/41062669466/artifacts/12981151175) expires 2026-11-29. **Observed SHA, not owner pins; no Planner generation.**
- See [full acceptance matrix](../docs/family-food/pr10-ff-forward-input-materialization-evidence-2026-10-30.md). No A/B owner acceptance, 21/42 real proof, Gate2 or release authority. NO_GO remains.

---

# 2026-10-30 — PR #263 accepted; bounded forward input freeze review proposed

- Verified [PR #263](https://github.com/Mitronomik/family-food-os/pull/263) `merged_at=2026-10-30T12:39:04Z`, merge `b734656562bca29cfb877e4e2827ff0adb81598f`, on current main. Recipe typed identity seam is available; the full Planner input / two independent generated weeks remain **unproven**.
- [Source-backed input review packet](../docs/family-food/pr10-ff-forward-input-freeze-review-packet-2026-10-30.md) identifies verified prior fixture source paths/hashes, a single proposed new date/3-member profile and exact PlannerConfig/role/exclusion semantics, plus explicit independent external A publication and B full logical-input manifest gates before any run.
- Scope is docs/state only, with no Planner or data run. The current 51-v1/7-v2 QA self-pinned manifest is **not** owner-approved independently frozen forward input; candidate/rights/nutrition/current target-energy completeness remain OPEN. No result hash, Gate2 or release signal promoted.

---

# 2026-10-30 — PR #263 independent follow-up P1/P2 corrections delivered

- P1: blocked mixed provider scenario where an existing canonical Recipe with random UUID and zero RecipeVersions could otherwise acquire a typed Version. Guarded opt-in preflight, reconcile, append and shared Version allocation path; verified no partial persisted write, while providerless legacy append remains allowed.
- P2: DC4-A3 existing-v2 additional corrected seed preflight now only in explicitly enabled fixture mode; ordinary default branch retains prior call sequence and nutrition/rights/replay. New real SQLite regression catches any unexpected corrected-v2 preflight, verifies seven-v2 EXACT_REPLAY and zero writes.
- [Focused verification on runtime HEAD `96ccff16fae3d...`](https://github.com/Mitronomik/family-food-os/actions/runs/41053340733): **36 passed, Ruff check and format PASS**. Added amended focused workflow/test inventory; no Planner/DB schema/source/Prep changes. Final docs-only receipt and remaining required CI still require exact-head check, independent review and owner merge decision.

---

# 2026-10-30 — PR #263 reviewer P1/P2 corrections implemented and focused QA passed

- All four review requests addressed in [PR #263](https://github.com/Mitronomik/family-food-os/pull/263): existing persisted Recipe/Version/Ingredient/Step UUID parity on replay; actual complete 12-stage 51-v1/7-v2 SQLite trusted seed fresh/replay integration; full metadata source/rights/equipment verification of predecessor in UoW; exact closed Recipe/Version/Ingredient/Step manifest allowlist.
- Immutable SQLite cannot be mutated in QA; negative cases inject forged repository readbacks (Step UUID, source-output metadata) without bypassing storage triggers. Invalid keys, missing/extra allowlist and altered v2 remain fail-closed.
- [Exact runtime focused run 41048238795](https://github.com/Mitronomik/family-food-os/actions/runs/41048238795): **34 tests passed, Ruff lint/format SUCCESS**, runtime HEAD `a243287b242b`. Docs-only receipt update after runtime freeze does not change tested backend bytes. Broad and docs verification on final HEAD plus independent review remain.
- No approved current-Planner input manifest, 3/21/42 real two-process proof, Prep/D3/Gate2/portion/safe batch acceptance claimed.

---

# 2026-10-30 — PR #263 resumption after merged publication-binding contract

- Verified [#264](https://github.com/Mitronomik/family-food-os/pull/264) merged as `dc4f2ff41865ce7721dac90b8bc29e4cdce6a0b1`. Integrated accepted main into the existing #263 branch without force-push.
- Added explicit frozen `PR10_FF_PUBLICATION_MANIFEST_V1` loader with independently passed raw SHA/source commit/stage inventory, full `TrustedRecipeVersionSeed` projection, immutable pre-approved key index, DC4-A3 raw artifact Git blob/SHA-256 and old/new Step authority checks; `recipe_version_key_for` as the only added provider method.
- Wired optional provider into existing Recipe constructor and composer, all 12 nested trusted seed modules/22 audited composer calls, preserving default providerless `uuid4` path. Confirmed static source and tests for conditional R3-A/B prerequisites and v1/v2 lineage.
- Added targeted workflow and focused conformance/SQLite/seed inventory tests: first run **28 passed**, then lint failure, which was corrected; exact HEAD verification required. Does **not** establish independently approved full pre-run manifest, two-process Planner fixture or downstream release gates.

---

# 2026-10-30 — PR #264 P2 manifest loader follow-up recorded

- Independent review P2 acknowledged as **non-blocking for docs-only #264**, but a **mandatory #263 implementation acceptance**. Added [§3.1 loader/completeness requirement](../docs/family-food/pr10-ff-publication-key-binding-amendment-2026-10-30.md): externally pinned test-only manifest; allowlist + complete trusted-seed/publication/lineage evidence; immutable snapshot, closed 12/22/7 coverage and negative tests. Current `ManifestPinnedFixtureIds(approved)` alone is insufficient for `recipe_version_key_for`.
- No production/provider/seed/runtime change and no authority for #263 resumption or Planner fixture proof. Independent #264 review + owner merge decision still required.

---

# 2026-10-30 — PR10-FF publication-key bridge amendment prepared for review

- After merged [#262](https://github.com/Mitronomik/family-food-os/pull/262) and blocked draft [#263](https://github.com/Mitronomik/family-food-os/pull/263), owner authorized **only docs-only amendment drafting**.
- Source audit found the trusted correction artifact/old/new Step evidence in `dc4_a3._publish_one`, but absent `correction_revision_sha256` and predecessor semantic key from `TrustedRecipeVersionSeed` passed into `FoodRecipeCatalogueService._new_detail`. Proposed one manifest-backed read-only provider `recipe_version_key_for`, detailed lineage/rights/live UoW/normal-path tests, and exact SHA for accepted seven-correction artifact in [amendment](../docs/family-food/pr10-ff-publication-key-binding-amendment-2026-10-30.md).
- Docs-only: no API/seed/schema/Planner/runtime changes, no new fixture or acceptance signal; independent review and owner protocol decision remain pending.

---

# 2026-10-30 — PR #262 exact-HEAD contract key-schema clarification

- Follow-up to owner P1/P2 review: independent SHA256→v4-shaped UUID conformance recalculation matched both pinned vectors. Tightened the same docs-only [typed ID contract](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md) to fix complete six-kind semantic key schemas, pre-frozen process evidence and operation-scoped Household/Member ID factories (not invocation-order counters). No code, schema or runtime tests changed. Review/owner decision and all PR10/Gate2 release blocks remain pending.

---

# 2026-10-30 — PR #262 two P1 / one P2 docs-only review corrections

- Owner review requested changes for [PR #262](https://github.com/Mitronomik/family-food-os/pull/262). Updated the same [test-ID contract](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md), without production code changes: exact version-4-shaped SHA256 digest derivation and two independently checked vectors; complete seed callsite/signature/default-path matrix; DC4-A3 valid corrected v2 append and replay distinguished from conflict.
- **Current architecture verdict unchanged:** explicit owner approval required before changing any normal service/composition/seed signature, regardless of compatible defaults. No new forward Planner fixture, two approved Prep actions, D3 or Gate2 proof; no merge. Await exact-head verification and independent re-review.

---

# 2026-10-30 — PR10-FF-ID-CONTRACT owner review gate, no runtime changes

- Verified [PR #260 merged](https://github.com/Mitronomik/family-food-os/pull/260) to `main@c631daa523531474a2e1e4a809fb56e81c37e468`; forward preflight remains `NO_GO_FORWARD_FIXTURE_IMPLEMENTATION_WITH_CURRENT_UNSTABILIZED_SEED`. Historic PR #196 baseline and #246/#254 negative proofs unchanged.
- [Issue #261](https://github.com/Mitronomik/family-food-os/issues/261) and [docs-only typed test identity contract](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md): 12 trusted seed stages/22 composer sites, RecipeVersion/member ordering, source/provenance and version history, and required domain UUID **v4** validation. Proposed key-based deterministic **test-only v4-shaped** IDs explicitly require separate owner approval for any added optional production-facing API signatures. Normal `uuid4` default preserved as mandatory future verification, not claimed today.
- Future two separate fresh DB/real Planner full 21/42 semantic equality, two independent `APPROVED_IMMEDIATE` steps, D3/Gate2 and `SAFE_BATCH_READY`/`PORTION_RELEASE_READY` remain unproven. Scope limited to docs/state proposal and independent review, no code or merge permission.

---

# 2026-10-30 — forward fixture implementation preflight, no runtime

- Verified [PR #258 merged](https://github.com/Mitronomik/family-food-os/pull/258) into `main@b73f060196aa2bb042f94395888390e0c338b979`; the accepted forward contract retains historic PR #196 and #246/#254 evidence while changing only the technical fixture comparator and D2 `B<A` proposal entry.
- Created [Issue #259](https://github.com/Mitronomik/family-food-os/issues/259) and scoped [preflight](../docs/family-food/pr10-fixture-forward-implementation-preflight-2026-10-30.md): immutable logical input manifest, ID/seed tie-order witness, two independent real Planner persisted readbacks with exact 3-member/7-day/21-event/42-Serving UUID-free semantic identity, negative/tamper and batch/portion/D3 preservation.
- **Current readiness:** `NO_GO_FORWARD_FIXTURE_IMPLEMENTATION_WITH_CURRENT_UNSTABILIZED_SEED` based on merged #254 actual two new runs yielding different semantics; no new candidate week, stable test-only ID provider, positive Step eligibility, Gate2 or production code. Require separately reviewed owner decision before any seed/composition API seam or runtime PR.

---

# 2026-10-29 — PR10-FIXTURE-FORWARD Issue #257 docs-only proposal

- Verified [PR #256 merged](https://github.com/Mitronomik/family-food-os/pull/256) as `f29f2279fa92d5b9d2854105007fb124460b4466`, including accepted historical request/ID-seam limitations; merged #254 two-process negative receipts and archived original PR #196 raw/hash remain untouched.
- Under [Issue #257](https://github.com/Mitronomik/family-food-os/issues/257), drafted [forward current-Planner fixture amendment](../docs/family-food/pr10-fixture-forward-contract-amendment-2026-10-29.md): explicit conditional Option A §§2–6, D2 entry condition and Option B §2 historic-fixture default supersession **only for technical reproducibility**. Retains D2/D2-FD safe batch scope, genuine 3/7/21/42 two-process Planner receipts, anti-cherry-pick, source/Step/rights/Decimal checks.
- Positive action subgate remains **two independently approved current `APPROVED_IMMEDIATE` Russian same-day tasks on two different generated `COOK_RECIPE` MealEvents**; D3 anti-rollback, Gate2 full chain, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN` unmodified. Docs-only, no fixture/week/runtime/output code generated. Await Docs CI and independent review; **no automatic merge**.

---

# 2026-10-29 — separate PR10 Option A historical input parity/ID seam decision

- Verified merged PR #254 as authentic negative 2-run Planner evidence; original positive Issue #252 remains OPEN. Accepted baseline `main@8a096a4f74711d04bcc2abb8ddbf91ce4086ef15`.
- [Issue #255](https://github.com/Mitronomik/family-food-os/issues/255) and [docs-only Decision Gate](../docs/family-food/pr10-option-a-historical-input-parity-id-injection-decision-2026-10-29.md) independently enumerate original literal receipt vs historical-source-derived `PlannerRequest` inputs vs UNKNOWNs; pin original Actions SHA `bd464237…`; identify the 44 v1/7 v2 original active RecipeVersion split, 12 nested Recipe seed modules/22 composer call sites, unkeyed shared ID allocation across Recipe/Version/Ingredient/Step and Household/MealPlan ID owners. No full original `PlannerRequest` snapshot or safe end-to-end test-only injection interface has been demonstrated.
- **Proposed decision only:** `NO_GO_TO_POSITIVE_OPTION_A_IMPLEMENTATION_FROM_CURRENT_EVIDENCE`; require independently reviewed typed fixture ID strategy and historical request parity before authorizing any production-facing composition/seed signature change. No new runtime, schema, data-authority or gate promotion. Draft remains docs-only pending independent review.

---

# 2026-10-29 — Issue #252 first true two-process diagnostic NO_GO

- On accepted `main@794302534a9f02a8452892aef62375daf0a13de2`, owner explicitly authorized starting [Issue #252](https://github.com/Mitronomik/family-food-os/issues/252); opened [PR #254](https://github.com/Mitronomik/family-food-os/pull/254), explicitly narrowed for independent **NO_GO research evidence**. New test-only real Planner two-process harness, 14 adversarial guards, dedicated CI; no production modifications.
- Exact source-code HEAD `900c353fa33ab31f5a221f4c252d797af8e5bfb8` [CI 40897666121](https://github.com/Mitronomik/family-food-os/actions/runs/40897666121): test/lint/format **PASS (14/14)**; two independent actual fresh SQLite PlannerService→persisted readbacks structurally **3/21/42 PASS**, semantically **NO_GO** (0/21 and 1/21 same historical slots). Correct UUID-free run digests `4c1c574c26b5262edd64687cde292f16ecfc262111233bf60ad003cfbd47fb0f` and `a7948dcc11e36131b11cd4397436ba30b9257a5b344d928d6430023258d36f04`, original `731ef32e…` unchanged.
- Complete independently downloaded two run raw JSONs and machine report archived in [versioned evidence](../docs/family-food/pr10-option-a-issue252-two-process-no-go-2026-10-29.md), independently checked against original artifact and GitHub published blobs. Source/Step parity **51/51**, active RecipeVersion UUID parity **0/51**; no sole-cause attribution. Standalone Planner probe exits 3 on negative result, while the later **negative-evidence CI wrapper** independently checks that exit, two full persisted receipts, original external anchor and 51/51 Step content before success; any green result certifies **NO_GO only**, never Option A implementation PASS.
- **Next:** independent QA/Architecture review and owner approval of the smallest *test-only* full seed ID-factory seam and historical input reconstruction if feasible; otherwise explicit `NO_GO_OPTION_A_UNACHIEVABLE_AS_SCOPED`. PR #254 may be offered for independent evidence-only review after full CI; **positive Issue #252 remains OPEN**, and no automatic merge/Gate2/D3/Prep advancement is authorized.

---

# PR #248 integration after PR #246 merge — 2026-10-29

- [PR #246](https://github.com/Mitronomik/family-food-os/pull/246) evidence-only negative fixture drift **MERGED** to `main@36ab339302557aafc2187f9d8a70b035869c8487` after its reviewer P2 state correction and **23/23 successful** exact-head workflows. Historical source comparison remains 3/21/42 structural PASS but zero of 21 matching recipe/date/position slots.
- Separate PR #248 retains the 21×42 original QA-only reference; corrected SHA256 of UUID-free portable `{canonical_code: per_recipe_digest}` to `d19f11a0074d095eaac02fc1d414a1f3d6a5088a884c78d27436984a63023d36` computed from two actual #196/#246 archives. Introduced [six QA regression tests](../backend/app/tests/test_pr10_option_a_process_content.py): source raw checksum, UUID independence, step/source/duplicate tamper. Locally **6 passed**, exact-head integrated CI and independent review still required.
- Archived PR #196 raw original 110511-byte SHA `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec` remains unchanged and reviewer-accessible; #246's merged evidence is not overwritten. No Planner/Recipe/Prep/Shopping/PDF schema/runtime changes. `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME`, D3 and safe-batch/portion-quality gates preserved.

---

# PR #248 P2 process checksum correction — 2026-10-29

- Independently recomputed QA-only V1 `{canonical_code: per_recipe_digest}` SHA-256 from both authentic archived PR #196 and CI PR #246 JSON receipts. **Correct expected value: `d19f11a0074d095eaac02fc1d414a1f3d6a5088a884c78d27436984a63023d36`**. The previous `2e04ea18…` value does not correspond to the documented algorithm; historical week digest `731ef32e…` remains unchanged.
- Updated Option A implementation contract and proposed JSON metadata. Added reproducible `backend/app/tests/test_pr10_option_a_process_content.py` asserting archived raw SHA, 51-source catalogue digest, ignoring transient UUIDs and run-local process hashes, plus four negative tamper cases. **6/6 tests passed locally** on the repo-snapshot synthetic JSON. Exact-head CI must be verified after branch changes.
- Archive of original synthetic receipt is in this branch and immutable by review. No production Planner/Recipe/Shopping/Prep/PDF/schema changes. `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME`. Follow review merge order #246 → synchronize this branch → #248; no automatic merge.

---

# 2026-10-29 — complete original PR #196 synthetic artifact archived in PR #248

- Verified original uncompressed JSON from conversation attachment: **110511 bytes**, raw SHA-256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`; synthetic-only scope, original `gate_decision=BLOCKED`.
- Published [full original receipt](../docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json) and [provenance/verification README](../docs/family-food/evidence/README-pr196-original-synthetic-fixture.md) directly on PR #248 feature branch. Fetched GitHub copy back; its Git blob SHA `e82f147be4f7d1c67fe298ce973a968223910d03`, byte count and independent raw-content SHA-256 all match. The original GitHub Actions artifact expiry is no longer a blocker for **branch reviewer access**.
- Updated [Option A docs-only implementation contract](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md) and proposed 21-event/42-serving JSON reference archival metadata; semantics unchanged. No Planner, runtime, migration, data-catalogue, eligibility or Gate2 changes; independent review and owner decision still outstanding.
- `NO_GO_EVIDENCE_NOT_DURABLY_PINNED` applies only if repository copy disappears or hashes fail. Historical PlannerRequest parity and stable seed ID strategy remain **unproven**, `NO_GO_TO_PR10_CORE_RUNTIME` continues.

---

# 2026-10-29 — PR10-CORE-A docs review fixes (not yet merge-ready)

- Implemented same-branch docs-only response to [independent review](https://github.com/Mitronomik/family-food-os/pull/248#issuecomment-6491422149): archival stop rule, verified 51/51 UUID-free process-content parity vs 0/51 ephemeral `process_hash`, QA-only canonical digest `d19f11a0074d095eaac02fc1d414a1f3d6a5088a884c78d27436984a63023d36`, seed constructor/composition limitations and full historical PlannerRequest input-parity requirements. Canonical 21/42 JSON semantics, source hashes and production code unchanged.
- Downloaded original PR #196 ZIP, checked the only raw JSON member is exactly 110,511 bytes / SHA `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`. Retained a compressed reversible backup in owner's private archive under `/FamilyFoodOS/QA-Evidence/pr196-original-synthetic-fixture-receipt.json.xz.b64`. Repository publication **blocked**; this is not independently accessible evidence and must be resolved before merge. Original Actions artifact expires 2026-11-09 UTC.
- No runtime/DB/Planner/RecipeVersion/Prep/Shopping/PDF changes or gate promotion. `NO_GO_EVIDENCE_NOT_DURABLY_PINNED`; `NO_GO_TO_PR10_CORE_RUNTIME` remains. Exact-head Docs CI must be checked on the latest branch commit; do not claim green before it runs.

---

# PR10-CORE-A — owner selected stable exact synthetic fixture reference — 2026-10-27

- Verified accepted `main@3c4645a27d675bb4464c913785aef3cd88de8681`, #244 merged; #242 closed without merge; [PR #246](https://github.com/Mitronomik/family-food-os/pull/246) was still open on 2026-10-27, with source-pinned 3/21/42 structural PASS but 0/21 recipe-code slot matches; **merged on 2026-10-29** as negative research evidence. User explicitly approved **Option A**, not a new source/MealPlan/Planner architecture.
- Created [Issue #247](https://github.com/Mitronomik/family-food-os/issues/247), [Implementation Contract Gate](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md) and [portable 21-event 42-serving fixture reference proposal](../docs/family-food/pr10-core-option-a-frozen-semantic-reference-proposal-2026-10-27.json). Transcribed all historic source-code/role/date/member ordinal/Decimal values from independently pinned PR #196 source (raw JSON sha `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`) and independently recalculated SHA256 of the ID-free normalized reference, matching external `731ef32e7137740ed5b46a6044a85d8b2f818a847fdc039842460d442df5aeb6`.
- Analyzed current Planner source: equal-score candidate selection uses `RecipeVersion UUID.hex` tie-break; original semantic digest incorporates generated RecipeVersion/Member UUIDs and is **not** portable. Snapshot-only rehydration would not prove actual Planner→MealPlan Gate2 path. Proposed test-only ID factories/seed binding with **unchanged production Planner**, two independent persisted runs against exact 21-slot 42-Serving digest, explicit no-go if infeasible. No source eligibility approval or production implementation.
- PR is docs-only and requires independent review/owner merge before fixture-only implementation; `NO_GO_TO_PR10_CORE_RUNTIME`, `PR10-FD-META=BLOCKED/TIME_UNRESOLVED`, SAFE_BATCH/PORTION_RELEASE gates intact.

---

# PR10-CORE — one-pass 21-event source-step triage for scalable review — 2026-10-23

- Owner approved changing bounded **research strategy** from repeated pair-focused review to a **single complete action-class triage of the existing accepted historical three-member, 7-day 21-event fixture**; accepted Gate2 two-event positivity and D3 source/reader independent approval remain unmodified. Base `main@5e5ee82f90a5f0f3103f96b09ac7a6d166565e3b`; concurrent [PR #242](https://github.com/Mitronomik/family-food-os/pull/242) remains unmerged and out of scope.
- Created [Issue #243](https://github.com/Mitronomik/family-food-os/issues/243) and [complete source audit](../docs/family-food/pr10-fixture21-action-class-review-2026-10-23.md) / [machine source-step inventory](../docs/family-food/pr10-fixture21-action-class-triage-2026-10-23.json). Resolved **21/21 historical COOK_RECIPE codes**, exactly **87** ordered Russian RecipeSteps across accepted source publication manifest blobs/DC4 historic verified RecipeVersion pins; no fresh production MealPlan/Serving read claimed. Heuristic groups **31 numeric, 35 thermal/hot-state, 17 ambiguous/compound, 4 other** after **full 87-step recomputation on 2026-10-27** fixing P2: wheat-milk-porridge Step 2 «довести смесь до кипения» must be heat review. Machine rule and six regression vectors stored in JSON. All are unapproved research-only labels.
- Chose smallest **two distinct MealEvents** for independent source/process/scale evaluation: cottage-cheese casserole first `Творог протереть` (R2-E `TVOROG_5` 139.5 g/source-base) and corn milk porridge first `Перебрать и промыть кукурузную крупу…` (R3-B `CORN_GROATS` 40 g/source-base; rinse water **not** automatically 68 g recipe cooking water). Source text is candidate evidence, **not** `NO_NUMERIC_DIRECTION` approved/PrepTask authorization.
- Proposed repeatable candidate action families and per-version/step source binding under existing independently approved D3; 0 `APPROVED_IMMEDIATE`, no runtime/RecipeVersion/schema/API/migration/Shopping/Pantry/PDF/PWA work. Stop further candidate search unless owner approves a new scope.

---

# PR10-CORE two-step R3-C/R2-B exact evidence and publication handoff — 2026-10-23

- Confirmed [PR #238](https://github.com/Mitronomik/family-food-os/pull/238) merged, `main@22a7f2ab9d94fe395739f0691e5fff3ba3928594`. Owner approved **exactly two first-step source/process/scale reviews**, with no `APPROVED_IMMEDIATE` without independent evidence and no runtime/migrations.
- Created [Issue #239](https://github.com/Mitronomik/family-food-os/issues/239) and one docs/evidence-only task. [Narrative review](../docs/family-food/pr10-core-two-step-source-process-scale-review-2026-10-23.md) + [machine Decimal receipt](../docs/family-food/pr10-core-two-step-source-process-scale-decision-2026-10-23.json) reconcile R3-C salmon and R2-B pollock source/base amounts with the **historical synthetic** three-member Serving factors; PDF **web text** corroboration recorded with original byte/screenshot verification caveat.
- R3-C salmon: first instruction compound prepare/blanch/saute with **unknown oil split** and unreviewed home-scale process. R2-B pollock: onion shred/blanch lacks independent home-scale technique; potential **original PDF tray-height vs published fish-height milk level** later Step4 difference requires Data/Recipe-owner review. Two syntax candidates but **0 independently approved** executable steps; `NO_GO_TO_APPROVED_IMMEDIATE` for both, no arbitrary third source.
- [Publisher/reader handoff](../docs/family-food/pr10-core-two-step-publisher-reader-acceptance-2026-10-23.md) pins exact independent review, trusted immutable eligibility source/status/anti-rollback and negative tests for later review. Not an implemented source publisher or deployed policy. `NO_GO_TO_PR10_CORE_RUNTIME`, PR10-FD-META/TIME_UNRESOLVED and Gate2/release blockers unchanged; docs PR pending CI/review.

---

# PR #238 — P2 anti-rollback docs correction — 2026-10-22

- Applied independent-review P2 correction to [PR10-CORE-D3](../docs/family-food/pr10-core-step-eligibility-d3-contract-2026-10-22.md) §4.1/§5/§6: an independent, durable and monotonically advancing current-status / minimum-policy-revision authority outside the rollback unit must affirmatively authorize the exact eligibility record before every executable task. Old release-local hashes, cached prior PASS and rolled-back readers cannot bypass a later revocation. Missing/stale/unavailable authority or a reader unable to check it => **no executable task**, never a positive fallback.
- Frozen negative test `approved A → revoked B → rollback to A → no executable task`, also no current stale Prep/PDF and no Pantry mutations. Specific durable store/service is **not** chosen; requires separately reviewed implementation/deployment/backup/rollback contract.
- Docs-only review correction, no source publication, PR10 runtime, schema/API, approved positive steps or Gate2 advancement. `NO_GO_TO_PR10_CORE_RUNTIME` and `PR10-FD-META=BLOCKED/TIME_UNRESOLVED` unchanged. Recheck exact-head Docs CI and independent review before owner merge.

---

# PR10-CORE-D3 — exact two-step eligibility governance proposed — 2026-10-22

- Verified PR #236 merged at `main@04da57bd02df493336036ec1f52b9df626c721ab`; prior `NO_GO_TO_PR10_CORE_RUNTIME` remains valid with two candidate-only same-day first steps and no authoritative eligibility.
- Opened [Issue #237](https://github.com/Mitronomik/family-food-os/issues/237) for one docs-only [source/read contract](../docs/family-food/pr10-core-step-eligibility-d3-contract-2026-10-22.md) and [machine review queue](../docs/family-food/pr10-core-step-eligibility-review-queue-2026-10-22.json). Producer/independent reviewer separation, exact RecipeVersion/Step/source hash, rights, suggested numeric classification vs reviewed immediate-action eligibility, trusted immutable local reader/publisher, revocation, source fingerprint, conflict and fail-closed tests specified.
- No classification `APPROVED`, no new executable PrepTask, no new source/publication or mutation; queue status `PENDING_INDEPENDENT_REVIEW`, approved count 0. Subsequent bounded publication/test task only after independent docs review/owner decision; no arbitrary catalog search, PR10-A runtime, migration, source rights change, Gate2/PDF/PWA.
- Existing three-table model, `AI_ENABLED=false`, Decimal, Household/Shopping/Pantry and release restrictions unchanged; `PR10-FD-META=BLOCKED/TIME_UNRESOLVED`.

---

# PR10-CORE-PREFLIGHT — two pinned candidates, NO_GO to runtime pending step review — 2026-10-20

- Verified [PR #234](https://github.com/Mitronomik/family-food-os/pull/234) **merged** into `main@094ded5edfa13874bf63f1bc3b83e18c9218dc67`. Option B stage split is approved in canonical docs: technical Gate2 positively useful same-day Prep, separate mandatory `SAFE_BATCH_READY` and measured `PORTION_RELEASE_READY=PASS` before enrolling any real family.
- Opened [Issue #235](https://github.com/Mitronomik/family-food-os/issues/235) for one **evidence/docs-only** PR10-CORE positive data/schema preflight. Reviewed historical PR #196 3-member fixture (21 events, 42 Servings) and source manifests for 2026-09-16 salmon lunch + pollock dinner; exact step Russian texts match accepted publication specs and member Decimal strings/RecipeVersion/Step pins are retained.
- Positive **leads only**: both source first-step texts have concrete same-day prep operations, no numeric literals, **no independently published eligibility policy**. Result `NO_GO_TO_PR10_CORE_RUNTIME`; zero authorized executable tasks. Three-table design conceptually fits ungrouped same-day tasks; repository latest registered migration `0043`; no new schema, source publication or runtime.
- Next bounded dependency after independent review: two specific step/scale/source-safety reviews and D3-style publisher/read contract if needed; no more open-ended source hunt. PR10-FD-META remains BLOCKED/TIME_UNRESOLVED, Gate2/PDF/PWA and real-family release unchanged.

---

# PR10-OPTION-B-STAGED-GATES — owner authorized docs proposal — 2026-10-17

- Verified PR #233 merged to `main@1c78bf033fecacf87ce62adc35a8bd34a33f4d11`. Existing serving-policy research does not establish a production physiologic bound, and `PR10-FD-META` remains `BLOCKED / TIME_UNRESOLVED`.
- Owner approved **PR10 Option B in project chat on 2026-10-17**; the exact verbatim later instruction is now recorded transparently in [Issue #220 comment #6233466777](https://github.com/Mitronomik/family-food-os/issues/220#issuecomment-6233466777). Approval authorizes **one docs-only PR** for review, not runtime or merge. Drafted [canonical staged-gate proposal](../docs/family-food/pr10-option-b-staged-delivery-gates-2026-10-17.md): technical PR10-CORE/Gate2 must prove real positive same-day source-reviewed Prep work, exact Servings/Russian steps, explicitly unresolved work and an all-UNKNOWN negative gate; safe finished-dish batch/reuse is deferred only to a **mandatory release gate before real households**, not silently waived.
- Reconciled PR10-ARCH/FD-ARCH/D1-D3 and Master Roadmap (including Gate2, Gate3, acceptance fixture and real-family conditions), plus 2026-09-13 addendum. Three Prep tables, Decimal, source locks, Household, Shopping, Pantry non-mutation, D2/D2-FD and D3 boundaries preserved.
- Review fixes on the same PR: release additionally requires a **separate versioned measurable `PORTION_RELEASE_READY=PASS`** for 100% of recipe-based member Servings in a complete seven-day real-service fixture with applicable reviewed policy, and unsupported-member/missing-reference negative tests; merely acknowledging the P1 risk is **NO-GO**. No runtime/schema/migrations/data, Planner semantics or accepted historical fixture changed. Docs-only PR awaiting exact-head verification and independent review. Next *possible* task after review/merge: bounded PR10-CORE data/schema preflight, **not automatic PR10 runtime**.

---

# P1-PLANNER-SERVING-POLICY-SOURCES — effective 2026 norms assessed — 2026-10-17

- Verified [#231](https://github.com/Mitronomik/family-food-os/pull/231) merged as `main@702064b85e8f8d8decbd519a04b8d4204246dd5d`. Research NO-GO for exactly three School2022 source/form/member scenarios persists; it is **not** a catalogue-wide claim.
- Opened [Issue #232](https://github.com/Mitronomik/family-food-os/issues/232) for source-applicability decision proposal: confirmed current `СанПиН 2.3/2.4.4282-26` effective 2026-09-01 superseding `3590-20`; distinguished Appendix 9 child *institutional* portions from school recommendations and adult food-group conditional quantities. No physical physiological safety cap, policy source bytes/hash publication or recipe-scale claim.
- Recorded [human-readable report](../docs/family-food/planner-serving-portion-policy-sources-2026-10-17.md) and [source matrix JSON](../docs/family-food/planner-serving-portion-policy-source-assessment-2026-10-17.json). Pending docs/CI review. No Option A/B choice, no `RESEARCH_READY` or `RUNTIME_READY` advancement, no production changes; PR10-FD-META / Gate2 still blocked.

---

# P1-PLANNER-SERVING-RESEARCH — #229 merged, bounded evidence NO-GO proposal — 2026-10-17

- Confirmed [PR #229](https://github.com/Mitronomik/family-food-os/pull/229) merged at `3c5663b3b87f6f9f83b511d8a9e465a9bc85e60d`. It introduced distinct `RESEARCH_READY` / `RUNTIME_READY` proof requirements, **not** a production portion policy or approved Option A/B.
- Opened [Issue #230](https://github.com/Mitronomik/family-food-os/issues/230) and a small research-only branch. Audited historical DC4 `planner-v0.5` three-member receipt (21 events/42 Servings) and three reviewed School2022 recipe publication source manifests. Preserved exact historical version pins, original/base servings, declared prepared-output g, expected energy and missing physical policy/scaling applicability.
- Proposed scoped `NO_GO` for these **three** recipe identities; no member/event positive physical PASS can be claimed. `RUNTIME_READY` not run, not a global catalogue claim, no source authority or Planner code changed. [Report](../docs/family-food/planner-serving-research-readiness-2026-10-17.md); [JSON](../docs/family-food/planner-serving-research-evidence-2026-10-17.json).
- Pending exact-head Docs verification and independent PR review. `PR10-FD-META=BLOCKED`, `TIME_UNRESOLVED`, Gate2 remain unchanged.

---

# PR #229 — two P2 review-contract corrections — 2026-10-17

- On the **existing** `docs/planner-serving-plausibility-gate` branch, clarified that a user-confirmed portion preference is an independent signal and **cannot** upgrade missing physical-policy evidence to `PASS_REVIEWED_FEASIBILITY`.
- Explicitly separated single-event `RESEARCH_READY` from **full seven-day, three-member** `RUNTIME_READY`; lack of admissible source-backed candidates for the entire week produces a bounded `NO_GO`. Fixture proof and strict Planner runtime are **future gated work**, not performed in this docs-only PR.
- Pending exact-head Docs CI and independent review. Option A/B not owner-selected; previous PlannerVersions, Recipe/Nutrition/Shopping/API/schema, `PR10-FD-META=BLOCKED` and Gate2 remain untouched.

---

# P1-PLANNER-SERVING-CONTRACT — next audit P1 scoped — 2026-10-17

- Confirmed [#227](https://github.com/Mitronomik/family-food-os/pull/227) merged `65c3aaeee8376a14a80af29c1a0fc6d0b5145c5b` after #226. Planner catalogue admission/Step10B regressions accepted; prior state saying #227 pending was stale.
- Selected audit [#225](https://github.com/Mitronomik/family-food-os/issues/225) next P1: energy-normalized but implausible portions. Started only [#228](https://github.com/Mitronomik/family-food-os/issues/228) docs-only serving feasibility source/policy contract and supporting source references; no invented max grams, no changes to historical Planner/MealPattern/Nutrition.
- Distinct missing-profile/under-3, PantryAvailability and snapshot-consistency proposals remain OPEN. **PR10-FD-META=BLOCKED; TIME_UNRESOLVED**; no authorization for Prep runtime/PDF/Gate2.

---

# AUDIT-PLANNER — correction to expanded V2 CI, #226 merged — 2026-10-17

- Confirmed [#226](https://github.com/Mitronomik/family-food-os/pull/226) merged at `2e2707349b1c677468e33aadd1a4d8cc411ce5ec`; its scripts no longer falsely signal successful unsupported backup/restore/startup.
- PR [#227](https://github.com/Mitronomik/family-food-os/pull/227) still open. Full Planner catalogue now uses `list_all()`, filters only inactive/unverified/unprojectable source cases; fixed pre-existing Step10B integration test adapter and included test in focused CI after two broad V2 workflow failures on prior HEAD. Branch incorporates #226 main and state is reconciled.
- No new portion thresholds, calorie targets, Pantry FEFO safety claims, schema or Gate2 work. `PR10-FD-META=BLOCKED`, `TIME_UNRESOLVED` remain. Exact-head review/CI needed before PR #227 merge.

---

# AUDIT-OPS-SAFETY — post-#224 remediation scope — 2026-10-17

- PR #224 merged (`2de47a9bc5df78824a7596ac1614d4e33d556daa`), fixed prior source-pin/temporary SQLite/CLI overwrite defects. **PR10-FD-META still BLOCKED**, `TIME_UNRESOLVED`, no safe storage/use authority or Prep runtime.
- Reviewed external 2026-10 audit against latest repository contracts. Filed [Issue #225](https://github.com/Mitronomik/family-food-os/issues/225) separating Planner realism/optional targets, candidate admission (>200 cap), dated Pantry availability, snapshot consistency and incremental current-head smoke into bounded follow-ups.
- Current branch `fix/audit-operational-placeholders-state` makes five nonfunctional developer/backup/restore commands fail closed rather than falsely exit 0, with focused regression tests and an isolated workflow. No product Planner/Nutrition/Pantry/Shopping code or historical Gate2 data changed.

---

# PR10-FD-META — one cooked goulash pilot candidate — 2026-10-13

- Confirmed #222 merged to `main@89b13a61fbfb8bb6246b7fb39ad8b3a1a3acf352`; accepted Finished-Dish-First and research-only two-event preflight with time-authority fail-closed.
- Opened Issue #223; pinned accepted School2022 goulash source/card SHA, R1-G manifest rights, five source steps, seven source ingredient quantities and null freezer/batch/storage fields. Evaluated official NCHFP/USDA/FoodSafety category guidance and RU Rospotrebnadzor category context, **no accepted dish- or jurisdiction-specific storage rule**.
- Authored disposable research-only 7-day MealPlan revision via real service (2 planned goulash MealEvents, exact Decimal `scale_recipe` demand parity), focused tamper tests and CI artifact proof. Actual persisted result is subject to exact-head CI, not asserted before execution. **FD-META=BLOCKED** pending batch/time/quality/policy authority; no real stock, source publication, schema or Gate2 changes.

---

# PR10-FD-ARCH — product direction approved, docs-only contract drafted — 2026-10-12

- [#219](https://github.com/Mitronomik/family-food-os/pull/219) merged as `09e9f3fd670aa40e1f0efdfb9d1173538503640c`. Owner explicitly approved finished cooked dishes → portion → safe cold/frozen storage → thaw/reheat → use as the primary Prep feature; existing raw-ingredient candidate NO-GOs stand.
- Issue #221 and [docs-only amendment](../docs/family-food/pr10-finished-dish-first-amendment-2026-10-12.md) propose exact boundaries: source-reviewed cooked final-state pair, source/rights/jurisdiction/quality gates, planned vs confirmed prepared food, Shopping single-demand, explicit B<A/PR10/Gate2 criterion change, and independently reviewed execution/inventory later. No architecture/schema/runtime changes or auto merge.
- PR10-META still BLOCKED on accepted main. Await independent review/merge of contract; only then one bounded PR10-FD-META source/policy evidence task.

---

# PR10-EXT-PAIR — bounded external acquisition pilot — 2026-10-12

- Confirmed [#217](https://github.com/Mitronomik/family-food-os/pull/217) merged (`162ce34e1b4e96099c51f6e547531d414b5414cf`). Issue #218 checked two pinned ForkRecipe cards and the UniTools sample for source rights, process state and usable quantities; [review](../docs/family-food/pr10-ext-pair-source-review.md), [receipt](../docs/family-food/pr10-ext-pair-source-evidence.json).
- **NO-GO:** external recipe cards share an onion ingredient description but not an independently verified reusable raw-diced output/holding rule or action graph. No canonical recipe publication or data change; PR10-META still BLOCKED. Await PR review then owner decision rather than another phrase-match sweep.

---

# PR10-S1-PAIR — bounded negative evidence — 2026-10-11

- Confirmed #215 merged `main@35d0787709d175fd11b8dece044854aa2a0b56f9`; Issue #216 compared published R3-D/R3-C/R2-B process evidence with external NCHFP raw diced-onion guide.
- Some recipe steps finely cut, shred, poach, sauté or blanch onion, but a common exact unheated diced output stage across two verified RecipeVersions has not been established. [Report](../docs/family-food/pr10-s1-pair-review.md), [receipt](../docs/family-food/pr10-s1-pair-evidence.json): NO-GO. Not a full live-DB census.
- No changed fixtures or production stage publication; PR10-META remains BLOCKED. Next: separate approved bounded source/rights curation direction, not another similarity sweep.

---

# PR10-SOURCE-SHORTLIST — source-family scouting — 2026-10-11

- Confirmed PR #214 merged `main@1b928b6583688e73f5933e702a30ebf6ffb12824`; D1/D2/D3 are repository-recorded decisions.
- Issue #213: independently located three public NCHFP process guides (diced onion, blanched carrot, sliced sweet pepper) and captured [source/rights/compatibility limitations](../docs/family-food/pr10-source-shortlist.md). Source page availability does not establish redistribution licenses or version-pinned recipe pairs.
- Verdict **NO-GO for PR10-META** on these findings: no pair of published FamilyFoodOS RecipeVersions/MealEvents and no net B<A. Next proposed bounded review only: verify a real S1 diced-onion recipe pair; stop if unsupported. No runtime or fixture change.

---

# PR10-DATA-RECOVERY — explicit D1/D2/D3 approval — 2026-10-11

- Verified PR #212 merged into `main@700bdea2c9a08e3cb250aa6a9d65e01e76139a12`. Product owner explicitly approved D1 (bounded source-first curation), D2 (possibility of separately approving a new Gate2 fixture after evidence) and D3 (mandatory separate authoritative stage publication contract).
- Added [durable decision record](../docs/family-food/pr10-data-recovery-approved-decisions-2026-10-11.md). These approvals authorize only supporting research, not a changed Gate2 fixture, new production stage contract, PR10 runtime or altered architecture.
- Next scoped source-shortlist review capped at three stage families; negative evidence is acceptable. PR10-META remains BLOCKED.

---

# PR10-DATA-RECOVERY — proposal delivered for review — 2026-10-11

- Confirmed #210 merged at `main@42b76adaed10a3a9b10e8600f71a5d1084b8fbbe`; original School2022 form equivalence remains UNKNOWN, PR10-META BLOCKED.
- Issue #211 proposes bounded existing-source review and a fallback curated source-backed batch-prep data strategy, with net B<A and rights/safety tests: [proposal](../docs/family-food/pr10-data-recovery-proposal.md).
- No roadmap, fixture, publication authority, migration, code or acceptance changes approved by this proposal. D1/D2/D3 await independent review and explicit user decision. PR10-A/B/C, PR10-PDF and Gate2 unauthorized.

---

# PR10-META-FORM — source identity not yet established — 2026-10-11

- PR #208 confirmed MERGED at `main@0a45188f79cf2eecdbd476715882e0f7cb97e4d6`. Issue #209 docs-only review captured in [report](../docs/family-food/pr10-meta-form-source-review.md) and [receipt](../docs/family-food/pr10-meta-form-source-evidence.json).
- Two pinned School2022 publication manifests match source document SHA256 and onion blanch, but salmon's accepted cut is UNKNOWN; the external 2021 candidate has no verified byte-equivalence to pinned School2022. Verdict `UNKNOWN`, not YES.
- No new source authority, runtime, DB, RecipeVersion/RecipeStep or migration, and no safe shared operation or net work reduction claim. PR10-META remains BLOCKED, PR10-A/B/C, PR10-PDF and Gate2 unauthorized. Await independent review and exact original-card evidence.

---

# PR10-META-ONION — improved source candidate with explicit blanching — 2026-10-11

- Verified PR #206 MERGED, main `f30a756476067ca99f66c71610aa80347286be7b` (2026-10-11T15:13:30Z). PR10-META BLOCKED, PR10-A/B/C and PR10-PDF unauthorized.
- Issue #207: recovered final accepted PR #196 JSON artifact SHA256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec` for **Wed 2026-09-16** lunch salmon `SCHOOL2022_54_17R_SALMON_TOMATO_VEGETABLES`, dinner pollock `SCHOOL2022_54_7R_POLLOCK_IN_MILK`. Both SOURCE-VERIFIED recipe publication manifests R3-C / R2-B explicitly include **onion blanching**.
- Pinned two events/RecipeVersion IDs, exact immutable first RecipeStep IDs/hashes, source document/common PDF SHA, source-base gross/net onion amounts and exact per-member Decimal Serving pins in [new evidence JSON](../docs/family-food/pr10-meta-onion-blanch-evidence.json) and [explanatory report](../docs/family-food/pr10-meta-onion-blanch-preflight.md).
- Source limitation: Salmon step's onion cutting form is not specified; pollock requires shredding first, and downstream uses differ. Same-day not same-session or safe hold, shared blanching capacity/time/water and extra handling unknown. Only hypothetical 2→1 first-stage operations, **no validated net B<A**.
- Machine result `REVIEW_REQUIRED_SHARED_BLANCH_STAGE_NOT_PROVEN`; no recipe publication, Prep runtime or migration, new storage data or source authority. Next strictly bounded original source/form equivalence investigation before any publication; keep PR10-META BLOCKED. Docs CI and independent review required.

---

# PR10-META-PUBLICATION — stage publication feasibility after #204 — 2026-10-11

- Verified PR #204 MERGED 2026-10-11T07:39:19Z; current accepted main `506e4c9f6f493bf2c91ce698a2d6c2eee0a413cb`. PR10-META still BLOCKED.
- Issue #205 docs-only preflight compared existing `append_trusted_version` immutable RecipeVersion publication vs `RecipeStep` (instruction + optional stage_code) and R3-D `consumer_steps_ru` publisher. Current platform can append corrected source-backed recipe steps but has **no accepted authoritative cross-recipe shared-stage data reader/fingerprint/hold contract**.
- Original soup MR 1.16 technology explicitly includes sort/peel/wash vegetable preamble; published steps do not isolate it. Original ragout MR 2.11 refers to *prepared onion/carrot*, then fine chopping, not independently verified equivalent raw clean/peel stage. Same canonical FoodIngredient is insufficient. Re-publishing soup alone cannot prove reusable operation for two events.
- New [publication decision](../docs/family-food/pr10-meta-publication-path-feasibility.md) + [machine receipt](../docs/family-food/pr10-meta-publication-path-feasibility.json): A sidecar evidence-only, B immutable per-recipe version append conditionally possible where source-backed, C shared-stage authority requires separate reviewed implementation contract. Proposed **BLOCKED_RECIPE_STAGE_PUBLICATION_AND_SHARED_COMPONENT_AUTHORITY**, no recipe/data/runtime/schema writes.
- No net physical action reduction, household prep clock or storage transition verified. PR10-A/B/C, PR10-PDF, Gate2 NOT AUTHORIZED. Next evidence must close explicit two-source stage completeness or select different accepted pair before any publication work. Docs-only CI and independent review required.

---

# PR10-META-DATA — source-level vegetable process authority preflight — 2026-10-10

- Verified PR #202 merged on `main@577bbeab86ba77f1d05ae8c6a4cabd042e98d05d`; accepted weekly fixture has 3 members/21 MealEvents, 21 within-day pairs with 0 equal RecipeStep text hashes. PR10-META gate remains BLOCKED.
- Issue #203 docs-only stage-source review: MR1.16 original source card says sort/peel/wash vegetables; R3-D immutable consumer recipe steps **do not expose this separately**. MR2.11 source says use prepared onion/carrot and finely chop, but does not independently specify the same wash/peel stage. Same CARROT/ONION_BULB_FRESH ingredients are insufficient to prove identical prep output form.
- New [contract preflight](../docs/family-food/pr10-meta-reviewed-stage-authority.md) and [source/evidence matrix](../docs/family-food/pr10-meta-reviewed-stage-authority.json) identify process-stage authority requirements, immutable RecipeVersion/RecipeStep/hash/rights pins, Decimal servings, output form, timing/hold safety, per-event split and real physical-action benefit.
- No source-backed shared stage published, no verified net B < A task comparison; decision **BLOCKED_RECIPE_STAGE_BINDING_NOT_PUBLISHED**. Proposed versioned curation receipt does NOT add any production identity/table/migration/API. Next move after independent review: separate immutable source-stage publication contract, or evidence-backed alternative; NOT PR10-A/B/C or PR10-PDF.

---

# PR10-META-ALTERNATIVE — actual same-day source candidate evidence — 2026-10-10

- PR #200 independently accepted/merged into main `9a8e978c5aecb5c5390e9189acb0a0536f05e426`: overnight raw composite pair remains case NO-GO; PR10-META BLOCKED.
- Issue #201 reviewed exact PR #196 fixture JSON SHA256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`, three selected events/day for 7 dates. Compared 21 same-calendar-day unordered pairs using immutable version-pinned step hashes. **Zero pairs have identical source step SHA256**, not proof of zero potentially compatible real-world work.
- Selected Tuesday 2026-09-15 lunch MR2019_2_11_BEEF_VEGETABLE_RAGOUT vs dinner MR2019_1_16_POTATO_SPLIT_PEA_SOUP; source R3-D confirms same canonical CARROT/ONION_BULB_FRESH/POTATO forms and distinct water/butter poaching processes. Source cards have different cut/step instructions and unresolved step water splits; meal schedule has dates not prep clock times. Candidate washing/peeling physical work remains ASSUMPTION.
- No claimed shared stage, safely held prepped component, physical task reduction or numeric ingredient scaling authority. Machine + narrative receipts in `docs/family-food/pr10-meta-same-day-pair-*.{json,md}` with exact event/version source references. **PR10-META BLOCKED**; no code/data publication/migration.
- Next scoped source/data gate only after reviewed candidate and useful operation evidence; cannot start PR10-A/B/C or PR10-PDF.

---

# PR10-META-SAFETY — narrowed official food-safety source review — 2026-10-10

- PR #198 merged into main `326480f42aa5f3bada5398a369eb75003d6cceaa` at 2026-10-10T15:01:31Z; existing common first recipe step and 3-member fixture source fingerprints accepted. PR10-META still BLOCKED.
- Issue #199 evidence-only review of 2026-09-18 SCHNITZEL / 2026-09-19 BITOCHEK. Primary Rospotrebnadzor 2021 minced-meat storage guidance, 2026 finished chopped-meat dish advice, and USDA FSIS/FoodSafety.gov general ground-meat guidance assessed by **food form/jurisdiction/source applicability**, not copied as recipe-specific shelf-life.
- **Exact raw beef + milk-soaked bread composite Friday-to-Saturday transition NOT established**; initial thaw state, real prep/use hours, measured cold-chain and shared component state unknown. Conditional first-step 2→1 text/action saving does not demonstrate net physical reduction after packaging/cleaning/splitting.
- Case report `docs/family-food/pr10-meta-safety-source-scope.md` and machine receipt `docs/family-food/pr10-meta-safety-source-scope.json` record **case NO-GO**, broader PR10-META BLOCKED. No RecipeVersion source numbers, `storage_days`, `freezable`, Prep implementation, migration or Pantry mutation changed.
- Next bounded option: review a different actual pinned two-event pair with less demanding holding/storage need. Docs CI and independent review required before merge.

---

# PR10-META-SHARED — selected real MealEvent pair preflight — 2026-10-10

- Verified PR #196 MERGED, exact `main@c73f8a935a1c8ab39d1897310ed326005d0b68fd`; accepted final fixture JSON SHA256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec` and 3/21/42 counts.
- Issue #197 docs-only source review pins exact 2026-09-18 SCHNITZEL and 2026-09-19 BITOCHEK synthetic events, distinct RecipeVersion IDs, identical first RecipeStep SHA256 `2d5b8a370947b64df0b0526ab55caa970be93ee062438c066024d26ab8a689da` and matching six reviewed base ingredient rows. Second step differs by dish shape; third source text identical but cross-day cooking cannot be merged.
- Primary Rospotrebnadzor and USDA FSIS safety guidance examined **only as context**, not adopted to set storage/freeze duration or declare mixed minced beef/soaked bread/milk safe overnight.
- Conditional one shared action across two events remains **UNPROVEN** due to unsafe/unknown Friday→Saturday hold, missing reviewed shared-component/process/equipment compatibility, nullable batch/freezer/storage and absent net-action validation. Decision `CANDIDATE_IDENTIFIED; PR10-META BLOCKED`. No authoritative data/runtime/migrations mutated.
- Next evidence operation should review this exact composite-meat cold-chain transition and publication/physical-work facts under separate authorization; PR10-A/B/C and PR10-PDF NOT AUTHORIZED. Docs CI and independent review still required.

---

# PR10-META-FIXTURE — independent validator blocker remediation — 2026-10-10

- Review of PR #196 at `50ed16aaac05bde3c66db3c54014be6c53499f26` identified insufficient receipt validation; the historical 10 tests / 23 workflows / JSON artifact pass applies only to **old head**.
- Evidence-local validator strengthened: recomputed counts, finite positive Decimal, unique event/member Serving pair, recipe step/process hash consistency, cross-checked event/Serving/pin semantics against independent pure Planner baseline (with separately pin-able external SHA).
- Added adversarial cases for valid-catalogue substitution, valid-event Serving reassignment, duplicate event/member, Infinity/NaN, false counts, forged process/step hash and concurrent embedded/external semantic digest tamper.
- Scoped work remains scripts/tests/docs/state. New exact-head CI and fresh artifact SHA required. PR10-META remains **BLOCKED**; PR10-A/B/C and PR10-PDF NOT AUTHORIZED.

---

# PR10-META-FIXTURE — evidence follow-up after BLOCKED receipt — 2026-10-10

- Confirmed PR #194 merged at `main@05610128ad7c1156e5908b809606a5cb7223acce`; accepted PR10-META receipt is **BLOCKED**, not READY.
- Issue #195 / evidence branch: isolated synthetic SQLite seed + accepted `PlannerService.generate_authoritative`, persisted MealPlan read-back, machine evidence for 3 members/21 events/42 Servings, verified active recipe version/step source hashes, Planner-v0.5 deterministic trace. No production DB or model changes.
- Scoped CI, tamper tests, artifact SHA256 and documentation verification required on final PR head. Full backend regression not required for isolated evidence script with byte-unchanged shared runtime.
- Gate still BLOCKED without verified food-state storage/holding/reheat/freezer and a shared task covering >=2 real events with fewer distinct physical actions. PR10-A/B/C, Prep execution, PR10-PDF, Gate 2 not started.

---

# PR10-META — candidate evidence + BLOCKED assessment — 2026-10-10

- PR #192 PR10-ARCH **MERGED** 2026-10-10T12:54:21Z; main `6189fc634030a6d011ed930ed70690e196af3ba0` accepted. Mandatory PR10-META precedes PR10-A/B/C.
- Issue #193 initiated a **docs/evidence-only** receipt `docs/family-food/pr10-meta-candidate-evidence.json` with 30 exact accepted historic DC4 RecipeVersion IDs cross-joined to 7 recipe-publication manifests. Reconciled metadata: 0/30 prep/total time, batch-friendly, freezable, fridge/freezer duration; 1/30 cook time. 109 steps, 16 regex-only numeric-text candidates in 12 recipes.
- DC4 3-member historical Planner fixture reports 21 events / 42 Servings but does not pin the actual Gate2 MealPlan UUID and all event→RecipeVersion mappings in its shared summary. No reviewed safe shared operation spanning >=2 real meal events can be proven. [PR10-META decision](../docs/family-food/pr10-meta-readiness-decision.md): **BLOCKED**, no fake READY.
- Follow-up is separately reviewed actual Gate2 pinning and recipe/process/hold/storage evidence, then immutable review/publication if required and measurable >=1 distinct-action saving without invented time estimates. PR10-A/B/C, Prep execution, PR10-PDF, Gate2 not authorized.
- Proportional docs-only CI/scope checks are required on the final PR head. No production runtime, migration or authoritative catalogue data changed.

---

# PR10-ARCH — three independent review blockers addressed — 2026-10-10

- PR #192 independent review requested changes for unresolved schema choice, Prep usefulness proof and quantitative RecipeStep instructions. Changes remain docs-only on `docs/pr10-prep-freezer-contract`.
- §5 now freezes three normalized Prep tables including obligatory `prep_unresolved_obligations`, 8 explicit reason codes, non-leaking Household/FK checks, NULL-safe uniqueness on optional step, atomic status source validation.
- §4 freezes separately scaled structured RecipeIngredient authority, four reviewed numeric-instruction classes, fail-closed unsupported directions and >=1 source-backed safe reduced-duplicate-work operation over >=2 MealEvents as product exit proof.
- Audit document `docs/family-food/pr10-prep-metadata-readiness-audit.md`: 30 accepted DC4 source-manifest RecipeVersions from 7 frozen seed packages; batch/freezer/fridge/freezer-days all 0/30 non-null; prep/total times 0/30, cook 1/30; 109 steps, heuristic 16 numeric candidates across 12 recipes. **Not the frozen Gate 2 fixture or live SQLite proof.**
- Mandatory PR10-META evidence gate **before** PR10-A/B/C; its failed evidence must not trigger source-data fabrication or baseline requirement weakening. Docs verification and renewed independent review pending. No backend runtime or migration changed.

---

# PR10-ARCH — Prep/Freezer contract-gate proposal — 2026-10-10

- Verified PR #190 PR9-C MERGED 2026-10-10T11:58:23Z; accepted `main@545c86b4dd39ba3b14e0c36fcbc4733da1137d14`. PR9 Shopping domain, persistence and API slices now merged. Previous PR9-C exact-head CI: 23/23 SUCCESS on `b452c9185fa97b36b6e0f2de10c7aef380fa1ddc`.
- Started **docs-only** Issue #191, PR10-ARCH proposal at `docs/family-food/pr10-prep-freezer-implementation-contract.md`; source preflight found nullable RecipeVersion time/batch/freezer/storage fields, recipe steps/equipment, but no accepted structured freeze_stage/defrost/reheat or PreparedBatch supply authority.
- Proposed conservative Prep generation, version/fingerprint lifecycle, no Pantry writes, fail-closed freezer/safety uncertainty and PR10-A/B/C candidate delivery sequence. **No runtime/schema/migration changed**; all proposals require independent review/approval.
- PR10-PDF and Gate 2 NOT STARTED. PR11/Prep execution/Retail/AI/Auth not authorized by this docs gate.

---

# PR9-C — HTTP query validation review correction — 2026-10-10

- Independent review of PR #190 at `09a5678ab47c9d8338c4a2b055777ee37404ef7b` found one blocking HTTP validation gap: unknown Shopping query parameters were ignored, unlike the strict request body.
- Scoped fix in `backend/app/api/shopping.py`: router-wide FastAPI dependency rejects **all** query parameters on generate/detail/current/regenerate/history before ShoppingService, returning structured Russian-safe `422 SHOPPING_INVALID_REQUEST`.
- Added TestClient regression matrix for `purchase_quantity`, `price`, `required_quantity`, arbitrary unknown parameter and combined `purchase_quantity&price`, asserting **zero Shopping/Pantry writes** on rejected generation/regeneration.
- PR9-A/B calculator, ShoppingService, SQLite transaction, DB tables/migrations and previously approved provenance policies unchanged.
- Exact-head focused + full backend/launcher CI must be rerun; earlier 23/23 receipt applies to pre-correction head only. PR #190 remains unmerged; PR10 NOT AUTHORIZED.

---

# PR9-C — Shopping API delivery in progress — 2026-10-10

- #188 PR9-B MERGED at `main@9e9db57e7d8ffc8b155c662b0091555de7dc8a34`, immutable SQLite Shopping foundation accepted; exact-head 26/26 CI SUCCESS.
- Issue #189 PR9-C: bounded HTTP adapter over unchanged ShoppingService, explicit Decimal-string/status/FEFO provenance DTOs, current/stale/missing state, safe Russian errors, household-scoped API tests and shared-engine composition. No new database migration or authoritative Shopping/Pantry logic.
- Branch `feat/pr9-c-shopping-http-api`. Focused PR9-C CI + required full backend/launcher regression pending after implementation. Independent review required; no merge/PR10.

---

# PR9-B — CI toolchain correction on PR #188 — 2026-10-10

- Independent review corrections remain scoped to PR9-B; source fingerprint, DBAPI error taxonomy and concurrency evidence are implemented and focused Shopping tests pass.
- Full exact-head run on `f0194bda1ac29118c64ed34b312c7bff6f2ec26c`: 24/26 workflows SUCCESS. Failures were only legacy R1-F and R1-H Ruff UP017 after unpinned installations resolved to 0.16.8/0.17.0. Their Python test suites passed, as did PR9-A/PR9-B and full backend/launcher regressions.
- Root cause: Ruff toolchain drift. Previous accepted head R1-F/R1-H installed Ruff 0.16.10 and both passed (122/135 tests respectively); CI workflows are now pinned to exactly 0.16.10. No legacy fixture/data/Shopping calculation changes made to suppress lint.
- New exact-head full CI and independent review must complete before merge. PR9-C API and PR10 remain blocked; PR9-B is not merged.

---

# PR9-B — review corrections committed; verification pending — 2026-10-10

- PR #188 remains OPEN/unmerged on feat/pr9-b-shopping-persistence; accepted base main@c83dba190b957300cad54c9c8df5afc01f86de60.
- Corrected accepted PR9-A food source fingerprint pins for both FoodIngredient ordering fields (category_code, canonical_name_key), retaining quantity/FEFO authority and deterministic output. No migration or new aggregate.
- Normalized repository INSERT constraint/DBAPI failures to driver-independent Shopping error types; UoW still owns atomic rollback.
- Added regression coverage for catalogue sort change -> STALE -> immutable Shopping successor, UUID collision, FK/CHECK negative writes and two independent concurrent generate calls producing no fork.
- New exact-head CI and independent review required; old 25/25 green receipt predates corrections. PR9-C NOT STARTED, PR10 NOT AUTHORIZED.

---

# PR9-B — IMPLEMENTING — 2026-10-09

- PR #186 Shopping pure calculator **MERGED** into `main@c83dba190b957300cad54c9c8df5afc01f86de60`; PR9-A completed.
- Issue #187: PR9-B Shopping persistence / atomic application service with dated Pantry provenance; PR9-ARCH accepted via #184.
- Branch `feat/pr9-b-shopping-persistence` adds conditional migration 0043 (verified free on accepted main), three immutable Shopping tables, household repositories, explicit SQLite BEGIN IMMEDIATE write scope, and application service; integration tests/CI pending independent review.
- No API, UI, Retail, Prep/PDF, AI, Pantry writes. PR9-C not started; PR9 overall NOT COMPLETE.

---

# PR9-A — IN DEVELOPMENT — 2026-10-09

- PR #184 Shopping Implementation Contract Gate **MERGED** as `b787dace4174ac9bf3bd6026efdfb64db5f43441`.
- Issue #185 authorized: PR9-A deterministic Shopping calculation (pure domain; no persistence/API).
- Implementation branch: `feat/pr9-a-shopping-calculation`. Contract: [PR9-ARCH](../docs/family-food/pr9-shopping-implementation-contract.md).
- Runtime slice: immutable quantity/obligation projection, recipe/member Serving scaling, date-aware Pantry FEFO allocation, `0.001` rounding, independent UNKNOWN prices, snapshot/content fingerprints. Test suite in `backend/app/tests/test_shopping_calculation.py`.
- Verification/CI, acceptance and merge remain pending. **PR9 overall NOT COMPLETE; persistence/UoW/API not started.**

---

# PR9-ARCH — IN PROGRESS — 2026-10-08

Accepted `main@73cb7ee6b20d1af958639f75f6fa5db286381cb3`; PR #181 Gate1-CLOSE merged, Planning Core COMPLETE. Issue #183 initiated to establish docs-only Shopping Implementation Contract Gate before persisted Shopping runtime. Contract: [pr9-shopping-implementation-contract.md](../docs/family-food/pr9-shopping-implementation-contract.md). Source-kind matrix uses exact current seven MealSourceKind values; current Pantry has no aggregate revision so contract proposes versioned deterministic fingerprint. Migration head 0042; proposed 0043 conditional on still-free runtime branch. No runtime, schema, migration, API, Pantry write, AI or Retail change. Status: awaiting independent contract review and merge; PR9 runtime NOT STARTED.

---

# Progress (historical entries below)

## Gate1-CLOSE — REVIEW-READY — 2026-10-08

Accepted main:
`c85fae8e8e2c135855f1ba64ca6722de20e1bd29` (merged PR #179).

Issue #180 / PR #181 / branch `docs/gate1-close`.

Accepted prerequisite chain:

- PR7 MealPlan/Serving — COMPLETE;
- PR8 Planner v0 — COMPLETE;
- DATA-CORPUS-V1 DC0..DC3 — COMPLETE;
- A/B correction tracks — COMPLETE;
- PR #179 DC4 rerun — MERGED / PASS.

Gate1 closure validator evidence head:
`4f3be9ad3d9c9ff929c86c7478a3881c65aa3c93`.

Observed closure baseline:

- 227 active FoodIngredient identities;
- 51 active current RecipeVersions;
- 51 verified current RecipeVersions;
- 51 Planner-eligible exact-energy recipes = 17/33/1;
- planner-v0.5;
- 3 required fixtures all persisted successfully;
- 7 / 21 / 42 individualized Servings;
- exclusions respected;
- deterministic traces present;
- bounded infeasibility fail-closed;
- DC4 reused/adversarial evidence matrix complete;
- UNKNOWN semantics preserved;
- migration 0042 / no 0043;
- AI_ENABLED=false.

Decision candidate:

```text
decision = CLOSE
planning_core_status = COMPLETE
failed_criteria = []
pr9_authorized_after_merge = true
```

Durable outputs:

- `data/curation/gate1-close/decision.json`;
- `docs/family-food/gate1-closure.md`;
- `scripts/validate_gate1_close.py`;
- `.github/workflows/gate1-close.yml`.

Status: **READY_FOR_INDEPENDENT_REVIEW**.

Do not start PR9 before PR #181 is merged. After merge, PR9 Shopping Engine is
the next authorized bounded milestone.

---

## DC4 corrected-runtime rerun — REVIEW-READY — 2026-10-08

Accepted main:
`2482c52085d7ba9e530f650105a6664ed6d369a7`.

Issue #178 / PR #179 / branch `evidence/dc4-rerun-v05`.

Prerequisites accepted:

- A1 #168 — MERGED;
- A2 #173 — MERGED;
- A3 #177 — MERGED;
- B1 #169 — MERGED;
- B2 #175 / planner-v0.5 — MERGED.

The rerun preserves historical #165 audit evidence and uses a new dedicated
script/test/workflow for current accepted runtime truth.

Exact execution evidence head:
`35cf1d154467ac4171979ea2943b600548c0fb27`.

Workflow `DC4 corpus readiness rerun`:

- run `37771436384`;
- job `113291728664`;
- artifact `11548231670`;
- focused tests: 7 passed;
- audit with `--require-pass`: SUCCESS;
- Ruff/format: PASS;
- migration/AI: PASS;
- scope/whitespace: PASS.

Observed:

- full active catalogue 51 / blocked 0;
- Planner eligible 51 = 17/33/1;
- `planner-v0.5`;
- fixtures: 7/7, 14/21, 21/42 events/Servings;
- zero selected hard-exclusion violations;
- bounded milk+egg failure is fail-closed with no partial plan;
- `overall_status=PASS`;
- `blockers=[]`.

Durable outputs:

- `data/curation/dc4-corpus-readiness/rerun-summary.json`;
- `docs/family-food/dc4-corpus-readiness-rerun-report.md`.

Status: **READY_FOR_INDEPENDENT_REVIEW**.

Do not call Gate1 closed from this evidence alone. After PR #179 merge, next
bounded operation is a separate Gate1-CLOSE decision. PR9 remains blocked until
that closure is accepted.

---

## DC4-A3 immutable Russian RecipeStep correction — REVIEW-READY — 2026-10-08

Accepted main:
`2a16521a69d48b6df6dcec944ef39fd270d0a95f`.

Issue #176 / PR #177 / branch `feat/dc4-a3-russian-step-corrections`.

Accepted prerequisites:

- A1 / PR #168 — MERGED;
- A2 Contract Gate / PR #173 — MERGED;
- B1 / PR #169 — MERGED;
- B2 planner-v0.5 / PR #175 — MERGED.

A3 runtime freeze:
`0aa949c7989f70658c2633e4792371c251bfcd7f`.

Delivered:

- exactly seven immutable same-source RecipeVersion successors;
- predecessor versions retained and linked through `created_from_version_id`;
- approved Russian RecipeStep language only; non-step recipe semantics preserved;
- prepared ENERGY_KCAL rebound atomically to successor IDs;
- 53 other frozen nutrient codes remain UNKNOWN;
- historical R3-A seed/prepared/activation replay remains zero-write;
- A3 exact replay is zero-write;
- injected failure between version append and prepared authority rolls back;
- current Planner `planner-v0.5`;
- active catalogue and Planner exact-energy supply remain 51 = 17/33/1;
- migration 0042 / no 0043; AI disabled.

Focused post-correction DC4 Layer-A evidence:

- workflow run `37762618205`, job `113262471748`;
- artifact ID `11543480822`;
- Layer-A active 51 / blocked 0;
- current `RUSSIAN_STEPS_NOT_READY` count 0;
- all seven prior Russian blockers cleared;
- exact-run UUID + source/steps/energy receipt committed at
  `data/curation/dc4-a3-russian-step-corrections/evidence.json`;
- human receipt at
  `docs/family-food/dc4-a3-post-correction-evidence.md`.

The exact-run RecipeVersion UUIDs are evidence-database-specific, not
cross-database stable IDs. Durable semantic identity remains the canonical recipe,
immutable provenance and lineage contract.

Track A is **not accepted until PR #177 is independently reviewed and merged**.

The focused receipt does not run or close full DC4. After A3 merge, the next
operation is a **separate DC4 rerun**. Gate1-CLOSE and PR9 remain blocked.

---

## Post-DC4 correction reconciliation — ACTIVE — 2026-10-07

Accepted main:
`d3e73072e4e24dde25a1251e19327731455e306f`.

Issue #170 / branch `docs/post-dc4-correction-reconciliation`.

Accepted evidence chain:

- PR #165 merged: DC4 reproducible evidence, status BLOCKED;
- PR #168 merged: all seven Russian RecipeStep language findings are genuine;
- PR #169 merged: heterogeneous Fixture 3 failure root cause is Planner global slot ordering, while MealPlan completeness validation enforces the accepted member-specific order.

Authorized next work splits into two independent tracks:

**A — RecipeStep language correction**
- A1 evidence investigation — MERGED #168;
- A2 next: docs-only immutable publication Contract Gate;
- A3 after A2 acceptance: separately reviewed RecipeVersion runtime/data correction;
- Track A becomes accepted only after A3 is merged and verified;
- merging A2 alone does **not** complete Track A and does **not** authorize a DC4 rerun;
- no existing RecipeVersion mutation;
- preserve provenance, source/process semantics, prepared-output authority and history.

**B — Planner ordering correction**
- B1 investigation — MERGED #169;
- B2 next: focused runtime correction under the existing cross-context contract;
- exact Fixture 3 remains unchanged;
- the known correction changes deterministic ordering for the same inputs, so a new Planner algorithm/config version is expected and should be treated as the default required outcome;
- no silent behavior drift under `planner-v0.4`; keeping the old version requires explicit independently reviewed proof;
- if implementation requires a cross-context contract change, stop and create a docs-only Contract Gate first;
- Track B becomes accepted only after B2 is merged and verified.

Only **A3 accepted + B2 accepted** authorizes one separate DC4 rerun. A2 merge by itself is insufficient. Gate1-CLOSE and PR9 remain blocked.

This reconciliation changes state only; it does not implement either correction.

---

## DC4 execution/evidence — ACTIVE — 2026-10-06

Accepted base:
`0ce316009eb6223d05756f175f388869ae8debd8` (merged PR #163).

Issue #164 / branch `feat/dc4-corpus-readiness`.

Initial execution harness added:

- `scripts/audit_dc4_corpus_readiness.py`;
- `backend/app/tests/test_dc4_corpus_readiness.py`;
- `.github/workflows/dc4-corpus-readiness.yml`.

The audit dynamically enumerates the full active catalogue, separately reconciles
the Planner-eligible exact-energy subset to 51 = 17/33/1, executes the three
frozen Gate1 fixtures and the exact MILK_2_5 + EGG fail-closed case.

Audit evidence from DC4 run #37569620771 at
`bc6c91b779fdd4c5d5c01b97e947a37ef049ca90` is frozen in
`data/curation/dc4-corpus-readiness/summary.json` and
`docs/family-food/dc4-corpus-readiness-report.md`.

DC4 result = BLOCKED: dynamically enumerated active catalogue 51,
44 PASS / 7 Russian-step BLOCKED. Planner exact-energy eligible 51 = 17/33/1,
baseline PASS. Fixtures 1/2 persist correctly; Fixture 3 generates 21 events
but fails MealPlan role/order persistence validation, with zero persisted
Servings. Selected hard exclusions respected in all pure Planner outputs.
MILK_2_5 + EGG bounded infeasibility is fail-closed PASS.

This is an evidence PR; final-head CI needs to be green for implementation
quality, but it must not relabel the product gate as PASS. Separate bounded
corrections are required before DC4 can be accepted as ready.

---

## DC4 Contract Gate — ACTIVE — 2026-10-06

Accepted base:
`d3fc30d7eb677d3dc7aec8f6cb219fffa22762e4` (merged PR #161).

Issue #162 / branch `docs/dc4-gate1-consumption-contract`.

Goal: freeze the corpus-wide readiness audit and Gate1 consumption contract
before executing DC4.

Contract:

`docs/family-food/dc4-corpus-readiness-contract.md`.

The contract requires ordinary accepted production catalogue consumption,
three materially different repository-backed Household fixtures, individualized
Servings, hard exclusions, heterogeneous meal patterns, deterministic trace/replay,
bounded infeasibility and explicit corpus authority/provenance/Russian-language
checks.

The review correction expands the audit from fixture-consumed recipes to the
full dynamically enumerated active production catalogue. Separately, the
Planner-eligible exact-energy subset must reconcile to 51 (17 breakfast /
33 MAIN / 1 sandwich). The correction also freezes the exact existing
`GATE1_ROLE_SHAPES`-based 1/2/3-member fixtures, including exact hard exclusions,
week shape, shared participation and expected outcomes.

One verification-only CI compatibility change adds a downstream guard to the
historical R3-D runtime changed-path allowlist. R3-D focused tests, gate
reconciliation, migration/AI checks and whitespace verification remain active.

No runtime/data publication/schema/migration/Planner redesign/PR9 scope belongs
to this operation.

After independent review/merge: one separate DC4 execution/evidence PR.

---

## R3-D final DC3 runtime — MERGED / DC3 COMPLETE — 2026-10-05

PR #160 merged into `main` at
`bbab6a0899c74f995c988455fe57d8d1f63d79af`.

Accepted result:

- R3-D runtime and final independent-review correction are accepted;
- 51 active exact-energy RecipeVersions;
- 17 breakfast / 33 MAIN / 1 sandwich;
- MAIN distribution: beef 14 / fish 9 / chicken 4 / meat-free 6;
- exact-beef unaffected MAIN 19 / capacity 57;
- hard exact `MILK_2_5` breakfast unaffected set 3 / capacity 9;
- migration remains 0042; no 0043;
- `AI_ENABLED=false`;
- no Planner algorithm/role/scoring/repetition change;
- no new Nutrition/Vector/Composition authority for R3-D identity-only foods.

DATA-CORPUS-V1 / DC3 is COMPLETE.

Next sequence:

`post-runtime reconciliation → DC4 corpus readiness audit + Gate1 consumption → Gate1-CLOSE → PR9 Shopping Engine`.

Do not create R3-E/R3-F merely to increase catalogue size.

---

## R3-D final DC3 runtime — corrected review-ready — 2026-10-05

Accepted base:
`a6c1a0bd203e0ec21fd73eb4107282c2b144ff9a` (merged PR #158).

Issue #159 / PR #160 / branch `feat/r3d-final-dc3-batch-runtime`.

Corrected runtime/test freeze and broad verification head:
`50934bca489e4c87204b56032dde6a4d0d3d1862`.

Independent review blocker closed:

- review commitment now includes frozen RecipeIngredient rows;
- review commitment now includes exact frozen `process_binding`;
- marker renamed from `source_partition_sha256` to `review_contract_sha256`;
- commitment also retains intermediates, alternatives, branch, household/medical
  context and prepared authority;
- adversarial test proves process-binding-only status/rule drift changes the hash.

Outcome remains:

- 10 identity-only FoodIngredients; zero Nutrition/Vector/Composition authority;
- 10 SOURCE_VERIFIED MAIN RecipeVersions;
- exact MR card URL/hash/source rows;
- PREPARED_OUTPUT_V1 + exact ENERGY_KCAL / 53 UNKNOWN;
- per-recipe atomic/resumable publication;
- one-UoW batch activation / replay / mixed-state / rollback proof;
- exact-energy 51 / MAIN 33;
- beef 14 / fish 9 / chicken 4 / meat-free 6;
- exact-beef unaffected 19 / capacity 57;
- hard MILK_2_5 breakfast path remains 3 / capacity 9;
- migration 0042; AI disabled.

Exact corrected verification:

- R3-D #37281889334 SUCCESS — **25 passed**;
- gate #37281889429 / Docs #37281889396 / DC1 #37281889497 SUCCESS;
- R1-C/R2/R2-B/R2-C/R2-E/R2-F/R3-A/R3-B/R3-C regressions SUCCESS;
- Russian methodologies #37281889405 SUCCESS;
- Nutrient registry #37281889714 SUCCESS with full backend/launcher regression;
- Partial nutrition #37281889327 SUCCESS with full backend/launcher regression.

Status: `READY_FOR_FINAL_REVIEW`.

Stop for independent review. Do not merge autonomously. After merge, perform
post-runtime reconciliation and move to DC4; do not create R3-E/R3-F.

---



## R3-D final DC3 Contract Gate — review-ready — 2026-10-04

Accepted base:
`1c82f34b960621aed3e1c43780270f8048edfe0f` (merged PR #156).

Issue #157 / PR #158 / branch `docs/r3d-final-dc3-batch-gate`.

Preflight completed before PR creation; PR #158 is open for independent review.

Preflight-frozen selection:

- 10 MR 2.4.0162-19 Appendix-5 / 12+ source cards;
- 6 meat-free MAIN;
- 2 chicken MAIN;
- 2 differentiated beef MAIN;
- 0 fish additions;
- 10 new identity-only FoodIngredients, no Nutrition/Vector/Composition authority.

Projected future runtime:

- exact-energy 41 -> 51;
- MAIN 23 -> 33;
- beef 12 -> 14;
- fish remains 9;
- chicken 2 -> 4;
- meat-free 0 -> 6;
- exact-beef unaffected 11 -> 19 / capacity 57;
- gap-to-50 -> 0.

Milk-free breakfast gap remains explicit: no additional source-clean in-scope
candidate survived review; hard exact MILK_2_5 unaffected set stays 3 / capacity 9.

Source/process preflight has already rejected/deferred internal conflicts rather
than padding the batch, including MR 2.2 quantity conflict, MR 2.17 beef/chicken
table-process conflict, MR 2.24 recipe-intermediate broth semantics and known
School2022 breakfast/chicken process defects.

Pre-PR exact-head verification `#37213223139` on
`3a66e892a340274fc1bf86b601f98364f8e090b9`: SUCCESS.
Repo-derived 41 → 51, 10/10 MR card hashes/rows, mappings, Ruff/format,
scope/whitespace and Markdown links all PASS. Durable School2022 ZIP/PDF
rehash and blocker replay also PASS outside CI.

Sequence decision: successful R3-D runtime hands directly to DC4 audit, not
another planned catalogue expansion.

Independent-review correction — household + prepared authority:

- frozen ten-recipe set unchanged;
- 10/10 household applicability REVIEWED_PASS;
- 10/10 specialized_medical_scope=false;
- soup low-energy Serving feasibility explicitly quarantined to DC4;
- MR 2.15/2.9 dietetic-source context retained as provenance only;
- 10/10 prepared authority = PREPARED_OUTPUT_V1 /
  RECIPE_PREPARED_OUTPUT_NUTRITION_V1;
- ENERGY_KCAL only AVAILABLE; all other frozen nutrient codes UNKNOWN;
- correction revision `ae8418bac52a9d4459a26f16b6ada607f654241a`;
- R3-D #37224055581 / Docs #37224055575 / DC1 #37224055565 SUCCESS.

Independent-review correction — source→frozen completeness:

- frozen ten-recipe selection unchanged;
- validator now requires exact multiset equality between every selected card's
  complete 12+ source table and the frozen partition:
  ingredients + source_intermediates + source_alternative_rows;
- 10/10 exact card URLs PASS;
- 10/10 full source-row partitions PASS;
- source_intermediates require source-exact labels + semantic_role;
- branch selections require exact source row/quantity bindings;
- MR 2.11 exact row restored as `варка крупным куском — 50`;
- milk-free breakfast conclusion explicitly scoped to reviewed MR + School2022;
- tested revision `48fdfb3743e4a9c23ec022c7073dc8eeb489ced7`;
- R3-D #37229372543 / Docs #37229372530 / DC1 #37229372415 SUCCESS.

Status: `READY_FOR_INDEPENDENT_REVIEW`.

---


## R3-C runtime — review-ready — 2026-10-04

Accepted base:
`3c5740b319e453715c5a58f5b65e6d216b7c4fdb` (merged PR #154).

Issue #155 / PR #156 / branch `feat/r3c-school2022-main-batch-runtime`.

Runtime freeze:
`c9e985eaad876fbc66519488d995d6e65975308a`.

Outcome:

- 1 identity-only FoodIngredient: `ATLANTIC_SALMON_FILLET_RAW`, no Nutrition/Vector/Composition authority;
- 8 immutable SOURCE_VERIFIED MAIN RecipeVersions;
- exact prepared ENERGY_KCAL + 53 UNKNOWN per recipe;
- per-recipe atomic/resumable inactive publication;
- one-UoW full-batch activation;
- exact replay / deliberate-deactivation / mixed-state fail-closed semantics;
- package tamper / partial state / identity conflict / wrong-energy rejection;
- Russian-only persisted consumer steps;
- `54-30м` steam-only 15–20 minute branch preserved;
- hard MILK_2_5 breakfast resilience preserved at 3 candidates / capacity 9;
- post-R3C exact-beef resilience = 12/23 dependent, 11 unaffected / capacity 33;
- exact-energy catalogue 33 -> 41; MAIN 15 -> 23; gap-to-50 = 9;
- DC4 remains BLOCKED;
- no schema/migration/Planner/new-authority change.

Exact runtime-freeze verification:

- R3-C #37202224299 SUCCESS — 22/22 focused/adversarial tests;
- Gate #37202224233 / Docs #37202224257 / DC1 #37202224207 SUCCESS;
- R1-C #37202224245, R2 #37202224250, R2-B #37202224294,
  R2-C #37202224239, R2-E #37202224235, R2-F #37202224202 SUCCESS;
- R3-A #37202224232 / R3-B #37202224209 SUCCESS;
- Russian methodologies #37202224243 SUCCESS;
- Nutrient registry V2 #37202224305 SUCCESS including full backend/launcher regression;
- Partial nutrition profiles #37202224282 SUCCESS including full backend/launcher regression;
- Ruff check/format and scope/whitespace PASS;
- migration head 0042; AI disabled.

Status: `READY_FOR_FINAL_REVIEW`.

Stop for independent review. Do not merge autonomously. After merge, reassess
DC3 catalogue readiness; do not start DC4/PR9 automatically.

---


## R3-C Contract Gate — merged historical — 2026-10-04

Merged as PR #154 at:
`3c5740b319e453715c5a58f5b65e6d216b7c4fdb`.

Issue #153 / PR #154 / branch `docs/r3c-post-r3b-catalogue-gate`.

Post-R3B reconciliation:

- exact-energy active = 33;
- breakfast 17 / main 15 / sandwich 1;
- breakfast-compatible = 18;
- hard MILK_2_5 unaffected set = 3, capacity 9;
- DATA-CORPUS-V1 usable gap to 50 = 17;
- DC4 = BLOCKED.

Frozen R3-C gate set:

- 8 MAIN RecipeVersions;
- +1 identity-only FoodIngredient: ATLANTIC_SALMON_FILLET_RAW;
- same-card prepared ENERGY_KCAL only; other frozen nutrients UNKNOWN;
- R3-A/R3-B Option-B transaction semantics reused;
- no migration/schema/Planner/new-Nutrition-authority change.

Why 8, not 10–12: nearest additional School2022 cards have unresolved required
ingredient placement, unquantified process inputs, source/process fat conflicts,
or medical scope. No numerical padding.

Future projection: exact-energy 41; main 23; gap to 50 = 9; DC4 still BLOCKED.

Verification: selected-set/mapping/source-hash/arithmetic/scope checks PASS; base→head whitespace audit PASS after correction.

Independent review found one formal blocker: the verification procedure/result was not durable.
The same PR added `scripts/validate_r3c_post_r3b_gate.py` plus
`data/curation/r3c-post-r3b-catalogue-gate/verification.json`; the frozen eight-recipe set remained unchanged.

A second independent-review blocker found that the first validator still trusted
summary constants for current catalogue truth and only checked mapped food codes
for non-empty text. The validator now reconstructs accepted exact-energy runtime
truth from merged seed modules/publication specs, derives the FoodIngredient reuse
universe and parses current Planner compatibility/repetition settings. CI-derived
result: 210 accepted food codes; 33 exact-energy = 17/15/1; breakfast-compatible
18; MILK_2_5 15 dependent / 3 unaffected / capacity 9; exact beef 7/15 -> 8
unaffected / capacity 24.

Final status: `MERGED`. The runtime continuation is PR #156 / Issue #155 above.

---

## R3-B runtime — review-ready — 2026-10-04

Accepted base:
`dcc5f37f57a83283e4dee0d3c2957ed0704e9a46`.

Issue #151 / PR #152 / branch `feat/r3b-school2022-breakfast-batch-runtime`.

Runtime freeze:
`bf4580684140b00404bc91d16b8c7fcda016acb4`.

Outcome:

- 3 identity-only FoodIngredients, no Nutrition/Composition;
- 10 immutable SOURCE_VERIFIED BREAKFAST RecipeVersions;
- exact same-card prepared ENERGY_KCAL + 53 UNKNOWN;
- per-recipe atomic/resumable inactive publication;
- reused one-UoW full-batch activation;
- exact replay / deliberate-deactivation / mixed-state fail-closed semantics;
- hash-pinned package tamper checks;
- Russian-only consumer steps;
- explicit omelet oven branch / steam provenance-only;
- hard MILK_2_5 rejects all ten R3-B recipes while unchanged milk-free capacity 9
  still produces a seven-breakfast authoritative week;
- prior R3-A deliberate deactivation is not silently repaired;
- no schema/migration/Planner/new-authority change.

Exact runtime-freeze verification:

- dedicated R3-B workflow #8 SUCCESS — 114 passed;
- Ruff check/format and scope/whitespace PASS;
- Docs #892 / DC1 #749 SUCCESS;
- R1/R2/R3-A regression workflows SUCCESS;
- Nutrient registry #949 and Partial nutrition #704 SUCCESS including broad
  backend and launcher regression;
- migration head 0042;
- `AI_ENABLED=false`.

Status: `READY_FOR_FINAL_REVIEW`.

Stop for independent review. No merge or next batch/DC4 authorization.

## R3-B breakfast Contract Gate — 2026-10-04

Accepted base:
`69c68f4153b25ac4e51cbe9ff54fb080201f08bd`.

Issue #149 / branch `docs/r3b-school2022-breakfast-batch-gate`.

Gate content freezes ten School2022 BREAKFAST RecipeVersions, three identity-only
foods, exact source output/ENERGY_KCAL, household/process review and reuse of the
merged R3-A batch transaction seam.

Projected future runtime effect:

- exact-energy active catalogue ~23 → ~33;
- breakfast-compatible pool ~8 → ~18;
- MAIN remains 15;
- DC4 remains blocked by the `50–80+` baseline.

Adversarial process-placement audit: PASS after replacing `54-3т` / `54-21к` with `54-2к` / `54-24к`.

Independent archive/PDF hash readback: PASS.

Content freeze: `f72c7c51d6758dcb11573ab88e49d51272d80e73`.

Verification:

- 10/10 cross-file set alignment — PASS;
- 10/10 exact source gross/net/output/energy — PASS;
- 3 identity-only / no Nutrition or Composition — PASS;
- process-placement audit — PASS;
- Docs #876 — SUCCESS;
- DC1 #733 — SUCCESS.

Independent-review blockers corrected:

- consumer Recipe Steps no longer contain internal English engineering terms;
- three omelets freeze oven branch and retain steam branch as provenance-only;
- future runtime acceptance includes hard `MILK_2_5` exclusion for all ten R3-B recipes plus unchanged three-candidate milk-free capacity 9.

Cross-file correction audit: PASS.

Corrected content freeze: `6d043ba23e73a3373de95a22dd6fa226db35e8a3`.
Docs #883 SUCCESS. DC1 #740 SUCCESS.

Status: `READY_FOR_FINAL_REVIEW`.

Runtime remains blocked until independent review and merge.

## R3-A runtime — review-ready — 2026-10-04

Accepted base:
`e152b357528bb000cf5cf16e792a0d31b983f117` (merged PR #146).

Issue #147 / PR #148 / branch `feat/r3a-school2022-main-batch-runtime`.

Runtime freeze:
`6887b58e2331c1324a8269c4f8778a4ef3a0b143`.

Outcome:

- 3 identity-only FoodIngredients, no Nutrition/Composition;
- 10 immutable SOURCE_VERIFIED MAIN RecipeVersions;
- exact same-card prepared ENERGY_KCAL + 53 UNKNOWN;
- per-recipe atomic/resumable inactive publication;
- transaction-neutral one-UoW full-batch activation;
- exact replay / deliberate-deactivation / mixed-state fail-closed semantics;
- frozen package tamper checks;
- reviewed 54-8м / 54-11м process semantics preserved;
- no schema/migration/Planner/new-authority change.

Exact runtime-freeze verification:

- dedicated R3-A workflow #13 SUCCESS — 95 passed;
- Ruff check/format and scope/whitespace PASS;
- Docs #873 / DC1 #730 SUCCESS;
- R1/R2 regression workflows all SUCCESS;
- Nutrient registry #929 and Partial nutrition #685 SUCCESS including broad
  backend and launcher regression;
- migration head 0042;
- `AI_ENABLED=false`.

Status: `READY_FOR_FINAL_REVIEW`.

Stop for independent review. No merge or next milestone/batch authorization.

## R2-F cheese-sandwich runtime — implementation active — 2026-10-03

Accepted base:
`2e4278cb06c2f683d1113434d04396c723409003` (merged PR #140).

Issue #141 / branch `feat/r2f-cheese-sandwich-runtime`.

Implementation scope is exactly the merged R2-F gate:

- +2 identity-only FoodIngredients:
  `WHEAT_BREAD_PLAIN`, `CHEESE_UNSPECIFIED`;
- +1 immutable SOURCE_VERIFIED `sandwich` RecipeVersion;
- retained raw-card source hash/size enforcement;
- prepared `ENERGY_KCAL=83` + 53 UNKNOWN;
- caller-owned atomic RecipeVersion + prepared authority publication;
- guarded activation;
- exact replay/deactivation preservation;
- tamper/partial/identity/wrong-energy/transaction failure fail-closed tests;
- hard exact-`MILK_2_5` seven-BREAKFAST success at three unaffected
  candidates × repetition 3 = capacity 9.

No migration/schema/Planner/new-Nutrition-authority change.

After independent review and merge, the next corpus publication unit should be a
larger R3 batch (~10–12 recipes initially), not another one-recipe PR by default.
Do not start that future batch before this runtime PR is merged.

Runtime freeze:
`a84395cfff2923881f78048b976f358333726419`.

Verification on exact runtime freeze:
- R2-F #4 — SUCCESS;
- focused/affected suite — 169 passed;
- Ruff check/format — SUCCESS;
- scope/whitespace — SUCCESS;
- hard exact-MILK persisted 7-breakfast closure — PASS;
- Docs #830 / DC1 #687 / R1-C #87 / R2 #71 / R2-B #61 / R2-C #49 / R2-E #32 — SUCCESS;
- migration head 0042; AI disabled.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-F cheese-sandwich resilience Contract Gate — provenance correction — 2026-10-03

Accepted main:
`561c13aad6ce978de399dfd807071232af06b71c` (merged PR #138).

Issue #139 / branch `docs/r2f-sandwich-resilience-gate`.

Selected future runtime candidate is exactly:

- `SAD28_SANDWICH_CHEESE_20_10` — 30 g / 83 kcal.

Butter candidate remains rejected on component inconsistency. New identity-only
foods remain exactly `WHEAT_BREAD_PLAIN` and `CHEESE_UNSPECIFIED`.

### Durable source correction

The future SOURCE_VERIFIED RecipeVersion source document is now the complete
selected-card raw text snapshot:

`data/curation/r2f-sandwich-resilience/raw-cheese-card.txt`

SHA-256:
`77bc74917305adb0d4fee7a54910c9675068b1ec093a051f7c58bd34cc7dd27c`

Byte size: 1783.

It is retained both in Git and durable Library:

`library:/FamilyFoodOS/source-artifacts/sad28-cheese-card-raw-text-2026-10-03.txt`
Library file id: `[идентификатор приватного источника скрыт]`.

The Library copy was materialized and re-hashed independently: same 1783
bytes and SHA-256 — PASS.

Provenance roles are now explicit:

- SAD28 / МАДОУ №28 = official host of the public file;
- document/card issuer = `NOT_ESTABLISHED_FROM_RETAINED_CARD`;
- upstream recipe collection = Kutkina M.N., Saint Petersburg, 2008.

Exact upstream PDF bytes were not retrievable through the available execution
environment. No PDF hash is invented; the PDF is discovery/corroboration only
and is not the future RecipeVersion source document.

Future source-family expansion requires upstream reacquisition and new review.

Product effect remains:

- hard exact-`MILK_2_5` unaffected pool 2 → 3;
- capacity 6 → 9 under repetition=3;
- BREAKFAST-compatible pool 8;
- LUNCH +1;
- SNACK +1.

Verification on corrected content head `2f2deaff731a07c1937e44059106f8bfcc2f4778`:

- JSON/source-contract consistency — PASS;
- raw-card 1783 bytes / SHA-256 `77bc74917305adb0d4fee7a54910c9675068b1ec093a051f7c58bd34cc7dd27c` — PASS;
- durable Library materialize/readback — PASS;
- source tuple coherence — PASS;
- host/issuer/upstream role separation — PASS;
- derivative SHA-256 `e2e717c8e44107e5b4ac4f4087af49fd0d279c6972ec2603ce2fd8244e61b63f` — PASS;
- Docs #824 — SUCCESS;
- DC1 #681 — SUCCESS;
- no runtime/schema/migration changes.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-E cottage casserole runtime review-ready — 2026-10-03

Accepted main:
`ea30ae82a253ee712d211b3b19caf53e9d2ccc45` (merged PR #136).

Issue #137 / branch `feat/r2e-cottage-casserole-runtime`.

Authorized runtime batch is exactly one RecipeVersion:

`SCHOOL2022_54_1T_COTTAGE_CHEESE_CASSEROLE` —
150 g / exact same-card 301.2 kcal.

The implementation reuses the existing R1-F/R2-B/R2-C prepared-output seam:

`identity-only FoodIngredients → inactive RecipeVersion → prepared authority in
one caller-owned UoW → exact projection → commit → guarded activation`.

Four new identity-only foods:
`TVOROG_5`, `SEMOLINA_GROATS`, `SOUR_CREAM_15`, `VANILLIN`.

No migration/schema/Planner/new-Nutrition-authority change is authorized.

Required milk-exclusion proof is intentionally bounded-infeasible:
after activation the unaffected pool is two recipes × repetition 3 = 6/week,
so a seven-BREAKFAST week must fail with no persisted partial plan.

Delivered:

- four identity-only FoodIngredients without Nutrition/Composition;
- one active SOURCE_VERIFIED cottage-casserole RecipeVersion;
- exact prepared output 150 g / 301.2 kcal with 53 UNKNOWN nutrient codes;
- guarded activation;
- exact replay zero-write and deliberate-deactivation preservation;
- contract tamper / identity conflict / partial state / wrong 301.3 authority
  fail-closed coverage;
- injected RecipeVersion/value/authority failure rollback;
- ordinary seven-BREAKFAST production success with 7 active exact-energy
  breakfast candidates;
- hard `MILK_2_5` exclusion leaves exactly two unaffected candidates and
  capacity 6/week, so seven-BREAKFAST generation fails boundedly with no partial
  MealPlan.

Runtime freeze:
`fc75f5dcbc4e5e640b64cb37028f3f599b0df8f6`.

Verification:
- R2-E workflow #4 — SUCCESS;
- focused/affected — 152 passed;
- Ruff check/format — SUCCESS;
- scope/whitespace — SUCCESS;
- Docs #802 — SUCCESS;
- DC1 #659 — SUCCESS;
- R1-C #59 / R2 #43 / R2-B #33 / R2-C #21 / Russian methodologies #452 —
  SUCCESS;
- migration head 0042;
- AI disabled.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-E 54-1т identity + household-applicability Contract Gate — 2026-10-03

Accepted main:
`99a579e35b0a0fa6d09947b80ffecb222a45bf96` (merged PR #134).

Issue #135 / branch `docs/r2e-cottage-casserole-gate`.

R2-E selects exactly one future runtime candidate:
`SCHOOL2022_54_1T_COTTAGE_CHEESE_CASSEROLE` — 150 g / exact same-card 301.2 kcal.

Identity review:
- new identity-only: `TVOROG_5`, `SEMOLINA_GROATS`, `SOUR_CREAM_15`,
  `VANILLIN`;
- exact reuse: `SUGAR`, `BREADCRUMBS`, `EGG`,
  `BUTTER_PEASANT_72_5_UNSALTED`, `SALT_IODIZED`, `WATER`;
- no new Nutrition/Composition authority.

Household applicability: PASS. Core cooking is ordinary household baking;
institutional serving-temperature/paraconvection context is provenance-only.

Deferred: 54-4т/54-6т quantity gaps, medical-scope 54-7т, and the larger new
SANDWICH source-authority surface.

Projected hard-milk-exclusion capacity after a later runtime activation is only
6/week, so R2-E does not claim seven-BREAKFAST closure.

Evidence head:
`444651459e64b9699a034fb4c67d95a45b98b464`.

Verification:
- exact pinned archive lineage/hashes — PASS;
- JSON evidence — PASS;
- Docs #795 — SUCCESS;
- DC1 #652 — SUCCESS;
- no runtime/schema/migration changes.

Status:
`READY_FOR_FINAL_REVIEW`.


## R2-D milk-exclusion breakfast resilience Contract Gate — 2026-10-03

Accepted main:
`463fe46f7c40156c1b8ebab5402ca45698d8c2bc` (merged PR #132).

Issue #133 / branch `docs/r2d-milk-exclusion-breakfast-gate`.

Post-R2-C production evidence:
- BREAKFAST active exact-energy count = 6 / capacity 18;
- MAIN active exact-energy count = 5 / capacity 15;
- five of six BREAKFAST recipes require `MILK_2_5`;
- hard `MILK_2_5` exclusion leaves only `HARD_BOILED_EGG` and capacity 3/week.

R2-D preflight reviewed the nearest retained breakfast candidates and stopped
fail-closed:

- 54-1т: prepared energy is ready at exact same-card 301.2 kcal / 150 g;
  retained 301.3 kcal menu evidence is QA-only. FoodIngredient/form and
  household-applicability review remain open;
- 54-4т: exact prepared energy exists, but process water for vanillin is
  unquantified;
- 54-6т: exact prepared energy and breakfast menu use exist, but the same process
  water is unquantified;
- USSR82-459 fallback is not accepted prepared-output authority and its retained
  secondary nutrient row has `EnergyQA=CHECK`.

No runtime publication, activation, FoodIngredient identity, migration, Planner
or Nutrition-authority change is authorized.

Independent final review found and corrected one contract blocker: the earlier
cross-record 301.2/301.3 treatment incorrectly overrode the accepted same-card
`PREPARED_OUTPUT_V1` rule.

Correction evidence head:
`21d768b243de4064292065ba10f36b9b5c900e54`.

Verification:
- Docs #793 — SUCCESS;
- DC1 #650 — SUCCESS;
- corrected evidence JSON parse — PASS;
- no runtime/schema/migration changes.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-C breakfast grain diversity review-ready — 2026-10-03

Accepted base:
`13a81d2497737f3b275b10055cd084548be02bf3` (merged PR #130).

Issue #131 / PR #132.

Proof/runtime freeze:
`5dc3bda151d412662f75e7cd64ae7f1811bb25c7`.

Delivered:

- School2022 54-13к / wheat milk porridge / 200 g / 270.3 kcal;
- School2022 54-20к / buckwheat milk porridge / 200 g / 187.3 kcal;
- School2022 54-25.1к / rice milk porridge / 200 g / 184.5 kcal;
- identity-only `WHEAT_GROATS`;
- exact reuse of `BUCKWHEAT` and reviewed `RICE_GROATS`;
- PREPARED_OUTPUT_V1 reused without a new authority kind;
- guarded activation;
- zero-write replay and deliberate-deactivation preservation;
- tamper / partial-state / identity-conflict fail-closed coverage;
- ordinary active exact-energy BREAKFAST pool 3 → 6;
- opportunity capacity 9 → 18/week;
- persisted seven-BREAKFAST proof selects all three new preferred recipes;
- wheat hard exclusion removes only the affected candidate while preserving a
  feasible week;
- no migration/schema/Planner algorithm change.

Source fidelity:
institutional serving temperature is provenance-only; source time ranges remain
inside RecipeSteps with scalar cook-time fields unknown. Rice source amount text
retains the exact decimal comma `30,8` while runtime quantity is Decimal 30.8.

Verification at proof/runtime freeze:

- focused/affected R2-C — 136 passed;
- Ruff check / format — SUCCESS;
- scope/whitespace — SUCCESS;
- AI disabled;
- migration head remains 0042.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-C breakfast grain diversity implementation started — 2026-10-03

Accepted main:
`13a81d2497737f3b275b10055cd084548be02bf3` (merged PR #130).

Issue #131 selects three School2022 breakfast porridges from distinct grain
families:

- 54-13к / wheat milk porridge / 200 g / 270.3 kcal;
- 54-20к / buckwheat milk porridge / 200 g / 187.3 kcal;
- 54-25.1к / rice milk porridge / 200 g / 184.5 kcal.

Only new identity-only FoodIngredient:
`WHEAT_GROATS`.

The batch reuses the existing prepared-output authority and guarded activation.
No migration, schema, shared service, Planner algorithm or new Nutrition authority
is introduced.

Projected BREAKFAST exact-energy active count:
3 → 6; opportunity capacity 9 → 18/week.

Status:
`R2C_IMPLEMENTATION_ACTIVE`.

## R2-B fish MAIN diversity review-ready — 2026-10-02

Accepted base:
`1e4a0e137dee87f2aaef7d885481fef17f6e324c` (merged PR #128).

Issue #129 / PR #130.

Proof/runtime freeze:
`4fd0c946b43785c0eb242d26184c7a20441a6012`.

Delivered:

- School2022 54-6р / pink salmon in milk / 80 g / 144.8 kcal;
- School2022 54-7р / pollock in milk / 80 g / 105.3 kcal;
- identity-only `PINK_SALMON_FILLET_RAW` and `POLLOCK_FILLET_RAW`;
- PREPARED_OUTPUT_V1 reused without a new authority kind;
- guarded activation;
- zero-write replay and deliberate-deactivation preservation;
- tamper / partial-state / identity-conflict fail-closed coverage;
- ordinary active exact-energy MAIN pool 3 → 5;
- MAIN opportunity capacity 9 → 15/week;
- persisted seven-DINNER proof selects both preferred fish recipes;
- fish hard exclusion removes only the affected candidate while preserving a
  feasible week;
- no migration/schema/Planner algorithm change.

Source/UX:
source thawing route is pinned for deterministic provenance only; consumer steps
start with already-thawed fillet. Institutional paraconvection/serving-temperature
context is not promoted.

Cod cutlet 54-1р remains deferred because its exact retained bread form does not
justify the narrower grade/stale identity in older R1-G evidence.

Verification at proof/runtime freeze:

- focused/affected R2-B — 128 passed;
- Ruff check / format — SUCCESS;
- scope/whitespace — SUCCESS;
- AI disabled;
- migration head remains 0042.

Independent audit correction after the earlier freeze:
- removed invented single-value `cook_time_minutes=25` for source range 20–25 min;
- corrected Russian consumer step grammar from `филе горбуша / филе минтай` to
  `филе горбуши / филе минтая`;
- added regression assertions for both facts.

Corrected exact head remains 128 passed; Ruff check/format and scope are SUCCESS.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-B fish MAIN diversity implementation started — 2026-10-02

Accepted main:
`1e4a0e137dee87f2aaef7d885481fef17f6e324c` (merged PR #128).

Issue #129 selects two low-authority-surface School2022 fish MAIN cards:

- 54-6р / pink salmon in milk / 80 g / 144.8 kcal;
- 54-7р / pollock in milk / 80 g / 105.3 kcal.

New identity-only foods:
`PINK_SALMON_FILLET_RAW`, `POLLOCK_FILLET_RAW`.

The batch reuses the existing prepared-output authority and guarded activation.
No migration, schema, shared service, Planner algorithm or new Nutrition authority
is introduced.

Projected MAIN exact-energy active count:
3 → 5; opportunity capacity 9 → 15/week.

The earlier cod-cutlet follow-up is deferred because its exact retained source
does not justify the narrower wheat-bread form proposed by an older R1-G note.

Status:
`R2B_IMPLEMENTATION_ACTIVE`.

## R2 breakfast capacity review-ready — 2026-10-02

Accepted base:
`8995e85e4cda2ae30fc62fdc63daaf441f4226bd` (merged PR #126).

Issue #127 / PR #128.

Proof/runtime freeze:
`1d93631b07a25a260b7d45cc0b91f3437865fd8a`.

Delivered:

- `SCHOOL2022_54_1O_NATURAL_OMELET` — 150 g / 225.5 kcal;
- `SCHOOL2022_54_9K_MILK_OAT_PORRIDGE` — 200 g / 272.9 kcal;
- identity-only `MILK_2_5` and `OAT_GROATS`;
- PREPARED_OUTPUT_V1 reused without a new authority kind;
- guarded activation;
- zero-write exact replay and deliberate-deactivation preservation;
- source-tamper / partial-state / identity-conflict fail-closed coverage;
- ordinary active exact-energy BREAKFAST pool 1 → 3;
- opportunity capacity 3 → 9/week;
- persisted seven-BREAKFAST production proof under unchanged repetition=3;
- milk hard exclusion restores bounded infeasibility with no partial MealPlan;
- no migration/schema/Planner algorithm change.

Verification on the exact proof/runtime freeze:

- focused/affected R2 suite — 120 passed;
- Ruff check / format — SUCCESS;
- scope/whitespace — SUCCESS;
- AI disabled;
- migration head remains 0042.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-C production Planner proof review-ready — 2026-10-02

Implementation base:
`5bf5127a238b8bb139903f008ad7c14b9b1309c7` (merged PR #125).

Proof freeze:
`2f643303308f3bb6b95d7161435474109ad91a34`.

PR #126 proves the production Planner through persisted ordinary boundaries
without changing application runtime behavior.

Delivered proof:

- active exact-energy pool = 1 BREAKFAST + 3 MAIN;
- one complete seven-DINNER week generated and persisted;
- all three MAIN RecipeVersions used under unchanged repetition=3;
- positive individualized persisted Servings under frozen v0.4 opportunity shares;
- same semantic week + same trace fingerprint on repeated generation;
- append-only MealPlan revision history;
- materially different BREAKFAST+DINNER pattern fails boundedly with no partial
  MealPlan;
- hard FoodIngredient exclusion rejects the affected production candidate and
  persists no partial plan;
- persisted two-member exclusion/sharedness proof keeps six unaffected dinner
  events shared, preserves the unaffected member's meatball eligibility and never
  assigns meatballs to the excluded member;
- Planner version `planner-v0.4`;
- compatibility `meal-role-recipe-v2`;
- migration head 0042, no 0043;
- AI disabled;
- no runtime/schema/authority publication change.

Exact proof-head verification:

- focused/affected suite — 102 passed;
- Ruff check / format — SUCCESS;
- scope/whitespace — SUCCESS.

Independent final-review blocker closure:
the original one-member exclusion proof did not demonstrate preservation of
other members/sharedness. The corrected persisted two-member scenario closes that
gap without runtime/schema/authority changes.

Status:
`READY_FOR_FINAL_REVIEW`.

## PR #123 merged / R1-C authorized — 2026-10-02

PR #123 / R1-H merged into `main` at:

`e50da0d21a6c740e5d60c257ac64de12e0c5d2b3`.

R1-C readiness reassessment against the merged production catalogue is complete.

Current ordinary exact-energy capacity:

- breakfast: `HARD_BOILED_EGG` = 1 active RecipeVersion;
- MAIN: `BOILED_CHICKEN_MAIN_PRODUCT`,
  `SCHOOL2022_54_29M_BEEF_MEATBALLS`,
  `SCHOOL2022_54_2M_BEEF_GOULASH` = 3 active RecipeVersions;
- unchanged `max_recipe_repetitions=3`;
- seven-DINNER MAIN-only week capacity is proven through the real authoritative
  Planner request path;
- hard FoodIngredient exclusion behavior is proven.

Therefore the historical R1-C minimum prerequisite
“active exact-energy R1 candidate count > 0” is closed.

Issue #124 now owns the bounded R1-C implementation:

`R1-C: production persisted Planner proof`.

No Planner algorithm/scoring/repetition, schema/migration, additional
Recipe/Nutrition publication, Gate1-CLOSE, Shopping or later-product scope is
authorized by this transition.

Status:

`R1_C_AUTHORIZED_NOT_STARTED`.

## R1-H runtime review-ready — 2026-10-02

Accepted base:
`07af24cf1821bbb1ee9f70bdcc3311361d7b443b`.

Runtime freeze:
`c300118fd554829ddd9d6429c2abccba8dbb250b`.

Final verification:
- R1-H focused/affected — 135 passed;
- Ruff check / format — SUCCESS;
- Russian nutrition methodologies — SUCCESS;
- Docs / DC1 — SUCCESS;
- Nutrient registry V2 — focused + 4 backend shards + launcher SUCCESS;
- Partial nutrition profiles — focused + 4 backend shards + launcher SUCCESS.

After the runtime freeze, only `state/*` and test-only acceptance assertions
changed; production runtime bytes remained unchanged.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-H runtime implementation — 2026-10-02

Accepted base:
`07af24cf1821bbb1ee9f70bdcc3311361d7b443b`.

Runtime freeze:
`c300118fd554829ddd9d6429c2abccba8dbb250b`.

Implemented:

- exact consumption of merged R1-G hash-pinned publication specs;
- four identity-only FoodIngredients with no Nutrition/Composition authority;
- two exact School2022 MAIN RecipeVersions;
- exact sparse PREPARED_OUTPUT_V1 authorities;
- guarded activation;
- zero-write exact replay;
- deliberate-deactivation preservation;
- conflict/partial/failure-injection coverage;
- ordinary authoritative Planner loading and exclusions;
- real seven-opportunity MAIN-capacity proof under max repetition 3;
- no migration/schema/Planner algorithm changes.

Focused verification at runtime freeze:
`135 passed`; Ruff check/format SUCCESS; Russian nutrition methodologies SUCCESS.

Broad backend + launcher verification is now the remaining review-readiness gate.

Status:
`R1_H_BROAD_VERIFICATION_PENDING`.

## R1-G gate frozen — 2026-10-01

The docs/data evidence gate now has an exact next runtime batch.

Frozen batch:
- School2022 54-29м / beef meatballs / 80 g / 153 kcal;
- School2022 54-2м / beef goulash / 80 g / 185.6 kcal.

Completed:
- durable corpus/archive/PDF hash verification;
- USSR82 467/492/1081/208 fail-closed dispositions;
- MAIN cross-corpus ranking;
- user-approved bounded household-applicability review for 54-29м / 54-2м / 54-1р;
- exact identity-only FoodIngredient decisions;
- exact source-card/variant/energy record hash verification;
- full immutable runtime publication specs and Russian RecipeVersion seeds;
- frozen PREPARED_OUTPUT_V1 receipt for the two selected mains;
- projected Planner capacity.

Projected after runtime:
- breakfast exact-energy active = 1;
- main exact-energy active = 3;
- MAIN opportunity capacity under repetition=3 = 9/week.

No runtime, migration, schema or Planner algorithm changes are present in #121.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-G research checkpoint — 2026-10-01

Draft PR #121 now contains a substantive evidence gate rather than only a shell.

Verified:
- exact post-PR119 accepted base;
- exact durable private corpus archive bytes/hash;
- exact School2022 source PDF bytes/hash;
- 467 / 492 salt blockers remain real;
- 1081 READY_RAW is not prepared-output authority and the discovered 370 kcal row
  lacks exact selected-variant linkage;
- 208 prepared row/source basis mismatch would require forbidden scaling;
- 364 has a strong III output / nutrient-row match but is not yet fully pinned;
- School2022 exact-kcal MAIN candidates exist, but household applicability remains
  the accepted first blocker.

Added:
- `research-status.json`;
- `school2022-main-shortlist.json`;
- refined `candidate-dispositions.json`;
- research findings in the R1-G gate document.

Current runtime batch:
`EMPTY / NOT YET AUTHORIZED`.

Status:
`R1_G_EVIDENCE_RESEARCH_ACTIVE`.

## R1-G evidence gate initialized — 2026-10-01

Accepted base:
`879d68087845dea09454089e822f5d8d8238d12d` (merged PR #119).

Created:

- issue #120;
- branch `docs/r1g-catalogue-capacity-expansion-gate`;
- canonical gate draft
  `docs/family-food/r1g-catalogue-capacity-expansion-gate.md`;
- initial evidence package
  `data/curation/r1g-catalogue-capacity-expansion/`.

Initial deterministic dispositions:

- 1081 → `PREPARED_OUTPUT_RECEIPT_RESEARCH_REQUIRED`;
- 467 → `SALT_QUANTITY_RESEARCH_REQUIRED`;
- 492 → `SALT_QUANTITY_RESEARCH_REQUIRED`;
- MAIN batch → `CROSS_CORPUS_MAIN_SHORTLIST_RESEARCH_REQUIRED`.

No runtime/schema changes have started.

Status:
`R1_G_EVIDENCE_RESEARCH_ACTIVE`.

## R1-F ordinary Planner boundary acceptance — 2026-10-01

Closed the last independent-review blocker with a test-only change.

The previous synthetic R1-F exclusion proof was replaced by a real authoritative
Planner composition proof through `PlannerService.compose_authoritative_request()`.
Both pilot RecipeVersions are now verified on the ordinary candidate-loading path
with exact energy, RecipeIngredient identity and member exclusion behavior.

Runtime freeze remains:
`ac647a9fd0546876db743faf545d64ef2622c595`.

Test-only acceptance head:
`2c35a0df7a6acafec09cbc107e12ac5e3e5a19a6`.

Verification:
- R1-F focused/affected — 122 passed;
- Ruff check / format — SUCCESS;
- Docs / DC1 / R1-D / Russian methodologies — SUCCESS;
- no runtime code changed, so prior broad backend + launcher receipt remains valid.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-F final blocker closure — 2026-10-01

Runtime freeze:
`ac647a9fd0546876db743faf545d64ef2622c595`.

Closed:

- reviewed AVAILABLE/UNKNOWN partition is explicit for all 54 frozen nutrient
  codes; only ENERGY_KCAL is AVAILABLE for the two pilot Recipes;
- arbitrary UNKNOWN→AVAILABLE promotion is rejected by contract validation and
  adversarial test;
- public unchecked Recipe activation was removed from Catalogue API;
- guarded prepared activation remains the application boundary.

Verification on the runtime freeze: R1-F runtime SUCCESS with 122 tests and Ruff/
format; Docs, DC1, R1-D and Russian methodologies SUCCESS; both broad Nutrition
workflows SUCCESS with focused checks, all four backend shards and full launcher
regression.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-F final-review corrections — 2026-10-01

PR119 review blockers are implemented on runtime head
`6f7ea30c23cb8a16fd9863425026399439c371e8`.

Delivered in this correction:

- canonical 54-code prepared Nutrition projection with explicit UNKNOWN;
- zero-vs-UNKNOWN semantics locked by tests;
- PARTIAL + exact-energy Planner eligibility preserved;
- guarded prepared Recipe activation boundary;
- exact Recipe/source/process binding through the reviewed trusted seed;
- explicit adversarial tests for wrong output/source/hash/rights, wrong cooking
  process/category, rejected 697/824 144 kcal, and missing/zero/negative energy.

No migration, Planner scoring/role/repetition change, Shopping/UI/Retail/Auth/AI
scope or historical Recipe rewrite was introduced.

Runtime verification at `6f7ea30...`: R1-F runtime SUCCESS (120 tests +
Ruff/format), Docs SUCCESS, DC1 SUCCESS, R1-D SUCCESS, Russian methodologies
SUCCESS, Partial nutrition profiles SUCCESS with all backend shards + full
launcher, Nutrient registry V2 focused + all backend shards SUCCESS. The duplicate
Nutrient registry launcher was cancelled by the subsequent state-only sync; the
same `python -m pytest -q launcher/tests` command already passed on the identical
runtime head via Partial nutrition profiles and is the accepted full-launcher
receipt.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-F runtime review-ready — 2026-10-01

Runtime freeze:
`a20d13aacbd5222c696658fdde2cc4a0efbba075`.

PR119 now delivers:

- migration 0042 prepared-output Nutrition persistence;
- `PREPARED_OUTPUT_V1 / RECIPE_PREPARED_OUTPUT_NUTRITION_V1`;
- identity-only `CHICKEN_CATEGORY_2_RAW`;
- active exact-energy-ready `HARD_BOILED_EGG` at 63 kcal;
- active exact-energy-ready `BOILED_CHICKEN_MAIN_PRODUCT` at 167.7 kcal;
- historical USSR82-697 preservation;
- ordinary Planner admission;
- ingredient exclusion behavior;
- Recipe-vs-Serving identity preservation;
- exact replay/deactivation semantics;
- publication and activation failure-injection coverage.

All exact runtime-freeze workflows passed, including full backend shards and full
launcher regression in both broad Nutrition workflows.

Implementation encountered only task-local migration regression debt: older tests
hard-coded migration head/table inventory through 0041. Those strict expectations
were advanced to 0042 without weakening coverage.

Status:
`READY_FOR_FINAL_REVIEW`.

## R1-F runtime implementation active — 2026-09-30

Accepted base:
`e138d615802f7928946e419156f8c6905f04075b` (merged PR117).

PR119 implements the merged R1-F contract:

- migration 0042;
- prepared-output RecipeVersion Nutrition authority;
- source-backed breakfast/main pilot;
- exact positive energy;
- explicit activation;
- ordinary Planner admission;
- replay/immutability preservation.

Focused R1-F verification is green after correcting two task-local regressions:
legacy minimal Recipe Nutrition test scope compatibility and migration-head
expectation 0041→0042.

Broad exact-head regression remains in progress. No follow-up expansion has started.

## R1-F cooked-Nutrition authority gate started — 2026-09-30

Accepted base:
`becc00f0e94c927598f930140c385f84f80aa21d` (merged PR115).

Issue #116 and branch `docs/r1f-cooked-nutrition-authority-gate` now define the
required Implementation Contract Gate.

Evidence review selected prepared-output RecipeVersion Nutrition as the narrow
runtime seam. The gate rejects raw→cooked fallback and the incompatible 697/824
50/50 nutrient row.

No runtime, migration, data publication or Recipe activation has occurred.

## R1-E blocker clustering started — 2026-09-30

Result in current branch:
- 547/547 retained identities classified;
- deterministic next blocker assigned to every row;
- School2022 aggregate Nutrition evidence is kept as an unproven later gate rather than per-recipe truth;
- accepted R1-B blockers are derived/asserted from the publication package;
- batch alternatives are explicitly compared;
- selected first cooked-authority pilot: USSR82-453 (breakfast) + USSR82-697 (main);
- mode-independent vs mode-dependent blockers are separated;
- activation remains downstream of accepted consumption Nutrition;
- no Recipe activation or new Nutrition runtime performed.

Accepted base:
`48707e1e84eff260726609c4508f05407e9f9448` (merged PR113).

Issue #114 / branch `data/r1e-corpus-blocker-clustering` now classify the full
547-row retained recipe inventory by evidence-backed next blocker and select a
blocker-based Planner-capacity batch.

No production activation or new Nutrition/meal-composition runtime has occurred.

## R1-D corpus-wide Planner admission started — 2026-09-30

Accepted base:
`e350e747a9c6e06e74b2cd450637c25a442c8749` (merged PR111).

Issue #112 was reframed from a one-recipe pilot to corpus-wide admission and
closure. Phase A implementation now exposes all published recipes to Planner
admission and preserves fail-closed selection through explicit blockers.

Current branch:
`data/r1d-planner-capacity-candidate-audit`.

No schema/migration or production activation has occurred.

## R1 cross-corpus candidate universe approved — 2026-09-29

Accepted base:
`076de7026a48809d68f314189455b29f35e32a04` (merged PR110).

Explicit user decision:
R1 is no longer restricted to the narrow USSR82 candidate set.

R1 candidate selection may draw from all retained/reviewable DATA-CORPUS-V1
recipe source families, including USSR82, School2022 and RU-MR-2019, while
preserving exact authority requirements.

This decision changes candidate selection scope only. It does not activate,
publish or authorize runtime/schema/data changes.

Immediate next bounded operation:
docs-only Recipe Nutrition Consumed-Authority Implementation Contract Gate.

Status:
`R1_CROSS_CORPUS_CANDIDATE_UNIVERSE_APPROVED`.

## R1 cross-corpus feasibility review started — 2026-09-29

Accepted base:
`03984aae526ddcd7765f6df6f43608bd4ef0e3fa` (merged PR109).

Scope:
docs-only cross-corpus review of consumed-Nutrition authority across current
USSR82 R1, School2022, RU-MR-2019 and licensed FIC RU-NUT-DB evidence.

Retained-corpus findings recorded:
- School2022: 471 resolved routes / 420 non-clinical / 377 non-clinical material
  executable / 376 non-clinical procurement-mass ready / 0 Nutrition-ready;
- School2022 nutrient reconciliation: 976 source-valid rows across 244 recipes;
- FIC RU-NUT-DB: 3216 source records under the accepted project license receipt;
- RU-MR-2019 is not currently the shortest ordinary-household R1-C route;
- current R1 active Planner-eligible count remains 0.

No Recipe activation, candidate-set change, runtime, schema, migration or
production data publication occurred.

Status:
`R1_CROSS_CORPUS_CONSUMED_NUTRITION_REVIEW_ACTIVE`.

## R1 activation-authority source-mapping correction — 2026-09-29

PR109 review established a durable correction to the earlier R1-A recipe-specific
dependency conclusion for USSR82-697:

- `CHICKEN_CATEGORY_1_RAW` / FIC `Куры 1 кат` remains valid canonical
  category-I FoodIngredient/Nutrition authority for its own identity;
- PR101's historical statement that USSR82-697 was dependency-ready is superseded
  **only for that recipe's exact source-to-canonical mapping**;
- the reviewed USSR82 recipe 697 branch is 155 g gross / 107 g net and aligns with
  the collection/Table 23 semi-eviscerated category-II source row;
- the existing R1-B category-I binding remains immutable historical inactive truth
  and must not be reused as exact activation authority for this recipe;
- this correction does not mutate or invalidate the canonical category-I
  FoodIngredient itself.

The same review also clarifies that future activation is governed by exact
**consumed-Nutrition authority**, not by a preselected retention implementation.
Applicability-aware transformed Composition with exact reviewed yield/retention is
one possible authority route; an exact source-backed cooked-output Nutrition
authority would be a separate possible route if evidence exists and its
publication/calculation contract is reviewed. No such activation authority is
published by PR109.

Status:
`R1_ACTIVATION_AUTHORITY_REVIEW_CORRECTED / ROUTE_C_REMAINS_INACTIVE`.

## PR104 merged / post-merge integrity correction — 2026-09-27

PR104 / R1-B runtime merged into `main` at:

`75e2854eff82955b5c01ccacaca35fe0fdc534bc`.

Accepted runtime/data outcome:
- migration 0040 adds immutable RecipeVersion source-output truth;
- one reviewed USSR82-697 RecipeVersion is published inactive;
- two exact V2 Composition bindings are pinned;
- deterministic input-composition energy is 255.892000 kcal;
- four reviewed candidates remain blocked rather than weakened;
- no yield/retention/transformation authority is inferred;
- R1-B publication is atomic across Recipe/RecipeVersion, both bindings and final
  Nutrition validation.

Final exact-head `1d9e079e6ada9c6953af3248da81f8456dd55df8` verification:
Docs, DC1, Russian methodologies, Nutrient Registry V2 and Partial Nutrition
Profiles all succeeded. Registry/Partial workflows included focused checks, four
backend regression shards and launcher regression.

Post-merge audit found one repository-state defect: PR104 accidentally committed a
truncated tool rendering of `state/progress.md`, deleting accepted historical
receipts. This corrective operation restores the exact pre-PR104 history and keeps
the legitimate R1-B entries above it. Runtime/data truth is not rolled back.

## R1-B PR104 review verification — 2026-09-27

Migration 0040, immutable RecipeVersion source output and exact replay are in
PR104. Five candidate dispositions are recorded: one chicken/main RecipeVersion
published inactive, four blocked for explicit source or V2 Composition reasons.
The package pins source workbook hashes, v20 card/instruction rows and DC1
relationship row identities. Deterministic V2 validation uses input Composition
and does not activate Planner consumption or infer yield/retention.

Final exact-head CI for `1d9e079e6ada9c6953af3248da81f8456dd55df8`
passed Docs, DC1, Russian methodologies, Nutrient Registry V2 and Partial
Nutrition Profiles. Registry/Partial included full backend shards and launcher
regression.

## R1-B runtime started — 2026-09-27

Accepted main:
`fb89cfeb84f4052233f82daa7dcc2d1c07aa971a`.

Status:
`R1B_RUNTIME_ACTIVE`.

Authorized:
- migration 0040;
- RecipeVersion source output fields;
- exactly five reviewed R1-B candidate dispositions;
- exact Composition bindings and V2 Nutrition validation.

No #100 / R1-C / Shopping / API/UI work started.

## R1-B source-output contract gate started — 2026-09-27

Accepted main:
`eb803cda82ce8073443981867291716a0eb0f0ad` (merged PR101).

Status:
`R1B_SOURCE_OUTPUT_CONTRACT_GATE_ACTIVE`.

Source audit for five R1-B recipes confirms:
- exact ingredient mass coverage;
- source-backed Russian instructions;
- exact outputs: 40 / 110 / 170 / 160 / 75 g;
- one selected source scenario per recipe;
- no proxy rows.

Architecture gap:
current RecipeVersion cannot persist structured source output/yield.

Current work:
docs-only contract for minimal immutable source-output fields and migration
preservation rules.

No migration, runtime, RecipeVersion publication, Planner change or next milestone
has started.

## R1-A Planner-energy closure verified — 2026-09-27

Verified runtime/data head:
`c92a19bdc4f3760bb50f2957068682d62ac126cf`.

Final dependency result:
- 20 unique dependencies;
- 11 exact FIC publications;
- 7 accepted late-state reuses;
- 2 blockers;
- 5 recipes dependency-ready for R1-B;
- WATER/SALT exact source-published zero-energy authority added via ATOMIC v2;
- 198 canonical V2 values;
- 286 retained source observations.

Verification:
Docs #458, DC1 #320, Russian #193, Registry #339, Partial #251 — SUCCESS.
All focused suites, backend shards and launchers are green.

Status:
`R1A_REVIEW_READY`.

## R1-A review-ready — 2026-09-27

Accepted base:
`9f72f6883e092cbf79930c7ac4a5a1314c7488d8`.

Verified runtime/data head:
`1f5cc62876a6985eb0d07f119de9b3ccaf9e35d9`.

Delivered:
- exact 20-dependency manifest for the selected 7-recipe R1 batch;
- 9 exact FIC authority publications;
- 9 accepted late-state reuses;
- 2 explicit blockers;
- 162 canonical V2 values;
- 234 retained source observations;
- one-UoW fresh publication, zero-write replay, conflict/rollback/tamper tests;
- no silent generic-form substitution;
- existing current profiles preserved;
- explicit allergen authority limitation;
- 5 recipes dependency-ready for R1-B.

Verification:
Docs #446, DC1 #308, Russian #181, Registry #317, Partial #239 — SUCCESS.
Registry focused: 400 passed.
All broad backend shards and launcher regressions are green.

Status:
`R1A_REVIEW_READY`.

No RecipeVersion, Planner, Shopping, Prep, Retail, API/UI or AI work started.

## R1-A started — 2026-09-27

Accepted base:
`9f72f6883e092cbf79930c7ac4a5a1314c7488d8`.

Status:
`R1A_DEPENDENCY_CLOSURE_ACTIVE`.

Selected batch:
7 recipes / 4 breakfast-target candidates / 3 main-target candidates.

Expected new/form dependency review set:
10 external identities.

No RecipeVersion, Planner, Shopping or UI changes have started.



## Post-PR96 sequencing corrected — 2026-09-26

Accepted main:
`7443f56b856184db6ddb040b9d68425db9f8d41a`.

PR97:
`SUPERSEDED_CLOSED_UNMERGED`.

Correction result:
- no regression to DC1-era preflight state;
- accepted DATA-CORPUS-V1 contract/source foundation remains accepted;
- the DATA-CORPUS-V1 baseline remains incomplete and Issue #67 stays active;
- Steps 4–10 remain the later controlling implementation history;
- dependency-driven DC2/DC3 publication sequencing is restored;
- DC3 may not bypass unresolved required DC2 food/form/Nutrition dependencies;
- no specific next production batch is authorized by PR98;
- no per-recipe governance milestone is introduced by default;
- PR9 remains blocked until DC4 + Gate1-CLOSE.

Status:
`POST_PR96_DC23_SEQUENCE_RESTORED`.

No production data/runtime changes occurred in this correction.


Next step after merge:
select and explicitly authorize one concrete bounded DC2 or DC3 operation under
Issue #67; implementation does not start automatically.

## PR96 Step 10-B review-ready — 2026-09-26

Verified runtime/test head:
`8b38053697845c7c63936a6b462e98331f5bb7e1`.

Step 10-B is implemented and fully verified:
- planner-v0.3;
- neutral V2/legacy candidate Nutrition;
- exact-energy readiness semantics;
- neutral MealPlan/Serving consumption;
- unknown-carbohydrate propagation;
- fully V2-bound cross-context application proof.

Review:
`#5327127307 READY TO MERGE`.

Verification:
- Docs #414 / DC1 #276 / Russian #163 / Registry #274 / Partial #207 — SUCCESS;
- focused 391 / 339 passed;
- backend 1074 / 804 / 776 / 968 passed;
- launcher 643 passed, 2 skipped;
- AI_ENABLED=false.

Status:
`STEP10B_RUNTIME_REVIEW_READY`.

No migration or production activation occurred.

## Step 10-B runtime active — 2026-09-26

Accepted base:
`1ef7d1ffd0896873034034b3eb629e62aa474803` (merged PR95).

Initial runtime implementation:
- planner-v0.3;
- exact-energy readiness seam;
- neutral Planner candidate Nutrition;
- neutral MealPlan/Serving consumption;
- legacy compatibility defaults;
- cross-context synthetic proof;
- verification workflow routing.

Status:
`STEP10B_RUNTIME_VERIFICATION_PENDING`.

No migration, activation or Step 11 work occurred.

## PR95 Step 10-A review-ready — 2026-09-26

Verified runtime head:
`3c779c7a0184be6f6838720b6fde78dbe482e8e8`.

Step 10-A is implemented and fully verified:
- 0039 immutable RecipeIngredient composition authority binding;
- exact Step 9 production binding;
- canonical 54-code Recipe V2 Nutrition;
- neutral legacy/V2 projection;
- exact legacy carbohydrate crosswalk;
- replay/rollback/immutability/race protections.

Runtime review:
`#5326633449 READY TO MERGE`.

Verification:
- Docs #404 / DC1 #266 / Russian #153 / Registry #257 / Partial #197 — SUCCESS;
- focused 352 / 300 passed;
- backend 1073 / 836 / 753 / 956 passed;
- launcher 643 passed, 2 skipped;
- AI_ENABLED=false.

Status:
`STEP10A_RUNTIME_REVIEW_READY`.

No Step 10-B work occurred.

## Step 10-A runtime active — 2026-09-26

Accepted base:
4f9331a8fa73f8488a07295076b0425c00e6654e (merged PR94).

Runtime branch and draft PR95 created.

Implemented:
- 0039 RecipeIngredient composition binding persistence;
- immutable binding guards;
- Nutrition-owned read/write scope;
- canonical V2 RecipeVersion Nutrition;
- neutral consumption projection;
- exact Step 9 binding publisher;
- focused acceptance tests.

Status:
STEP10A_RUNTIME_VERIFICATION_PENDING.

No Step 10-B work occurred.

 PR94 final compatibility correction review-ready — 2026-09-26

Semantic head:
5e2d9a9336a94798327e3a9445e0dffd41e05ff9.

Closed review #5326205581:
legacy NutritionValues.carbohydrates_g now maps exactly and only from
CARBOHYDRATE_BY_DIFFERENCE under RECIPE_COMPOSITION_NUTRITION_V1.

Forbidden:
- CARBOHYDRATE_AVAILABLE fallback;
- STARCH+SUGARS synthesis.

Step 9 legacy projection remains INCOMPLETE.

Review #5326221930: READY TO MERGE.

Verification:
Docs #375 / DC1 #237 SUCCESS.
Registry focused 328.
Partial focused 276.

Status:
STEP10_CONTRACT_GATE_FINAL_CORRECTED_REVIEW_READY.

No runtime/schema/production data mutation occurred.

## PR94 final compatibility blocker corrected — 2026-09-26

Review #5326205581 blocked the gate on an unfrozen legacy carbohydrate crosswalk.

Correction:
`NutritionValues.carbohydrates_g` now maps exactly and only from
`CARBOHYDRATE_BY_DIFFERENCE` under
`RECIPE_COMPOSITION_NUTRITION_V1`.

AVAILABLE carbohydrate and STARCH+SUGARS are explicitly forbidden fallbacks.

Status:
STEP10_CONTRACT_GATE_FINAL_COMPATIBILITY_CORRECTION_VERIFICATION_PENDING.

No runtime/schema/production data changed.

## PR94 deep-corrected Contract Gate review-ready — 2026-09-26

Corrected semantic head:
560cce41e1c1ce54212052bd95dfc8fe4b0cdb13.

Closed deep-review blockers from #5326074689:
1. exact canonical V2 request-set identity;
2. separate recipe-level calculation/version policy;
3. exact durable Planner version identity.

Additional bounded closures:
- gram-only Recipe V1 mass authority;
- optional/transformed roots fail closed in V1;
- historical read vs mutable active-state boundary;
- replay created_at preservation;
- SQL REPLACE immutability.

Corrected semantic review:
#5326161326 READY TO MERGE.

Verification:
Docs #373 / DC1 #235 SUCCESS.
Registry focused 328 passed.
Partial focused 276 passed.
54/54 request-set comparison PASS.

Status:
STEP10_CONTRACT_GATE_DEEP_CORRECTED_REVIEW_READY.

No runtime/schema/production data mutation occurred.

## PR94 deep semantic blockers corrected — 2026-09-26

Review #5326074689 blocked the gate on:
- missing canonical V2 request-set identity;
- missing separate recipe-level calculation version;
- non-exact Planner version identity.

Corrections:
- exact RECIPE_V2_NUTRIENT_SET_V1 / 54-code request set;
- exact RECIPE_COMPOSITION_NUTRITION_V1 recipe formula;
- exact FOOD_COMPOSITION_APPLICABILITY_V2 lower-level formula;
- exact planner-v0.3 for Step 10-B;
- historical read / mutable active-state boundary frozen.

Status:
STEP10_CONTRACT_GATE_DEEP_CORRECTION_VERIFICATION_PENDING.

No runtime/schema/production data changed.

## PR94 corrected Contract Gate review-ready — 2026-09-26

Corrected semantic head:
c23bca0e6df4787f8f083a976fd6257e454d1777.

Closed blockers from review #5325781916:
1. binding owner / UoW;
2. in-UoW active dependency validation for fresh and replay;
3. exact immutable calculation-policy identity.

Corrected semantic review:
#5325809090 READY TO MERGE.

Verification:
Docs #368 / DC1 #230 SUCCESS.
Registry focused 328 passed.
Partial focused 276 passed.

Status:
STEP10_CONTRACT_GATE_CORRECTED_REVIEW_READY.

No runtime/schema/production data mutation occurred.

## PR94 Contract Gate blockers corrected — 2026-09-26

Review #5325781916 blocked the gate on ownership/UoW, transaction-time active
dependency validation and unfrozen calculation-policy identity.

All three are corrected in the canonical Step 10 contract:

- Nutrition owns the binding authority;
- one Nutrition-owned UoW owns dependency reads/classification/write;
- fresh and replay recheck active dependency inside that UoW;
- external preflight is non-authoritative;
- policy is exactly FOOD_COMPOSITION_APPLICABILITY_V2;
- returned CompositionResult.calculation_version must match the persisted policy.

Status:
STEP10_CONTRACT_GATE_CORRECTED_VERIFICATION_PENDING.

No runtime/schema/production data changed.

## PR94 Step 10 Contract Gate review-ready — 2026-09-26

Semantic head:
761871e36a5a019621eb0c8e7900b2dfcf5e2773.

The docs-only Step 10 gate is complete and reviewed.

It freezes:
- Step 10-A: migration 0039 + immutable Composition authority binding +
  canonical V2 Recipe Nutrition + neutral consumption projection;
- Step 10-B: Planner V2 readiness + planner version advance + MealPlan/Serving
  consumption, only after Step 10-A merge;
- no production Step 9 Recipe activation;
- no MealRole compatibility expansion;
- legacy Nutrition preservation;
- unknown WATER/carbohydrate preservation.

Verification:
Docs #366 / DC1 #228 SUCCESS.
Semantic review #5325759751 READY TO MERGE.

Status:
STEP10_CONTRACT_GATE_REVIEW_READY.

No runtime/schema/production data mutation occurred.

## PR93 merged / Step 10 gate opened — 2026-09-26

PR93 merged as:

d0a1a217d3e23b0b930f14de37405a7ca7ba3d16

Step 9 is accepted.

The next bounded operation is the docs-only Step 10 Recipe V2 Nutrition / Planner
Integration Contract Gate.

Preflight discovered a required immutable Composition authority seam: persisted
RecipeIngredient currently does not pin FoodCompositionVersion, so general
Nutrition must not infer latest/current Composition.

Status:

STEP10_CONTRACT_GATE_ACTIVE

No runtime/schema/activation work has occurred.

## PR93 corrected runtime verified — 2026-09-26

Runtime correction head:
`99f3d2b9ae592e9370a0f432316828da7a3b6cfb`.

Closed:
1. exact replay now fails closed when the required Step 8 FoodIngredient becomes
   inactive between external preflight and strict write-UoW reconcile;
2. a concurrent exact publication after external FRESH preflight now resolves as
   successful zero-write EXACT_REPLAY rather than a stale-disposition RuntimeError.

Verification on the corrected runtime:
- Docs #360 / DC1 #222 / Russian #123 / Registry #201 / Partial #152 — SUCCESS;
- focused 328 / 276 passed;
- backend 1202 / 751 / 650 / 991 passed;
- launcher 643 passed, 2 skipped;
- `AI_ENABLED=false`.

Status:
`STEP9_RUNTIME_CORRECTED_REVIEW_READY`.

No Step 10 work occurred.

## PR93 transaction/replay correction — 2026-09-26

The later independent exact-head review superseded the earlier READY TO MERGE
status with two blockers:
- inactive Step 8 dependency could pass an exact replay race;
- loader trusted stale external FRESH disposition after the write-UoW recheck.

Both are corrected in PR93 with two adversarial race tests. Default historical
`reconcile_seed()` behavior remains unchanged; the stricter dependency guard is
limited to trusted preflight / `strict_history=True`.

The prior runtime head
`31751069adec7ada062c8b4b7fcb291f4cd89bed` is no longer the current runtime
verification receipt after this code change.

Status:
`STEP9_RUNTIME_CORRECTED_VERIFICATION_PENDING`.

No Step 10 work occurred.

## PR93 Step 9 runtime-data review-ready — 2026-09-26

Verified runtime head:
`31751069adec7ada062c8b4b7fcb291f4cd89bed`.

Step 9 publication is implemented and verified:
- inactive Recipe;
- SOURCE_VERIFIED immutable v1;
- exact Step 8 10 g dependency;
- two material source-backed steps;
- institutional applicability preserved;
- 17-value deterministic V2 validation;
- exact replay zero-write;
- activation-preserving replay;
- strict in-UoW history recheck;
- rollback and Planner exclusion verified.

Verification:
Docs #358 / DC1 #220 / Russian #121 / Registry #198 / Partial #150 SUCCESS.
Semantic review #5325378822 READY TO MERGE.

Status:
`STEP9_RUNTIME_REVIEW_READY`.

No Step 10 work occurred.

## Step 9 runtime authorized — 2026-09-26

PR92 is merged into main at
`2c50782b17584a5708a946e497d6a628977420e9`.

The user explicitly authorized Step 9 runtime/data publication under the merged
corrected Contract Gate.

Status:
`STEP9_RUNTIME_ACTIVE`.

No Step 10 activation or Planner integration is authorized.

## PR92 corrected gate review-ready — 2026-09-26

Both blockers from review #5324872702 are closed.

Corrected semantic head:
`3f7a4276ca623c23b61cb344c75e3751f2f83f54`.

Frozen corrections:
- institutional-only holding/14 °C are source context, not domestic executable steps;
- exact process quarantine hash pinned;
- fresh Step 9 Recipe is inactive;
- default-preserving initial activation seam frozen;
- replay never mutates activation;
- current Planner candidate pool remains unchanged before Step 10.

Verification:
Docs #353 SUCCESS; DC1 #215 SUCCESS; corrected review #5324890694 READY TO MERGE.

Status:
`STEP9_CONTRACT_GATE_CORRECTED_REVIEW_READY`.

No runtime/schema/production RecipeVersion write occurred.

## PR92 blockers corrected — 2026-09-26

Review #5324872702 found:
1. institutional-only refrigerated-holding evidence was being promoted to a
   domestic RecipeStep;
2. active SOURCE_VERIFIED Recipe would enter current Planner enumeration before
   Step 10.

Corrected contract head:
`1c8dc51c889c50713f0027efe0d31a31a9f66f7b`.

Corrections:
- exact institutional process-evidence hash pinned;
- only material preparation facts become RecipeSteps;
- institutional holding/14 °C stay source context;
- home storage remains not granted;
- fresh Step 9 Recipe is inactive;
- additive initial-activation seam is frozen with default-preserving behavior;
- replay never mutates activation;
- Planner candidate pool stays unchanged before Step 10.

Status:
`STEP9_CONTRACT_GATE_CORRECTED_REVERIFYING`.

No runtime/schema/production RecipeVersion write occurred.

## PR92 Step 9 Contract Gate review-ready — 2026-09-26

Step 9 preflight is frozen in:
`docs/family-food/russian-recipe-version-publication-contract.md`.

Verified semantic head:
`b0b5f890ce850075ea91d43e54bc8f93a6497c0d`.

Outcome:
- exact School2022 source lineage and one-food execution route pinned;
- Recipe/RecipeVersion/ingredient/process fields frozen;
- canonical factual-publication rights boundary frozen;
- deterministic 10 g V2 Composition acceptance frozen;
- legacy current-profile Nutrition path explicitly excluded;
- strict replay/conflict semantics frozen;
- no migration/source-corpus/Planner expansion.

Verification:
Docs #350 SUCCESS; DC1 #212 SUCCESS; semantic review #5324830015 READY TO MERGE.

Status:
`STEP9_CONTRACT_GATE_REVIEW_READY`.

No runtime/schema/production RecipeVersion write occurred.

## Step 9 Contract Gate started — 2026-09-26

PR91 is merged at:
`88a22a3cdfdd13d5481875dcd499abf06939582c`.

Step 8 is accepted.

Step 9 preflight selected the same exact School2022 `53-19з` vertical slice and
confirmed:
- source material execution is one exact 10 g ingredient;
- Step 8 closes the required food/composition dependency;
- existing Recipe Catalogue persistence is sufficient without migration;
- canonical normative-recipe rights policy allows narrow factual publication;
- old v0.3 rights/carbohydrate blockers must be adjudicated explicitly;
- legacy current-profile NutritionService cannot be used for the non-current
  Step 8 profile;
- V2 Composition is the Step 9 deterministic calculation authority;
- Planner integration remains Step 10.

Status:
`STEP9_CONTRACT_GATE_ACTIVE`.

No runtime/schema/production RecipeVersion write has occurred.

## Step 8 runtime/data review-ready — 2026-09-25

Accepted base:
`76ca8f8ffba589576af4e0fad4d7a4817a84089f`.

PR91:
`feat/step8-recipe-dependency-butter-runtime`.

Verified runtime/test/workflow head:
`068847f4a3b886e6b8133558f2d4820a6a01474e`.

Status:
`STEP8_RUNTIME_REVIEW_READY`.

Delivered:
- one exact FIC-backed butter FoodIngredient;
- source-only no-added-salt form binding;
- explicit WATER unknown;
- 17-value V2 vector;
- non-current profile;
- ATOMIC v1 / INPUT;
- idempotent fresh/replay semantics;
- conflict and rollback protection;
- generic butter/history preserved;
- no transformation or RecipeVersion;
- no migration/schema change;
- CI focused paths explicitly include Step 4 + Step 8 suites.

Verification:
- Registry #180 SUCCESS: focused 310; shards 1205/798/614/959; launcher 643/2 skipped;
- Partial #139 SUCCESS: focused 258; shards 1205/798/614/959; launcher 643/2 skipped;
- Russian #116 SUCCESS;
- Docs #347 SUCCESS;
- DC1 #209 SUCCESS;
- AI_ENABLED=false;
- bounded patch audit clean.

Step 9 remains not started.

## Step 8 runtime authorized — 2026-09-25

PR90 is merged into main at
`76ca8f8ffba589576af4e0fad4d7a4817a84089f`.

The user explicitly authorized Step 8 runtime/data publication under the merged
Contract Gate.

Status:
`STEP8_RUNTIME_ACTIVE`.

Scope is exactly one FIC-backed butter bundle; no schema/migration/Step 9 work is
authorized.

## PR90 corrected Contract Gate review-ready — 2026-09-25

The unsalted-form blocker from review #5312850815 is closed in the canonical
Step 8 Contract Gate.

Corrected semantic head:
`f0b2fa24403589de8b6c16a20b3cc326772c0fbe`.

Frozen closure:
`FIC DB/533 salt_ad=0.0` is source-only form compatibility for no added salt;
it remains outside the V2 nutrient vector and cannot be inferred from sodium.

Adversarial acceptance now rejects non-zero/null/missing salt evidence.

Verification:
Docs #345 SUCCESS; DC1 #207 SUCCESS; corrected review #5314905510 READY TO MERGE.

Status:
`STEP8_CONTRACT_GATE_CORRECTED_REVIEW_READY`.

No runtime/schema/production data/Step 9 work occurred.

## PR90 blocker correction — 2026-09-25

Re-review #5312850815 identified an unsalted-form authority gap in the Step 8
Contract Gate.

The canonical contract now closes it with exact FIC DB/533 source evidence:

`salt_ad = 0.0` / source label `Добавленная соль`.

The evidence is source-only form compatibility for no added salt. It does not
become canonical V2 nutrition, does not imply zero sodium, and cannot be inferred
from sodium. Non-zero/null/missing salt evidence is an explicit publication
conflict.

No runtime/schema/production data changed.

Status:
`STEP8_CONTRACT_GATE_CORRECTED_REVERIFYING`.

## Step 8 Contract Gate review-ready — 2026-09-24

Accepted base:
`8ae941a1f5c4f07177b2e80272e582f8690dd747`.

PR90:
`docs/step8-recipe-dependency-food-batch-contract`.

Verified semantic head:
`49c291ab5e46a88e34a6f3ae897c32f4cccc6378`.

Status:
`STEP8_CONTRACT_GATE_REVIEW_READY`.

Frozen:

- exact Step 9 target School2022 53-19з;
- exact new butter identity;
- exact licensed FIC DB/533 authority;
- 17-value sparse V2 vector with WATER unknown;
- non-current profile + ATOMIC v1 / INPUT;
- zero transformation/applicability publication;
- no migration/schema;
- one-food bounded vertical-slice scope.

Verification:

- Docs #343 SUCCESS;
- DC1 #205 SUCCESS;
- semantic review #5303638521 READY TO MERGE;
- scope/whitespace clean;
- 0 behind main;
- unresolved threads 0.

No production Step 8 data, Step 9 RecipeVersion or Step 10 Planner work occurred.

## Step 8 Contract Gate started — 2026-09-24

PR89 is merged into main at
`8ae941a1f5c4f07177b2e80272e582f8690dd747`.

The user explicitly authorized continuing to the next bounded Russian-data
integration operation.

Under the repository Implementation Contract Gate rule, current work is
documentation/preflight only.

Preflight selected the minimum-risk vertical slice:

- Step 9 target source card: School2022 `53-19з`;
- dependency: exact unsalted 72.5% butter;
- new source-faithful FoodIngredient:
  `BUTTER_PEASANT_72_5_UNSALTED`;
- licensed FIC authority: code 1417 / DB/533;
- exact raw record SHA-256:
  `b21345dd5ffa8b1348931808067b116940a252abec6c26b01870c192829a711d`;
- expected 17-value sparse V2 vector because source `water=null`;
- expected ATOMIC v1 / INPUT;
- no transformation/applicability and no schema migration.

The durable private corpus archive was independently retrieved and hash-verified.

Status:
`STEP8_CONTRACT_GATE_ACTIVE`.

No production Step 8 data or Step 9 RecipeVersion has been published.

## Step 7 runtime review-ready — 2026-09-24

Accepted base:
`71e4cfc63908440a54631e68b7507e94311980d2` (merged PR88).

PR89:
`feat/step7-transformation-applicability-runtime`.

Verified runtime/test/workflow head:
`e481b6cda42afa2f33e5239262dae3f3c6780797`.

Status:
`STEP7_RUNTIME_REVIEW_READY`.

Delivered:

- immutable TransformationApplicability dependent state;
- migration `0038_transformation_applicability`;
- explicit V2 registry-aware retention seams;
- applicability-aware V2 publication/calculation;
- exact food/season/evidence-scope enforcement;
- late-applicability and mixed-registry fail-closed behavior;
- same-UoW rollback proof;
- legacy V1 replay/snapshot semantics preserved;
- no production numeric source-loss publication.

Verification:

- Russian methodologies #113 SUCCESS;
- Registry V2 #169 focused: 280 passed;
- Partial #130 SUCCESS:
  - focused 228 passed;
  - backend shards 1252 / 768 / 582 / 962 passed;
  - launcher 643 passed, 2 skipped;
- Registry V2 launcher: 643 passed, 2 skipped;
- AI_ENABLED=false;
- bounded GitHub patch whitespace/conflict/scope audit clean.

Step 8+ remains not started.
PR89 is not merged; stop for review.

## Step 7 Contract Gate review-ready — 2026-09-24

Accepted base:
`6ec1069d867388e5d1f4782ce6cdeed08c017694`.

PR88:
`docs/step7-transformation-applicability-contract`.

Verified contract head:
`7068b4d7af9d0b8817e933daeaa89a08f68feb26`.

Status:
`STEP7_CONTRACT_GATE_REVIEW_READY`.

Delivered docs-only contract freezes:

- exact transformation applicability ownership;
- V1 historical replay preservation;
- explicit V2 retention registry seams;
- no V1→V2 factor relabelling;
- exact food/season/source scope;
- no late applicability;
- expected additive 0038 migration;
- synthetic-only initial runtime publication boundary;
- 33 adversarial runtime acceptance cases.

Verification:
- Docs #335 SUCCESS;
- DC1 #197 SUCCESS;
- semantic review #5299903757 READY TO MERGE.

No runtime/schema/data publication occurred.
Step 8+ remains not started.


## Step 7 Contract Gate started — 2026-09-24

PR87 / Step 6B is merged into main at
`6ec1069d867388e5d1f4782ce6cdeed08c017694`.

The user explicitly authorized Step 7 transformation applicability.

Under the repository Implementation Contract Gate rule, current work is
documentation/preflight only.

Preflight established:

- legacy Composition retention semantics are V1-pinned;
- 0035 already carries registry identity in retention rows;
- old retention snapshot hashes cannot safely absorb a new registry field;
- no implicit V1→V2 retention reuse is acceptable;
- exact applicability must include food, source/process scope and explicit season
  semantics;
- source corpus loss/retention rows remain non-production evidence.

Canonical gate created:
`docs/family-food/transformation-applicability-contract.md`.

Expected runtime migration after a separately accepted gate:
`0038_transformation_applicability`.

Current status:
`STEP7_CONTRACT_GATE_ACTIVE`.

No runtime/schema/numeric transformation publication is authorized yet.


## Step 6B runtime review-ready — 2026-09-23

PR87 verified runtime/test head:
`8853d2a09240d26997c83915bc4167ab39979323`.

Status:
`STEP6B_RUNTIME_REVIEW_READY`.

Delivered:

- MealPlan reference-methodology dependent pins;
- immutable member target-input snapshots;
- complete-or-zero coverage;
- Step 6A selection ownership validation;
- Russian applicability at week_start;
- SQLite member-state CAS guard;
- migration 0037;
- zero-backfill legacy compatibility;
- Planner default preservation.

Verification:
- Docs #331 SUCCESS;
- DC1 #193 SUCCESS;
- Russian #98: 380 passed;
- Registry #139: 257 focused, 4/4 backend shards, launcher 643/2 skipped;
- Partial #109: 228 focused, 4/4 backend shards, launcher 643/2 skipped.

Step 7+ remains not started and not authorized.


## Step 6B runtime authorized — 2026-09-23

PR86 merged into main at
`ef021c44e3166fbd2aa930c35b57dcb258e11bcc`.

The user explicitly authorized the next bounded Step 6B runtime operation.

Current target:
`MealPlanMemberReferenceMethodologyPin` persistence with additive migration
`0037_meal_plan_reference_methodology_pins`.

Step 7+ remains not started.

Current status:
`STEP6B_RUNTIME_AUTHORIZED`.


## Step 6A runtime review-ready — 2026-09-23

PR86 runtime head:
`e03be7b0c4a9b7766a961026cdf8de7d1f56d8d8`.

Status:
`STEP6A_RUNTIME_REVIEW_READY`.

All independent re-review blockers are closed:

- SQLite cross-connection state revalidation now uses a real CAS/write-intent
  guard and has a real two-connection regression;
- no-op request-id semantics are explicitly consistent with zero-write behavior;
- durable state records final verification.

Runtime verification is fully green:
- Docs #314;
- DC1 #176;
- Russian #81: 358 passed;
- Registry #110: 257 focused, 4 backend shards, launcher 643/2 skipped;
- Partial #92: 228 focused, 4 backend shards, launcher 643/2 skipped.

Step 6B remains not started and not authorized.


## Step 6A runtime authorized — 2026-09-23

PR85 merged into main at
`e38692f7839ecab2da9499dc968dd01638227046`.

The user explicitly authorized Step 6A runtime implementation.

Current target:
`MemberReferenceMethodologySelection` persistence with additive migration
`0036_member_reference_methodology_selection`.

Step 6B / migration 0037 remains not started.

Current status:
`STEP6A_RUNTIME_AUTHORIZED`.


## Step 6 PR85 blocker correction — 2026-09-23

Independent re-review found three Contract Gate blockers despite green CI.
All three are now corrected in the canonical Step 6 contract:

- runtime split into Step 6A / 0036 and Step 6B / 0037;
- source-native Russian food policy removed from member reference selection;
- exact retry uses persisted request identity rather than bundle equality.

The contract also preserves:

- NASEM personal baseline;
- optional additive Step 5 Russian group reference;
- no invented historical backfill;
- Household/member stale-read guards;
- `MealPlan.week_start` replay date in Step 6B;
- reserved 0033;
- no Planner/API/UI default switch.

Current status:
`STEP6_CONTRACT_GATE_REVERIFYING`.


## Step 6 Contract Gate drafted — 2026-09-23

Accepted base:
`3de3c58ee898284f8d2168af1aae04af754a6bfc`.

Canonical contract:
`docs/family-food/persisted-nutrition-methodology-selection-contract.md`.

Preflight closed the main hidden couplings before runtime:

1. mutable HouseholdMember cannot own replayable methodology history;
2. methodology version alone cannot reproduce a historical NASEM target;
3. MealPlan must pin the exact methodology selection plus member calculation
   input snapshot;
4. Russian group reference remains additive to NASEM, not a replacement;
5. existing plans must not be backfilled with invented selection state;
6. additive 0036 is expected; reserved 0033 remains reserved.

Current status:
`STEP6_CONTRACT_GATE_REVIEW_PENDING`.

No runtime/schema implementation is included in this gate.


## Step 6 Contract Gate authorized — 2026-09-23

PR84 merged into `main` at
`3de3c58ee898284f8d2168af1aae04af754a6bfc`.

Russian-data integration Steps 1–5 are accepted.

The user explicitly authorized Step 6:
**persisted nutrition methodology selection**.

Current operation is the required pre-implementation Contract Gate only.
No migration/runtime implementation has started.

Preflight already proves that methodology version alone is insufficient for
historical planning replay because HouseholdMember nutrition inputs are mutable.
The gate will freeze an immutable/versioned member selection and MealPlan/member
pin + calculation-input snapshot boundary while preserving existing plans and
current Planner/NASEM behavior.

Current status:
`STEP6_CONTRACT_GATE_ACTIVE`.


## Step 5 Contract Gate merged; runtime authorized — 2026-09-23

PR83 merged into `main` at
`f12a3f58279eb07c710d1ff889cc70d933da3310`.

Accepted Contract Gate:
`docs/family-food/reviewed-russian-reference-table-contract.md`.

The user explicitly authorized the next bounded operation: Step 5 runtime
publication of the reviewed Russian adult micronutrient group-reference table.

Frozen publication target remains:

- 48 rows;
- 24 canonical definitions × 2 sexes;
- tables 11/12 + 16/17;
- age 19+;
- KFA-independent;
- exact source Decimal values and provenance;
- pinned V2 definition/unit compatibility;
- no schema/migration;
- no Planner/API/UI default switch;
- no Step 6.

Current status:
`STEP5_RUNTIME_AUTHORIZED`.

## Step 5 contract gate authorized — 2026-09-22

PR82 Step 4C is merged at
`aa5ebcb4c70c9adee0fd1242f520ef1298f6b167`.

The user authorized the next roadmap item:
**reviewed Russian reference table**.

Contract/adversarial preflight established a bounded first publication shape:

- source `МР 2.3.1.0253-21`;
- population source transport already QA-checked in the supplied corpus;
- first production table will be adult scalar micronutrients only;
- tables 11/12 + 16/17;
- 24 canonical definitions × male/female = 48 rows;
- age 19+ from source `Старше 18 лет`;
- KFA-independent;
- no schema/migration expected;
- existing explicit Russian selector/provider boundary is reused;
- NASEM/default Planner behavior remains unchanged.

Current status:
`STEP5_CONTRACT_GATE_IN_REVIEW`.

No numeric reference-table publication has occurred in this gate.

## Step 4C runtime publication authorized — 2026-09-22

PR81 is merged at `be6eed3591752d38ece3de5892e4306134e8d762`.
The user explicitly authorized the next bounded Step 4 runtime publication.

Implementation target:
- exact five licensed RU-NUT-DB records;
- hash-pinned runtime payload and merged 18-field mapping;
- 90 V2 numeric values total;
- transaction-neutral one-bundle seam;
- one five-food UoW / one commit;
- exact replay zero-write;
- whole-batch rollback on conflict/failure;
- no migration/schema;
- current USDA truth preserved and new FIC profiles non-current.

Runtime verification is not yet recorded here; final readiness depends on the
delivery PR's exact-head focused and regression evidence.


## Step 4B RU-NUT-DB semantic mapping closure — 2026-09-22

PR80 is merged at `f7ac885dde055900b3a6397aa64a15fe698abe5b`.

The licensed five-record source-semantic review is complete:

- 26 RU-NUT-DB fields reviewed;
- 18 numeric field mappings approved;
- 8 fields deliberately deferred/source-only;
- 130 source observations retained;
- 87 published numeric / 43 published zero;
- **90 V2 numeric candidate values — 18 per food**;
- published zero is preserved as numeric zero for approved fields with explicit
  source provenance.

The closure confirms PR80's no-migration expectation. Existing `VALUE`
observations represent source-supplied numeric literals including zero; they do
not claim independent analytical exactness.

Status:
`MAPPING_FROZEN_RUNTIME_READY`.

No runtime/schema/production numeric data is changed by this evidence operation.

## Step 4 licensed RU-NUT-DB authority reconciliation — 2026-09-22

The project owner supplied the signed FIC database license and
`FamilyFoodOS-corpus-0.3.0-2026-09-20.zip`.

Verified from the archive:

- archive SHA-256:
  `c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea`;
- official RU-NUT-DB raw HTML SHA-256:
  `155107ddb381c14721c77fe995d604a5197982441446b54034e4d84645efbd6d`;
- 3216 electronic database rows;
- exact Step 4 candidates at source codes 1150/1187/1184/1204/66;
- corpus identity evidence rejects DB126 as generic `CARROT`; user approved
  new source-faithful `CARROT_RED_RAW / Морковь свежая красная`;
- first batch identity shape is now 3 reuse + 2 create
  (`CARROT_RED_RAW`, `RICE_GROATS`);
- all five are identically corroborated across the second official FIC interface;
- RU-NUT-DB differs numerically from Book2002, so Book2002 is not Step 4
  production numeric truth.

License review clears the historical `rights_use_unresolved` blocker for this
electronic source under the supplied conditions. The exact §7.1 attribution text
and §7.2 repository-link requirement are frozen in the authority receipt.

Remaining blocker is canonical source-field semantics. Across the five rows the
source contains 130 nutrient observations: 87 published numeric and 43 published
zero. Current corpus evidence safely maps only positive kcal/protein/fat values,
13 canonical V2 values total. Carbohydrate definition, hidden-field bindings and
zero semantics remain unresolved.

Because sealed vectors are immutable, no sparse production publication occurs
until the intended mapping set is explicitly frozen.


## Step 4 first Russian food batch contract gate — 2026-09-21

PR79 is merged at `0ee9e5a3335e876d5a1de6a2c32ea245efe8e5e6`; Step 3 transactional publication is accepted.

The user authorized Step 4 through the mandatory pre-implementation Contract Gate.

Preflight result:

- no new migration is expected;
- exact batch scope is five reviewed Book2002 records;
- four existing FoodIngredient identities are reused without replacing current
  USDA profiles;
- generic polished rice must become new `RICE_POLISHED_DRY`, not `RICE_WHITE`;
- explicit ATOMIC versions are SUGAR2 / CARROT2 / CABBAGE_GREEN2 / BEET1 /
  RICE_POLISHED_DRY1;
- existing V2 policy can map source-native carbohydrate explicitly to
  `CARBOHYDRATE_AVAILABLE`;
- 60 reviewed source cells imply 37 positive canonical V2 values, with
  below-detection values remaining nonnumeric and ash/organic acids retained only
  as source observations;
- Step 4 must be one five-food transaction, not five independent commits;
- adversarial preflight confirmed a hidden transaction-ownership coupling:
  Step 3 `publish()` commits its own UoW, so Step 4 requires a bounded
  transaction-neutral bundle seam plus a batch service owning the single commit.

The user stated on 2026-09-21 that they possess permission for Book2002 use.
Current repository evidence predates that statement and still reads
`BLOCKED_PENDING_RIGHTS_REVIEW`. The remaining task is to inspect the permission
and record its exact scope in an authority receipt before runtime/data publication.
No source numeric values are published by this gate.


## Step 3 transactional V2 publication runtime — 2026-09-21

Accepted base is merged PR78 at `e5466121e4958cf4fb95ba9041d1c7926daab17e`.
The user explicitly authorized Step 3 runtime implementation under the merged
transactional-publication contract.

Implementation on `feat/transactional-nutrition-publication-v2` provides:

- one reviewed publication service for
  `FoodIngredient → non-current FoodNutritionProfile + immutable observations
  → RU_NUTRIENT_REGISTRY_V2 NutrientVector → ATOMIC FoodCompositionVersion`;
- a specialized unsealed profile writer that never invokes historical V1
  auto-bootstrap;
- exact `FFO_NUTRIENT_VALUE_EVIDENCE_V2` decoding with duplicate-key rejection,
  explicit top-level method, source-neutral component identity and no fabricated
  FDC-only metadata;
- V1 provenance decoding unchanged and `source_nutrient_nbr` preserved for V1;
- explicit V2 method validation and fail-closed reviewed mapping status;
- one existing project UoW / one transaction / seal-last persistence;
- exact replay with zero database changes and stable persisted IDs;
- fail-closed profile/vector/composition conflicts, V1-seal conflict and refusal
  to adopt partial pre-existing bundles;
- rollback/failure injection after each fresh-write boundary plus commit failure;
- preservation of existing current profiles and V1-pinned CompositionCalculator
  semantics;
- no schema migration, production numeric source publication or Step 4 work.

An earlier focused exact-head generation passed 253 tests before final acceptance
hardening/state sync. Final review readiness remains tied to the merged contract's
exact-head focused, full backend, full launcher, methodology, Docs and DC1
verification on the final branch head.


## Step 3 Implementation Contract Gate — 2026-09-21

PR77 is merged at `5343734e620c9f36d24aad54320c2196588b004d`. The user accepted a new process: high-coupling
runtime work now receives a docs-only contract/adversarial preflight before code.

Step 3 preflight found the main hidden coupling before implementation: complete
`FoodNutritionProfile` insertion auto-bootstraps historical V1, which conflicts
with publishing one V2 seal for the same profile. The contract therefore requires
a specialized no-V1-bootstrap publication writer while preserving generic legacy
behavior.

The existing 0034/0035/Composition schema is sufficient; Step 3 assumes no new
migration. The contract defines one-UoW write order, non-current publication,
explicit V2 registry/version, explicit ATOMIC version, exact replay with zero
writes, fail-closed conflicts, rollback injection points and the final regression
tier. No runtime code or production Russian values are included in this gate.

Additional preflight found two more hidden cross-context assumptions before code:
the nutrient-vector reader still decodes V1/FDC-shaped provenance, and the legacy
CompositionCalculator deliberately resolves V1 nutrient definitions. The Step 3
contract now requires source-neutral V2 provenance decoding while freezing V1
evidence/decoder behavior, and explicitly leaves V2 transformation/Composition
calculation for Step 7.


## PR77 registry V2 delivery trigger — 2026-09-21

PR #77 is open from merged PR76 main. The bounded implementation now includes
registry V2 definitions, explicit Russian method adapters, migration 0035,
version-aware registry reads and V1-pinned legacy Composition semantics.

No V2 production nutrient values or Russian food profiles are published. Final
review readiness requires focused registry/migration/methodology verification,
full backend shards, full launcher regression, Russian-methodology regression,
Docs and DC1 on one exact head.

## Nutrient Registry V2 / adapters — 2026-09-21

PR76 is accepted at `011f4b74abd29f7b5ec77ab0f15998f781f43c43`.
The user authorized continuation to plan step 2.

Implementation introduces `RU_NUTRIENT_REGISTRY_V2` with 54 definitions
(51 V1 codes + three distinct Russian-reference equivalents), explicit V2
method adapters and migration `0035_versioned_nutrient_registry`.
V1 snapshot/value/seal history is preserved. Available carbohydrate is
method-independent in V2 while method remains required provenance. No implicit
vitamin-equivalent conversions are introduced.

No production V2 food vector/profile/ATOMIC value is published. Step 3 remains
transactional publication after review/merge.

## Partial nutrition profiles — migration-tail correction

The next CI generation confirmed repository compatibility and domain-state fixes.
Only two historical VECTOR-B tests remained red because their expected migration
lists stopped at `0032_meal_plan_serving`.

Those expectations now include `0034_partial_nutrition_profiles`. Their actual
rollback/resume behavior, audited VECTOR-B semantics and assertions are unchanged;
only the accepted migration tail advanced.

No functional acceptance criterion was weakened. The next CI run is the final
verification target for PR #76.

## Partial nutrition profiles — CI correction receipt

Initial PR #76 CI on pre-fix heads exposed two task-local regressions:

- profile reads during historical migration-prefix tests attempted to query the
  new observation table before migration 0034 existed;
- two new domain fixtures exercised a partial profile with the legacy
  `is_current=true` default instead of the required non-current state.

Corrections:
- repository reads now consult the migration history and treat accepted pre-0034
  complete profiles as having no new observation rows;
- partial-profile fixtures explicitly use `is_current=false`; a separate test
  proves that a partial profile cannot become current through the legacy selector.

The acceptance contract is unchanged. Final-head CI must rerun focused
migration/vector tests, full backend, full launcher, Russian methodology, DC1 and
Docs verification before review readiness is claimed.

## Partial nutrition profile storage — 2026-09-20

User approved the ten-step Russian-data integration sequence and authorized step 1
as an implementation PR.

Implemented on branch `feat/partial-nutrition-profiles` from merged PR75 main:

- `FoodNutritionProfile` legacy kcal/protein/fat/carbohydrate values may be
  explicitly unavailable;
- unavailable core fields require immutable source-observation evidence;
- source states are `value`, `missing`, `below_detection` and
  `method_incompatible`;
- partial profiles stay non-current under the legacy selector and do not receive
  V1 vector seals automatically;
- migration `0034_partial_nutrition_profiles` rebuilds profile storage and adds
  immutable observation rows;
- old profile IDs/values, vector seals and ATOMIC references are preserved;
- `0033_recipe_template_catalogue` remains reserved and unused.

Verification target includes populated upgrade, actual migration failure rollback,
backup/restore/re-upgrade, focused profile/vector regressions, full backend and
full launcher suites with `AI_ENABLED=false`.

No Russian production profile/source-use/publication is included. After merge,
step 2 is the new nutrient registry/adapters version.

## PR75 Russian methodology sync — 2026-09-20

PR75 was synchronized with merged PR74 main without force-push. User authorization
for the Russian calculation/service layer and the opt-in
`RU_SOURCE_NATIVE_PUBLISHED_ZERO_ESTIMATE_V1` policy is now explicit and durable.

The methodology trial now consumes PR74 evidence rather than the older PR72 lock.
Repository acceptance uses a numeric-free receipt derived from five reviewed
profiles / 25 core observations / 50 policy evaluations, with 3 strict unknowns,
3 approved estimated-zero interpretations and 0 canonical profile imports.
External numeric A/B hashes are not merge acceptance evidence.

No schema/migration, source rights, profile publication, Russian norm-table
publication or Planner/API/UI default change is included.

## Preserved pre-PR74-sync Russian methodology receipt — historical

The following block records the original PR75 branch state before PR74 merged.
Its base/status, local A/B-trial and “PR74 not presumed merged” wording are
superseded by the PR75 synchronized section above. It is historical evidence only.

### Original Russian methodology layer — 2026-09-20

User approved Russian method support and broader compatibility adaptation.
Base a9472c2a0bb0534b70b41c541aa0ac9b4cb26ba0. New policy layer and internal
services preserve V1 rather than relabel its USDA/NASEM semantics.
322 focused/regression tests passed; SQLite vector/ATOMIC read tested.
Independent audits caught held-observation provenance and energy partition issues;
fixed with explicit held state, original evidence receipt, basis/form checks and
reviewed disjoint energy partition requirement.

Five locked book profiles:25 core observations,50 evaluations;5 source-native
available carbs accepted per policy,3 unknowns in strict mode,3 explicitly marked
zero estimates in alternate mode. Two final trial files byte-identical. Numeric
trial stays in local deliverables/ru-methodology-trial-v1-final.json outside Git.
No source profiles imported, no automatic Russian norm table enabled.

Read docs/family-food/russian-nutrition-methodologies.md before continuation.
The next implementation dependencies (already directionally authorized) are
partial-profile persistence/registry, accepted target tables and method selection
in Planner/API/UI. Source rights and scientific mapping remain separate gates.
PR74 is not presumed merged. No new migration or live production write.


## PR73 blocker corrections — 2026-09-20

The user explicitly authorized correction of all PR73 blockers and completion
of the bounded exact-input evidence review. This does not authorize merge or
production publication.

Review hardening now:
- validates form-level authority remains unassigned/unaccepted;
- pins mapping source identity/accounting/net-mass/retention/version/context
  semantics and exact allowed flags;
- records School2022 §1.5 heat-loss treatment in a separate machine-readable
  policy without granting canonical retention authority;
- adds adversarial tests that refresh receipts/checksums before attempting
  authority promotion;
- makes current-focus merge-stable.

Reverify the final PR head and stop after review/merge pending explicit scope for
a production DC2 publication payload.

## Exact source-input mappings — 2026-09-20

Base PR72 merge: `0322d0a74a0edf53802adc394446011a7d8acc06`.
Continuation authorized by user. Prepared211 school2022 occurrence annotations:
sugar89, carrot69, cabbage24, beet12, rice17. Two suspicious source rows hold
four execution routes. Source evidence confirms polished rice and puree20%.
Immutable corpus0.3.0 and previous packages preserved. No runtime publication.

Verification: eight offline tests (including adversarial authority, mass,
exception, route, summary and manifest changes); two full builds byte-identical.
Independent source audit identified exceptions and validator gaps, now covered.
See [package](../data/curation/dc2-exact-input-mappings/README.md).
Next: review this bounded overlay, resolve nutrient method/reuse and exact
canonical profile equivalence before a separately reviewed production payload.
The user has not yet answered the nutrient-method choice; no approval inferred.


## PR72 blocker-fix receipt — 2026-09-20

Review delivery was hardened without changing evidence decisions or production data:
CI now watches every repository input consumed by the first DC2 review package;
committed validation recomputes route/summary safety and binds input-lock to the
generated receipt; current-focus is merge-stable. Reverify the final PR head and
stop after review/merge. No DC2 publication, DC3, Gate1-CLOSE or PR9 is authorized.

## Current update — first DC2 batch review, 2026-09-20

PR71 merged at `9b1d5c73da4f1d779336a35e0e7e2c2d32363e85`.
The user authorized the next source/form review stage. See
[first-batch review](../data/curation/dc2-first-batch-review/README.md) and
[current focus](current-focus.md), which supersede older execution statuses below.
25 group decisions account for1532 occurrences and24 source-record candidates;
14 profiles have earlier visual evidence. No publication, accepted canonical
mapping or nutrient-policy change. The next exact blockers are documented in
publication-decisions.md; do not restart source discovery without reading them.


Updated: `2026-09-20`

## DATA-CORPUS-V1 / DC1 recovery and delivery

DC1 recovery is review-ready on `data/data-corpus-v1-dc1` from accepted main
`d8c76a64483e3d5814e702be33c12cbe2e144160`.

- preserved the inconsistent pre-rebuild package under
  `data/curation/data-corpus-v1-dc1/recovery/pre-rebuild-b7bc19e8881ddc90/`;
- recovered the root cause: truncated text-rendered XLSX rows had been treated as
  complete source shards, causing missing recipe compositions to become zero demand;
- rebuilt directly from raw XLSX bytes plus accepted PR #39 mappings;
- recovered 68 recipe families / 991 relationship rows / 96 external identities;
- 33 existing/alias mappings are reused as identity decisions; 63 identities
  remain later DC2-level work if pursued;
- source structure is 31 one-Variant / 37 multi-Variant; after ChoiceGroup,
  optional, boundary, relationship-compatibility and semantic-label checks the
  safe branch split is 5 simple / 63 review-required;
- full v22.13 row-level equality remains blocked because exact v22.13 row-nutrient
  shards were unavailable; 20 recipes show additional non-calc relationships;
- the original 68-family funnel is preserved and its assortment skew is recorded
  rather than automatically expanding scope.

Reproducible tooling:

- `scripts/build_data_corpus_v1_dc1.py`;
- `scripts/validate_data_corpus_v1_dc1.py`;
- `scripts/test_data_corpus_v1_dc1.py`;
- `.github/workflows/dc1-verification.yml`.

Review-fix verification: exact GitHub package audit PASS; checksum manifest PASS
for all 11 generated files; full PR39 metadata is 350/363; production nutrition
metadata is 183 rows with exact Git blob identity; DC2/DC3 partitions reconcile
exactly and all 96 demands have explicit authority status.

Current heavy verification applies to generator/generated-package bytes
finalized at `78c81ff7f55c6878be9112b75f766c78fe73c639`: exact PR39 mapping inputs and
production nutrition seed were restored byte-for-byte; raw XLSX source hashes
were enforced by the current generator; two independent builds PASS; validator
A/B PASS; 15-case adversarial suite PASS; A==B deterministic comparison PASS.

The 28 previously labelled source-family "identified" rows are now explicitly
`SOURCE_FAMILY_SEARCH_TARGET_EXACT_RECORD_UNVERIFIED`: they are search
priorities only, not evidence that a compatible FIC/USDA record exists.

Raw XLSX source bytes remain operator-managed external evidence. Canonical source
identity is the exact expected file set plus per-file SHA-256; ZIP/container hash
is diagnostic only. The raw source ZIP is forbidden as a GitHub Actions artifact
in this public repository; only regenerated package outputs may be retained.
Automatic PR CI verifies the committed package; full raw-source rebuild is manual
`workflow_dispatch` against explicit `target_ref`, using the temporary URL
only through `DC1_SOURCE_BUNDLE_URL`.

Later state-only commits do not change generator/generated-package bytes covered
by the heavy verification above. No production data/schema/migration/Planner/API/UI change.

DC1 remains ACTIVE / REVIEW-READY. DC2/DC3 are NOT STARTED. Stop after review/merge.

## Historical milestone receipts

The sections below are historical accepted progress snapshots. They do **not**
represent the current authorized operation. Current authorization and sequencing
are defined by `state/current-focus.md` and the latest canonical DATA-CORPUS-V1
documents.

## FamilyFoodOS milestone status — historical snapshot

```text
PR0   Frozen Fork                          COMPLETE
PR1   Identity Detox                       COMPLETE
PR2-A Architecture & Persistence Contract COMPLETE
PR2-B Persistence Foundation               COMPLETE
PR2-C Household Foundation                 COMPLETE
PR2-DOCS Canonical Roadmap Sync            COMPLETE
PR3   FoodIngredient Catalogue             COMPLETE
PR4-DATA Recipe coverage support           COMPLETE
PR4-DATA2 Russia/SPB corpus re-curation    COMPLETE
PR4   Recipe Catalogue                     COMPLETE
PR5   Pantry                               COMPLETE
PR6   Nutrition Core                       COMPLETE (PR6-CLOSE accepted)
PR7-SUPPORT Meal Pattern Catalogue          COMPLETE (#47 / PR #51)
PR7   MealPlan / Serving                    COMPLETE (#53 / PR #54)
PR8   Planner v0                            COMPLETE (#57 / PR #59)
GATE1-A candidate data readiness           ACTIVE AT TIME OF SNAPSHOT (#61)
GATE1-A-E1 primary-source evidence          ACTIVE AT TIME OF SNAPSHOT (#64)
GATE 1 Planning Core                        NOT STARTED
```

Canonical implementation order remains `docs/family-food/master-roadmap.md`.


## GATE1-A-E1 primary-source evidence kickoff

PR #63 is MERGED; accepted post-PR63 main:

`7408d161575870149f0d1938e1f126bb41561537`.

User authorization to continue Gate1-A is recorded as bounded Issue #64:

`GATE1-A-E1 — Primary-source authority review for minimum candidate set`.

Accepted PR63 audit baseline:

- 30 current verified RecipeVersions;
- 29 `INCOMPLETE` / 1 `CONDITIONAL`;
- only current Planner-eligible candidate:
  `WIC1_OVERNIGHT_OATS_CINNAMON_APPLE:v2`;
- generic/current-largest fixture capacity = 7 versions;
- generic repair gap = 6;
- target selection remains
  `TARGET_SELECTION_BLOCKED_PENDING_PRIMARY_EVIDENCE_REVIEW`;
- final blocker classification:
  70 new-primary-evidence / 16 immutable-revision / 7 exact-rebind /
  1 profile-or-form repair.

E1 reviews only the six current minimum-set candidates:

- `FNS2_ORANGE_PORK_CHOPS`;
- `FNS4_OVEN_FRIED_FISH`;
- `FNS5_BAKED_LENTILS_CASSEROLE`;
- `SNAP4_DILLED_FISH_FILLETS`;
- `TNC6_EGGS_SPINACH`;
- `WIC1_BEYOND_BASIC_GRILLED_CHEESE`.

Fallback review is conditional and limited to
`SNAP4_SPANISH_FRITTATA` and `SNAP4_BRAISED_CHICKEN_SPINACH`.

E1 is research/evidence only: no production FoodIngredient/Nutrition/evidence/
assessment/RecipeVersion publication, no schema/migration, no Planner change.
Migration head remains `0032_meal_plan_serving`; `0033_recipe_template_catalogue`
remains reserved.

After E1 review/merge, stop for a separately authorized production data-repair
operation. Gate1-CLOSE and PR9 remain **NOT STARTED**.

## GATE1-A Planning Core candidate data readiness kickoff

User authorization recorded after merged PR #60.

- Issue: #61 — `GATE1-A — Planning Core candidate data readiness`.
- Accepted starting main:
  `792d855448e16edcf36b41e0f6e321346fb915ed`.
- Accepted migration head remains `0032_meal_plan_serving`.
- `0033_recipe_template_catalogue` remains reserved and untouched.
- Gate1-A is a bounded data-readiness operation, not Gate1-CLOSE and not PR9.
- Historical PR8 kickoff blocker was 30/30 unknown-kcal. PR #63 supersedes that
  execution-state snapshot with the fresh Gate1-A result: 29 `INCOMPLETE` and
  one Planner-eligible `CONDITIONAL` oatmeal.
- First required step is a fresh current-truth blocker matrix for all 30 recipes;
  historical PR6 audits are prioritization evidence only.
- Repair target must be the smallest Planner-compatible authoritative subset
  justified by current evidence and a role-capacity proof under
  `meal-role-recipe-v2` / `max_recipe_repetitions=3`.
- At least one real SQLite-backed Household must reach a persisted complete
  seven-day MealPlan with individualized positive Decimal Servings before
  Gate1-A is review-ready.
- Estimates/unknowns may not be promoted to exact; Planner eligibility may not be
  weakened to accept `INCOMPLETE`.
- No schema/migration is expected by default. If a schema change proves necessary,
  stop for a separate migration decision rather than consuming `0033`.
- After Gate1-A merge, stop for separate Gate1-CLOSE review. PR9 remains
  **NOT STARTED**.

## PR8 Planner v0 closure

PR8 / Issue #57 is COMPLETE through merged PR #59.

- Cloud-authorized implementation base:
  `64061b20cc7f9c6106ffbc577871616c53720892`.
- Merged PR8 delivery head:
  `6b029149be6852e49b6c010e8f625c652a689702`.
- Accepted PR8 product merge commit:
  `aabe1f5d72a108110d92d8132bc4a45d7cc51d9c`.
- Issue #57 is CLOSED / completed.
- Accepted migration head remains `0032_meal_plan_serving`;
  `0033_recipe_template_catalogue` remains reserved and untouched.
- Deterministic `planner-v0.2`, compatibility `meal-role-recipe-v2` and
  `meal-pattern-recommender-v2` are merged without a schema change.
- The authoritative application path composes Household, current accepted member
  patterns, current verified RecipeVersions, Nutrition, Pantry and bounded recent
  MealPlan history before deterministic planning.
- Household reconciliation supports safe deterministic participant splitting and
  subset fixed events. Successful planning uses individualized Decimal Servings;
  infeasible planning writes no partial MealPlan.
- Canonical implementation detail: `docs/family-food/planner-v0.md`.
- Focused Planner/application/recommender/architecture/Gate suite:
  **25 passed**.
- Affected Household / MealPattern / Recipe / Nutrition / MealPlan / Pantry suite:
  **291 passed**.
- Docs verification run `35363385855`: **GREEN**.
- Exact-head full backend run `35364987805` on
  `6b029149be6852e49b6c010e8f625c652a689702`:
  **3317 passed, 1 warning in 537.77s (8:57)**.
- Launcher was not rerun because PR8 changed no launcher/startup/API bootstrap
  surface.

Gate 1 remains **NOT STARTED**. Its current authoritative data-readiness blocker
is that all 30 current verified RecipeVersions still produce `INCOMPLETE`
Nutrition with unknown kcal, so the repository-backed fixture fails closed with
bounded `NO_ELIGIBLE_CANDIDATE` rather than fabricating energy or persisting a
partial plan. Per the 2026-09-16 roadmap addendum, any required candidate/data gap
must be closed through separately authorized bounded curation/import/evidence
work. PR9 remains **NOT STARTED**.



## PR7 MealPlan / Serving closure

PR #54 is MERGED; Issue #53 is CLOSED / COMPLETE.

- Accepted PR7 product merge commit: `3b1c8393c22461a1570d664ba5dcb035ec6cf633`.
- Post-PR54 state synchronization: COMPLETE through merged PR #55.
- Merged PR7 delivery head: `eea7c7bf61d1e20c5cfbce7a59a6e78e8dbcae70`.
- Accepted SQLite migration head: `0032_meal_plan_serving`.
- Focused PR7 verification: **60 passed**.
- Full launcher regression: **GREEN**.
- Full backend regression on the exact final PR head: **3292 passed, 1 warning in 664.05s (11:04)**.
- PR7 preserved the deterministic `AI_ENABLED=false` core and did not pull PR8, Shopping, Prep, Retail, AI, Auth/PostgreSQL or frontend scope forward.
- `PR8 — Planner v0` is the next eligible milestone but remains **NOT STARTED** and requires separate explicit authorization.


## PR6-ARCH-COMPOSITION verification

Exact starting main: `47299ceb2c740f40f69f3b02359ce71c8be6b1c1` (PR #23 merged).
Branch: `docs/pr6-arch-composition`. This changeset establishes only the approved
docs / architecture / roadmap / governance / state contract. PR6 remains NOT COMPLETE.
The existing user checkout and its unrelated `.DS_Store` change are preserved;
work is isolated in a separate worktree from the exact base.

Approved user decisions and consequences: Option A is DECISION / APPROVED;
FoodIngredient is sole identity; atomic/composite, exact/declared-only composition,
recursive versioned DAG, distinct mass states, evidence-backed yield/retention,
extensible NutrientVector with nutrient-level provenance/unknown != zero, RU
availability/familiarity, full Russian consumer/admin display without English
fallback, and deterministic RecipeTemplate/Assembly precede MealPlan/Serving.
[Composition](../docs/family-food/food-composition-and-assembly.md) and
[language](../docs/family-food/russian-language-contract.md) own the contracts;
[roadmap §6.5](../docs/family-food/master-roadmap.md#65-pr6-arch-composition--approved-roadmap-differences)
records the exact approved reorder and unchanged downstream gates.

Exact changed-file scope (13 documentation/governance/state files):

- `AGENTS.md`;
- `docs/family-food/architecture.md`;
- `docs/family-food/master-roadmap.md`;
- `docs/family-food/nutrition-core.md`;
- `docs/family-food/nutrition-data-readiness.md`;
- `docs/family-food/recipe-localization-and-substitution.md`;
- `docs/family-food/technical-spec.md`;
- `docs/family-food/data-ingestion.md`;
- `docs/family-food/food-composition-and-assembly.md` (new canonical owner);
- `docs/family-food/russian-language-contract.md` (new canonical owner);
- `state/current-focus.md`;
- `state/progress.md`;
- `state/handoff.md`.

Production/runtime/schema/data impact: none. Nutrition v1 remains the current
implementation; 30 current FNS recipes / 189 rows / 30 INCOMPLETE remain technical
production baseline. All 43 estimates remain non-executable. Migration head:
`0027_recipe_same_source_revisions`. Old PR6-DATA-B2-B2: **SUPERSEDED / PENDING
REDESIGN**. Next logical operation: PR6-NUTRIENT-VECTOR — NOT STARTED / requires
separate authorization after merge; PR7+ — UNAUTHORIZED.

Verification executed on 2026-09-10, docs-only tier:

- `git diff --check`: PASS after fixing newly added Markdown hard-break trailing
  spaces. No whitespace defect remains.
- `git diff --cached --check`: PASS; staged scope is exactly the 13 authorized
  files. Runtime/data/schema/CI/dependency paths are absent from the staged diff.
- Read-only Git-blob audit against exact base: all **957** baseline tracked files
  outside the allowed documents are byte-identical. The audit uses `git ls-tree -r`
  and hashes each worktree file as a Git blob; it covers runtime, schema,
  migrations, seeds, all curation (including B2-B1), scripts, dependencies and CI.
  Exact changed-file allowlist is the 13 files above, including the two additions.
- Migration inventory: latest module is `0027_recipe_same_source_revisions`;
  no 0028 exists. No production database is opened or modified.
- Nutrition Core's entire prior document is preserved as an exact prefix before
  the later target section; current config IDs and PR #18 history are unchanged.
- Retained audit v3 SHA-256:
  `baac9e19b0b6cd3f6990a059a098ab5d69162b9c5459db0e61d9e59e4b547100`.
  Read-only JSON assertions confirm 30 records / 189 rows / 30 INCOMPLETE and
  exactly 43 CONVERSION_ESTIMATE_NOT_ACCEPTED rows, each with mass_g=null.
  These are checks of accepted evidence, not a fresh runtime audit execution.
- Relative Markdown link and GitHub-style heading/explicit-anchor validation:
  **109 links / 42 fragments PASS** across the exact changed-file scope.
  Repository search found no inbound links using the renamed historical headings.
- Static conflict audit with `rg` over root AGENTS, active `docs/family-food/*.md`
  and state: no active unapproved Option A, old B2-B2-next instruction, mandatory
  FoodProductType Nutrition layer, fixed-five-field final target or permitted
  English fallback remains. Hits were inspected in context: historical B2-B1
  recommendations are labelled and superseded; persistence Option A is unrelated;
  migration-plan allows only later classification metadata; source TЗ diagrams
  have explicit supersession notes. Unchanged curation report remains historical
  research evidence, not an active implementation/architecture authority.
- Roadmap regression audit: sequence from Gate 1 onward, PR9–PR15/Gates 2–3,
  shared-deployment/PostgreSQL/Auth/Retail/AI/Billing sections and the acceptance
  fixture section are byte-identical to base. Added qualitative gates and
  pre-PR7 supporting operations are the explicit approved differences in §6.5.
- No backend/frontend/launcher tests, builds, nutrition replay, dataset re-research
  or localization runtime tests were run: no such behavior changed. This follows
  the docs-only verification tier; later implementation must add its own gates.

## PR6-INFRA verification

Exact base: `2ce9917f51ac3161d4cb2839f6003e7a24bc96bd` (PR #20 merged).
Branch: `infra/sqlite-rebuild-migration-runner`. This changeset establishes the
explicit SQLite rebuild capability documented in
[architecture §13.1](../docs/family-food/architecture.md#131-sqlite-foreign-key-table-rebuild-capability-pr6-infra).
PR6 remains NOT COMPLETE. B2-A is the next separately authorized product/data
operation, starting from accepted main containing this capability. B2-B remains
NOT AUTHORIZED; PR7+ remain UNAUTHORIZED. No INFRA-CLOSE is required.

Executed with `PYTHONPATH=backend AI_ENABLED=false` using
`backend/.venv/bin/python -m pytest`:

- New runner contract tests: **22 passed in 1.00s**. Real SQLite standard →
  rebuild → standard behavior, FK OFF outside a transaction, explicit BEGIN,
  schema + marker commit, pre-commit whole-database FK check, rollback on upgrade,
  marker, check-query and FK-violation failures, restoration on all those paths,
  initial/disable/restore setting failures, connection disposal, fresh failure /
  resume, unknown modes, and prohibited module transaction/marker ownership.
- Focused migration/startup/backup/restore selection: **261 passed in 52.25s**
  with authorized local-loopback access. Selection: `test_migration_runner_rebuild`,
  `test_database_foundation`, `test_migration_lineage`, persistence
  `test_migration_coexistence` / `test_nutrition_evidence`,
  `test_d4_a_startup_compatibility`, `test_backup_consistency`, and launcher
  `test_restore_validation`, `test_restore_execution_coordinator_c4i`,
  `test_restore_startup_recovery`.
- The same focused sandbox attempt had **235 passed, 5 failed, 21 errors in
  41.20s**; all failures/errors were launcher loopback socket permission denials.
  No tests were weakened or skipped to resolve this environment restriction.
- Full backend + launcher sandbox attempt (`--maxfail=1 --tb=short`):
  **2862 passed, 1 failed in 197.22s**. The first failure was the launcher
  backend-handshake test attempting a denied `127.0.0.1` bind.
- Full backend + launcher with authorized local-loopback access:
  **3498 passed in 496.89s (0:08:16)**, zero failures/errors/skips. Command:
  `PYTHONPATH=backend AI_ENABLED=false backend/.venv/bin/python -m pytest -q backend/app/tests launcher/tests --tb=short`.
- Static/scope checks: Ruff check and format check pass for the two changed
  Python files; `git diff --check` and `git diff --cached --check` pass. Seven
  intended files staged; unrelated `.DS_Store` excluded. Local documentation
  links resolve; protected production paths are byte-identical to accepted base.
- Populated prerequisite fixture: 30 v1 RecipeVersions / 189 RecipeIngredients /
  B1 57 evidence / 189 assessments / 123 issues. Full SQL dump before/after an
  opt-in no-op migration is identical after excluding only its synthetic marker;
  this includes all existing IDs, values, indexes, triggers and FK relationships.
- Accepted-runner comparison: loaded the original runner from exact base using
  `git show`, migrated separate empty temporary databases with accepted and new
  runners, and compared every `(type, name, tbl_name, sql)` schema object. All
  **172 schema objects are identical**. Both chains have exactly 26 migrations,
  head `0026_nutrition_measure_evidence`, empty FK checks and `[]` on second apply.
  SHA-256 of the ordered schema JSON:
  `9ec78400ce9efd57e2fa92c8fb6e6884cb105946e4a11491515557258255a727`.

Production migrations 0001–0026 and all `data/` bytes are unchanged. No production
migration ID, table, RecipeVersion, RecipeIngredient, FoodNutritionProfile or
B1 payload changes. Synthetic migration modules exist only in tests.

## PR6 implementation evidence

- Accepted starting main: `0979181409d34e4a193d58b60f4bbc8fa8d1e974` (PR #17 merged).
- [PR #18](https://github.com/Mitronomik/family-food-os/pull/18): ACCEPTED / MERGED; merge commit `7c449672c039c66b8d475064462eba2a9f6d38e6`.
- Merged delivery head: `9dffb5fcbc8ec0b3d4a1f36f5349d68c944f2bbe`.
- Verified implementation commit: `0d08839216ddd40a3ef2f5fd84edb8f69b2447f6`.
  The publication commit changes only state delivery evidence; verified runtime/tests
  are byte-identical. Engine implementation is ACCEPTED / MERGED.
  PR6 milestone is NOT COMPLETE, pending data readiness / closure.
- Contract: [Nutrition Core](../docs/family-food/nutrition-core.md).
- Read-only, Decimal ingredient/RecipeVersion nutrition and member reference
  targets, with versioned NASEM/DRI/Atwater inputs and explicit uncertainty.
- No schema/cache, API/frontend, catalogue truth changes or PR7+ implementation.
  Migration head remains `0025_pantry`.
- Production seed audit: 30/30 INCOMPLETE, other status counts zero. Reasons:
  missing density 123, unsupported piece mass 35, missing ingredient/profile 0,
  unknown fiber 30, estimated=true 0, estimation status unknown 189, optional 4.
  These are overlapping row occurrences including optional rows; see the contract
  for affected-recipe counts and the bounded follow-up recommendation.

Executed verification (all with `AI_ENABLED=false`):

```sh
python3 -m pytest -q backend/app/tests/test_nutrition*.py backend/app/tests/persistence/test_nutrition*.py
# 131 passed in 2.56s (115 domain/target including 3 family fixtures,
# 8 application, 5 persistence, 2 architecture, 1 audit)

python3 -m pytest -q backend/app/tests/test_food_ingredient*.py backend/app/tests/test_food_recipe*.py backend/app/tests/test_household*.py backend/app/tests/persistence/test_food_ingredient_repository.py backend/app/tests/persistence/test_food_recipe_repository.py backend/app/tests/persistence/test_household_repository.py backend/app/tests/persistence/test_unit_of_work.py
# 225 passed in 10.20s; includes affected contexts, seed/migration compatibility,
# their architecture tests and the shared Unit of Work.

python3 -m pytest -q -s backend/app/tests/test_nutrition_catalogue.py
# 1 passed; exact 30-version audit printed, no production data edits.

python3 -m pytest -q backend/app/tests launcher/tests
# Sandbox attempt: 3100 passed, 162 failed, 121 errors in 230.19s.
# All failure/error entries are launcher tests; loopback bind was denied by
# the sandbox (PermissionError: [Errno 1] Operation not permitted).
# Required rerun with loopback access: 3386 passed in 485.55s (0:08:05),
# zero skips; all 131 new Nutrition tests included. No runtime changes after this run.
```

Ruff check and format check: PASS, 13 changed Python files. `git diff --check`:
PASS. `git diff --cached --check` and final staged scope audit: PASS, 18 files
(7 runtime, 6 tests, 2 canonical docs/status, 3 state). The only unrelated
working-tree change is `.DS_Store`, excluded from staging/commits. No milestone
completion or PR7 authorization is claimed.

## PR6-DATA-A evidence

Supporting research/data-curation starts from exact main
`7c449672c039c66b8d475064462eba2a9f6d38e6` on
`data/pr6-nutrition-conversion-audit`. The
[nutrition data-readiness audit](../docs/family-food/nutrition-data-readiness.md)
and its 290-record source manifest cover all 30 accepted RecipeVersions and
189 ingredient rows: 31 g, 123 ml and 35 pcs. All 158 conversion rows have one
controlled decision; all 189 have semantic review. Accepted original artifacts
were reopened and their PR4 hashes verified for all 30 recipes.

Numeric candidates: 66 exact, 43 estimated, 49 unresolved. Readiness: 66 exact,
0 estimated, 92 not ready. Semantic findings include 17 form mismatches,
1 identity mismatch and 19 ambiguities; source quantity findings affect six
rows in five recipes. These are review findings, not production corrections.
Exact affected-recipe counts and source limitations are in the canonical audit.

Executed DATA-A verification on 2026-09-06 (`AI_ENABLED=false` for pytest):

```sh
python3 -m pytest -q backend/app/tests/test_pr6_data_a_research.py
# 18 passed in 0.89s

python3 -m pytest -q backend/app/tests/test_pr6_data_a_research.py backend/app/tests/test_pr4_data2_research.py backend/app/tests/test_pr4_data_coverage.py backend/app/tests/test_food_recipe_seed.py
# 199 passed in 5.74s (18 research + 181 existing PR4/corpus/seed checks)

python3 -m pytest -q -s backend/app/tests/test_nutrition_catalogue.py
# 1 passed in 0.58s; 30 INCOMPLETE / 189 rows; MISSING_DENSITY 123/30 recipes,
# UNSUPPORTED_PIECE_MASS 35/21; UNKNOWN_FIBER 30/21;
# ESTIMATION_STATUS_UNKNOWN 189/30; OPTIONAL_INGREDIENT 4/2.

python3 scripts/validate_pr6_data_a.py
# PASS: exact stable-row coverage, source references, Decimal candidate
# arithmetic, pinned summary and 450 protected-file SHA-256 checks.

python3 -m ruff check scripts/validate_pr6_data_a.py backend/app/tests/test_pr6_data_a_research.py
python3 -m ruff format --check scripts/validate_pr6_data_a.py backend/app/tests/test_pr6_data_a_research.py
# PASS
```

The initial `.venv/bin/python` audit attempt could not import SQLAlchemy;
the successful checks above use the available `python3` environment. No full
backend/launcher run is claimed or required for this data/docs-only operation.

Production seeds, accepted PR4 source evidence, runtime, schema, API and frontend
remain byte-identical to the accepted base. Migration `0026` is absent.
The unrelated `.DS_Store` change is excluded from delivery.
`git diff --check`, `git diff --cached --check` and the staged scope audit PASS:
13 intended files (three curation artifacts, five canonical docs, three state
files, one offline validator and one focused test file). Documentation file links
resolve. The post-staging focused rerun passed all 18 tests in 0.88s.

Historical DATA-A delivery state: PR6 engine implementation ACCEPTED / MERGED;
PR6 milestone NOT COMPLETE. DATA-A evidence was supplied for project review;
its next action required explicit authorization of bounded DATA-B work. None was
pre-authorized. PR7+ remain unauthorized. No DATA-A-CLOSE operation is needed.

## PR6-DATA-B1 evidence

Explicit B1 supporting-operation authorization starts from DATA-A accepted main
`60908eb8270ef356eff8552855b4cc5d2aa9ee44`, branch
`feature/pr6-data-b1-measure-evidence`. Migration/head:
`0026_nutrition_measure_evidence`. Foundation established by this changeset:
57 immutable evidence records, 189 current assessments, 123 ordered issues;
66 exact approvals, 20 clean g approvals, 37 estimate reviews, 66 blocked rows.
All 43 estimate candidates remain non-executable. Production audit: all 30
recipes INCOMPLETE, missing-assessment and old recipe density/piece warnings zero.

Initial B1 verification at `8aae50a` (`AI_ENABLED=false`): focused Nutrition/targets/DATA-A
**212 passed in 25.40s**; affected catalogue/Recipe/Household/Pantry/migration/UoW
**472 passed in 28.31s**; full backend + launcher with local loopback access:
**3467 passed in 501.50s (0:08:21)**. Preliminary sandbox run: 3158 passed,
186 failed, 121 errors in 256.02s; outdated backend schema/config/audit assertions
were corrected and launcher loopback access supplied for the final full rerun.
Ruff/format (34 Python files), deterministic promotion/audit regeneration,
diff/staged checks and staged scope audit PASS.

Fresh and populated 0025→0026 upgrade preserve prior schema/data. Idempotent seed
has zero second-run inserts and identical dump; late import/migration failures
roll back; profile replacement invalidates review, explicit v2 restores authority,
and an open snapshot retains old inputs coherently. All production recipe/profile
seed and DATA-A research bytes remain unchanged. Full commands, exact hash pins,
warning/issue counts and changed-file inventory:
[B1 verification report](../docs/family-food/pr6-data-b1-verification.md).

Review correction seals issue sets at assessment INSERT using a deferred child
FK and a late-insert rejection trigger. Regression first reproduced the old
loophole, then focused persistence/migration/reassessment/UoW and affected
Nutrition tests passed: **102 passed in 23.31s**; the additional pre-commit sealing
assertion passed in its targeted rerun (**1 passed in 0.67s**). Ruff/format and
diff/staged scope checks PASS. Calculation policy, DATA-A classifications and
57/189/123 payloads remain byte-identical to `8aae50a`. Per user instruction,
full regression was not repeated; its result above remains historical evidence.
Current focus and handoff retain durable B1 outcomes and authorization boundaries.

PR6 engine and DATA-A are ACCEPTED / MERGED. B1 is established by this changeset.
PR6 remains NOT COMPLETE; DATA-B2 is
NOT AUTHORIZED; PR7+ remain UNAUTHORIZED. No DATA-B1-CLOSE is required.

## Historical delivery records

The records below describe prior accepted operations and their then-current
state. Their PR6 pre-implementation wording is historical, superseded by the
PR6 acceptance and DATA-A evidence above; it grants no current authorization.

## AGENT-HARNESS governance evidence

PR #16 (PR5-CLOSE) merge was verified via GitHub and remote main on 2026-09-06:
`abcb1ca8d464477baed72cdf8e06a0d126b5e743`, merged at `09:39:32Z`.
[PR #17](https://github.com/Mitronomik/family-food-os/pull/17) carries the agent
harness from that exact base: shorter root/scoped instructions, task routing,
one PR delivery Skill, proportional verification policy,
rule-disposition ledger and eight-case eval matrix. Roadmap edits are limited to
reading navigation; UI instruction files remain unchanged (P2 follow-up).

This is supporting governance, not a numbered milestone. No runtime/schema/data
change or backend regression run is claimed. Verification evidence is recorded
in [harness evals](../docs/family-food/agent-harness-evals.md). The harness
establishes the active repository governance/instruction design and leaves
product state unchanged: PR5 COMPLETE, PR6 AUTHORIZED / NOT STARTED,
PR7+ unauthorized.

## PR5 closure

`PR5 — Pantry — COMPLETE`

- [PR #15](https://github.com/Mitronomik/family-food-os/pull/15): MERGED;
- accepted/merged head: `4778b6e99fde027be7e70b8a8966db85394e100d`;
- merge commit / verified main: `5f1bb47199ab661d58b92b8cbb9e40b4aeb7b0d0`;
- fully tested implementation: `d5b821ce9969ee2bf167333d9b48675d0f6d470f`;
- final project review: `PR5 FINAL REVIEW: ACCEPT — READY TO MERGE`.

PR5-CLOSE reuses the accepted verification from PR #15, recorded below; no new
regression run is claimed. The publication commit changed only state files,
and the accepted head and merge commit have identical file trees.
PR6 Nutrition Core is AUTHORIZED / NOT STARTED.

## PR5 implementation evidence

- Base: `main` / `b7fb609fc28dc46fa5891fc677272b6d21b58b58`.
- Branch: `migration/pr5-pantry`; [PR #15](https://github.com/Mitronomik/family-food-os/pull/15) → `main`, MERGED.
- Verified implementation commit: `d5b821ce9969ee2bf167333d9b48675d0f6d470f`.
  Subsequent publication commit only records this PR/evidence in state files.
- Contract: [Household Pantry core](../docs/family-food/pantry-core.md).
- Dedicated PantryItem/current Decimal balance and immutable PantryMovement.
- Add, FEFO ingredient consumption, waste, target adjustment, metadata-only
  update, available quantity and expiring queries; eight HTTP route capabilities.
- One UoW per command, exact Decimal-text compare-and-swap, non-negative balance,
  positive unsigned movements, ledger reconciliation and Household isolation.
- Additive migration `0025_pantry`, custom-runner/restore-lineage registration,
  composite Household/item/unit FK and SQLite immutability guards.
- Populated `0024 → 0025` upgrade preserves all previous rows/schema, including
  the accepted 30 Recipe / 30 Version / 189 RecipeIngredient catalogue and a
  Household. Fresh migration and foreign-key enablement are verified.

### PR5 accepted checks (reused by PR5-CLOSE)

Runtime: local Python 3.12.13 via `backend/.venv/bin/python`; `PYTHONPATH=backend`.

- Focused Pantry: **267 passed in 33.33s** — 98 domain, 50 application, 62 API,
  51 persistence/UoW, 3 migration, 3 architecture.
- Affected Household/FoodIngredient/Recipe domain/application/repository and
  generic UoW regression: **167 passed in 9.52s**.
- Backend migration selection (`pytest backend/app/tests -k migration -q`):
  **142 passed, 2468 deselected in 13.60s**.
- Focused tests include exact ledger reconciliation, insufficient stock with no
  movement, multi-item rollback after second-write failure, overlapping writers,
  commit/rollback failure discard, terminal handles and foreign UUID isolation.
- Read-only adversarial review found epoch-string calendar coercion; strict ISO
  validation and API negative regressions fix it. Signed zero normalizes to
  `0.000`.
- Full backend + launcher (`pytest backend/app/tests launcher/tests -q --tb=short`):
  **3255 passed in 467.40s (0:07:47)**, zero skips, zero failures.
  The initial sandbox run
  blocked localhost socket binds; the authorized rerun enables localhost sockets.
  Obsolete migration-tail/table/backup expectations were corrected while preserving
  original historical cutoff coverage.
- Ruff format/check: PASS for all 26 changed Python files.
- `git diff --check`, `git diff --cached --check`: PASS.
- Staged scope audit: PASS, exactly 30 reviewed files; no secrets, local DBs,
  frontend/data/workflow changes or historical migration edits.

### PR5 limitations and next gate

No Auth: Household selection is not authorization. Quantity precision is 0.001
for g/ml/pcs (fractional pcs supported), with max 999999999999.999 per item or
command. No conversion, invented expiry, food-safety recommendation, automatic
conflict retry or idempotency key. Supported service commands own ledger writes;
raw repository primitives are internal. No frontend or future context work.

PR5 is COMPLETE. PR6 Nutrition Core is AUTHORIZED / NOT STARTED.
Its scope remains FoodIngredient nutrition → RecipeVersion nutrition → Member
target formula/config foundation. Serving begins only in PR7.

## PR4-DATA2 closure

PR #13 merged after `PR4-DATA2 FINAL REVIEW: ACCEPT`.

The dated `2026-09-05` [DATA2 README](../data/curation/pr4-data2/README.md)
and [correction review report](../data/curation/pr4-data2/review-report.md) remain
historical evidence snapshots. Their review status, next-action instructions
and PR5 authorization statements are superseded by the accepted closures here
and the current master roadmap; they are not operative milestone gates.

- accepted head: `918bf81b5da306fc65a57643de515ca1b3fbd1e4`;
- merge/main commit: `2f5fba991f1f612ce7b4b8dfda8ebd41ad6333e7`;
- final corpus: 30 recipes;
- 189 selected ingredient rows;
- exact 81 existing FoodIngredient codes;
- 86 source-backed equipment rows / 34 codes;
- 0 new FoodIngredient;
- 0 unresolved required ingredient rows;
- 0 unresolved required direction-consumables;
- accepted source-specific narrow direct-FNS rights posture.

## PR4 scope reset

The user approved retaining PR #10's Recipe Catalogue runtime while removing obsolete seed/acquisition assumptions.

Superseded as PR4 hard gates:

- old 119-FI historical seed;
- all-servings-6 assumption;
- old 365 ingredient / 315 step / zero-equipment production counts;
- blanket rights inference;
- exact historical retrieval instant requirement;
- fresh-source acquisition as a prerequisite for publishing the accepted DATA2 technical corpus.

`source_retrieved_at` is nullable. Known true instants are stored; unknown values remain `NULL`.

## PR4 closure

`PR4 — Recipe Catalogue — COMPLETE`

- GitHub PR [#10](https://github.com/Mitronomik/family-food-os/pull/10): MERGED;
- merge commit: `e7a2e00615c8ef1f5bdb4634089e821542ba50dc`;
- accepted/merged head: `0ac6c9d34a3cc54052c8fd01af3acfc49786242f`;
- final project review: `PR4 FINAL REVIEW: ACCEPT — READY TO MERGE`;
- final regression gate: PASS;
- deterministic seed/idempotency and fail-closed curation validation remain accepted.

## PR4 accepted implementation

Latest fully tested implementation commit:

`173b0f5479c7af2dd7095bf54f9393b2ff68ba55`

Merged PR #10 delivered:

- Recipe and immutable/versioned RecipeVersion;
- ordered RecipeIngredient referencing `food_ingredients`;
- ordered RecipeStep and RecipeEquipment;
- exact Decimal scaling;
- source/rights/verification metadata;
- append-version/current-verified semantics;
- deactivate behavior;
- repository contracts and synchronous SQLAlchemy Core adapters;
- Recipe Catalogue UoW/read scope;
- migration `0024_food_recipe_catalogue` after `0023`;
- DB immutability triggers for version-owned rows;
- deterministic offline DATA2 compiler/seed;
- idempotent seed reconciliation;
- fail-closed validation against accepted per-recipe ingredient selection, equipment order, reviewed steps and step lineage.

Production seed counts:

```text
30 Recipe
30 SOURCE_VERIFIED RecipeVersion v1
189 RecipeIngredient
169 RecipeStep
86 RecipeEquipment
34 equipment codes
81 referenced FoodIngredient codes
0 unresolved required ingredients
0 unresolved required direction-consumables
```

Ordered steps are durably reviewed in `data/curation/pr4-runtime/recipe-steps.json`. The selected Grilled Fruit variant has three active steps; wooden-skewer soaking is conditional and not active because DATA2 selected a non-wood skewer.

## Verification

### Scope-reset / seed acceptance — run 34001179713

- DATA2 validator PASS;
- DATA2 focused `164 passed`;
- PR4 focused `55 passed`;
- fresh first seed `30/30/189/169/86`, conflicts 0;
- second identical seed 0 inserts, existing `30/30/189/169/86`, conflicts 0;
- compiler regeneration byte-identical;
- full backend+launcher `2983 passed, 2 skipped`;
- Ruff and diff checks PASS;
- final workflow diff empty.

### Final fail-closed hardening — run 34002182325

- DATA2 validator PASS;
- DATA2 focused `164 passed in 3.56s`;
- PR4 focused `58 passed in 15.56s`;
- full backend+launcher `2986 passed, 2 skipped, 1 warning in 626.61s`;
- Ruff PASS;
- `git diff --check` and staged diff PASS;
- temporary hardening workflow removed before push;
- new negative regressions prove same-count ingredient mapping drift, equipment-order drift, step-text drift and step-lineage drift are rejected.

## Current gate

PR5 is COMPLETE. PR6 engine and DATA-A are ACCEPTED / MERGED.
B1 exact evidence/binding foundation is established by this changeset.
PR6 milestone remains NOT COMPLETE; DATA-B2 is NOT AUTHORIZED and PR7+ remain
UNAUTHORIZED. No separate DATA-B1-CLOSE is required. Current authorization and
scope are in [current focus](current-focus.md).

## PR6-DATA-B2-A verification

Updated: `2026-09-08`. Persistence/migration + production curation verification
under the explicit B2-A task. Exact starting branch HEAD and merge base:
`74bc80eb3ef0e34e17751856638ac58bbccb840e`. Continued
`data/pr6-b2a-source-quantity-corrections` by fast-forward from its previous
pre-implementation base; unrelated `.DS_Store` remained modified and excluded.

This changeset establishes the bounded result described in the
[B2-A decision](../docs/family-food/nutrition-data-readiness.md#decision--pr6-data-b2-a-same-source-quantity-corrections):
five immutable v1→v2 chains, all six source-quantity outcomes resolved,
32 new ingredient rows with 32 explicit assessments, and audit v3. All original
external provenance remains identical. PR4 v1 and B1 57/189/123 payloads remain
byte-identical to the starting main; SHA-256 values are pinned in the
[correction manifest](../data/seed/recipe_corrections/pr6-data-b2a/manifest.json).

Executed evidence:

- Initial Recipe seed/migration/repository suite: **30 passed**.
- B2-A + B1 persistence + Nutrition architecture + runner focused suite:
  **87 passed** (`AI_ENABLED=false python3 -m pytest
  backend/app/tests/test_recipe_same_source_revisions.py
  backend/app/tests/persistence/test_nutrition_evidence.py
  backend/app/tests/test_nutrition_architecture.py
  backend/app/tests/test_migration_runner_rebuild.py -q`).
- Final lineage/startup/backup, read-scope, migration, architecture and B2-A
  suite: **143 passed**. After aligning the existing current-verified index's
  descending order in Core metadata, the affected B2-A + Nutrition read-scope
  suite passed **23 tests**.
- Actual 0027 migration runs through the established runner on empty and
  populated 0026 databases. Before correction publication, every pre-existing
  table row/value/UUID/timestamp is identical and all unrelated sqlite_master
  definitions are unchanged. Both FK checks return `[]` with enforcement ON.
  Observed connection events prove FK OFF before the active rebuild transaction,
  then marker → whole-database FK check → commit → FK ON. Injecting failure
  after the real rebuild restores the exact old dump and schema without a 0027
  marker; resuming succeeds. Only RecipeVersion is rebuilt.
- Schema inspection proves external provenance uniqueness removed, internal
  `(recipe_id, version_number)` uniqueness retained, and matching non-unique
  metadata/index inventory. Backup tests prove pre-migration copies retain the
  old UNIQUE while the live database advances to 0027. Lineage explicitly maps
  0027 to no new persistent table.
- Exact PR4→B1→corrections→assessments double pass: second pass inserts zero
  versions, evidence or assessments; database dump remains identical and no v3
  exists. Historical v1 details and Nutrition outputs remain exactly equal.
  New v2 rows initially have no mass authority; all 32 receive explicit new
  assessments before current audit. The six changed rows use new review
  decisions; 26 unchanged rows carry explicit row/profile equality proofs.
  Parent corruption, conflicting v2/parent chain, conflicting review and partial
  insert failures are rejected transactionally. An unresolved finding suppresses
  its entire recipe's revision and assessment promotion in the publication-gate test.
- `python3 scripts/promote_pr6_data_b2a.py` and
  `AI_ENABLED=false python3 scripts/audit_pr6_data_b2a.py` reproduce committed
  payloads/report without differences. Audit: 30 current versions / 189 rows;
  30 INCOMPLETE, all other Nutrition statuses zero. Current assessments:
  21 direct, 66 exact, 37 estimate-review, 65 blocked; 118 current issues.
  All six matrix outcomes are RESOLVED on v2.
- `python3 scripts/validate_pr6_data_a.py --protected-revision
  60908eb8270ef356eff8552855b4cc5d2aa9ee44` passes and retains all 43 historical
  estimate candidates. Direct git byte comparison confirms protected PR4/B1
  inputs against the exact B2-A starting main.

The first full sandbox run reported **171 failed / 3224 passed / 121 errors**:
launcher localhost binds were denied (`PermissionError: [Errno 1]`); nine backend
failures exposed stale head/count expectations and the missing 0027 lineage map.
Those defects were corrected without weakening the checks. An initial loopback
run, started before those fixes, was interrupted after **9 failed / 3115 passed**;
it is not claimed as verification of the final files. Final full regression and
publication scope results are recorded below.

PR6 remains **NOT COMPLETE**. B2-B remains **NOT AUTHORIZED**; PR7+ remain
**UNAUTHORIZED**. Accepted estimated conversions: **0**. Form/profile corrections
started: **0**. No separate B2-A-CLOSE operation exists.

Final complete regression on the final runtime/tests:

```sh
AI_ENABLED=false python3 -m pytest backend/app/tests launcher/tests -q
```

**3516 passed in 517.91s (0:08:37)** with explicitly authorized local loopback
access. No test was weakened or skipped to bypass the sandbox failures.
Ruff check and Ruff format check pass for all **22 changed Python files**.
Relative documentation links and B2-A payload hashes validate; no database UUIDs
occur in the committed curation/production artifacts. The bounded inventory is
**34 intended files**, excluding `.DS_Store` and every protected PR4/B1/DATA-A
payload, all API/frontend and FoodIngredient/Profile data.

Final diff and staged-scope checks pass: `git diff --check` and
`git diff --cached --check`; staged inventory exactly matches the 34 intended
files. Only migration 0027 is added; protected source/seed files, local databases,
credentials and unrelated `.DS_Store` are absent from the changeset.

## PR6-DATA-B2-B1 verification

Historical PR #23 evidence below is preserved. Option A was then a recommendation;
[PR6-ARCH-COMPOSITION](#pr6-arch-composition-verification) now approves it and marks
the old B2-B2 plan SUPERSEDED / PENDING REDESIGN.

Updated: `2026-09-08`. Exact starting main:
`7f17b1372bbd2e9f97fc025ac26b3f04a15cf837`. Branch:
`data/pr6-b2b1-semantic-profile-audit`.

This changeset establishes the semantic/profile research audit: 37 target issue
occurrences on 37 distinct current rows in 23 recipes, affecting 19 foods.
All 46 current uses across 25 recipes are reviewed. Twenty-five original recipe
records were reopened against 21 accepted artifact hashes, matching PR4/DATA-A.
The [report](../data/curation/pr6-data-b2b1/README.md) owns the complete matrices,
12 exact profile candidates, seven proposed forms, source limitations and A/B/C
comparison. Option A is a RECOMMENDATION, not an architecture approval.

Executed verification:

- `python3 scripts/validate_pr6_data_b2b1.py`: PASS; exact B2-A v3 hash,
  coverage/provenance, controlled decisions, Decimal source facts, all-use
  compatibility proofs, deterministic summary, 683 protected baseline files,
  migration 0027 and 43 non-executable estimates.
- `AI_ENABLED=false python3 -m pytest -q
  backend/app/tests/test_pr6_data_b2b1_research.py`: **35 passed**. Tests include
  source/Decimal corruption, missing/historical/duplicate/non-target rows,
  incomplete all-use proofs, protected-file mutation/rebaselining, forbidden
  migration inventory and unauthorized production/estimate authority claims.
  An initial collection failure used an incorrect test root path; corrected
  before these successful runs. Existing pytest-asyncio configuration warning
  remains; no test was skipped or weakened.
- `python3 scripts/promote_pr6_data_b2a.py`: PASS, no-write deterministic payload
  validation; five revisions and 32 assessments reproduce unchanged.
- `AI_ENABLED=false python3 scripts/audit_pr6_data_b2a.py`: PASS, byte-identical
  production audit v3. 30 current versions / 189 rows / 30 INCOMPLETE; COMPLETE,
  COMPLETE_WITH_WARNINGS and CONDITIONAL are zero. Current assessments remain
  66 exact, 21 direct, 37 estimate-review and 65 blocked. All 43 estimate
  descendants retain null executable mass, including six with other blockers.
- Ruff check and Ruff format check pass for the two new Python files. The only
  initial lint issue was a local lambda assignment; corrected to a named helper.
  No full backend/launcher regression is required for this research-only scope.

PR6 engine and DATA-A remain ACCEPTED / MERGED. B1, PR6-INFRA and B2-A remain
established; production bytes and audit are unchanged. B2-B1 research is
established by this changeset. PR6 remains NOT COMPLETE. B2-B2 production
corrections and estimate-policy implementation remain NOT AUTHORIZED; PR7+
remain UNAUTHORIZED. No separate B2-B1-CLOSE operation is required.

Final delivery checks: `git diff --check` and `git diff --cached --check` pass.
The staged scope audit contains exactly the 11 allowed research/test/docs/state
files; staged bytes match reviewed working files. No production seed/runtime/
schema file, local database, credential, artifact cache or unrelated `.DS_Store`
is staged. All 46 relative documentation links and heading anchors validate.
The final focused run passes **35 tests**; Ruff check/format and the offline
validator pass. Production B2-A audit reproduction remains byte-identical.

## PR6-NUTRIENT-VECTOR-A verification

Date: `2026-09-10`. Exact starting main:
`307ba3475581087b079ebcf2fa643e19a00bf06d` (PR #24 merged).
Branch: `data/pr6-nutrient-vector-a-registry`. Scope: registry/provenance research,
offline validator/tests and active docs/state only. The [report](../data/curation/pr6-nutrient-vector-a/README.md)
owns the full canonical registry, mapping exceptions, source hashes and VECTOR-B
recommendations. Current FDC Foundation April 2026 and SR Legacy April 2018
were checked against official downloads; actual archive hashes match B2-B1.

Established artifacts: 51 definitions, all 51 APPROVED_FOR_VECTOR_B, no blocked
or deferred entries; 51 Russian names, no English fallback. 140 release-specific
FDC mappings: 76 exact, 24 method-specific, 24 distinct/rejected, 6 conversion,
10 unproven. INFOODS: 36 exact, 11 method-specific, 1 conversion, 3 unproven.
All 183 accepted profile identities across seed history / 915 fields audited:
870 source-confirmed, 45 absent fibres, no mismatches or ambiguous present values.
There are 64 source-reported numeric zeros (the original "known zeros" wording
is superseded by the zero-provenance correction below); 138 profiles have five confirmed values and 45 have
four plus unknown fibre. No accepted historical-only profile was found; the
original 100 profiles remain unchanged after the 83-profile expansion.

Executed verification, data-curation tier:

- `backend/.venv/bin/python scripts/validate_pr6_nutrient_vector_a.py
  --write-summary`: PASS. Summary is derived from the validated artifacts.
  Exact base, selected source rows/hashes, Decimal comparison, registry/mapping
  integrity, all current/historical seed provenance and 961 protected files
  are checked. Migration remains `0027_recipe_same_source_revisions`; all 43
  estimated rows retain null executable mass.
- `AI_ENABLED=false backend/.venv/bin/python -m pytest -q
  backend/app/tests/test_pr6_nutrient_vector_a_registry.py`: **69 passed in 1.71s**.
  Includes scientific collisions, unproven mapping rejection, poisoned IDs/source
  amounts, Russian/code fallback, unit/Decimal boundaries, null vs zero, missing
  fields/profiles and additional historical profile coverage. A disposable SQLite
  database confirms the complete accepted inventory with no current-only filter;
  a separate test replacement retains its prior historical profile. Definition
  and conversion evidence references are required; USDA Handbook 74 preface
  p. iii independently confirms the 4.184 energy unit factor.
- The initial root `.venv` test invocation could not collect because SQLAlchemy
  is absent there. The existing `backend/.venv` contains the project dependencies;
  the successful run above uses it. No dependency or runtime files were changed.
- Ruff check and format checks cover the new validator and focused test only.
  Runtime, seeds, schema, B1/B2-A/B2-B1 bytes are unchanged; full backend/launcher
  regression is not required for this bounded research surface.
- `git diff --check` and `git diff --cached --check`: PASS. Staged scope is
  exactly the 15 authorized files; the pre-existing `.DS_Store` modification is
  excluded. `python3 scripts/validate_pr6_nutrient_vector_a.py --staged`: PASS,
  including staged-byte agreement. Local documentation validation: **89 relative
  links and heading anchors across 8 changed Markdown files**, all resolved.

PR6-ARCH-COMPOSITION is MERGED / established. This changeset establishes VECTOR-A
registry/provenance research for final review. PR6 / PR6-NUTRIENT-VECTOR remain
NOT COMPLETE; VECTOR-B NOT AUTHORIZED; COMPOSITION-CORE / PR7+ UNAUTHORIZED.
Nutrition v1 is current, migration head 0027, 43 estimates non-executable.

## PR6-NUTRIENT-VECTOR-A zero-provenance correction

Correction of the final-review blocker in existing PR #25, branch
`data/pr6-nutrient-vector-a-registry`. Before edits GitHub showed OPEN,
mergedAt=null, base `main` at `307ba3475581087b079ebcf2fa643e19a00bf06d`, and
reviewed head `f8adf97382e737d71ee36813af21b22395f68413`; no intervening commits.
The exact baseline replay passed: 183 profiles (102 Foundation / 81 SR),
915 fields, 870 SOURCE_COMPONENT_CONFIRMED, 45 VALUE_ABSENT, zero numeric
mismatches / ambiguous component mappings, 64 numeric source zeros, 961 protected
files, migration 0027 and 43 non-executable estimates. Baseline focused tests:
**69 passed in 1.68s** before edits.

The [zero audit](../data/curation/pr6-nutrient-vector-a/README.md#zero-provenance-correction--fact-open-question-and-decision)
records FACT / OPEN QUESTION / DECISION, all 64 exact source rows, orthogonal
states, supplemental same-release metadata and complete reconciliation.
`known_zero_observations` is removed: 64 SOURCE_REPORTED_ZERO = 14 Foundation +
50 SR. Censoring partition: 0 explicitly non-censored, 0 explicitly censored,
0 LOQ-present/status-unspecified, 64 without available censoring metadata.
Resolution partition: 0 exact confirmed, 0 proven-censored blocked, 64 unresolved.
None of these zeros is approved for authoritative exact normalized backfill.
Absence of metadata is not evidence of exactness. Current v1 values are preserved.

All five required original source hashes matched before analysis. Complementary
JSON exports are from the same releases and have separate pinned hashes; they
do not replace CSV truth. Thirteen Foundation and 50 SR zero records match JSON;
pollock is absent from Foundation JSON. All 35 available same-component Foundation
child measurements and their links/methods are retained. Child adjusted amounts
are not reinterpreted as LOQ. Original FDC selected extracts/hashes are unchanged.

Executed verification for the research/data/docs/tests/validator-only correction:

- `python3 scripts/validate_pr6_nutrient_vector_a.py --source-directory
  [локальный путь скрыт] --write-summary`: PASS; all seven pinned raw files verified
  before parsing; all 64 observations and supplemental evidence replay exactly.
- Offline VECTOR-A validator: PASS, including 961 protected files, migration
  `0027_recipe_same_source_revisions` and all 43 null executable masses.
- `AI_ENABLED=false backend/.venv/bin/python -m pytest -q
  backend/app/tests/test_pr6_nutrient_vector_a_registry.py`: **104 passed in 4.66s**.
  Includes unproven/censored zero promotion, raw LOQ loss in a synthetic trusted
  snapshot, forged row hashes, invalid states, absent/missing/failed/filtered
  states, aggregate partition mismatch, protected files, 0028 and estimate changes.
- Ruff check and format/check: PASS for the validator and focused tests.
- Comparison with reviewed HEAD: all 915 original source/profile fields and
  numeric comparisons unchanged; original selected FDC extracts unchanged.
- Local links/anchors: **91 resolved across 8 PR Markdown files**.
- `git diff --check`: PASS. Correction touches 12 of the original 15 allowed
  files; unrelated `.DS_Store` remains excluded. Full backend/launcher regression
  is not required for this unchanged production surface.
- `python3 scripts/validate_pr6_nutrient_vector_a.py --staged` and
  `git diff --cached --check`: PASS; staged bytes match the validated artifacts.

Production seed/schema/runtime, B1/B2 evidence, assessment/profile history and
Nutrition v1 behavior remain unchanged. FAMILY_FOOD_NUTRITION_V1 is current.
PR6 NOT COMPLETE; VECTOR-B NOT AUTHORIZED; COMPOSITION-CORE UNAUTHORIZED;
PR7+ UNAUTHORIZED. Next action is final re-review of PR #25; no automatic merge.

## PR6-NUTRIENT-VECTOR-B verification

Authorized implementation from fetched main
`e35d87a24d5d8afb59509e566aa1ff4b7a58a11a` (PR #25 merged),
branch `codex/pr6-nutrient-vector-b`. Migration head 0027 → 0028.

Measured [evidence](../data/curation/pr6-nutrient-vector-b/implementation-evidence.json):
51 approved definitions, 183 existing profiles examined/backfilled, 806 normalized
values; 64 unresolved zeros retained and zero promoted; 45 absent fields.
All pre-existing table rows and full runtime readiness report compare equal.
Current B2-A classifications are 66 exact / 21 no-conversion / 37 review-required /
65 blocked; 30 current versions / 189 rows / 30 INCOMPLETE and 43 non-executable
estimates. The supplied older 20/66 regression context predates B2-A.

Executed on 2026-09-12 (test runs use `AI_ENABLED=false`):

- Initial targeted implementation/research/architecture/B2-A tests: 187 passed.
- Expanded vector + nutrition architecture/read-scope + VECTOR-A tests: 155 passed.
- `scripts/audit_pr6_nutrient_vector_b.py`: before/after equality and complete audit PASS.
- `scripts/validate_pr6_nutrient_vector_a.py --content-only`: PASS.
- Mypy for all ten new/affected runtime files, using the project interpreter,
  `--follow-imports=silent --ignore-missing-imports --check-untyped-defs`: PASS.
  Existing adapter annotations now explicitly accept SQLAlchemy RowMapping;
  no conversion/behavior change was needed.
- Full backend/launcher command: `AI_ENABLED=false backend/.venv/bin/python -m pytest -q backend/app/tests launcher/tests`:
  **3699 passed in 593.83s (9:53), zero skips**. Final code verified.
- The first full run found 23 schema-inventory/lineage/startup expectation failures
  (3669 passed). Registered all four 0028 tables in restore lineage and the shared
  table guard, and updated the exact prior/head backup expectations. All 23 passed
  on immediate rerun; the full final run above then passed.
- Startup/backup/migration-lineage focused run: **107 passed in 6.72s**.
- `ruff check` and `ruff format --check` for all **25** changed Python files: PASS.
- Accepted VECTOR-A JSON and production seeds are byte-identical to base main.
- Updated documentation file links, `git diff --check`, staged scope and
  `git diff --cached --check`: PASS. Unrelated `.DS_Store` excluded.
- `origin/main` rechecked before delivery: still the exact base SHA above.

Mypy command: `mypy --follow-imports=silent --ignore-missing-imports --check-untyped-defs --python-executable backend/.venv/bin/python`,
covering migrations/lineage, vector domain/backfill, migration 0028, Core
metadata/repository/read scope, existing profile repository and vector contracts.
No type-check errors are suppressed in changed source files.

Implementation is ready for review; PR6 is not complete and merge is not authorized.

Full current content checks are retained. Old research-only scope guards are
exercised unchanged on their exact accepted Git trees; future authorized runtime
changes are not recast as changes inside those earlier research PRs.

Delivery: [PR #26](https://github.com/Mitronomik/family-food-os/pull/26) opened into `main`;
implementation commit `265aa247726d7520a7914d16ecabe6c607419f34` pushed on
`codex/pr6-nutrient-vector-b`. This delivery receipt changes state documents only;
verified runtime/test bytes are unchanged. Local `gh` returned HTTP 401; Git push
and the connected GitHub API succeeded. No publication blocker remains.

## PR6-COMPOSITION-CORE preflight

Executed 2026-09-12 on fetched `origin/main`
`b39d9f5786796dc689bdee8ae52a90cbcc4ebdfe` (PR #26 merge).
`git fetch origin main` succeeded. Local `main` was stale; created
`codex/pr6-composition-core` directly from the verified remote base, preserving
unrelated `.DS_Store`. Runner registration and the disposable-database audit
confirm head `0028_normalized_nutrient_vector`.

- `AI_ENABLED=false backend/.venv/bin/python scripts/audit_pr6_nutrient_vector_b.py
  > [локальный путь скрыт]`: PASS, exit 0.
  This reruns the existing 0027 → 0028 audit on temporary seeded databases;
  its embedded VECTOR-B base SHA describes that older migration, not this task.
- Re-measured baseline: 51 definitions / 183 profiles / 806 values;
  30 current recipes / 189 ingredient rows / 30 INCOMPLETE;
  66 APPROVED_EXACT / 21 APPROVED_NO_CONVERSION /
  37 REVIEW_REQUIRED_ESTIMATE / 65 BLOCKED. All 43 estimates remain
  non-executable. The audit verifies unchanged prior tables/readiness and clean
  foreign keys. No developer or real-user database is opened.
- Canonical composition/architecture and food domain/service inspection found
  no normalized coefficient invariant. Task section 5 explicitly requires a
  decision instead of inventing normalization. Proposal and consequences:
  [approved follow-up decision](../docs/family-food/food-composition-and-assembly.md#pr6-composition-core--concrete-runtime-contract).
- Changes so far are delivery-state synchronization only. Runtime/schema and
  production data are unchanged; Composition Core tests/full regression have
  not been run because Composition Core is not implemented.
- `git diff --check` and changed Markdown local file-link validation: PASS.

Implementation and PR delivery remain pending the normalization decision.
PR6 is NOT COMPLETE; no merge or later milestone is authorized.


## PR6-COMPOSITION-CORE verification

The user explicitly resolved the preflight normalization ambiguity: exact
component `input_mass_g` is authoritative; no normalized fractions are persisted.
Implementation uses verified base `b39d9f5786796dc689bdee8ae52a90cbcc4ebdfe`
(PR #26 merged), branch `codex/pr6-composition-core`, migration 0028 → 0029.

[Reproducible measured evidence](../data/curation/pr6-composition-core/README.md):
all seven new table counts are zero; all existing rows/readiness unchanged;
all 183 vector seals verified; 30 recipes / 189 rows / 30 INCOMPLETE;
66/21/37/65 classifications and 43 non-executable estimates. No production
composition data is invented, and no existing profile/vector/B1 binding changes.

Executed checks (2026-09-12, runtime tests with `AI_ENABLED=false`):

- `backend/.venv/bin/python scripts/audit_pr6_composition_core.py`: PASS.
  Real 0028 → 0029, all prior row values compared, full before/after readiness,
  every vector seal read, clean foreign keys, zero production composition rows.
- `backend/.venv/bin/python -m pytest -q backend/app/tests/test_food_composition.py
  backend/app/tests/test_food_composition_migration.py`: **59 passed in 7.56s**.
  Includes direct/two/multi-hop cycle rejection, shared DAG reuse, corrupted
  persisted cycles, snapshot digest corruption, sparse unknown/zero distinctions,
  independent yield/retention, explicit mass-state chains, profile/child/process
  historical replay, physical database insertion-order independence, caller
  Decimal context/traps, exact Decimal roundtrip, rollback and deferred-FK failure.
- Migration/backup/rebuild corrections: **64 passed in 7.58s**. Existing assertions
  retain their exact scope and now enumerate migration 0029 and its seven tables.
  Injected mid-migration failure restores schema, existing data and marker;
  deterministic resume and native backup schema preservation are tested.
- `backend/.venv/bin/python scripts/validate_pr6_nutrient_vector_a.py --content-only`:
  PASS, including registry, mappings, historical observations and zero evidence.
- `ruff check` and `ruff format --check` on all **21 changed Python files**: PASS.
- `mypy --follow-imports=silent --ignore-missing-imports --check-untyped-defs
  --python-executable backend/.venv/bin/python` on all **9 new/affected runtime
  files** (domain, services/contracts, Core adapters/scopes/metadata, 0029,
  migration runner and lineage): PASS.

The first full backend/launcher run finished with **3751 passed, 1 failed in
622.58s**. The remaining failure was
`test_user_mode_startup_creates_backup_before_migration_for_existing_database`:
its backup expectation still described 0027. Updated it to assert an intact 0028
backup (including VECTOR-B), with all seven composition tables only in the live
0029 database. Immediate targeted rerun: **1 passed in 0.65s**.

Final full-suite verification uses frozen runtime/migration/adapter/audit bytes.
During that run, only the focused caller-context fixture was strengthened with
an explicit recurring division (`12 / 1.3`), precision 2 and an Inexact trap.
The complete strengthened Composition Core suite passed separately (59 tests,
above); runtime bytes remained unchanged. No weaker assertion or skipped test
was introduced.

Final full command:
`AI_ENABLED=false backend/.venv/bin/python -m pytest -q backend/app/tests launcher/tests`
— **3758 passed in 606.21s (10:06), zero skips**. The strengthened focused
suite separately passed 59 tests against the same runtime. All 9 runtime files,
migrations, adapters and audit bytes were checked unchanged against hashes taken
at full-suite launch. All required checks are green.

`origin/main` fetched again before delivery: still the exact base SHA above.
Staged scope contains 29 task files, no `.DS_Store`, production seeds, secrets,
local databases or environment files. `git diff --check`, staged diff/check and
40 relevant local Markdown file links/new anchors PASS. Nutrition v1 runtime,
VECTOR-B runtime/registry and existing seed artifacts remain byte-identical to
base; no frontend/API files changed.
PR6 remains NOT COMPLETE. No autonomous merge or next-operation authorization.


Delivery: [PR #27](https://github.com/Mitronomik/family-food-os/pull/27) opened into `main`,
branch `codex/pr6-composition-core`, implementation commit
`657c692ce5ab8e49719ed9a164cda224cdfb296d`. Git push and the connected GitHub
create-PR API succeeded. PR is ready for review, not merged. The delivery-receipt
commit changes docs/state only; all verified runtime/test/audit bytes remain
unchanged. No further implementation scope is authorized.


## PR6-RU-FOOD-DATA verification

Exact fetched starting main: `d5b5ce3fdc4ec79de5454b3ed23b1d527772c0bc`.
PR #27 is MERGED at that SHA, independently checked through GitHub; the previous
COMPOSITION-CORE delivery receipt above is historical and superseded.
Branch: `codex/pr6-ru-food-data`. Migration head before/after:
`0029_food_composition_core`. PR6 remains NOT COMPLETE.

The [version 1 package](../data/curation/pr6-ru-food-data/README.md) audits 81
current food codes (185 required + 4 optional recipe rows) and seven candidates.
PROMOTE: CAULIFLOWER_FROZEN / SR 170398 and
STRAWBERRY_FROZEN_UNSWEETENED / SR 168173. DEFER: APPLE_PEELED,
LEMON_JUICE, ORANGE_JUICE, PASTA_COOKED, SPINACH_BABY. Exact reasons, primary
source extracts and market/form review are in the package; no rejection or
forced seven-food promotion. Both official USDA archive downloads matched their
pinned hashes; fresh official Lenta food and SPB/LO presence pages were inspected.

[Reproducible implementation evidence](../data/curation/pr6-ru-food-data/implementation-evidence.json):
183 existing foods/profiles/seals retained; 2 new foods/profiles/seals, 66 nutrient
values and 60 ATOMIC versions. 60 RU_READY / 28 NOT_READY; all 88 researched
records classify as 4 mass-market / 73 available / 11 specialty-or-unclear.
Only three pass the separate food/market default gate; unknown nutrients and later
recipe/preparation gates are not waived. Existing rows, registry, all 183 seals,
B1/B2-A bindings and all historical truth are unchanged. No composite,
transformation, yield or retention rows. The second complete RU seed inserts zero
and leaves all database contents identical. Tests use disposable databases;
synthetic adversarial profiles are excluded from production counts.

Complete before/after readiness reports compare equal, including every row and
source-quantity finding, and equal accepted B2-A production audit v3. Canonical JSON
SHA-256 for both: `d209a2598bf452952314f82569d841abf57910eae3a00afa679a71883cc92490`.
Baseline remains 30 recipes / 189 rows / 30 INCOMPLETE; 66 APPROVED_EXACT,
21 APPROVED_NO_CONVERSION, 37 REVIEW_REQUIRED_ESTIMATE, 65 BLOCKED.
All 43 estimate candidates remain non-executable. No existing profile replacement,
recipe remapping, new migration, API/UI, AI, Retail or Assembly runtime changes.

Executed on 2026-09-12, with `AI_ENABLED=false` for runtime checks:

- `backend/.venv/bin/python scripts/audit_pr6_ru_food_data.py`: PASS. Actual full
  baseline, all-row preservation, all 183 old seals read before/after, all 185
  final seals read, 60 exact ATOMIC owners/profile pins replayed, no-op second
  seed, clean foreign keys and scope audit. Retained JSON is the final execution.
- `backend/.venv/bin/python scripts/validate_pr6_ru_food_sources.py
  --source-directory [локальный путь скрыт]`: PASS, two primary archives and five
  complete retained profile/nutrient/vocabulary/available-derivation extracts.
- Focused `test_ru_food_data.py`: **41 passed in 4.67s**. Identity/name/alias,
  candidate exclusion, package tamper, market panel/form/region/date/status,
  Russian display, exact same-source sparse import/digest/zeros, transactional
  rollback, sealed immutability, current-profile replacement replay and scope.
  An earlier run had 40 passed / 1 failed because the static test used the wrong
  repository parent directory; corrected the test path and reran all 41.
- FoodIngredient domain/application/seed/repository, NutrientVector and registry,
  Composition Core/domain migration, Nutrition domain/application/catalogue:
  **311 passed in 20.45s**.
- Migration lineage/rebuild, backup consistency/audit, FoodIngredient migration
  and persistence migration coexistence: **154 passed in 21.60s**.
- `scripts/validate_pr6_nutrient_vector_a.py --content-only`: PASS.
- `scripts/promote_pr6_data_b2a.py` without write option and
  `scripts/audit_pr6_data_b2a.py`: PASS; accepted artifacts not modified.
- Ruff check and format check: PASS, all eight new Python files.
- Mypy with `--follow-imports=silent --ignore-missing-imports
  --check-untyped-defs --python-executable backend/.venv/bin/python`: PASS,
  all five new runtime files (two domain, service, Core adapter, seed).
  Initial constructor metadata, protocol typing and lint defects were corrected
  before final passing verification and full-suite launch.

Full backend + launcher command:
`AI_ENABLED=false backend/.venv/bin/python -m pytest -q backend/app/tests launcher/tests`
— **3799 passed in 632.45s (10:32), zero skips**.

Final `git diff --check` passes; 27 relevant local Markdown file links resolve.
A second `git fetch origin main` confirms the exact starting SHA is unchanged.
HTTPS push could not obtain local credentials; SSH returned publickey denial and
`gh` returned HTTP 401. Delivery uses the authenticated GitHub connector instead;
remote blobs are compared to local Git blob hashes before publication.

No production runtime/data/test changes were made after full-suite launch;
remaining edits are documentation and the retained audit result. Delivery uses
only intended files; unrelated local `.DS_Store` is excluded. Stop for review;
no autonomous merge or B2-B2/Recipe Assembly/PR7 start.

Staged review: `git diff --cached --check` PASS; exactly 19 intended files.
No seed CSV/recipe data, old curation, migrations, dependencies, API/UI, private
records or `.DS_Store` are staged. All staged paths and content were reviewed.

Delivery: [PR #28](https://github.com/Mitronomik/family-food-os/pull/28) is OPEN,
not merged, targeting exact main above from `codex/pr6-ru-food-data`.
Implementation commit: `6da0d711d25a172c2b0e5ef308283dd0c698cee6`.
The GitHub API published all 19 reviewed blobs; its tree SHA matched the staged
local tree exactly: `8c519881f45229db6e5a657ed424b53c27e1d6e2`.
Fetched remote branch and advanced the local branch to that identical commit;
only the unrelated `.DS_Store` remained modified. GitHub confirms no merge conflict.
This later delivery receipt changes state documents only; verified runtime,
tests, source package and audit bytes remain unchanged. PR6 remains NOT COMPLETE.

READY FOR PR6-RU-FOOD-DATA FINAL REVIEW

## PR6-DATA-B2-B2-REDESIGNED — implementation and verification

Starting main fetched before editing: `4180297d47d68a0e0d9efbe7a7a27f3900c4f388`.
GitHub independently confirms PR #28 MERGED at that commit. Created requested
`codex/pr6-data-b2-b2-redesigned` from origin/main; unrelated `.DS_Store` preserved.
The complete accepted seed measured 185 foods and migration 0029; all 37 B2-B1
identities and 46 uses re-resolve against this actual database.

[The evidence package](../data/curation/pr6-data-b2-b2-redesigned/README.md)
records two source-backed frozen-form revisions, three SR profile promotions,
PEACH deferral, three exact mass records and complete all-use/assessment review.
There were no prior compositions for the three profile candidates (PR28
NOT_READY): first ATOMIC v1 is the applicable case, while synthetic old-v1 → v2
replay is separately tested. No new FoodIngredient, new policy or schema change.
The explicit populated-0029 data upgrade is atomic/idempotent and has tested
native backup/restore replay. All historical data is preserved except the
allowed 3 profile and 7 assessment current-marker retirements.

Executed with AI_ENABLED=false where applicable:

- `PYTHONPATH=backend:. backend/.venv/bin/python -m pytest -q
  backend/app/tests/test_pr6_data_b2b2.py`: **27 passed in 10.27s**.
  Covers complete production audit, 46-use guards, both immutable remaps,
  six real publication-stage failure injections and retry, sealed profiles,
  all-use reassessments/stale binding, conditional historical composition v2
  replay, deferred/yield/APPLE/estimate boundaries, hash tampering, missing
  frozen composition and changed exact evidence/carry-forward review on rerun.
- `backend/.venv/bin/python scripts/validate_pr6_data_b2b2_sources.py --archive
  [локальный путь скрыт]`: PASS; 5 complete source/portion
  extracts, 6 CSV member hashes, archive SHA matches accepted SR 2018-04.
- `backend/.venv/bin/python scripts/audit_pr6_data_b2b2.py`: PASS; populated
  0029 upgrade, all historical rows/seals/compositions, no-op second command,
  native backup/restore, integrity/FKs and full report reproducibility.
- `backend/.venv/bin/python scripts/audit_pr6_ru_food_data.py`: PASS; unchanged
  PR28 historical operation reproduces its accepted evidence.
- `backend/.venv/bin/python scripts/validate_pr6_nutrient_vector_a.py --content-only`:
  PASS for unchanged registry/mappings/legacy observations/zero evidence.
- `backend/.venv/bin/python scripts/promote_pr6_data_b2a.py` and
  `scripts/audit_pr6_data_b2a.py`: PASS; immutable correction chain and v3 audit.
- `backend/.venv/bin/python scripts/audit_pr6_nutrient_vector_b.py` and
  `scripts/audit_pr6_composition_core.py`: PASS; historical upgrades/readiness.
- `ruff check` and `ruff format --check`: PASS on all six new Python files.
- `mypy --follow-imports=silent --ignore-missing-imports --check-untyped-defs
  --python-executable backend/.venv/bin/python` on
  `backend/app/domain/b2b2_vector_import.py`, `backend/app/seed/b2b2.py`,
  `backend/app/persistence/sqlalchemy_core/b2b2.py`: PASS (3 source files).

Early task-local checks found wrong environment paths, a repository getter name,
formatting and test comparisons that included the explicitly mutable profile
current marker. These were corrected; actual seal/value/history byte comparisons
remain enforced. A partial full-regression run was interrupted to add the final
mass-evidence and frozen-composition prerequisite checks, and is not claimed as
passing. The final full backend + launcher run passed: **3826 passed in 649.81s (0:10:49)**,
zero skips. This includes FoodIngredient/profile, B1 evidence/assessment, B2-A
immutable revisions, Nutrition catalogue, NutrientVector, Composition Core,
all migration/rebuild/backup/restore/coexistence and PR28 RU regressions:
`AI_ENABLED=false PYTHONPATH=backend:. backend/.venv/bin/python -m pytest -q
backend/app/tests launcher/tests` (local loopback/process access enabled).

Measured readiness: 71 exact / 23 no-conversion / 35 review-required / 60 blocked;
29 INCOMPLETE + 1 CONDITIONAL, zero COMPLETE. Full before/after SHA-256 and all
ten row deltas are retained; only seven assessment statuses improve. Three old
estimate usages gain independent exact authority, while every original estimate
record and the remaining 40 current non-executable usages retain their boundary.
PR6 is NOT COMPLETE. All required checks pass; implementation is review-ready.
Final identity audit: 37 unique target dispositions / 46 complete uses / no UUID
curation keys. All 31 protected inputs and 56 checked local documentation links
pass. Working/staged whitespace and the 19-file scope audit pass; `.DS_Store` is
excluded. Origin/main was fetched again and remains the same verified SHA.
A non-mutating Git push dry-run confirms feature-branch publication access.
Delivery: feature branch pushed normally; [PR #29](https://github.com/Mitronomik/family-food-os/pull/29)
opened into main. Implementation commit `d0a238ce32193d5884d61ee384d5eb7f242bcaed`.
The delivery receipt updates state only; all tested runtime, data, scripts and
tests remain byte-identical. PR6-DATA-B2-B2-REDESIGNED is REVIEW-READY;
**READY FOR PR6-DATA-B2-B2-REDESIGNED FINAL REVIEW**. No merge or next operation.

## PR6-CLOSE — closure verification

Exact main fetched before editing and again before delivery:
`3caa95e636c02e8f34657b1b6c885f646451114c`. Authenticated GitHub metadata confirms
PR #29 MERGED at `2026-09-12T07:42:03Z`, head
`8a80ce26e7155ab17a5623d07294fbfd1124d9bf`. Merge and accepted head full tree:
`f953fb4d3693c4eead77fad301342359dc8bd206`. `git diff --name-only
 d0a238ce32193d5884d61ee384d5eb7f242bcaed 3caa95e636c02e8f34657b1b6c885f646451114c
 -- backend launcher frontend data scripts` is empty. The accepted **3826 passed
with AI_ENABLED=false** is reused historical PR29 evidence; no full rerun.

**PR6 COMPLETE; PR6-CLOSE COMPLETE** under the
[20-criterion closure decision](../docs/family-food/pr6-closure.md).
Measured 30 current recipes / 189 rows / 82 required foods in the inventory;
71 exact, 23 direct-g, 35 review-required, 60 blocked; 29 INCOMPLETE + 1 CONDITIONAL.
No current stale profile links. All 40 estimates, nine rows for five deferred
forms and three named yield cases remain non-executable. All 188 seals / 63
compositions read/replay; 185 old seals / 60 old compositions preserved. All 35
pre-upgrade and 37 final RecipeVersion input/config snapshots replay. Migration
remains `0029_food_composition_core`. No production behavior/schema/data changes.

Exact commands and retained outputs are in
[verification.json](../data/curation/pr6-close/verification.json):

- B2-B2 populated production audit, PR28 RU audit, VECTOR-A content audit,
  VECTOR-B upgrade, Composition Core upgrade and B2-A catalogue/readiness audit:
  **PASS**, each with `AI_ENABLED=false`, using the existing scripts without write flags.
- Nutrition domain/application/catalogue/evidence, target/config and B2-B2 focused
  tests: **178 passed in 11.72s**. Includes adult/child, sex/PAL, age/growth/fiber
  boundaries, missing/unsupported inputs, explicit reference-estimate warnings,
  deterministic precision/config and current/historical authority.
- Composition, NutrientVector and coherent Nutrition read-scope tests:
  **105 passed in 10.67s**. Missing yield/retention, sparse unknowns, corrupt seals,
  immutability, explicit profile pins, stale bindings and history/snapshot behavior.
- New read-only `scripts/audit_pr6_close.py`: **PASS**; independent regeneration
  and comparison of all three measured JSON files. No user database or network.
  Its first development run failed the deferred-form coverage assertion because
  the old artifact stores null new-food fields for deferrals; nine exact reviewed
  row identities replaced the heuristic. Production data/tests were unchanged.
- Ruff check and format check on the audit script: **PASS**.

Legacy zero differences are explicitly reviewed, not hidden: 185 nutrient
occurrences retain v1 uncertainty; normalized composition never substitutes them
for unknown. Distinct accepted result/config contracts provide the boundary;
no new unified API or exact-zero policy is imposed for closure. Sparse food vectors,
optional combinations, Russian consumer/kitchen readiness and Gate 1 remain limited
as documented. Empty milestone blocker register does not erase those limitations.

`gh` metadata access returned HTTP 401; authenticated GitHub connector provided
independent merge verification. Routine fetch succeeded through the required Git
metadata sandbox escalation. Unrelated `.DS_Store` remains excluded.

Final documentation/scope checks: `git diff --check` PASS; **128 local links and
anchors** checked, including every criterion's canonical reference. The check
found an older progress link to a removed handoff anchor; it now points to the
canonical Composition Core contract. Full changed-path allowlist excludes all
production runtime/schema/seed/test paths and unrelated `.DS_Store`. Exact
static results are retained in the closure package.

Staged verification: `git diff --cached --check` PASS; exactly **25 intended
files**, no backend/launcher/frontend/production seed/test changes and no
`.DS_Store`. All 16 package file hashes verified against checksums.json.
READY FOR PR6-CLOSE FINAL REVIEW. No merge or next operation.

Delivery: branch `codex/pr6-close` pushed normally; [PR #30](https://github.com/Mitronomik/family-food-os/pull/30)
opened into `main`, OPEN / not merged. Closure implementation/evidence commit:
`c3590e67bac9d4b884f2f22df6aed7986f988d10`. This delivery receipt changes state
only; measured evidence and verified runtime/data/test bytes remain unchanged.
Stop for final review. RECIPE-ASSEMBLY-A remains NOT STARTED and separately gated.


## RECIPE-ASSEMBLY-A — authorized preflight

2026-09-12: fetched `origin/main` and verified exact SHA
`e8a75e5b828ef935292da593f9f4d5edbd199474`. GitHub connector confirms PR30
MERGED at `2026-09-12T08:32:53Z` with the same merge commit. Created requested
branch `codex/recipe-assembly-a` from that base. PR6 / PR6-CLOSE COMPLETE;
Assembly A explicitly authorized, evidence preflight in progress. Assembly B and
PR7+ NOT STARTED. Ordered migration source head remains 0029.
Local `gh` returned HTTP 401; connected GitHub read succeeded. Git fetch/branch
creation succeeded through the sandbox escalation flow. Unrelated `.DS_Store`
remains excluded. No runtime or production data changes at this point.


### RECIPE-ASSEMBLY-A — blocked preflight result

**BLOCKED / not review-ready / not COMPLETE.** The user's explicit stop condition
was reached: three production families could not be established from the bounded
reviewed evidence. [Evidence package](../data/curation/recipe-assembly-a/README.md)
records all 30 current RecipeVersions screened and three shortlisted families
DEFERRED. Twenty-nine have unavailable required mass; the remaining oats v2
lacks MILK_1_PERCENT composition authority. Kitchen scope, substitution and RU
default eligibility are not inferred. Positive USDA collection testing evidence
and source-access limitations are retained without granting candidate approval.

No runtime/domain/persistence/API/frontend/seed or historical migration changes.
Migration remains 0029; no production templates. 0030 is still required upon
resuming catalogue implementation. Full implementation tests and full
backend/launcher regression NOT RUN because the explicit evidence stop preceded
implementation; those original acceptance gates remain unmet, not waived.

Verification with `AI_ENABLED=false`:

- Existing `audit_pr6_close.measure` on a disposable accepted database reproduces
  recipe-readiness.json and food-readiness.json byte-for-byte. Its old CLI main-head
  guard is unchanged; no actual user database is inspected. Preserved 188 seals,
  63 compositions, 35 old / 37 final captured recipe snapshots; 40 estimates remain
  non-executable and five deferred forms absent.
- `python3 scripts/audit_recipe_assembly_a_preflight.py`: evidence consistency PASS,
  production readiness false; 30 screened / zero carry-forward-ready / three deferred.
- Disposable-copy corruption checks: accepted-input drift and package drift both
  rejected, with no live evidence mutation.
- `ruff check scripts/audit_recipe_assembly_a_preflight.py`: PASS.
- `ruff format --check scripts/audit_recipe_assembly_a_preflight.py`: PASS after
  formatting the new script. Initial format check correctly requested formatting.
- Initial root `.venv` database invocation lacked SQLAlchemy; retry with
  `backend/.venv` passed. Ruff is installed on PATH, not in backend/.venv.
- Affected-runtime mypy is N/A: no runtime files changed.

Draft publication records the blocker; it must not be described as the requested
three-template implementation being ready for review. Assembly B and PR7+ remain
NOT STARTED. No autonomous merge.

Final pre-publication checks: `git diff --check` and staged whitespace PASS;
16-file staged scope excludes runtime, production seed and `.DS_Store`.
Local documentation verification: 71 links/anchors PASS.
The committed auditor also reproduces the temporary baseline with `--database`: PASS.

Draft delivery: [PR #31](https://github.com/Mitronomik/family-food-os/pull/31),
OPEN / DRAFT / not merged. Evidence commit:
`cbccc22ea87a326256891545c715259a0d67e8cf`. This publishes the blocker report,
not a review-ready RecipeTemplate implementation. Stop for evidence review.

## RECIPE-ASSEMBLY-A-R1 — bounded evidence recovery

2026-09-12. Accepted BLOCKED PR31 merged under explicit user authorization;
exact fetched merge/base `3c854f55323c895c1bdc5aabd5f1146fb6514935`.
Branch `codex/recipe-assembly-a-r1` created from that commit.
[Evidence package](../data/curation/recipe-assembly-a-r1/README.md) records 23
screened donors and nine detailed reviews. Thirteen names/cards overlap earlier
PR4 donor research and were re-inspected; ten expand it. The three PR31 deferred
candidates were not privileged. No final three established: **Assembly A BLOCKED;
R1 BLOCKED**, not milestone completion. PR6 COMPLETE; Assembly B / PR7+ NOT STARTED.

Positive evidence: exact source weights and existing compositions for AFRS plain
oatmeal inputs; explicit standardized-card relationships; published optional and
substitution leads. Remaining form/composition, exact mass, verified substitution
and default market gates are retained. No automatic food-data remediation.

Executed verification:

- `AI_ENABLED=false backend/.venv/bin/python scripts/audit_recipe_assembly_a_r1.py --database`:
  PASS for evidence consistency, not publication readiness. 23 screened / nine deep /
  zero selected; 29 resolved and 24 unresolved mass rows (includes optional/process
  rows; unresolved values are not treated as zero).
- Disposable accepted DB reproduces PR6-CLOSE food/recipe reports byte-for-byte;
  185 foods, 63 compositions, 188 seals; exact natural identities checked.
  Migration head 0029; 40 estimates non-executable; five deferred forms absent;
  three yield blockers and historical replay preserved. Existing PR6-CLOSE CLI
  head guard unchanged; imported measurement function used under the R1 base guard.
- Package SHA-256 inventory, accepted-input hashes, source/provenance review
  completeness, no-float JSON audit, exact-weight/portion arithmetic, FoodIngredient
  resolution, Composition pins/unknowns, market policy and Russian display checks PASS.
- Five disposable-copy negative checks rejected package drift, incorrect source
  weight, JSON float, cross-food portion and missing required terminal input.
  Semantic cases recomputed package checksums before testing rejection.
- `ruff check scripts/audit_recipe_assembly_a_r1.py`: PASS.
- `ruff format --check scripts/audit_recipe_assembly_a_r1.py`: PASS after initial formatting.
- `git diff --check`: PASS. Scope audit allows only R1 evidence/auditor and owning
  docs/state; unrelated `.DS_Store` excluded from delivery.
- Source checks: 12 primary PDF downloads hashed; remaining readable primary/ICN
  sources reviewed through web text, with actual HTML fallback URLs retained.
  Local ICN/military TLS failures, oversized full AFRS PDF, screenshot cache misses
  and search-only third salt-chain evidence remain explicit limitations, not passes.
- Full backend regression NOT RUN, as authorized for research-only scope.

Research PR delivery follows; stop for review, no autonomous merge or implementation.

Delivery: [PR #32](https://github.com/Mitronomik/family-food-os/pull/32), OPEN,
not merged. Evidence commit `4c7f0712875bbb9ad86a1615d6ddb819178b026c`.
Research evidence is ready for review; R1 and Assembly A remain BLOCKED.
Stop for review. No next-phase or merge authorization.

## RECIPE-ASSEMBLY-A-R1-CORRECTION — canonical market semantics

2026-09-12. Continue existing `codex/recipe-assembly-a-r1` / PR32 from reviewed
head `4741e91710e17b86dbc25c5e69ca58ea36c5c635`. Fetched `origin/main` and PR32
base independently match `3c854f55323c895c1bdc5aabd5f1146fb6514935`.
The preceding R1 zero-ready and universal RU_AVAILABLE failure statements are
historical and superseded by this correction.

Corrected R1 to follow canonical localization policy §5 and the composition
contract's existing RU gate. Classification is unchanged and independent of
ordinary retail, exact form, commodity exception, product reason, dependency
risk and actual substitution requirement. Basic table salt remains RU_AVAILABLE
and passes default-use using retained category evidence; no third chain/SKU is
required. Sugar, specific basic oils and named single spices are reviewed
individually. Water's explicit exception remains. Generic oil, unresolved salt
choices and herb blends cannot inherit it. No donor/market search performed.

**R1 BLOCKED; individually ready 1 (R1-21), selected final three 0.** All 23 donor
dispositions recalculated; nine detailed gate records and eight near-misses.
R1-21 passes every individual gate only for the published 100-portion water/oats/
salt variant. No inferred household-scale, substitution or cooked-output authority.
Fourteen screen-only donors retain their non-market failure and explicit
NOT_REVIEWED terminal-level gates; they are not declared unavailable or ready.

Counted residuals among nine deep reviews (overlapping): food/form/composition 7,
exact mass 8, kitchen scope 2, rights 5, familiarity 1, actual form-specific market
evidence 2 (margarine 72% vs retained 80%; olive-oil content of reduced-fat mayo
unconfirmed). Unresolved identities are not counted twice as rare ingredients.
Verified substitution is still a separate final-three feature gap, with zero
providers; it is not an individual market obligation for every RU_AVAILABLE food.

Verification:

- `AI_ENABLED=false backend/.venv/bin/python scripts/audit_recipe_assembly_a_r1.py --database`:
  evidence consistency PASS, R1 BLOCKED / individually ready 1 / selected 0;
  29 exact and 24 unresolved mass rows unchanged. Disposable accepted DB reproduces
  PR6-CLOSE food/recipe reports byte-for-byte: 185 foods / 63 compositions / 188 seals.
  Migration 0029, 40 non-executable estimates, five deferred forms, three yield
  blockers and historical replay unchanged.
- Fourteen re-hashed temporary package mutations rejected: RU_AVAILABLE-only
  refusal; commodity without identity; blanket oils/spices; lost water exception;
  unreasoned substitution; specialty PASS; market repairs to mass/form/composition;
  wrong ready count; omitted terminal; float; cross-food portion.
- Package checksums and accepted-input hashes PASS; no-float audit PASS. Protected
  quantity/Composition/rights/kitchen/familiarity/substitution/baseline/inventory
  evidence equals the reviewed head. No production seed/schema/runtime change.
- Ruff check and format check PASS. Changed/new local file links and anchors: 15 PASS.
- Working and staged whitespace/scope checks performed before delivery. Unrelated
  `.DS_Store` remains excluded. Full backend regression unnecessary and not run.

Deliver correction to existing PR32 and update its body; stop for final re-review.
PR6 COMPLETE; Assembly A BLOCKED; Assembly B / PR7+ NOT STARTED. No merge or
next-phase authorization.


## RECIPE-ASSEMBLY-A-R2 — targeted recovery

2026-09-12. PR32 MERGED, exact fetched main/base
`8730b9fcfdb56cec2215f7e70319241c83431371`; R1 COMPLETE AS BLOCKED RESEARCH,
accepted 1/3. Branch `codex/recipe-assembly-a-r2`, only R1-23/R1-13 reopened.
[R2 evidence](../data/curation/recipe-assembly-a-r2/README.md) derives Outcome A:
2/3 individually ready (fixed R1-21 plus F00400 method 1 / 100 portions),
selected final three = []. Rice rights and garlic mass recovered; exact base
kitchen/process scope unresolved. Substitution and optional-role gates open.
All R1 files remain byte-identical. No production runtime/data/schema/seed
mutation; migration 0029; Assembly A BLOCKED; B/PR7 NOT STARTED.

Executed verification:

- `AI_ENABLED=false backend/.venv/bin/python scripts/audit_recipe_assembly_a_r2.py --database --adversarial --source-dir <originals>` — PASS; Outcome A, 2/3, selected 0. The source directory held the three exact originals named in the manifest; no production DB path is accepted.
- Disposable accepted DB: PR6-CLOSE food/recipe reports match bytes; 185 foods / 63 compositions / 188 seals / 40 estimate usages; historical replay, five deferred forms and yield rows match the accepted baseline; migration 0029.
- Stable Composition references compare canonical identity/version, INPUT/kind and profile source/version/type/basis. Fresh loader UUIDs and UUID-bearing snapshot hashes differ between disposable DBs; internal snapshot/seal correctness is independently verified by accepted replay, not by equating unrelated DB UUIDs.
- All 19 adversarial cases rejected plus DEFER positive control passed: AP/EP, piece inference, revision mixing, wrong lb constant, garlic food/form/estimate/density, alternative/optional, OR kitchen assumption, incomplete substitution branches/Composition, household claims, unsupported rights and false final-three/count states.
- Full original SHA-256/size, exact AFRS original-to-excerpt pages, source rice/garlic observations, whole-package and frozen R1/accepted-input hashes, no-float, Russian ingredient display and Decimal/rational arithmetic — PASS. Relevant source PDF pages rendered and visually reviewed.
- Local links/anchors — 80 PASS. `ruff check` and `ruff format --check` for the new audit — PASS.
- `git diff --check`, `git diff --cached --check`, staged 25-file scope audit — PASS; `.DS_Store` excluded. Changed scope is R2 evidence, its read-only auditor and five state/canonical documents only.
- Full backend regression was not run: production code/data did not change. Direct local TLS downloads were unavailable; browser downloads supplied the exact source bytes. No original HTML or unavailable Army-PDF byte hashes are invented.

R2 evidence is ready for review. Assembly A remains BLOCKED, not COMPLETE.
Feature branch and PR published; stop for review, with no autonomous merge or follow-up research.


Delivery: [PR #33](https://github.com/Mitronomik/family-food-os/pull/33),
OPEN into main, not merged. Evidence commit:
`bb9254143f2449eeb0e7786ce1f06af91afbe517`.
R2 evidence READY FOR REVIEW; Assembly A BLOCKED. Stop for review.


## RECIPE-ASSEMBLY-A-R3 — Third-Family Closure

2026-09-12. PR33 MERGED at exact fetched main/base
`f2b6bc9015a1b892bb533b5d322d981d5a1782bd`; R1/R2 COMPLETE AS BLOCKED RESEARCH,
accepted ready count 2/3. This supersedes the historical OPEN PR33 delivery
record above. R3 is the current authorized evidence operation on
`codex/recipe-assembly-a-r3`.

[R3 evidence](../data/curation/recipe-assembly-a-r3/README.md): twelve serious
prefilter candidates, none passing, zero deep reviews. R3 BLOCKED; no third
candidate; individually ready 2/3; final three empty. Optional/substitution gates
remain OPEN. Exact published E00100 and F00400 method 1 batches remain frozen;
all bytes of both accepted packages are preserved. No production mutation;
migration 0029, Assembly A BLOCKED, B/PR7+ NOT STARTED.

Executed verification:

- `AI_ENABLED=false backend/.venv/bin/python scripts/audit_recipe_assembly_a_r3.py --database --adversarial --source-dir <originals>` — PASS; R3 BLOCKED, 2/3, no selected third. After tightening source-weight binding, the affected local semantic/adversarial audit was rerun and passed; production replay inputs were unchanged.
- Disposable accepted DB replay matches PR6-CLOSE food/recipe reports byte-for-byte: 185 FoodIngredients, 63 exact Composition/profile pins, 188 seals, 40 non-executable estimate usages. Historical replay, five deferred forms and yield rows equal the accepted baseline; migration remains 0029.
- Complete R1/R2 package file inventories and SHA-256 match exact merged base. Accepted input hashes and production scope pass; no production truth is published. Stable profile pins compare canonical code, Composition version, INPUT/kind and source/version/type/basis; random disposable UUIDs are not equated.
- Full AFRS and SDSU original SHA-256/size pass. Five retained AFRS pages equal their original pages in the June 2003 system; extracted text equals the retained PDF. N50200 weight/issue alignment was rendered and visually inspected. Missing original hashes for indexed/text-only sources remain explicitly null.
- Package hashes, no-float/Decimal conversions, source weight bindings, optional/group semantics, whole substitution branch rejection, Russian display, corrected market/familiarity policy and local links/anchors (88) — PASS.
- Thirty adversarial cases rejected; complete synthetic positive control passed. Coverage includes missing Composition/mass, alternative-as-optional, processing medium, one-sided/inferred substitution, untested variant/unrelated family, estimates/density/piece/AP, specialty input, English display, household scaling, rights, incomplete branch, frozen bytes, runtime/schema/seed scope and false final-three states. The fixture is a validator test, not an additional donor.
- `ruff check` and `ruff format --check` for the new script — PASS.
- `git diff --check`, `git diff --cached --check` and exact staged 26-file scope audit — PASS; unrelated `.DS_Store` excluded. Scope is the R3 package, read-only auditor and five state/canonical documents only.
- Full backend regression was not run because production code/data did not change. Direct original retrieval was unavailable for several rejected candidates; those sources were never promoted to publication authority.

R3 research evidence READY FOR REVIEW; R3 result and Assembly A remain BLOCKED.
Stop after delivery for review. No merge, follow-up donor search, food-data repair
or migration 0030 is authorized.


Delivery: [PR #34](https://github.com/Mitronomik/family-food-os/pull/34), OPEN
into main, not merged. Evidence commit:
`b2b9fe94737328bd2c16e3e0dc34b34802a185f7`.
R3 research evidence READY FOR REVIEW; R3 result and Assembly A BLOCKED.
Stop for review; no next-operation authorization.


## RECIPE-ASSEMBLY-A-R4 — N50200 deep viability

2026-09-12. PR34 verified MERGED at exact accepted fetched main
`a375f005b09880cf6a63cb5c8b1e964a0f558cb7`; R1/R2/R3 COMPLETE AS BLOCKED RESEARCH.
R4 is the authorized one-candidate evidence operation on
`codex/recipe-assembly-a-r4-n50200`.

[Complete R4 evidence](../data/curation/recipe-assembly-a-r4-n50200/README.md)
and [derived decision](../data/curation/recipe-assembly-a-r4-n50200/final-decision.json):
R4 = BLOCKED. All 13 source rows bound, 11 required base rows retained; exact
Weight EP grams computed with Decimal. Six current INPUT Composition paths
reusable; seven selected rows lack Composition. No 90-to-93 turkey or arbitrary
yellow-onion mapping. Generic onion and six primary missing-profile candidates
reviewed without production promotion. Five exact mandatory input profile/market
issues survive. Published cheese and patty process mass inconsistencies prevent
kitchen verification for all three complete branches. Optional food semantics
PASS; full substitutions UNVERIFIED. Dish identity is familiar, exact recipe
familiarity/default eligibility NOT_ESTABLISHED. Data-enablement plan withheld.

Executed verification:

- `AI_ENABLED=false backend/.venv/bin/python scripts/audit_recipe_assembly_a_r4_n50200.py --database --adversarial` — PASS.
- Same audit with `--source-dir <originals>` — PASS; full AFRS/SR/Foundation hashes,
  exact page/extract lineage and turkey dataset search verified.
- Disposable accepted replay exactly matches PR6 closure food/recipe reports:
  185 foods, 63 Composition pins, 188 seals, 40 non-executable estimates,
  historical replay/deferred/yield evidence and migration 0029 unchanged.
- 51 adversarial negative cases rejected; positive all-gates control accepted.
- Frozen R1/R2/R3 byte hashes, package hashes, no-float Decimal evidence,
  Russian display and local links/anchors — PASS.
- `ruff check scripts/audit_recipe_assembly_a_r4_n50200.py`, corresponding
  `ruff format --check`, and unstaged whitespace check — PASS.

Initial replay comparison exposed random disposable profile/food UUIDs and
insertion timestamps. Auditor now compares all stable food/source/version/value/
seal facts, excluding only those three volatile identity/storage fields;
replayed semantic evidence passes. Root `.venv` lacked SQLAlchemy; actual
verification used `backend/.venv`. Local `gh` returned 401; PR metadata was
verified through the GitHub connector. Web-byte hashes unavailable for fresh
retailer/manufacturer text remain null, with factual notes and access limits explicit.

No full backend regression: production runtime/data/schema are unchanged.
Ready remains 2/3; third candidate none; family_count/optional_role/
verified_substitution OPEN. Assembly A BLOCKED; B/PR7+ NOT STARTED; 0029.
Stop for review after delivery. No self-merge or automatic data PR/search.

Delivery: [PR #35](https://github.com/Mitronomik/family-food-os/pull/35), OPEN
into exact accepted main, not merged. Evidence commit:
`678d8d0e4c3d5f67ccf6645e2f9f95a0719c01f2`.
All 28 intended files were reviewed and staged; unrelated `.DS_Store` excluded.
`git diff --check` and `git diff --cached --check` — PASS before commit.
R4 research evidence READY FOR REVIEW; R4 result and Assembly A BLOCKED.


## PR36 final provenance/idempotency corrections

2026-09-13. Review `5190228147`, existing PR36 branch
`codex/ru-normative-recipe-corpus`; accepted main
`7388d19677cffbf5cd6cb192eabc0b93cad870f7`; prior head
`874879db6467eaebd045b853a1727fde539d1503`.

Bundle-provided card hashes are now required and passed unchanged to domain
validation. Missing/stale hashes fail. Existing document identity now compares
all persisted immutable document/card/child facts before returning idempotent 0;
conflicting facts raise `CorpusImportConflictError` before any write. No update
semantics, schema or shared persistence/UoW changes.
[Canonical comparison contract](../docs/family-food/ru-normative-recipe-corpus.md).

New verification on the correction runtime (with `AI_ENABLED=false`):

```bash
[локальный путь скрыт] -m pytest -q \
  backend/app/tests/test_recipe_source_corpus.py \
  backend/app/tests/persistence/test_recipe_source_corpus_persistence.py \
  backend/app/tests/test_food_composition_migration.py \
  backend/app/tests/test_migration_lineage.py \
  backend/app/tests/test_migration_runner_rebuild.py \
  backend/app/tests/persistence/test_migration_coexistence.py --tb=short
```

Result: **105 passed in 11.59s**. Includes exact bootstrap/frozen repeats,
34 parameterized metadata/card/structured-child conflict cases, late frozen-card
conflict, unchanged complete DB dumps, and zero additional SQLite changes even
when the caller catches the conflict and commits the transaction. Decimal values,
equivalent timestamp offsets and reordered unordered collections repeat correctly.
Fresh/upgrade/lineage/migration-coexistence checks PASS.

Ruff check and `ruff format --check` on the four changed Python files: PASS
(`All checks passed!`; `4 files already formatted`).
Offline CLI smoke with the frozen `--bundle` and a disposable database: first
import 214, repeat 0, same document ID; stale-hash and valid-rehash conflicting
bundles each exit 1, with the complete DB dump unchanged after each failure.
SQLite foreign keys/integrity PASS; production `food_recipe_versions` remains 0;
migration head `0030_recipe_source_corpus`.

Initial focused run: 4 failed / 7 passed / 35 errors. Strict validation exposed
six pre-existing stale hashes in `bootstrap.json`; all six were corrected to the
existing UTF-8 raw texts, with no text/structured/document change. The new test
also incorrectly indexed the set returned by `current_migrations`; corrected.
Second run: 1 failed / 45 passed due to treating pooled SQLite `total_changes()`
as transaction-local; the assertion now measures its delta. The final 105-test
run above passes; no acceptance criterion was weakened.

Frozen 214-card bundle is byte-identical to prior head, SHA-256
`ee0aad55080ba09294625af57800172862a53293518f7869e1b974ed7e9ab0b7`.
No production data/schema changes in this correction. Only the six bootstrap
hash literals changed among source data files.

Historical full backend + launcher regression and live 214-card acquisition:
PASS at `5f95530472e83748b67dd9efa9fa4542aeb5c546`, GitHub Actions
run `34744992334`, retained in
[the original receipt](../data/curation/ru-normative-recipe-corpus/verification.json).
Not rerun: this correction is confined to corpus domain/repository validation,
with no shared runtime/persistence/startup changes or remaining regression concern.

PR36: **READY FOR FINAL RE-REVIEW**, not merged. Assembly A BLOCKED; Assembly B
and PR7+ NOT STARTED. Same-origin/redirect hardening remains follow-up.
Stop after correction publication; no merge or next milestone authorization.

## Corpus v0.3 reconciliation — 2026-09-20 branch work

The user authorized a separate evidence/curation PR integrating the local v0.3
corpus with the existing DC1 work. This bounded operation does not authorize
DC2/DC3 production publication or a roadmap reorder.

Base: `d8c76a64483e3d5814e702be33c12cbe2e144160`. PR #70 was OPEN / NOT MERGED
at reconciliation, pinned at `c23227be12605c27f3621b38e839085f141ceb8b`.
That was the capture-time state. PR70 is now accepted as recorded below; its recovery package remains unchanged.

See [integration plan](../docs/family-food/corpus-v03-integration-plan.md) and
[reconciliation package](../data/curation/corpus-v03-reconciliation/README.md).
The package accounts for all 68 historical PR70 families, 479 v0.3 cards,
1473 routes and 2693 food occurrences. Lexical review groups are not canonical
food identities. The 46 review queues are not publication-ready batches.

Original delivery boundary: review-ready, without merge authorization at that time.
The later authorization below supersedes only the PR71 merge boundary.

## PR70 accepted; PR71 synchronization — 2026-09-20

PR70 merged as `b9768984392982bd05d28fc0f7793453fe8378b5`. Final PR70 head `514c6b1` and the historical
`c23227b` reconciliation pin have identical trees. No source input correction
or numerical regeneration is implied by the merge.

The user authorized updating, verifying and merging PR71 after PR70.
Current focus/handoff are synchronized; historical receipts remain preserved.
The integration remains curation-only. No production/catalogue/schema/API/UI/
Planner change, no DC2/DC3 publication and no Gate1 closure are included.

## 2026-12-05 — Маршруты горячего выхода USDA

Оператор проверил 169 маршрутов, сопоставил 19 со строками упомянутого выпуска и удержал все 19 назначений. Проверены холодное чтение и откат на синтетической БД. [Проверка и причины удержания](../docs/family-food/foodos-usda-cooking-yields-results.md)


## 2026-12-12 — OWNER DECISION: bulk-retain and publish all retained source records

Owner explicitly changes #380 execution strategy: no per-recipe manual qualification is required merely to preserve or publish the source-catalogue record. Bulk-retain every source membership actually present in the frozen inputs, preserve exact source/edition/variant identity, payload/locator/digest and unknown fields, keep all variants and cross-links, and publish browseable source records with explicit states (retained-unqualified, reference-only, duplicate/edition link, or source bytes unavailable). Apply deterministic batch normalization; route exceptions by shared cause; reconcile every input to an auditable outcome; make replay idempotent. Do not silently drop records.

This does NOT authorize invented source bytes/facts, unlawful redistribution, or treating incomplete source records as executable household recipes. Keep source retention/publication separate from Planner/Nutrition/Shopping/Serving eligibility. Existing accepted RecipeVersions and receipts remain immutable. The current 1,039 figure is source memberships, not unique recipes; some retained entries are only indexes/references and the full source payload is not present in the repository. Record missing/private payloads explicitly and recover from their exact authorized source, never fabricate them.

Canonical owner decision: [bulk retention/publication](../docs/family-food/owner-decision-bulk-retain-and-publish-recipe-corpus-2026-12-12.md). First implementation target: one corpus-wide idempotent source-archive import and reconciliation receipt, not per-card PRs or approval gates.
