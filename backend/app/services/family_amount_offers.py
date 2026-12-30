"""Server-owned, finite operational amount decisions for local PC2.

This is deliberately not a physical portion policy or catalogue publisher.
Numeric completeness and native child/large-batch declarations do not admit a
quantity. Only explicitly reviewed rules can produce an operational offer.
"""

import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal as D
from functools import lru_cache
from itertools import product
from math import prod

from app.services.family_catalogue import digest, dump
from app.services.family_joint_selection import AUTOMATIC_STRUCTURES as STRUCTURES
from app.services.family_joint_selection import (
    MISSING_OFFERS,
    JointMealOffer,
    JointOfferSet,
    OfferEvidenceEncoder,
    OfferRejection,
    QuantityOffer,
)
from app.services.family_week import eligible, whole_preparations

POLICY = "LOCAL_SOURCE_AMOUNT_OFFERS_V1"


@dataclass(frozen=True)
class ComponentDecision:
    card_id: str
    source: str
    ref: str
    card_pin: str
    # Published output per serving, independently of ingredient batch size.
    output_g: D
    factors: tuple[D, ...]
    member_grams: tuple[D, ...]
    batch_factor: D
    batch_output_g: D
    source_evidence: str
    scale_evidence: str


@dataclass(frozen=True)
class MealDecision:
    role: str
    components: tuple[ComponentDecision, ...]
    compatibility_evidence: str
    # Exact approved local operational decision, never a request parameter.
    decision_ref: str
    context: str = "ADULT_MAINTENANCE_CONTEXT_V1"


@dataclass(frozen=True)
class MealDecisionClass:
    """One reviewed compatibility scope, applied to all its pinned alternatives.

    Each slot contains explicitly evidenced quantities; None means the class
    specifically permits omission of that slot. No implicit scale, substitution,
    or compatibility is inferred from card metadata. All cross-slot combinations
    must be authorized by the class evidence, not by independent component approval.
    """
    role: str
    slots: tuple[tuple[ComponentDecision | None, ...], ...]
    compatibility_evidence: str
    decision_ref: str
    context: str = "ADULT_MAINTENANCE_CONTEXT_V1"


