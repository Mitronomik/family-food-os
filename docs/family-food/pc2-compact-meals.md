# PC2-A · Serving mass, rotation and preview time

30 December 2026 · [PR #430](https://github.com/Mitronomik/family-food-os/pull/430) · [parent a18165c7](https://github.com/Mitronomik/family-food-os/commit/a18165c7d6a070e8e7ce95acf3069813909d35db) · [contract #429](pc2-joint-planner-contract.md) §§3, 5–7. Personal local adult proposals only. No new scientific admission, clinical advice, deployment, SQL migration or approval to merge.

## Matched weeks

Two synthetic confirmed maintenance profiles, 6–12 January 2027, unchanged from [v3](pc2-rotation-evidence.md). Actual installed public cards, disposable SQLite, deterministic local solver and FastAPI. No private archives, injected decisions, AI, invented serving fractions or target adjustments. A and B have reference values of 2617.87 and 1950.90 kcal/day. On 3/3 both have .30/.40/.30, 21 events each. On 3/2 A has .30/.35/.25 and B .40/.50, 21 and 14 opportunities respectively. Ten percent is outside the latter plan. There is no comparable PC1 on that schedule.

| Scope and catalogue | A signed kcal/week | B signed kcal/week | Sum of absolute weekly gaps | A / B sum of absolute day gaps |
| --- | ---: | ---: | ---: | ---: |
| 3/3 PC1 same 903 cards | −2996.69 | +1672.10 | 4668.79 | 2996.69 / 1672.10 |
| 3/3 PC2 v3 previous 894 cards | −946.09 | +266.70 | 1212.79 | 946.09 / 543.90 |
| 3/3 PC2 v4 current 903 cards | −675.09 | +243.70 | 918.79 | 675.09 / 307.50 |
| 3/2 PC2 v3 previous | −325.581 | −370.67 | 696.251 | 327.415 / 370.67 |
| 3/2 PC2 v4 current | −121.581 | −232.67 | 354.251 | 171.083 / 241.05 |

3/3 v4 reduced the aggregate gap by 80.32% against matched PC1 and 24.24% against previous PC2. 56 of 56 day-nutrient comparisons evaluated. All 42 daily and six weekly protein, fat and carbohydrate distances remain zero. Planned weekly kcal/P/F/C are 17650/1060.28/512.99/2100.95 and 13900/836.69/395.46/1635.94. A's carbohydrate label sum was 2094.24 g previously, lower bound 2061.572625 g. UK and USDA carbohydrate definitions still differ. The sums use existing accounting. No claim about actual intake.

On 3/2 the planned weekly energies are 16371 and 12058 kcal. The aggregate energy gap fell 49.12%. Only the 14 planned daily energy comparisons apply. Partial-scope macro distances remain unknown. Both people improved on both weeks in these aggregate energy metrics. Individual days and event shares can still be worse. The v3 comparison measures data and solver changes together.

| Per-week observation | 3/3 before | 3/3 now | 3/2 before | 3/2 now |
| --- | ---: | ---: | ---: | ---: |
| Apple smoothie appearances | 7 | 2 | 7 | 2 |
| Large potato | 11 | 1 | 13 | 2 |
| Potato, both sizes | 11 | 3 | 14 | 3 |
| Distinct complete lunch menus | 5 | 7 | 2 | 7 |
| Peak individual event, g | 1227 | 995 | 1252 | 944 |
| Mean individual event, g | 828.76 | 732.45 | 840.03 | 730.09 |
| Shopping rows | 142 | 179 | 95 | 125 |
| Whole preparations including single measures | 74 | 83 | 70 | 85 |

Count each source revision once per scheduled occurrence, whether one or both members receive it. Count distinct lunches by ordered component IDs, without using date, recipient or a different receipt to manufacture novelty. The seven solo lunches rotate four primary dishes. Mass is the sum of finished grams times actual recipient factors across all components, drinks included. Means cover 42 and 35 served events. A separate raw purchase quantity, an unserved person or a batch input cannot inflate the total. The fixture check below 1 kg is a regression assertion only. Up to 995 g can still be substantial. Bread is frequent (large slice six and five times), and the shopping and preparation counts increased. Taste, tolerance, affordability, sugar intake and physical feasibility need separate assessment. No claims beyond these fixtures.

## Reproduction

Run in a checkout with the Family week workflow dependencies. Inspect PUBLIC_RUNTIME, shopping, daily residuals, per-member mass and source menus. The test verifies independent ingredient demand, read-only Preview, exact receipts, Save, reopen, Buy, Close and next Preview.

```sh
export AI_ENABLED=false PYTHONPATH=backend:.
python -m pytest -qs backend/app/tests/test_family_pc2_review.py -k 'public_runtime or v4_preserves or reuse_is'
python -m pytest -q backend/app/tests/test_family_pc2.py backend/app/tests/test_family_pc2_review.py
sha256sum data/curation/pc2-native-v1/cards.json
```

The 41-row ledger SHA-256 is `03c9c68f6dea9929b9b8b9c6c923cf3081f63128f44a8e5c7eae93d4afaa6a19`. To replay v3, run the public runtime test at the parent commit. Use the same mass sum on those saved choices.

Local Preview measurement in milliseconds, three successive real TestClient requests per fixture per version. Run the prior checkout first, then the candidate on the same host. After profile commit, fetch State once. Time each POST to /family-api/preview with schema_version 3 and the current revision, including response serialization, with perf_counter. No writes between samples. These are development observations subject to host load, separate from mobile Chromium click-to-render in the Family week log.

| Schedule | v3 ms | v4 ms | Median v3 → v4 |
| --- | --- | --- | --- |
| 3/3 | 5274, 5641, 6444 | 2139, 1907, 1827 | 5641 → 1907 |
| 3/2 | 2766, 2702, 2982 | 1452, 1279, 1445 | 2766 → 1445 |

The larger alternatives payload also grew to about 3.35 MB and 2.49 MB respectively. One adapter session reuses qualification and pins only for the same card snapshot, serialized schedule, member contexts and projected family. It never caches across requests. Full event and recipient authority still gets hashed individually. The solver reuses identical component arithmetic only after checking each dated authority. FastAPI skips duplicate traversal of already primitive alternative lists. New parallel joint_grams values are backend-computed strings in member order or null without native evidence. UI shows the entire meal mass for the selected and alternative offers. Neither display data nor browser traces authorize a save.

## V4 scoring and limits

The solver version is part of the existing v3 token. Old v1–v3 solver identifiers round-trip and saved decisions are checked against the exact earlier receipt. Manual shapes are unchanged. Extra positions are restricted to reviewed whole automatic combinations. The prior 32 records and 621 complete decisions are retained. The test pins the original class digest. The new total is 1594 decisions across 478 breakfasts, 498 shared lunches, 110 solo lunches and 508 dinners. Each dated event is below the existing 512 event budget.

1. Revalidate eligibility, role, scale, recipients, provenance and known quantities. For two scored members with two or three home events, keep exhaustive small domains through 4096 day tuples. For larger native domains, compute the heaviest recipient's total per combination. Within each event order by summed event energy loss plus the fourth power of mass relative to that event's heaviest option divided by 8, component prior-day counts including an extra yesterday count divided by 32, and previous identical solo menu count. Break ties by event loss then canonical component ID, factor and pin.
2. Prioritize combinations up to the day's sorted mass at zero-based index floor(5N/6) over unique whole offers, retaining the group if this would empty it. This is a relative shortlist heuristic. No option is withdrawn from household selection and no universal gram threshold is applied. Retain up to 16 per prefix event. Index the last group by individual comparable macro intervals and energy. On partial days without macro intervals, prefer an unused final combination absent yesterday's primary and without the prefix primary, relaxing those preferences when empty.
3. For each prefix retain the leading compatible row and the first in the tightest probed two-person energy window (eight binary steps, 256 relative bins, initial mask fallback). This approximates search only. Include the first four per group unconstrained by macro intervals on comparable days. Evaluate exact per-component normalized Decimal losses in prior order. Day and cumulative targets remain fixed. A nonzero earlier macro residual is evaluated explicitly. Never infer full macros from partial days.
4. Keep the [v3 per-member unavoidable loss guard](pc2-rotation-evidence.md). For bounded native days and partial days use the four non-dominance axes of day plus cumulative scope S and event loss sum E separately per person. Prefer all-in-range rows on this frontier when available. Rank by same-day primary duplicates, identical solo reuse, primary overlap with yesterday, previous primary tuple count, then summed S plus R/4096 plus the sixth power of peak relative to the day's largest admitted peak divided by 32. R adds component day counts and yesterday overlap, twice intra-day duplicates and twice primary day counts. Break ties by scope and existing preference/identity rules. Exact small comparable domains retain the previous two-axis comparison.
5. The public 3/3 run scored 741 day tuples including 293 in-range, omitting 846483723. The 3/2 run scored 3584, omitting 186970896. All days are bounded. Neither a global optimum nor infeasibility is inferred. Other schedules retain the existing fallback search.

## Local compatibility and source audit

The local proposal policy permits the existing egg and avocado breakfast or the mushroom omelette with one optional intact bread unit per participating recipient, grain breakfasts with optional walnut kernels, and optional source cups with breakfast. Sandwiches or wraps receive no extra bread. Bread accompanies selected savoury plates without built-in starch. A lunch may have a cup alongside a reviewed plate instead of soup. The same source gram basis applies to the actual lunch recipients, including solo cups and the paired shared version. Walnuts can accompany single lunches or sandwich dinners with an explicitly paired salad. No additional unreviewed combination can be assembled by the client. The old exclusion and allergy holds remain in force including for nuts, gluten and dairy.

[Diabetes UK mushroom and spring onion omelette](https://www.diabetes.org.uk/guide-to-diabetes/recipes/mushroom-and-spring-onion-omelette), checked 30 December 2026. One complete preparation, 310 g, 251 kcal and 22.2/16.5/2.7 g P/F/C excluding serving suggestions. Two eggs, one named pinch white pepper, one teaspoon rapeseed oil, 150 g mushrooms, one spring onion, 10 g reduced-fat Cheddar. No optional salad, no invented weight per pinch. Russian cooking instructions summarize the method independently.

[USDA SR28 NDB 12155](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg12.pdf#page=259), pages [259–261](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg12.pdf#page=261). English walnuts, measure 3, 28 g edible yield, 183 kcal and 4.26/18.26/3.84 g P/F/C. Purchase 28 g already shelled kernels per serving. The 55% shell refuse applies to unshelled nuts. No purchase conversion from in-shell counts. Primary reports checked via indexed pages, no claim of byte stability. Use only matching products. No external pages or images bundled and no commercial rights asserted.

### Additional side choices from USDA SR28

USDA National Nutrient Database for Standard Reference, Release 28 (2015), food group 18, Baked Products. Checked 30 December 2026 against the indexed primary report. Each row uses the published whole common measure column for edible finished food with zero refuse. The page links point to the nutrient panel and the corresponding measure key. The carbohydrate field is by difference.

| NDB | Source form | Measure | g | kcal | Protein / fat / carbohydrate g | Source pages |
| --- | --- | --- | ---: | ---: | --- | --- |
| 18001 | Enriched plain bagel containing calcium propionate, untoasted | 1, one bagel | 99 | 261 | 10.45 / 1.31 / 51.86 | [81](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg18.pdf#page=81) / [83](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg18.pdf#page=83) |
| 28306 | Commercial plain chapati or roti | 1, one piece | 68 | 202 | 7.65 / 5.07 / 31.53 | [154](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg18.pdf#page=154) / [156](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg18.pdf#page=156) |
| 18029 | French or Vienna bread, untoasted | 2, one large slice by weight | 139 | 378 | 14.94 / 3.36 / 72.11 | [185](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg18.pdf#page=185) / [187](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg18.pdf#page=187) |

Local preparation choice under #429 §3. Purchase the finished food, one matching unit each for bagel and chapati, and bread by mass for the unusually large slice. Serve the intact stated measure per recipient, no cooking, spreads or toppings. Match the named form and weight. A generic roll or an arbitrary slice is not equivalent. Each is a separate starch accompaniment for compatible savoury dishes. Avoid adding further bread to sandwiches, wraps or dishes with built-in starch. These are local household suggestions. The source establishes common measures only and supplies no individual suitability or pairing recommendation. Preserve the existing exclusion and allergy holds.

### Breakfast drink evidence · USDA SR28

Checked 30 December 2026 in the USDA Agricultural Research Service [Standard Reference 28 page reports](https://www.ars.usda.gov/northeast-area/beltsville-md-bhnrc/beltsville-human-nutrition-research-center/methods-and-application-of-food-composition-laboratory/mafcl-site-pages/sr28-page-reports/), 2015 edition. Read the Measure 1 column of Proximates and the matching 1 cup mass at the end of each NDB record. Each record states 0% refuse. Use the published note on carbohydrate by difference. No multiplication of rounded 100 g data or derivation from macronutrients. Columns give the published values for one source unit.

| NDB and PDF pages | Local product identity | g | kcal | Protein g | Fat g | Carbohydrate g |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [01102 · 532–534](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/reports/sr28fg01.pdf#page=532) | Commercial whole chocolate milk fortified with A and D | 250 | 208 | 7.93 | 8.48 | 25.85 |
| [01077 · 632–634](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR/SR28/reports/sr28fg01.pdf#page=632) | Whole milk, 3.25% fat, fortified with D | 244 | 148 | 7.70 | 7.93 | 11.71 |
| [09135 · 363–365](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg09.pdf#page=363) | Unsweetened grape juice without added ascorbic acid, bottled option | 253 | 152 | 0.94 | 0.32 | 37.37 |
| [09442 · 805–807](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg09.pdf#page=805) | Bottled pomegranate juice | 249 | 135 | 0.36 | 0.73 | 32.69 |

Local use under #429 §3 as one optional drink with a breakfast or lunch main. Every recipient gets a separately weighed, intact source measure of the same purchased ready-to-drink product, without mixing, dilution or toppings. Buy the same net grams, never infer package counts or volume. No recipe decomposition, reject undocumented substitutions or unverified exclusions. These are household serving options. They do not establish recommended beverage intake, sugar adequacy or clinical suitability. The commercial chocolate milk has 23.85 g total sugars, the grape juice 35.93 g and the pomegranate juice 31.51 g per source measure. Free or added sugars cannot be inferred from those totals.
