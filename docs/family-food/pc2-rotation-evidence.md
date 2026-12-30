# PC2-A · adult recipe expansion and rotation · 29 December 2026

[PR #430](https://github.com/Mitronomik/family-food-os/pull/430) follows the [12-card measurement](pc2-native-week-evidence.md) on parent `2a535f73dd86feb76123611f73b892395fed7aed`.
The applicable policy remains [#429 §§3, 5 and 7](pc2-joint-planner-contract.md). Confirmed adult maintenance (19+) in a personal local workspace only. The household confirms operational quantities at Save. No clinical advice, physical suitability approval, strict publication or release.

## Reproduce the comparison

Run from the checkout with the Family week test dependencies installed.

```sh
export AI_ENABLED=false PYTHONPATH=backend:.
python -m pytest -qs backend/app/tests/test_family_pc2_review.py -k public_runtime
python -m pytest -q backend/app/tests/test_family_pc2.py backend/app/tests/test_family_pc2_review.py
sha256sum data/curation/pc2-native-v1/cards.json
```

Disposable SQLite, real public catalogue and resolver. The household and clock are test inputs.
Two confirmed inactive adults, age 40 on the start date, A male 180 cm / 80 kg and B female 165 cm / 60 kg, 6–12 January 2027, no exclusions.
Same catalogue and effective full-day energy points 2617.87 and 1950.90 kcal in PC1 and PC2, all meals at home, 21 opportunities each. PC2 uses accepted custom shares .30/.40/.30.
The tests recompute shopping independently from preparations, check no preview writes, save and reopen the same permissions, buy, close and generate next week. No injected recipes or factors.

## Measurements

| Metric, complete 3/3 scope | PC1 on this catalogue | PC2 on this catalogue |
| --- | ---: | ---: |
| Weekly signed kcal, A / B | −3004.69 / +1664.10 | −946.09 / +266.70 |
| Sum of weekly absolute gaps | 4668.79 | 1212.79 |
| Sum of absolute day gaps, A / B | 3004.69 / 1664.10 | 946.09 / 543.90 |
| Planned kcal, A / B | 15320.40 / 15320.40 | 17379 / 13923 |
| Weekly protein, fat, carb distances, each | 0 / 0 / 0 | 0 / 0 / 0 |
| Day and nutrient pairs evaluated | 56/56 | 56/56 |
| Assigned components, A / B | 55 / 55 | 53 / 43 |
| Shopping rows | 133 | 142 |

Absolute weekly energy deviation fell 74.02% against the matched PC1 replay and 37.45% against the previous PC2 result of 1938.79 kcal. Both people improved on both weekly comparisons. Daily PC1 signed gaps for A were −428.47, −432.87, −427.87, −429.87, −424.87, −431.87, −428.87 and for B +238.50, +234.10, +239.10, +237.10, +242.10, +235.10, +238.10 kcal. B's January 9 absolute error increased on PC2 despite the better week.

The same PC2 fixture previously repeated one breakfast seven times and peppers fourteen times. It now chooses three breakfast mains, seven lunch/dinner mains, seven distinct ordered days and no consecutive-day primary repeat. A's carbohydrate label sum rose from 1755.81 to 2094.24 g against a lower reference bound of 2061.572625 g/week. All 42 daily macro distances are zero. UK label carbohydrate and USDA carbohydrate by difference remain different definitions. This is a result under existing PC1 accounting, not evidence of actual intake or treatment of deficiency. 74 whole preparations, 30,345 day tuples scored including 27,944 interval matches, 17,500,140 omitted. No event domain exceeded 512.

### Mixed 3/2, coverage only

A .30/.35/.25, B .40/.50. Planned 90% each, 21/14 recipe events. PC1 cannot express this attendance. PC2 planned 16167/11920 kcal, 49/35 components, 70 whole preparations, 95 shopping rows, 14 evaluated energy pairs, no full-day or weekly macro distance. The weekly gaps changed from −2808.581/−222.67 to −325.581/−370.67 kcal against earlier PC2. A improved, B worsened by 148 kcal. No comparative claim versus PC1. 24,633 tuples scored and 1,124,907 omitted. Six dinner mains and two solo lunch mains. The breakfast still repeats every day and six solo lunches are the same chicken.

### Practical limits

Automatic proposals still repeat components. On 3/3 the same smoothie occurs seven times, large potato eleven times, chowder and chicken salad six times each. The largest proposed meals exceed 1.2 kg. Practical acceptance, taste and preparation burden require household assessment. No invented mass ceiling, additional servings or claim of universal meal quality. Next data work should target whole one-serving lunches, alternative carbohydrate sides and substantial breakfasts with quantified purchases.

### Reading the tables

Numbers refer to source cards in ledger order below. An unmarked number gives one original serving to each member. A or B means one serving to that person only. The day tables use independently summed published component labels and the exact schedule shares.

### 3/3 assignments

| January | Breakfast | Lunch | Dinner | A kcal gap | B kcal gap | A carbs, g |
| --- | --- | --- | --- | ---: | ---: | ---: |
| 6 | 1 + 3 | 21 + 11A + 29 | 24 + 8A | -23.87 | -25.90 | 295.54 |
| 7 | 14 + 3 | 5 + 11 + 9 | 19 + 11 + 8A | -223.87 | +53.10 | 302.08 |
| 8 | 13 + 3 | 21 + 11A + 29 | 7 + 11 + 8A | -22.87 | -24.90 | 300.78 |
| 9 | 1 + 3 | 5 + 11 + 29 | 22 + 11A + 10 | -97.87 | +290.10 | 305.88 |
| 10 | 14 + 3 | 4 + 29 | 19 + 11 + 8A | -279.87 | -2.90 | 295.64 |
| 11 | 13 + 3 | 21 + 11A + 29 | 24 + 8A | -82.87 | -84.90 | 298.04 |
| 12 | 14 + 3 | 22 + 11 + 29 | 7 + 11 + 8A | -214.87 | +62.10 | 296.28 |

Sum of absolute daily errors A/B 946.09/543.90 kcal. Largest single planned meal per person by declared output 1227 g including all components.

### 3/2 assignments

| January | Breakfast | Lunch | Dinner | A kcal gap | B kcal gap | A carbs, g |
| --- | --- | --- | --- | ---: | ---: | ---: |
| 6 | 1 + 3 | 7A + 11A | 32 + 11 + 10 | +0.917 | -3.81 | 253.28 |
| 7 | 1 + 3 | 30A + 11A | 21 + 11 + 8 | -13.083 | -19.81 | 246.38 |
| 8 | 1 + 3 | 30A + 11A | 5 + 11 + 8 | -20.083 | -26.81 | 237.18 |
| 9 | 1 + 3 | 30A + 11A | 31 + 11 + 8 | -46.083 | -52.81 | 225.18 |
| 10 | 1 + 3 | 30A + 11A | 32 + 12 + 8 | -80.083 | -86.81 | 210.83 |
| 11 | 1 + 3 | 30A + 11A | 7 + 11 + 8 | -83.083 | -89.81 | 223.78 |
| 12 | 1 + 3 | 30A + 11A | 23 + 11 + 8 | -84.083 | -90.81 | 211.78 |

Sum of absolute daily errors A/B 327.415/370.67 kcal. Largest single planned meal per person by declared output 1252 g including all components.

### Assignment key

1. breakfast-eggs-avocado-and-black-beans
2. welsh-leek-rarebit
3. apple-and-muesli-smoothie
4. chicken-and-spinach-burritos
5. spiced-mince-and-lentil-stuffed-peppers
6. quinoa-stuffed-butternut-squash
7. open-sardine-sandwich-chilli
8. chicken-and-soya-bean-salad
9. mint-pea-and-creme-fraiche-soup
10. chickpea-and-tuna-salad
11. SR28-11674-299
12. SR28-11674-173
13. evesham-egg-muffins
14. bircher-muesli
15. microwave-mug-apple-and-cinnamon-fruity-porridge
16. fruity-french-toast
17. baked-oats
18. peach-and-raspberry-smoothie
19. vegetable-wrap
20. ham-leek-and-parmesan-frittata
21. salmon-red-onion-and-sweet-pepper-wraps
22. sweet-and-sour-pork
23. chinese-steamed-trout
24. thai-style-noodles-with-gingered-pork
25. beef-chop-suey
26. tomato-and-tuna-pasta
27. vietnamese-crunchy-peanut-salad
28. crisp-salmon-salad
29. corn-chowder-sweet-potato-croutons
30. pizza-topped-chicken
31. quick-chicken-korma
32. turkey-and-chickpea-curry


## Local authority and recovery

The [ledger](../../data/curation/pc2-native-v1/cards.json) SHA-256 is `42e864eb0fb311e442934ae4d51a4d315ed00a0fae4418b39a886f112531f29d`.
The first twelve rows retain their prior evidence and the old 86 whole-event decisions remain valid. Fresh candidates now use solver v3. Historical v1 and v2 tokens remain bound to their original versions. Unchanged assignments must retain the exact current receipt, including when a second, lower pin exists. Revocation still blocks use.

Of 894 active revisions, 397 have the four published or available macro values, positive output and known purchase quantities. Only 32 have the reviewed local amount/role evidence here. The other 862 remain outside this registry. Coverage is 7 breakfast mains, 2 drinks, 15 other mains, 2 sides, 2 soups and 4 salads. A one-serving preparation may be repeated separately for both. Two-serving batches always go to both, one portion each. No fractional or enlarged portion. Optional single-serving components may go to either person. The original source-basis, exclusion, allergy, restriction and historical holds still apply. Mixed attendance never creates lunch or purchases for B.

These meal combinations are local culinary decisions. Source publishers supply the individual recipes only. The [pinned registry](../../backend/app/services/family_amount_offers.py) records the exact alternatives. No inferred role from nutrient completeness.

| Meal / recipients | Class and decision count | Combination rule |
| --- | --- | --- |
| Breakfast / 2 | SAVOURY_FRUIT 15, GRAIN_FRUIT 20 | Three savoury and four cereal or toast options with optional whole fruit smoothie |
| Lunch / 1 | INDIVIDUAL_LUNCH 12 | Sardine sandwich, vegetable wrap, frittata or tomato chicken with optional whole potato |
| Lunch / 2 | SAVOURY_LUNCH 168 | Those four plus peppers, salmon wrap, sweet-and-sour pork or trout. Optional potato and optional pea soup or chowder |
| Lunch / 2 | RICE_WRAP 3, GRAIN_LUNCH 12 | Burritos, quinoa squash, two noodle dishes or pasta with optional soup, no extra potato |
| Dinner / 2 | PEPPERS 35, SAVOURY_DINNER 245, CURRY 70 | The same eight ordinary mains or either curry, optional whole potato and optional chicken/soya or chickpea/tuna salad |
| Dinner / 2 | SUBSTANTIAL_SALAD 16 | Eight ordinary mains with either noodle/peanut or salmon/potato salad, no separate potato |
| Dinner / 2 | FILLED_MAINS 25 | The five mains with an included starch side and optional chicken/soya or chickpea/tuna salad |

Omission of a separate potato with the two substantial salads is a scope choice for automatic combinations. The existing hard no-second-garnish check still applies to every integrated main, including manual edits.
The two curries are dinner-only in this automatic scope. No ready-meal or assumed leftover inventory. When an actual recipient has exclusions these source cards remain unavailable pending verified nested composition.

## Deterministic search

`local-dated-finite-v3` operates inside the existing dated selection. First enforce all owner, recipient, form, role, scale, recipe, eligibility and purchase checks. Rank whole offers by knownness, normalized event loss and stable component identity. The previous 512-per-event bound remains. Manual, other household sizes, unsupported day shapes, unknown nutrients, unavailable or point macro objectives on full days and previous out-of-range complete prefixes retain the general soft local passes.

For two scored adults with two or three home events, all values known, use the following bounded joint comparison.

1. For comparable days index the last event by member and interval using closed bounds. Intersect the matching positions for each prefix (at most 8192 prefixes). Take up to 4096 in-range rows and also the first seven whole alternatives per event crossed without any macro filter. Exhaust all small domains up to 4096. If prefixes exceed budget revert to general passes. Outside-range choices remain eligible and use the original soft interval losses. For partial days without macro scoring retain the widest event and reduce the other widths largest-first until the product fits 4096. No wall clock, random or database iteration tie-break.
2. Use Decimal per-component normalized energy losses for each accepted event, the actual planned day and the cumulative target. For each person let S be day plus cumulative loss, including existing comparable macro losses where applicable. E is the sum of that person's event losses, n the number of their planned events. For each person reserve F = minimum S plus minimum E over the examined tuples. Keep candidates with sum over people of max(F, S + E/n) at most the best observed sum of (S + E). This relative guard always includes the additive optimum. It blocks large avoidable losses purely for novelty. This is a relative aggregate guard, not a guarantee of individual improvement. No fixed nutritional cutoff, calorie scaling or share adjustment.
3. On comparable full days retain the non-dominated pairs of individual S + E/n losses, preferring all-in-range rows when represented on that frontier. For partial days with no macro comparisons preserve S and E separately per person (four non-dominance coordinates). Exact ties survive. After that minimize same-day primary duplicates, primary repeats from yesterday, prior uses of the ordered primary tuple, individual primary reuse on comparable days, then summed losses (S alone for partial days). Break remaining ties in event order by fewer prior component title uses, more preferences, fewer components and canonical IDs and sizes.
4. The trace separates event and joint evaluations, tracks interval matches, omitted tuples, limited days and frontier widths. This is a bounded search with no global optimality claim. The tests include an exhaustive small frontier and closed-interval oracle, reversed offer order, a 0.1 g protein trade-off and a 1 vs 900 kcal counterexample, and an unavoidable error for A that must not subsidize an avoidable error for B.

## Source audit

For the initial 12 cards, cited editions, USDA carbohydrate definition, preparation units, rights and recovery procedure see the [original evidence](pc2-native-week-evidence.md). The checked-in facts are the recoverable input, not a copy of the publisher pages. For each new ref inspect [Diabetes UK](https://www.diabetes.org.uk/) using the paths below or the recipe finder. Check servings, finished panel, ingredients, method and serving exclusions. The local Russian kitchen notes are independently written. No photographs, external HTML or copied instructions are bundled. Mutable pages require new review before repinning. Personal local use only. No commercial or redistribution licence is asserted.

## Breakfast and drink facts, Diabetes UK, checked 2026-12-29

Retrieve each public primary card from the recipe finder under `/guide-to-diabetes/recipes/{ref}`. Numbers are per declared finished serving, in kcal and g. Household partitions below use complete unchanged batches. The two-serving drink is available to two recipients together only. No clinical advice or publication licence is inferred.

| ref | serves | g each | kcal | protein | fat | carbs | decision and relevant procedure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| bircher-muesli | 1 | 330 | 286 | 9.1 | 9.3 | 39.3 | One bowl, same-day 45 minute soak with 50 ml milk and 50 ml water. Optional sweetener omitted. |
| microwave-mug-apple-and-cinnamon-fruity-porridge | 1 | 263 | 212 | 5.6 | 3.8 | 36.2 | Whole mug, 100 ml water from method step 2. Count the finishing pinch separately. Optional sweetener omitted. |
| fruity-french-toast | 2 | 237 | 245 | 13.0 | 8.4 | 26.9 | Two 40 g slices halved diagonally. Each receives two triangles and half the apple and berries. |
| baked-oats | 1 | 135 | 235 | 12.0 | 7.6 | 28.0 | Whole small dish, no optional serving toppings. The recipe note explicitly excludes dairy and berry toppings from the panel. |
| peach-and-raspberry-smoothie | 2 | 288 | 133 | 7.4 | 2.2 | 19.7 | Buy one 213 g can, drain and use all fruit. No drained mass invented. Select the fresh raspberry option and split the blend equally. |

Withheld alternatives include banana pancakes with unquantified spray, mini bagels with unspecified chives, overnight-only pots and very-berry porridge with an unexplained 256 g yield despite 250 ml water, 100 ml milk, 50 g oats, nuts and fruit. No inference from carbohydrate demand.

The card `evesham-egg-muffins` serves two at 275 g, 316 kcal, 25.3/10.6/26.6 g per person. One whole muffin and egg each with equal ham and asparagus.

## Additional mains · 2026-12-29 · Diabetes UK

Each source was opened and checked for Serves, Nutrition information per finished serving, Ingredients and Method. All 48 count, mass and kcal/protein/fat/carbohydrate fields match. Use the existing personal local terms and source attribution. Ingredient measurements are factual observations, methods are independently written Russian summaries. Recipes with two servings are one preparation divided equally, with no fractional rescaling. Those with one serving are independently prepared for each recipient. These are local choices, not clinical advice.

Except for two paths below, resolve the ref under the Diabetes UK site at /guide-to-diabetes/recipes/{ref}. The source web paths can change. No original pages, prose or photographs are bundled.

| Ref | Servings | g each | kcal each | Protein / fat / carbohydrate g | Operational basis |
|---|---:|---:|---:|---|---|
| vegetable-wrap | 1 | 266 | 291 | 8.7 / 8.7 / 39.2 | /living-with-diabetes/recipes/vegetable-wrap. One intact wrap, one small handful of alfalfa and one handful of lettuce as named measures. Lunch. |
| ham-leek-and-parmesan-frittata | 1 | 270 | 292 | 25.5 / 18.6 / 4.1 | One whole frittata, one small leek by count. Suggested serving chives and salad outside panel. Lunch or warm main. |
| salmon-red-onion-and-sweet-pepper-wraps | 2 | 363 | 396 | 32.7 / 10.8 / 39.0 | One 200 g can before draining. Retain the specified soft canned bones, discard skin. One named grind of pepper, no imputed grams. Each person gets one filled tortilla, both halves. Lunch. |
| sweet-and-sour-pork | 2 | 354 | 234 | 21.9 / 5.1 / 21.8 | Measured optional garlic and ginger included, 110 g tin before draining. Divide sauce and stir fry equally. No starch side in panel. |
| chinese-steamed-trout | 2 | 264 | 325 | 40.3 / 16.1 / 4.4 | Four fillets bought by count, two per person with equal dressing. Steamer water is a process utility. Suggested noodles, rice or vegetables outside panel. |
| thai-style-noodles-with-gingered-pork | 2 | 418 | 545 | 25.3 / 13.4 / 76.9 | /living-with-diabetes/eating/recipes/thai-style-noodles-with-gingered-pork. 150 g dry noodles cooked per pack and drained. Generic frying oil in source, one level tsp, no invented cultivar. Equal halves, built-in starch. |
| beef-chop-suey | 2 | 555 | 545 | 38.7 / 12.7 / 60.9 | Step 3 specifies 2–3 tbsp of retained process water, select the explicit 2 tbsp endpoint. Separate noodle cooking water drains away. Dry noodles, two equal bowls, built-in starch. |
| tomato-and-tuna-pasta | 2 | 420 | 455 | 35.3 / 5.6 / 60.1 | Choose the stated spaghetti option and include measured chilli flakes. No suggested Parmesan, basil or side salad. Dry pasta drained after cooking, one 185 g tin before draining. Equal halves, built-in starch. |

No manually invented food weights or energy coefficients. Further holds include prawn-dill-open-sandwich (unmeasured pepper in filling), spicy-bean-quesadillas (unidentified half-can size), tandoori-chicken-chapatti (leftover cooked chicken) and speedy-salmon-pasta (raw-fish marinade reuse). Keep existing exclusion and allergy holds.

[Diabetes UK with Slimming World, Pizza-topped chicken](https://www.diabetes.org.uk/guide-to-diabetes/recipes/pizza-topped-chicken), reviewed on 2026-12-29 for local personal use. Serves one, entire breast with its toppings, 398 g, 328 kcal, P/F/C 46.0 / 8.9 / 12.0 g. The panel expressly excludes serving suggestions. No suggested potato wedges or side salad counted. Method steps 1 and 4 each specify a couple of spray pumps. Count 2 + 2 = 4 actuations, no conversion to mass or bottles. One fresh cherry tomato is separate from the two vine tomatoes. Check source rights before distribution.

[Diabetes UK, Quick chicken korma](https://www.diabetes.org.uk/guide-to-diabetes/recipes/quick-chicken-korma), checked on 2026-12-29. Two 334 g servings, each 363 kcal and 44.4/12.0/17.8 g P/F/C. One medium breast per person, cooked with the sauce and divided evenly, including the measured teaspoon of almond flakes between both. No basmati rice in this record. Rice is listed only for serving and the nutrition panel excludes serving suggestions. This main allows a separately accounted side.

[Diabetes UK, Turkey and chickpea curry](https://www.diabetes.org.uk/guide-to-diabetes/recipes/turkey-and-chickpea-curry), checked on 2026-12-29. Two 495 g servings, each 447 kcal and 42.7/15.1/30.1 g P/F/C. Halve the cooked mixture evenly across the two diners. Buy 300 ml prepared liquid chicken stock and 200 g already cooked turkey separately. No inferred raw purchase, stock preparation, prior meal or assumed leftovers. Buy one 400 g can of chickpeas before draining and rinsing. Frying oil measured at 1 tsp, type unspecified. The panel excludes serving suggestions. Our local interpretation leaves out both steamed rice and the coriander garnish, used only in the final serving step after the curry is finished. No amount has been imputed for either.

The following recipes remain outside this class.

- sesame-crusted-salmon-and-green-bean-salad includes a salad, incompatible with a second salad.
- tuna-balls-tomato-sauce remains on hold. Published 2 × 380 g appear difficult to reconcile with the ingredients, including just 455 g in listed gram measures before egg, zest and seasoning. No retained water or extrapolated output.

## Additional soup and salads

Diabetes UK /guide-to-diabetes/recipes/{ref}, same local scope as previous edition. Panels record each stated portion excluding serving suggestions. Facts checked against each live primary page, 29 December 2026.

- vietnamese-crunchy-peanut-salad. 2 × 294 g. 459 kcal, 18.0/13.6/62.2 g P/F/C per box. Both quantified optional ingredients included, 1/4 small red chilli per batch and 1 tsp reduced-salt soy sauce per box. Source instructs cooking dry egg noodles by pack and draining twice. No stock or retained water entered as an ingredient. Use as a substantial salad, avoid stacking with another starch side.
- crisp-salmon-salad. 2 × 338 g. 343 kcal, 24.3/16.1/23.0 g P/F/C per plate. Two skinless fillets at about 100 g each. No additional oil. Cooking water for potatoes discarded. Avoid stacking with another potato or starch side.
- Held tabbouleh and white-bean salad for unmeasured seasoning. The tuna rice salad from Balance Summer 2025 is four portions. No borrowing or rescaling of its values.
- corn-chowder-sweet-potato-croutons. 2 × 510 g. 313 kcal, 12.0/6.2/47.5 g P/F/C per bowl. Recipe specifies two separate teaspoons of oil. First for oven roasting, no variety stated. Second explicitly olive oil in the pan. Stock cube and water are separate. A single named generous grind of black pepper for both bowls is a source measure, not converted to grams. Divide the declared garnish once, without doubling it in the final repeated instruction.