# Both inputs are repository-owned reviewed authority. The class path removes
# the need to enumerate each compatible combination in a separate code change.
# Neither an empty class registry nor numeric coverage grants new authority.
APPROVED_LOCAL_DECISIONS: tuple[MealDecision, ...] = ()
# Source revision, complete installed card digest, original party size, grams per serving.
# An edited source must be reviewed again. Never derive these pins from the live database.
NATIVE_PINS = {
    'breakfast-eggs-avocado-and-black-beans': ('070d37dc5941ee43313c40f8e0a72af52bc10b49c697e3e9678bca399e3c3e74', 'a5a45e37fe2e0b8f77d032ffba5a49e26bef8f3fd26102e83341906c9b194882', 2, 322),
    'welsh-leek-rarebit': ('a0d60b8e760448915468a5e69cdfc225b932297ea9d96b0d3239bf6116f96ce6', '629fec44219768d7373c91f1d7bf32236ede45d820fcd2e5950af5cf474a8fa3', 2, 164),
    'apple-and-muesli-smoothie': ('72fb1cba2933fc609673593c9ac6e581bf26333b5cb1f1b8d72bdeb015d06c53', 'bd95c6b2c2a21c027607f581b67eec7eae5752b3eeea5622214c7f7d6e589c0c', 1, 345),
    'chicken-and-spinach-burritos': ('e375aecd99bb17129c1c7dd751113a582be374b2c87c51787ad318dd807a49ae', 'a9b81559dfa1c6d2d8c46c9cad89e326ac4c1bfaa025c488d9428d7594801056', 2, 360),
    'spiced-mince-and-lentil-stuffed-peppers': ('9c9de86caa7078698aea9af5ede2d7de1ba2cab13ced8c0656325ffb262771e9', '5962bd00d9532f9843b8a4c428408ddb8122272a7f4a89fae833ca80c9ee3200', 2, 418),
    'quinoa-stuffed-butternut-squash': ('6b08b7bbb81ce8643d935b874032bab5cd737e4bfe97186cfe4172a723f57bfa', '3f103cbf160aa86a6b6bdad1fa8eb303db9eabe970560152205cb7446e7fffcf', 2, 414),
    'open-sardine-sandwich-chilli': ('ebf5d9927ee2ab80a52e756019a41bda9c727049db7575ece989f52875811061', '1504765ccb7ef04cbb74d046a66c6e8626acb33621479da5354ea75c4f3a07c9', 1, 190),
    'chicken-and-soya-bean-salad': ('df1ca93cf6b1e1749c632427a5fc26504f45b70c11d880003b72d54923cbfdac', 'baf44bbdce8b11b5f2a10493d379706b5143273193e6da6e67488ea8ed23af6b', 1, 452),
    'mint-pea-and-creme-fraiche-soup': ('bdec1d283eb06bec5d3985341d13ad12f7f4848bb7c76a1fd6315070bb0e118b', 'a8bf57d114a90f8c513397e3e3541bd5991dcd2271d7542408e7be7b10250150', 2, 499),
    'chickpea-and-tuna-salad': ('0e51d17d547874e9a02fcb17ce83a000c0ba3d9dde7c7f1c0ee0e2bef4243c9c', 'cd29c9368dd016e5d884e35aa7bce5aa414733435504ea3d039fdf0c8cc3c68f', 2, 458),
    'SR28-11674-299': ('0348558bdf786c5aee603061c22e89d229eb9ba3fa0bef94ff7256764ac1b139', 'bfe8b448fe892fbeb28ea7ddd0a239967f5e262a0ebb3b251ace4127721ab87f', 1, 299),
    'SR28-11674-173': ('11c3352fe1c9d850a056e60e229999d5a401ed11507e25554accf64dc79a4e03', '97086647599be553fc261c94d1a044e42deb976b22eca3cdb4d6211b369c0b44', 1, 173),
    'evesham-egg-muffins': ('c710426077a4eff00d305b960c7a177e78270954c21ac3954d2f078aa07a3b80', '0088230eb8560af928940ed7610f0e95b2b5f794d24fe718bd9ac0e82fcce8e6', 2, 275),
    'bircher-muesli': ('2ce01f4dddcf221ce262144a32f887a21bd5b6d3d494343c743295efbb56ea2a', 'afc0151e18e819e93d21a0c9296bbb481a6692e60fce17187dcf1bbdfa49c228', 1, 330),
    'microwave-mug-apple-and-cinnamon-fruity-porridge': ('3a9caf5c3cee6ba9b50e3d9280bea344876dee679b2c3c6b74cfa91e111ef9d1', 'c771602ceb8debd83b67010058fdb0ea89d7e9b46c7d58d7f4c806a35ce5c055', 1, 263),
    'fruity-french-toast': ('212b301a9e46e73b42083b0bb8d9ddc8d6712a1ace6aa28a0eab9b0a11222207', '808c245092b7dee576b0c92d7d338933b34f4b81656524cb8a329cc0a67c59c5', 2, 237),
    'baked-oats': ('5cb41727c3d94e82d18df944129b6d21ac0e1831de8eb9cbe191342c34699f1f', '3e22008cc4c491796cdfabac020dc3e6c094b9b887a427ee52d75f1e9fac10d5', 1, 135),
    'peach-and-raspberry-smoothie': ('3515db977906d2197008c06256cb810e803786c7964cc3b0181be0e2d09f291d', '4e11908d99d0b6b37685def7742cd196034c9c3aa9150f8ac4385a83fc7b191b', 2, 288),
    'vegetable-wrap': ('355a5351a992da88d5b99ad8385aae97c96f5fdacf90c8dfc967cbad72dbe590', 'b1ba597920b91552435e0594fe00b740de23539a961513b5241726c6ede4a918', 1, 266),
    'ham-leek-and-parmesan-frittata': ('b609f10a35b17d15432ac3c0d71ee1f130ee26b6859c79b6f89a0c10b85dcc7f', 'ea8f93bda83f80b1d84ddedf9c66099fcecd17d2e11d30e53b7d6e0e34bb89e8', 1, 270),
    'salmon-red-onion-and-sweet-pepper-wraps': ('cf93b5287d9f62231c7fc840e71909ae3de6ca85dd134a6340da6a18a007f53c', '092bacd9fb62606a20e8f2035825e0335a438280e35b3bed94c8ea0f3794d1d2', 2, 363),
    'sweet-and-sour-pork': ('7c14ab98d819b7dfe989c34425c542279cc61afc47e930a3320453ab780add14', 'ef78e2c10f880209e37ece433ddef858a499046e374434282c41c012eacd498a', 2, 354),
    'chinese-steamed-trout': ('5f0ef83228908cb58a11f97cdedd75794cafa8fa3ca1f11941e7fdc2fc0612ec', '3e775458b02516d2d63d6fca5b2259ae398528c4508b5c6a6d3f85849f613fbc', 2, 264),
    'thai-style-noodles-with-gingered-pork': ('07c78629bd460c9d06c9551f31fd7fe15d54f5e2d99a1fddb61ebd375befc237', '9cffdb3197200a6ff218ffc550db7ca2ff09b51f7f1c5998f833e154f5a51c20', 2, 418),
    'beef-chop-suey': ('cd1ba50b224543c2e7210bd23b434ef97b4d2ec2653a5981fbef7eb7fdb515a0', '32416167fc4142f0d9601dde92bfac1a780ff3e50ef0117b21e7a2d0465fe20d', 2, 555),
    'tomato-and-tuna-pasta': ('b882570294d1dd610f2cd2468afed8e7fa770d5450a1ea6befc7de38b0258529', '9390340141372f0a979afa9f27093aa0dd2e2122a9d72968742fccd4d312c859', 2, 420),
    'vietnamese-crunchy-peanut-salad': ('0a0f9d531bd80f0a2817e9b2e3d8c66040912825835710f5144818b83318938b', '3529584860ff037273b4cc393cc7ac10e287f1f6cbd3a50f9f10f3b23e9e1066', 2, 294),
    'crisp-salmon-salad': ('51bd2f2d8b32197a01a033e17e72e8e670a3427240a6483a9186cb2ce04cf597', '60dfad81c0c7f055de9b5015aeb6529a85a51c312fa0beba27e955d5ccd409e0', 2, 338),
    'corn-chowder-sweet-potato-croutons': ('ffa7cefb12ac89164e09a2e35c6274aa5b10f9facacc76cc06bc105a986ba28c', '80e28daa92098ff57c63ef932557c8c8837c7df43ff36413f580e6ef9de4dbcf', 2, 510),
    'pizza-topped-chicken': ('ba09424987d2d5b63466f3459b12e8743d8c70827b39a50e1d5358569b71941b', '2c39ce2ca2aa31906c330931e06d20aba2678301170212933c108b9fbcbe9ef6', 1, 398),
    'quick-chicken-korma': ('864f86eefa13e5182a96d40bf4df70e7c232d966eab774be96b9f99f900bbf8f', '87d81f13c7e42e078e559a010b1c4b1f5921c530f76b56db9d2f39051761eb32', 2, 334),
    'turkey-and-chickpea-curry': ('261e7268c5c9ea9c7d0e4984320ac527c5db03abf543c0f82d883cc8ac632413', 'dc5ddc11e22d408bf3645f20cc9b81a33e618a41f6a60263f12816477e51f3c6', 2, 495),
    'SR28-01102-250': ('f39bcaeecb3b32ff5caaa35cbd26efc646cb6b24bbda61eebc261e0d0f4b0af8', '6df6d364ad8508e216ff49620997b070a6e455ca756ee9d51a339f4054f8a4b0', 1, 250),
    'SR28-01077-244': ('485a36bd2c93261c3b5d9ab8da6bc6344cc43b30cfe9df767471a85006df9855', '07efd79592fea41936ea4ae3ad997bc855d1b53a5243de5e27ab49a21eabd3ec', 1, 244),
    'SR28-09135-253': ('3579888ae409d99ce1e164a027549d9c5ff58f512da961a3e32ff666413146a8', 'c634bdc942fbd9d4c81d99029d3400fc3366e9b0eb9df8289a12c13a5edaa29e', 1, 253),
    'SR28-09442-249': ('2b463c4e6833ca52e44ca797cc7a9be48ff9c86a84eae65ef089fb5385db2aa1', 'a2c1a6a672cf4165d74fa7f06371e215a2d5a1c3fbb31f1ac6fbb156a1cea569', 1, 249),
    'SR28-18001-99': ('83ce8108b51e14cea7bce57fe017c74104019ef92156bd1cabf695a8a8f5c871', 'c91eeaef0a1855ad866be1c4cfcfd28cce829332e5eeefa494cc311710c35e6e', 1, 99),
    'SR28-28306-68': ('0c0ea195af58e22f6ea37f44bb481a93994b4675cddb07c1d758825f1e0b7931', '5a26f061072cb3d7c620c45e52652d93ad006d0b4a1fc5e1e4da421e64e42553', 1, 68),
    'SR28-18029-139': ('c3b105231e86b3f5341de5bab2f54a18a76ebbaa9fa412cb634cd67fd09dd31d', '3cf12673502f26e4d7b6dc887c834369cb222f30edb25ac675cfab9d64051ba5', 1, 139),
    'mushroom-and-spring-onion-omelette': ('8e2beef5590eedccca7229779ab092598b9c5cb4ca4ec0640d0dc83735db9c97', '140507ce37552f85530410188aaa952e0ea49fc7958e9fd8e2748048c897078a', 1, 310),
    'SR28-12155-28': ('42300c4ac8c4941ffb797bc81a914b7b704a468618b4de396704196fa5014028', '3c00510ba681ffe7fd40a44c514c4022639d1711a3ed4ecdeb102505d5e871b8', 1, 28),
    'SR28-20037-202': ('c2973ec10f5df33753f2871bb3871b1610904a5991d36a396296c032364b0db2', 'ffb4b02de77cb43707f37a1a0f57b9c998da90f2ee479605da05aa735c756ba9', 1, 202),
    'SR28-20445-158': ('e85387555b8d4288e8b6da86afaeadc0dae35295689b2ecb97a7634c6cdf1c74', 'bb846dedeceae76737e4e2e0f2f04bd5e7cb91c9a4aede40ab18d77263b72b97', 1, 158),
}


