# School2022 V2 — actual first candidate publication packet

Status: OPERATOR_SOURCE_REVIEW, NOT ADMITTED. Accepted implementation gate
[#382](https://github.com/Mitronomik/family-food-os/pull/382) is on main
`c54517568f6ed668fb2face51c1d676ef40d198d`. [Owner decision](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521).

The exact private PDF was restored (SHA-256 `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`, 4102547 bytes).
Pages 71–72 and 76 rendered and checked; two unique source output pairs
and eight input rows inspected. This packet proposes two **inactive root**
versions, not adult portions or new Planner roles.

| Card | Declared output | Printed energy | Printed additional positive fields |
| --- | ---: | ---: | ---: |
| 54-6г | 150 g | 203.5 kcal | 11 |
| 54-11г | 150 g | 139.4 kcal | 11 |

[Candidate manifest](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11.json)
retains row digests, exact unit/lexeme/column, 42 UNKNOWN codes per recipe,
proposed existing FoodIngredient reuse, gross/net evidence, process resources
and factual Russian steps. No personal data, original PDF, protected expression
or private locator committed. The source's printed energy and mineral sums
are declared values, not a measured home yield. Independent Data reviewer must
confirm the exact variant, existing ingredient identity/form, energy basis,
rights and manifest seed before the separate trusted policy pin is enabled.
No automatic activation: school reference mass is not adult serving authority.
The rice water is an input, not a cooked mass; the potato cooking water is
unquantified and drained, kept as a process instruction, not invented mass.
Gross/net conversion and purchase applicability need accepted Shopping evidence.

The remaining 169-card / 84-priority queue is unchanged except these two
actual review candidates; neither is a terminal result. Of the original six
all-row search leads, the 1000 g milk soup still lacks serving basis, sauce
54-1соус has zero/mismatched salt, sauces 54-4соус and 54-5соус lack component
serving/role authority. Do not treat 100 g sauce output as an individual
serving. All other retained cards and branches continue by the existing queue;
other source families are independent. This is not a reduction of #380 scope.

The production allowlist must remain empty for this revision until independent
review accepts the exact manifest. Test-only injection is allowed only on
ephemeral non-personal SQLite and must not be a public or runtime override.

## Runtime candidate delivery

The separate manifest boundary is implemented in
[School2022 V2](../../backend/app/services/school2022_corpus_prepared.py).
The [operator](../../backend/app/seed/school2022_corpus_prepared.py)
uses the existing writer in one UoW per unit, with separate root/successor
guards, inactive root commit protection, exact replay and guarded activation.
The concrete candidate manifest remains **not approved** in production;
the active/historical pin sets are empty until independent review accepts
exact bytes. There is no runtime override. The CLI
`python -m scripts.publish_school2022_corpus_prepared --database <copy.sqlite>`
refuses completion when no approved entries exist.

The [tests](../../backend/app/tests/test_school2022_corpus_prepared.py)
inject test-only pins and use a disposable DC4 catalogue to exercise the
two real candidate roots, cold read, replay, rejection and an isolated
successor fixture. No test receipt is production authority. Current role
and individual portion/Shopping applicability are not admitted; activation
is separately held. Required full backend/launcher and independent reviews
remain pending, plus all remaining source groups. This is a bounded runtime
candidate for #380, not final acceptance.
