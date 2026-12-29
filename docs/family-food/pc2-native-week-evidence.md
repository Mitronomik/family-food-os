# PC2-A · local source amounts and two automatic weeks · 29 December 2026

This supersedes the zero-offer finding in the [previous audit](pc2-public-runtime-qualification-2026-12-29.md) for the new edition only.
Parent of the change in [#430](https://github.com/Mitronomik/family-food-os/pull/430) is `12a4bf6f8e84389c5cdf31194ea7a8e16167c601`.
Authority is [#429 §3](pc2-joint-planner-contract.md) local household quantity proposals for confirmed adult maintenance, age 19+.
The household confirms the quantities at Save. No clinical or physical suitability claim, strict publication, new nutrition method, migration, PC3 admission or release decision.

## Recovery and evidence

The checked-in [normalized input](../../data/curation/pc2-native-v1/cards.json) has SHA-256
`0cde1f3261a4ba783ec83ecac358f7de8968897a819349f2cb5dc43a319b4cfa`.
This file ships in the offline family package. No source download at startup.
Use each ref below to reproduce the inspection of public facts on 2026-12-29.
For [Diabetes UK](https://www.diabetes.org.uk/) use the site recipe finder or the path
`/guide-to-diabetes/recipes/{ref}`. Inspect Serves, Nutrition information per stated
finished serving excluding serving suggestions, Ingredients and Method together.
The ledger contains selected numerical facts, ingredient units and independently authored Russian kitchen notes.
No original web pages, photographs or recipe prose are bundled. These are mutable pages.
The digest pins our edition, not the live external HTML. Website terms are at
`/about_us/legal-information/terms-of-use-of-our-website`. No open or commercial licence
is asserted. Restrict use to local personal planning. Recheck rights before reuse in
a distributed product or a commercial catalogue. Attribution does not confer redistribution rights.

| Diabetes UK ref | Original servings | g each | kcal each | How the household divides the preparation |
| --- | ---: | ---: | ---: | --- |
| breakfast-eggs-avocado-and-black-beans | 2 | 322 | 375 | One egg in one avocado half each, equal accompaniment |
| welsh-leek-rarebit | 2 | 164 | 235 | Two whole toasts with evenly distributed topping |
| apple-and-muesli-smoothie | 1 | 345 | 296 | One blend, apple flesh measured separately from piece count |
| chicken-and-spinach-burritos | 2 | 360 | 483 | One filled wrap each, rice included, no suggested salad in the panel |
| spiced-mince-and-lentil-stuffed-peppers | 2 | 418 | 389 | Two peppers, half of each colour per person, filling divided equally |
| quinoa-stuffed-butternut-squash | 2 | 414 | 331 | One stuffed half each, no additional starch side |
| open-sardine-sandwich-chilli | 1 | 190 | 326 | Both small slices constitute one serving |
| chicken-and-soya-bean-salad | 1 | 452 | 390 | Entire salad per recipient |
| mint-pea-and-creme-fraiche-soup | 2 | 499 | 184 | Two equal bowls. Discard initial cooking water, count 200 ml retained water. No extra finishing cream or pepper |
| chickpea-and-tuna-salad | 2 | 458 | 355 | Equal boxes. Buy cans, use the indicated drained contents |

The partition in this table is the local whole-batch interpretation of stated yields and process.
For peppers the intermediate instruction names only red pepper when reserving shells.
The ingredients specify both colours halved and deseeded and the filling step uses the halves.
Both shells are retained. The source does not establish a different yield per colour.
A named spoonful with a heap, handful, clove, pinch, can or slice stays a count of that named measure.
Level tsp and tbsp use 5 and 15 ml respectively. No mass conversion for these units.
Recipe-line stock remains isolated under the existing source-basis rules. Shopping shows
recipe requirements and rounds piece purchases, without claiming supermarket pack availability.

For the other two refs use [USDA SR28, NDB 11674, p. 1436 and following](https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg11.pdf#page=1436).
Measures 2 and 3 give one large (299 g, 279 kcal) or medium (173 g, 161 kcal)
potato baked with skin, no salt. Buy one raw tuber of the selected size per recipient.
The cooked mass is a source reference, not a measured yield or raw purchase weight.
[Illinois Extension, p. 47](https://extension.illinois.edu/sites/default/files/4hcooking101-pressquality-book.pdf#page=47)
and [Iowa State Extension](https://spendsmart.extension.iastate.edu/recipe/best-baked-potatoes/)
support the whole-unit preparation. No toppings included. Carbohydrate by difference
and UK reported carbohydrate retain their distinct provenance. The existing local sum
of label values is descriptive, not a harmonized scientific endpoint.

## Class decisions and limits

Six reviewed local combinations expand to 86 whole-event decisions before dates and exclusions.
The combinations are household culinary choices, not prescriptions by the sources.
A mask assigns one source serving to every selected eater. A two-person preparation
requires both recipients. A one-person preparation for both is made twice separately.
An optional dish may be omitted. No recipient receives a fraction or double portion.
Original composition, output, purchase units, panels, method and partition are pinned by
[revision and snapshot digests](../../backend/app/services/family_amount_offers.py).
Changing one invalidates affected offers. Never repin automatically or substitute an equivalent
permission for a revoked saved one. Manual edits also require whole preparations.

| Local scope | Cooking recipients | Primary and compatible additions | Alternatives |
| --- | ---: | --- | ---: |
| SAVOURY_FRUIT | 2 | Egg halves or cheese toast with optional apple drink | 8 |
| INDIVIDUAL_LUNCH | 1 | Sardine open sandwiches with optional whole potato | 3 |
| SAVOURY_LUNCH | 2 | Sandwiches or stuffed peppers with optional potato and pea soup | 28 |
| RICE_WRAP | 2 | Burrito with optional pea soup, no second garnish | 2 |
| PEPPERS | 2 | Peppers with optional potato and optional salad | 35 |
| FILLED_MAINS | 2 | Rice wrap or quinoa squash and optional salad, no second garnish | 10 |

The [862 prior revisions](pc2-public-runtime-qualification-2026-12-29.md) remain outside this
automatic class. Of 874 active public cards, 377 have numerical coverage and 12 have reviewed
local records (2 breakfast, 1 drink, 4 main, 2 side, 1 soup, 2 salad).
Couscous without a water measure, soups with unquantified seasoning, ambiguous drained forms
and preparations requiring advance stock were not added. The new edition has no verified
nested exclusion mapping. If an actual recipient has exclusions, withhold this edition for
that component. Allergy, canonical restriction and historical revision gates continue to apply.
Unsupported parties and missing roles can still require explicit manual planning.

## Reproduction

Run from the root of a clean checkout with backend test dependencies installed.

    AI_ENABLED=false PYTHONPATH=backend:. python -m pytest -qs backend/app/tests/test_family_pc2_review.py -k 'public_runtime or native_amounts or saved_permission or manual_native'
    python scripts/package_family_week.py /tmp/PC2Family
    (cd /tmp/PC2Family && AI_ENABLED=false PYTHONPATH=backend:. python scripts/family_week_browser.py)

The browser step requires Playwright Chromium. The local API run used public runtime
artifact 18160185402 (SHA-256 `cde355e06e6a44bb6105eb0bb8093b018f804a1a4abb590bd8090126f7f40c08`),
repository tests and the implementation diff. No private sources. Both scenarios use real
FastAPI, disposable SQLite, synthetic adult profiles and clock, no injected permissions.
Preview leaves all tables unchanged. Both tests verify each ingredient demand from
the number of native preparations, Save, reopening the exact permissions, Buy, zero
unfilled shopping, Close and next-week Preview. These runs do not establish actual consumption.

## Observations

Start 2027-01-06. Same confirmed inactive reference profiles (180 cm, 80 kg and 165 cm, 60 kg,
born 1987-01-04), 2617.87 and 1950.90 kcal per day. Full home shares .30/.40/.30.
An additional run on the prior 862 cards reproduced the historical PC1 signed weekly
−3001.59 / +1667.20. Both sides of the comparison below instead use **all 874**.

| Profile | PC1 signed kcal by day | PC2 signed kcal by day | PC1 signed / absolute week | PC2 signed / absolute week |
| --- | --- | --- | --- | --- |
| A | −428.47, −429.87, −431.87, −429.87, −430.87, −428.87, −426.57 | −154.87 × 7 | −3006.39 / 3006.39 | −1084.09 / 1084.09 |
| B | +238.50, +237.10, +235.10, +237.10, +236.10, +238.10, +240.40 | +122.10 × 7 | +1662.40 / 1662.40 | +854.70 / 854.70 |

No sign reversal in either series, so absolute daily gaps are the magnitudes shown.
Aggregate absolute weekly energy error fell from 4668.79 to 1938.79 kcal (58.47%).
Both evaluate 56/56 day-nutrient pairs, 21 shared events and 56 components.
PC1 assigns 56/56 components to A/B and 15318.70 kcal to each, with 104 shopping rows.
PC2 assigns 56/49 components and 17241/14511 kcal, with 77 whole preparations and 45 shopping rows.
Breakfast, lunch and dinner have 8/30/45 options each day (581 dated offers).
The solver chooses egg halves and smoothies, peppers with large potatoes and pea soup,
then peppers with medium potatoes and an additional chicken salad only for A.
No dish-level input or edits were needed. The solver uses the existing finite local passes,
with zero truncated events. These counts do not measure preparation time or savings.

**Trade-offs.** The same menu repeats every day, including 14 pepper mains.
Weekly PC1 macro distances are zero. PC2 A falls below the carbohydrate range by
43.680375 g/day (305.762625 g/week). All other PC2 weekly interval distances are zero.
This demonstrates energy improvement on one full fixture, not general nutritional
superiority, realistic variety, physical feasibility or readiness for family deployment.

**Mixed schedule.** A has breakfast/lunch/dinner .30/.35/.25. B has breakfast/dinner .40/.50.
The unassigned 10% remains outside scope. 21 household events cover 21/14 attendances,
8/3/45 alternatives per day (392 dated offers). All seven lunches assign B zero.
PC2 assigns 42/35 components (49 distinct event components, 62 whole preparations, 50 shopping rows).
Planned intake is 13684/12068 kcal. Day 1 deviations are −336.083/−61.81,
days 2–7 each −412.083/−26.81. Signed weekly gaps are −2808.581/−222.67 kcal.
Only 14 energy pairs are evaluated. Full-day macro distances are intentionally unavailable.
PC1 would assign 21/21, so there is no comparable PC1 quality denominator here.

Review exact-head Family week logs for packaged mobile and desktop runs and observed timings.
The local environment lacks a runnable Chromium binary. Next review the source-form decisions,
portion practicality and variety independently before any wider rollout.