def _native_classes():
    """Only whole, independent preparations or one unscaled two-way partition."""
    from app.services.family_native_cards import DUK, USDA

    def option(ref, mask):
        cid, pin, count, grams = NATIVE_PINS[ref]
        factors = tuple(map(D, mask))
        portions = sum(factors, D(0))
        if not portions or portions % count or any(x not in (0, 1) for x in factors):
            raise ValueError("Incomplete native preparation")
        return ComponentDecision(
            cid, USDA if ref.startswith("SR28-") else DUK, ref, pin, D(grams), factors,
            tuple(x * grams for x in factors), portions, portions * grams,
            "PC2_NATIVE_V1/" + ref, f"WHOLE_BATCHES:{int(portions) // count}:SERVES:{count}",
        )

    def optional(*refs):
        return (None, *(option(ref, mask) for ref in refs
                        for mask in ("10", "01", "11") if mask.count("1") % NATIVE_PINS[ref][2] == 0))

    def group(role, scope, mains, *extras, mask="11"):
        return MealDecisionClass(role, (tuple(option(ref, mask) for ref in mains), *extras),
                                 "PC2_NATIVE_V1/" + scope, "LOCAL_NATIVE_" + scope + "_V1")

    breakfast = ("breakfast-eggs-avocado-and-black-beans", "welsh-leek-rarebit")
    lunch = ("open-sardine-sandwich-chilli",)
    stuffed = ("spiced-mince-and-lentil-stuffed-peppers",)
    burrito = ("chicken-and-spinach-burritos",)
    squash = ("quinoa-stuffed-butternut-squash",)
    potato = ("SR28-11674-173", "SR28-11674-299")
    side = optional(*potato)
    soup = optional("mint-pea-and-creme-fraiche-soup", "corn-chowder-sweet-potato-croutons")
    salad = optional("chickpea-and-tuna-salad", "chicken-and-soya-bean-salad")
    substantial = tuple(option(ref, "11") for ref in
                        ("vietnamese-crunchy-peanut-salad", "crisp-salmon-salad"))
    drink = optional("apple-and-muesli-smoothie", "peach-and-raspberry-smoothie")
    individual = (*lunch, "vegetable-wrap", "ham-leek-and-parmesan-frittata", "pizza-topped-chicken")
    ordinary = (*individual, *stuffed, "salmon-red-onion-and-sweet-pepper-wraps",
                "sweet-and-sour-pork", "chinese-steamed-trout")
    # Do not pair the new noodle/pasta plates with another noodle dish.
    pasta = ("thai-style-noodles-with-gingered-pork", "beef-chop-suey", "tomato-and-tuna-pasta")
    filled = (*burrito, *squash, *pasta)
    noodle_salad, salmon_salad = substantial
    bread = ("SR28-18001-99", "SR28-28306-68", "SR28-18029-139")
    beverages = ("SR28-01102-250", "SR28-01077-244", "SR28-09135-253", "SR28-09442-249")
    loaves = optional(*bread)[1:]
    cups = optional(*beverages)[1:]
    omelette = "mushroom-and-spring-onion-omelette"
    grains = ("SR28-20037-202", "SR28-20445-158")
    rice = optional(*grains)[1:]
    eggs = (breakfast[0], omelette)
    plain = ("ham-leek-and-parmesan-frittata", "pizza-topped-chicken")
    plates = (*plain, *stuffed, "sweet-and-sour-pork", "chinese-steamed-trout")
    grain = ("bircher-muesli", "baked-oats", "fruity-french-toast",
             "microwave-mug-apple-and-cinnamon-fruity-porridge")
    walnuts = "SR28-12155-28"
    # Keep original references on unchanged combinations for pinned weeks.
    return (
        group("BREAKFAST", "SAVOURY_FRUIT", (*breakfast, "evesham-egg-muffins"), drink),
        group("BREAKFAST", "GRAIN_FRUIT", ("bircher-muesli", "baked-oats", "fruity-french-toast",
              "microwave-mug-apple-and-cinnamon-fruity-porridge"), drink),
        group("LUNCH", "INDIVIDUAL_LUNCH", individual, (None, *(option(p, "1") for p in potato)), mask="1"),
        group("LUNCH", "SAVOURY_LUNCH", ordinary, side, soup),
        group("LUNCH", "RICE_WRAP", burrito, (None,), soup),
        group("LUNCH", "GRAIN_LUNCH", filled[1:], (None,), soup),
        group("DINNER", "PEPPERS", stuffed, side, salad),
        group("DINNER", "CURRY", ("quick-chicken-korma", "turkey-and-chickpea-curry"), side, salad),
        group("DINNER", "SAVOURY_DINNER", tuple(r for r in ordinary if r not in stuffed), side, salad),
        group("DINNER", "SUBSTANTIAL_SALAD", ordinary, (None,), substantial),
        group("DINNER", "FILLED_MAINS", filled, (None,), salad),
        # One intact side for savoury plates without an existing bread or starch.
        # The drink is optional and is never substituted for the primary dish.
        group("BREAKFAST", "GRAIN_NUTS", grain, optional(walnuts)[1:],
              (*drink, *(option(b, "11") for b in beverages))),
        group("LUNCH", "SOLO_NUTS", individual, (option(walnuts, "1"),),
              (None, *(option(b, "1") for b in beverages)), mask="1"),
        group("BREAKFAST", "OMELETTE", (omelette,), drink),
        group("BREAKFAST", "CUP", (*breakfast, omelette, "evesham-egg-muffins", *grain), cups),
        group("BREAKFAST", "EGGS_BREAD", eggs, loaves, (None, *cups)),
        group("LUNCH", "SOLO_CUP", individual, (None, *(option(p, "1") for p in potato)),
              tuple(option(b, "1") for b in beverages), mask="1"),
        group("LUNCH", "SOLO_BREAD", plain, tuple(option(b, "1") for b in bread),
              (None, *(option(b, "1") for b in beverages)), mask="1"),
        group("LUNCH", "PLATE_BREAD", plates, loaves, soup),
        group("LUNCH", "PLATE_BREAD_CUP", plates, loaves, tuple(option(b, "11") for b in beverages)),
        group("DINNER", "SANDWICH_NUTS", (*lunch, "vegetable-wrap", "salmon-red-onion-and-sweet-pepper-wraps"),
              optional(walnuts)[1:], tuple(option(s, "11") for s in ("chicken-and-soya-bean-salad", "chickpea-and-tuna-salad"))),
        group("DINNER", "PLATE_BREAD", (*plates, "quick-chicken-korma", "turkey-and-chickpea-curry"), loaves),
        group("DINNER", "BREAD_PULSE_SALAD", (*plain, *stuffed, "chinese-steamed-trout"), loaves,
              (option("chickpea-and-tuna-salad", "11"),)),
        group("LUNCH", "COMPACT_SALAD", (*ordinary, *burrito, *squash), (None,), substantial),
        group("LUNCH", "PASTA_SALAD", pasta, (None,), (salmon_salad,)),
        group("LUNCH", "PLATE_CRUNCH", (*stuffed, "chinese-steamed-trout", "sweet-and-sour-pork"),
              (*loaves, *side[1:]), (noodle_salad,)),
        group("DINNER", "PAIR_SALAD", (*burrito, *squash, "quick-chicken-korma"), (None,), substantial),
        group("DINNER", "PASTA_SALAD", pasta, (None,), (salmon_salad,)),
        group("DINNER", "PLATE_CRUNCH", (*stuffed, "chinese-steamed-trout", "sweet-and-sour-pork"),
              (*loaves, *side[1:]), (noodle_salad,)),
        group("BREAKFAST", "EGGS_RICE", eggs, rice, (None, *cups)),
        group("LUNCH", "SOLO_RICE", plain, tuple(option(r, "1") for r in grains),
              (None, *(option(b, "1") for b in beverages)), mask="1"),
        group("LUNCH", "RICE_PLATE", plates, rice, (None, *substantial)),
        group("DINNER", "RICE_PLATE", (*plates, "quick-chicken-korma", "turkey-and-chickpea-curry"),
              rice, (None, *substantial)),
        group("LUNCH", "SOLO_SMOOTHIE", individual, (None, option(walnuts, "1")),
              (option("apple-and-muesli-smoothie", "1"),), mask="1"),
        group("BREAKFAST", "GRAIN_MILK", grain, optional(walnuts)[1:],
              tuple(option(b, m) for b in beverages[:2] for m in ("10","01"))),
    )


