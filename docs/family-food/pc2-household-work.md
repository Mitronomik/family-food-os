# PC2-A · Serving mass and household work

30 December 2026 · [PR #430](https://github.com/Mitronomik/family-food-os/pull/430) · [v4 parent 501f905f](https://github.com/Mitronomik/family-food-os/commit/501f905fe797738c0a8ef71679203ce21da78fed) · [prior evidence](pc2-compact-meals.md) · [contract #429](pc2-joint-planner-contract.md) §§3, 5–7.

## Replay on the installed public catalogue

The same synthetic reference maintenance profiles and 6–12 January 2027 dates as v4. Disposable SQLite, no stock, no injected permissions, AI disabled. A and B have 2617.87 and 1950.90 kcal/day. The complete 3/3 comparison uses .30/.40/.30 and 21 opportunities each. Both PC1 and PC2 see the same 905 public cards. The PC1 result also reproduced on the previous 903. The v4 to v5 comparison measures search and data together. The preferences were tuned on these fixtures. This is a regression comparison, without held-out family validation.

| Week | Signed kcal/week A | Signed kcal/week B | Sum of absolute week gaps | Sum of absolute day gaps A / B |
| --- | ---: | ---: | ---: | ---: |
| 3/3 PC1 | −2996.69 | +1672.10 | 4668.79 | 2996.69 / 1672.10 |
| 3/3 PC2 v4 | −675.09 | +243.70 | 918.79 | 675.09 / 307.50 |
| 3/3 PC2 v5 | −142.09 | +191.70 | 333.79 | 370.61 / 241.50 |
| 3/2 PC2 v4 | −121.581 | −232.67 | 354.251 | 171.083 / 241.05 |
| 3/2 PC2 v5 | −88.581 | −176.67 | 265.251 | 108.083 / 213.43 |

3/3 aggregate gap decreased 92.85% relative to PC1 and 63.67% relative to v4. V5 planned kcal and grams of protein / fat / carbohydrate are 18183 and 1074.97 / 550.87 / 2135.89 for A and 13848 and 835.03 / 417.20 / 1580.14 for B. 56/56 daily comparisons evaluated. All 42 daily and six weekly macro distances are zero. UK and USDA carbohydrate definitions differ. The result uses the existing accounting. It cannot establish actual intake, sugar or micronutrient adequacy.

In 3/2 A has .30/.35/.25 and B .40/.50, hence 21 and 14 opportunities covering 90% of energy. V5 plans 16404 and 12114 kcal. The comparable gap fell 25.12% relative to v4. Only the 14 daily energy comparisons apply. PC1 has no matched schedule and full macro distances remain unknown. Both people improved on both aggregate energy metrics in both schedules. Individual days and event shares need not all improve.

## Household results

| Weekly measure | 3/3 v4 | 3/3 v5 | 3/2 v4 | 3/2 v5 |
| --- | ---: | ---: | ---: | ---: |
| Peak individual meal, g | 995 | 872 | 944 | 809 |
| Mean individual meal, g | 732.45 | 676.79 | 730.09 | 707.34 |
| Individual meals ≥900 g | 10 | 0 | 2 | 0 |
| Separate bread sides, including flatbread and bagels | 11 | 6 | 12 | 8 |
| Events with bread including recipe ingredients | 15 | 7 | 18 | 12 |
| Juice drinks | 6 | 2 | 5 | 1 |
| Smoothies | 2 | 1 | 2 | 2 |
| Potato sides, both sizes | 3 | 3 | 3 | 2 |
| Distinct complete lunches | 7 | 7 | 7 | 7 |
| Positive Shopping rows by stock identity | 179 | 153 | 125 | 122 |
| Distinct label and unit pairs | 144 | 123 | 109 | 108 |
| Ingredient lines across scheduled components | 359 | 349 | 283 | 297 |
| Scheduled components needing preparation | 37 | 35 | 33 | 32 |
| Whole kitchen batches | 50 | 42 | 44 | 38 |
| Ready measures | 33 | 32 | 41 | 46 |
| All whole batches and measures | 83 | 74 | 85 | 84 |

Mass sums served finished grams including drinks, over 42 and 35 nonzero member events. The largest meals combine 420 g tuna pasta with 452 g chicken salad, and 266 g vegetable wrap with 299 g potato and 244 g milk. The 900 g threshold is only a fixture check. Count a bread or juice event once, including when both people receive it. Individual bread side measures fell 17→8 and 17→12. Juice measures fell 10→3 and 8→2. The broader bread count includes bread, muffins, toast, sandwich and tortilla ingredients. Unique lunches compare ordered component revisions, independent of amount, date and receipt.

Kitchen batches count assigned source portions divided by the declared whole batch size. Smoothies, salad assembly and potatoes count. Ready measures are the purchased bread sides, drinks, shelled kernels and cooked rice. These quantities do not measure minutes or trips. Shopping is independently recomputed from every purchase line and compared by stock ID. Equal labels and units are diagnostic only. No merging of different stocks, estimated pack counts or assumed leftovers.

The 3/3 list is still longer than PC1's 134 rows. Mixed shopping savings are modest, with more ingredient occurrences and ready measures. Rice sides occur six and eight times. The noodle-peanut salad appears six and five times, chocolate milk three and six times. The large potato increased from one to three in 3/3. Some meals pair a side with a salad containing noodles or potato, and some ingredients appear twice on the same day. Taste, tolerance, affordability, availability and feasibility need household review. No clinical pass, release change or merge authorization.

## Local operational scope

43 pinned local revisions and 2164 distinct server decisions. All 41 earlier rows and 1594 earlier decisions remain unchanged. The v4 list digest is checked in the test. The two additional food forms participate in 392 decisions. Native ledger SHA-256 `6bb4a3b9012753d724b84f7ce90d85b8766ca07676bbf9dda8fec85aed2172a7`.

V5 permits a paired whole salad as an automatic lunch accompaniment, using the existing two-serving noodle-peanut or salmon-potato salad partition. Pasta and noodle mains may take the salmon option only from these two. Selected savoury plates may take the noodle salad and a separately assigned bread or potato side. Rice is an alternative side with egg breakfasts, designated solo plates or shared savoury plates with no built-in garnish, optionally with a paired salad at lunch or dinner. One source smoothie can accompany a solo lunch with optional walnuts. A milk cup can accompany a grain breakfast with walnuts for one recipient. These are household combinations. The sources establish quantities only. Each recipient and complete menu still requires an exact dated permission. No change to manual slots, allergy or exclusion holds, historical receipts, SQL, strict publication or storage policy.

### Two cooked rice accompaniments

Checked 30 December 2026 on indexed pages of the USDA National Nutrient Database for Standard Reference, Release 28 (2015), food group 20. The 903-card baseline includes R1-22 with salt and oil and no declared finished mass, and School2022 54-6г made with butter and salt. Neither is the corresponding plain, already cooked rice product. Each row below uses the Proximates panel's first common measure and matching measure key, zero refuse, carbohydrate by difference. No rescaling from rounded 100 g data.

| NDB | Source form | Published measure | g | kcal | Protein / fat / carbohydrate g | Pages |
| --- | --- | --- | ---: | ---: | --- | --- |
| 20037 | Cooked long-grain brown rice | 1, one cup | 202 | 248 | 5.54 / 1.95 / 51.67 | [277](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg20.pdf#page=277) / [279](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg20.pdf#page=279) |
| 20445 | Cooked regular long-grain white rice, unenriched and unsalted | 1, one cup | 158 | 205 | 4.25 / 0.44 / 44.51 | [334](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg20.pdf#page=334) / [336](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg20.pdf#page=336) |

Local household scope only. Buy the same edible grams of the matching fully cooked ready-to-eat product, with no additions. Weigh one whole source measure separately per recipient and follow the package directions. No conversion to raw grain, inferred yield, pack count, leftover stock or reheating policy. Require the exact cooked form. These reports do not establish availability of a matching commercial product, individual suitability, source-recommended pairings or commercial rights. Indexed primary pages checked without asserting PDF byte identity.

## Deterministic bounded search v5

The existing solver field pins v5. Identifiers v1–v4 remain readable. Event limits are 704 for automatic whole menus and the unchanged 512 for manual combinations. No event limit was reached in this replay. Event domains were 682 breakfast, 656 shared or 138 solo lunch, 688 dinner. The small exact path through 4096 day combinations, unknown-value fallback, per-person unavoidable-loss budget and Pareto axes follow [v4](pc2-compact-meals.md). No target, amount or source nutrition changes during scoring.

For the bounded two-person native day path only, the following ordered steps apply. Paired coefficients list days with one or more comparable macro intervals first and energy-only days second. Coefficients and relative mass are ranking preferences, without absolute admission thresholds.

1. For each menu use the heavier recipient's served mass. M is this value divided by the largest mass across the day's qualified menus. Prefer rows up to index floor(3N/4) in the sorted list of N distinct menu masses keyed by whole offer, retaining ties and the original group if empty. U counts lines for cards absent on earlier days. H counts source batches, doubling multi-ingredient batches as an effort proxy. B and J count separate bread sides and juice drinks. R counts earlier days per component plus yesterday overlap.
2. Start in event loss and canonical identity order. Sort stably by summed event energy loss + M⁴/8 + R/(64 or 256) + prior occurrences of this ordered main-course menu + yesterday primary overlap + U/(128 or 160) + H/64 + B/(16 or 24) + J/16. For solo meals prefer primary cards with fewer than two earlier days. Prefer cards seen on fewer than five days, three for bread and, on interval days, for each rice and chocolate milk. Prefer other choices after two combined prior card-days for potato sides or smoothies. Revert empty shortlists. Multiple uses of a card on one day count once for future days.
3. Keep 16 rows per prefix event. Intersect final-event bitsets with applicable macro intervals. Prefer distinct primaries completing a previously unseen primary day with a fresh last menu and no yesterday primary, then unseen distinct day, fresh distinct ending, distinct ending, then any matching row. Keep the leader and closest two-person energy window candidate as in v4. Include the first four unconstrained per role on interval days. Apply the existing exact Decimal losses, individual guards and non-dominance before choosing among finalists. V5 scored 1572 days including 1124 in range for 3/3, and 3559 for 3/2. Respectively 2154638300 and 453259097 day tuples were omitted. All seven days are bounded in both runs. No infeasibility or global optimum claim.
4. Among finalists prefer fewer primary duplicates within the day, fewer exact main-course menu repeats, less primary overlap with yesterday, fewer repetitions of the primary day, then fewer duplicate components within energy-only days. Next minimize four times summed day and cumulative scope loss plus R′/4096 + peak M⁶/64 + U/(2048 or 4096) + H/1024 + (B+J)/512, summing menu costs across the day. R′ adds twice the same-day duplicate count and twice prior primary day counts to R. Resolve ties by summed protected loss and the existing preference and identity order. The search does not consider elapsed time.

## Additional profile checks and v6

Changing only synthetic A and B weights exposed late-week losses after rotation narrowed the menu. On [v5](https://github.com/Mitronomik/family-food-os/commit/5112104225aa9c3aa0a33e5f558b388ed1f8b229), 85/55 at 3/2 reached 1211.536 kcal against 266.536 previously. At 3/3 five daily macro comparisons missed their intervals and A had a weekly carbohydrate shortfall of 35.921375 g. The following cases informed the correction and are regression fixtures. The 80/60 weeks above reproduced unchanged on v6.

| A/B kg · schedule | PC1 gap | PC2 v4 gap | PC2 v5 gap | PC2 v6 gap | A / B signed v6 kcal |
| --- | ---: | ---: | ---: | ---: | ---: |
| 75/65 · 3/3 | 3765.44 | 607.44 | 639.44 | 73.26 | +10.41 / +62.85 |
| 85/55 · 3/3 | 5572.14 | 2052.14 | 1359.14 | 223.96 | +5.41 / +218.55 |
| 75/65 · 3/2 | — | 490.966 | 444.966 | 312.104 | +143.569 / −168.535 |
| 85/55 · 3/2 | — | 266.536 | 1211.536 | 225.926 | −218.731 / +7.195 |

V6 against v4 below. All comparable daily and weekly macro distances on both extra full weeks were zero, and all partial macro distances remain unknown. Lower combined errors do not imply every person improved. For 75/65 at 3/2 A's absolute weekly gap increased from 117.431 to 143.569 kcal. B's decreased from 373.535 to 168.535 kcal.

| A/B kg · schedule | Peak g | All bread events | Juices | Shopping rows | Kitchen batches | With ready measures | Distinct v6 lunches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 75/65 · 3/3 | 975→870 | 17→10 | 4→1 | 153→142 | 52→43 | 89→71 | 7 |
| 85/55 · 3/3 | 995→872 | 14→11 | 5→2 | 152→138 | 48→43 | 81→73 | 5 |
| 75/65 · 3/2 | 944→804 | 17→10 | 5→2 | 125→107 | 44→35 | 82→80 | 7 |
| 85/55 · 3/2 | 944→806 | 18→14 | 4→1 | 131→133 | 43→39 | 84→81 | 5 |

Seven distinct ordered triples of primary dishes in all six weeks. The 85/55 mixed list grew by two rows. A repeated component can still be frequent, for example eight noodle salad appearances on each extra full week.

### Additional search budget

V6 retains v1–v5 solver pins for saved weeks. For a bounded native day only, retry once if the protected frontier has no interval match or the chosen energy differs from either participant's planned day by more than 1/20. This is a search cost decision only. No fit label, nutrition rule, admission, amount, reference target or final validation changes.

The retry preserves the compact mass shortlist in original event-loss and identity order. Skip rotation filters and the final novelty mask, then use the same prefix width and indexed search. Combine distinct ordered whole offers from both passes including component pins, then recompute loss protection, Pareto frontier and interval preference on the union. Rank by primary day repetitions, complete main menu repetitions, summed day and cumulative scope loss, primary duplicates, yesterday overlap, energy-only duplicates, the previous workload and mass term, protected loss and canonical tie order. The most candidate evaluations before deduplication for three events are 2 × (16 × 16 × 2 + 4³) per day. The trace counts unique evaluated and omitted tuples once. Small exact, unknown and manual paths are unchanged.

## Reproduction

Use the Family week workflow dependencies. Run the same public runtime test on the parent for v4. Apply the test-only counter from this revision to the parent menus for the additional workload counts. For the additional runs on prior commits, use the same profile changes as test_rotation_does_not_starve_late_days, retaining the original solver and logging metrics before v6 assertions. Look for SENSITIVITY, PUBLIC_RUNTIME, HOUSEHOLD_WORK, component frequencies, signed day totals and served masses. The test exercises read-only Preview, exact ingredient demand, Save, reopening the week, Buy, Close and next Preview.

```sh
export AI_ENABLED=false PYTHONPATH=backend:.
python -m pytest -qs backend/app/tests/test_family_pc2_review.py -k 'public_runtime or rotation_does_not_starve or v5_preserves or native_amounts'
python -m pytest -q backend/app/tests/test_family_pc2.py backend/app/tests/test_family_pc2_review.py
sha256sum data/curation/pc2-native-v1/cards.json
```