APPROVED_LOCAL_CLASSES = _native_classes()

MAX_CLASS_COMBINATIONS = 4096


def compile_decision_classes(classes):
    """Expand finite class decisions deterministically, without invented amounts.

    Explicitly reject a malformed/oversized class, rather than silently truncate
    its authority domain or admit an unapproved subset of combinations.
    """
    result = {}
    for cls in classes:
        structure = STRUCTURES.get(cls.role)
        if (not cls.decision_ref or not cls.compatibility_evidence or not structure
                or cls.context != "ADULT_MAINTENANCE_CONTEXT_V1"
                or not cls.slots or len(cls.slots) > len(structure)
                or any(not slot for slot in cls.slots) or None in cls.slots[0]
                or prod(len(slot) for slot in cls.slots) > MAX_CLASS_COMBINATIONS):
            raise ValueError("Invalid or oversized reviewed meal decision class")
        for combination in product(*cls.slots):
            parts = tuple(d for d in combination if d is not None)
            rule = MealDecision(cls.role, parts, cls.compatibility_evidence,
                                cls.decision_ref, cls.context)
            result[digest(asdict(rule))] = rule
    return tuple(result[k] for k in sorted(result))


@lru_cache(maxsize=4)
def _compiled(classes):
    return compile_decision_classes(classes)


def reviewed_decisions():
    return (*APPROVED_LOCAL_DECISIONS, *_compiled(tuple(APPROVED_LOCAL_CLASSES)))


def _technical_holds(card):
    """Common card-level prerequisites, shared by qualification and audit."""
    issues = []
    if card.get("historical"):
        issues.append("HISTORICAL_REVISION")
    pin = NATIVE_PINS.get(card["ref"])
    if card["batch"] or (D(card["base"]) != 1 and not (
            pin and card["id"] == pin[0] and digest(card) == pin[1] and D(card["base"]) == pin[2])):
        issues.append("UNSUPPORTED_AMOUNT_BASIS")
    if not card["steps"] or not card["lines"]:
        issues.append("MISSING_PROCESS_OR_COMPOSITION")
    if card["output"] is None or D(card["output"]) <= 0:
        issues.append("MISSING_POSITIVE_OUTPUT")
    if card["macros"][0] is None or card["macro_basis"][0] != "published":
        issues.append("MISSING_PUBLISHED_ENERGY")
    if any(x["buy"] is None or x["qty"] is None or x.get("opaque") for x in card["lines"]):
        issues.append("MISSING_PURCHASE_OR_FORM")
    return tuple(issues)


def audit_amount_candidates(cards):
    """Batch audit of every active card; technical readiness is not admission."""
    groups = defaultdict(list)
    pins = defaultdict(set)
    for rule in reviewed_decisions():
        for part in rule.components:
            pins[part.card_id].add(part.card_pin)
    for c in cards.values():
        if not c.get("historical"):
            groups[c["source"]].append(c)
    report = {}
    for source, rows in sorted(groups.items()):
        complete = [c for c in rows if c.get("output") and D(c["output"]) > 0
                    and all(x is not None for x in c["macros"])
                    and all(x["buy"] is not None for x in c["lines"])]
        holds = Counter()
        ready_roles = Counter()
        review_roles = Counter()
        for c in rows:
            issues = _technical_holds(c)
            if not issues:
                ready_roles[c["role"]] += 1
            # Exact reviewed component presence is not whole-event admission.
            if c["id"] not in pins or digest(c) not in pins[c["id"]]:
                issues += ("MISSING_REVIEWED_QUANTITY_COMPATIBILITY",)
            elif not issues:
                review_roles[c["role"]] += 1
            holds.update(issues)
        report[source] = dict(cards=len(rows), numeric_complete=len(complete),
                              roles=dict(Counter(c["role"] for c in rows)),
                              technical_ready_by_role=dict(ready_roles),
                              eligible_review_records=sum(review_roles.values()),
                              reviewed_component_roles=dict(review_roles),
                              hold_reasons=dict(holds))
    return report


def _decimal(value):
    return isinstance(value, D) and value.is_finite()


def _component(decision, cards, indices, count):
    c = cards.get(decision.card_id)
    if (not c or _technical_holds(c) or c["source"] != decision.source
            or c["ref"] != decision.ref or digest(c) != decision.card_pin
            or D(c["output"]) != decision.output_g
            or not decision.source_evidence or not decision.scale_evidence
            or len(decision.factors) != len(indices) or len(decision.member_grams) != len(indices)):
        return None
    if not all(_decimal(x) for x in (decision.output_g, decision.batch_factor,
                                     decision.batch_output_g, *decision.factors, *decision.member_grams)):
        return None
    if (decision.output_g <= 0 or decision.batch_factor <= 0 or decision.batch_output_g <= 0
            or any(x < 0 or x > 100 or x != x.quantize(D(".001")) for x in decision.factors)
            or not any(decision.factors)
            or tuple(x * decision.output_g for x in decision.factors) != decision.member_grams
            or sum(decision.factors, D(0)) != decision.batch_factor
            or sum(decision.member_grams, D(0)) != decision.batch_output_g):
        return None
    if c.get("native_partition"):
        pin = NATIVE_PINS.get(c["ref"])
        base = D(c["base"])
        if (not pin or pin[0] != c["id"] or pin[1] != decision.card_pin
                or not whole_preparations(c, decision.factors)
                or decision.scale_evidence != f"WHOLE_BATCHES:{int(decision.batch_factor / base)}:SERVES:{int(base)}"):
            return None
    sizes = [D(0)] * count
    for i, size in zip(indices, decision.factors, strict=True):
        sizes[i] = size
    return QuantityOffer(decision.card_id, tuple(sizes), digest(asdict(decision)))


def resolve_local_offers(cards, schedule, members, family, *, decisions=None):
    """Resolve exact current revisions and complete combinations, not a Cartesian
    product of independently permitted dishes. Decisions are trusted repository
    inputs, never sourced from a Preview/Save request or mutable card metadata.
    """
    decisions = reviewed_decisions() if decisions is None else tuple(decisions)
    # Only reuse validation inside this immutable household/card snapshot.
    # Dated evidence and the actual participants remain part of each receipt.
    checked = {}

    def qualify(part, indices):
        key = (part, indices)
        if key not in checked:
            offer = _component(part, cards, indices, len(schedule.member_ids))
            if offer:
                recipients = [p for p, q in zip(family.people, offer.sizes, strict=True) if q]
                if offer.card_id not in eligible({offer.card_id: cards[offer.card_id]},
                                                 family.model_copy(update={"people": recipients})):
                    offer = None
            checked[key] = offer
        return checked[key]

    # Class expansion reuses frozen component objects across many meals.
    # Preserve exact Decimal spelling (including trailing zeroes) by identity.
    parts = {}

    def payload_for(rule):
        for part in rule.components:
            if id(part) not in parts:
                # This copy is only for the JSON evidence. Convert Decimal to
                # its exact text once, not for each occurrence of this rule.
                # Qualification and calculations still use the original part.
                parts[id(part)] = json.loads(dump(asdict(part)))
        return dict(vars(rule), components=tuple(parts[id(part)] for part in rule.components))

    prepared = [(rule, payload_for(rule)) for rule in decisions]
    # Keep role/recipient scope distinct from evidence. A matching decision
    # whose source, compatibility or amount pin fails is still in scope.
    by_role = defaultdict(lambda: defaultdict(list))
    for rule, payload in prepared:
        if rule.context == "ADULT_MAINTENANCE_CONTEXT_V1" and rule.components:
            by_role[rule.role][len(rule.components[0].factors)].append((rule, payload))

    # Structure and recipient checks depend on this snapshot, role and
    # actual participant indices. Date and occurrence still get distinct pins.
    def qualify_menus(role, indices):
        for rule, payload in by_role[role].get(len(indices), ()):
            if not rule.decision_ref or not rule.compatibility_evidence:
                continue
            components = tuple(qualify(d, indices)
                               for d in rule.components)
            if any(x is None for x in components):
                continue
            roles = tuple(cards[x.card_id]["role"] for x in components)
            structure = STRUCTURES[role]
            if (roles[0] != structure[0] or len(set(roles)) != len(roles)
                    or any(role not in structure for role in roles)
                    or roles != tuple(sorted(roles, key=structure.index))
                    or any(not components[0].sizes[i] for i in indices)
                    or ("side" in roles and "-garnish" in cards[components[0].card_id]["variant"])):
                continue
            yield components, payload

    evidence = OfferEvidenceEncoder()
    menus = {}
    records, rejections = {}, {}
    for event in schedule.events:
        indices = tuple(schedule.cooking_indices(event))
        records[event.key] = ()
        if not indices:
            continue
        counts = by_role[event.role.value]
        if event.role not in STRUCTURES:
            rejections[event.key] = OfferRejection(
                "UNSUPPORTED_CONTEXT",
                "Автоматические порции для этого типа приёма пищи пока не поддерживаются.",
            )
            continue
        if any(members[i].member.id != schedule.member_ids[i]
               or not members[i].member.active
               or members[i].selection.status != "REFERENCE_ESTIMATE"
               or not members[i].selection.confirmation
               or not members[i].selection.confirmation.applies_to(members[i].member)
               or members[i].selection.reference is None
               or members[i].selection.reference.age_years < 19 for i in indices):
            rejections[event.key] = OfferRejection(
                "UNSUPPORTED_CONTEXT",
                "Автоматические порции доступны с 19 лет с подтверждёнными расчётными ориентирами "
                "для поддержания веса у всех участников приёма пищи. Выберите ручные порции.",
            )
            continue
        if counts and len(indices) not in counts:
            rejections[event.key] = OfferRejection(
                "UNSUPPORTED_CONTEXT",
                "Для такого числа участников приёма пищи автоматические порции пока недоступны. "
                "Выберите ручные порции.",
            )
            continue

        scope = [(str(schedule.member_ids[i]), members[i].selection.confirmation.basis)
                 for i in indices]
        key = (event.role.value, indices)
        if key not in menus:
            menus[key] = tuple(qualify_menus(*key))
        qualified = []
        day = str(event.day)
        for components, payload in menus[key]:
            authority = {
                "policy": POLICY, "decision": payload, "day": day,
                "role": event.role.value, "occurrence": event.occurrence, "recipients": scope,
            }
            qualified.append(JointMealOffer(components, evidence.pin(authority), authority))
        if not qualified:
            rejections[event.key] = MISSING_OFFERS
        records[event.key] = tuple(sorted({o.evidence_pin: o for o in qualified}.values(),
                                          key=lambda x: x.evidence_pin))
    # Scope and policy changes invalidate fresh candidates even when the pool is empty.
    return JointOfferSet(POLICY, records, digest([payload for _, payload in prepared]), rejections)
