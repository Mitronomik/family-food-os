"""Resolve a whole cross-release NDB group; a supplier family alone grants no identity."""

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from app.domain.nutrient_vector_backfill_v1 import canonical_json
from app.services.nutrition_publication import (
    PublicationIngredientAction,
    ReviewedIngredientSpec,
)

from scripts.foodos_batch_bundle import HeldProfile, build_batch_bundle
from scripts.foodos_batch_identity import _key
from scripts.foodos_batch_science_sources import PrimaryTaxonomySubject
from scripts.foodos_v7_observations import _RELEASES
from scripts.import_foodos_v7 import FOODOS_V7

RULE = "FOODOS_USDA_NDB_PAIR_V1"
_RAW = {"сырой продукт", "сырой", "сырое", "сырая", "сырые"}
_TERM_KINDS = {
    "alias_ru",
    "family_ru",
    "source_head_ru",
    "name_ru",
    "v6_alias",
    "v6_family_ru",
    "source_en",
}
_PREFIX = "http://purl.obolibrary.org/obo/"


def _unique(values):
    return next(iter(values)) if len(values) == 1 else None


def _words(text):
    return " ".join(re.findall(r"[^\W_]+", _key(text), re.UNICODE))


def _lexical_head(head, item):
    words = head.split()
    last = words[-1]
    variants = {head}
    if last.endswith("ies"):
        variants.add(" ".join([*words[:-1], last[:-3] + "y"]))
    elif last.endswith("s") and not last.endswith("ss"):
        variants.add(" ".join([*words[:-1], last[:-1]]))
    return item in variants


def _could_name(aliases, text):
    words = _words(text).split()
    for alias in aliases:
        tokens = alias.split()
        if not tokens:
            continue
        for offset in range(len(words) - len(tokens) + 1):
            segment = words[offset : offset + len(tokens)]
            if segment == tokens:
                return True
            # An inflected Russian alias can still denote the same commodity.
            # Approximate stems only hold candidates and never license a merge.
            if all(re.fullmatch(r"[а-я]{4,}", word) for word in tokens) and all(
                value.startswith(word[:-1])
                for word, value in zip(tokens, segment, strict=True)
            ):
                return True
    return False


def _russian_heads(label):
    # The supplier uses both singular and regular plural for simple food nouns.
    # This production is restricted to the unambiguous hard-consonant suffix.
    forms = {label}
    if re.fullmatch(r"[а-я]+[бвдзлмнпрстф]", label):
        forms.add(label + "ы")
    return forms


def _coverage(rows):
    required = {"ENERGY_KCAL", "PROTEIN", "FAT_TOTAL", "CARBOHYDRATE_BY_DIFFERENCE"}
    states = [
        (
            bool(r.get("mass_evidence")) and not r["source_issue"],
            required <= r["fields"].keys(),
        )
        for r in rows
    ]
    return {
        "has_mass_evidence": any(m for m, _ in states),
        "has_four_fields": any(f for _, f in states),
        "same_member_mass_and_four": any(m and f for m, f in states),
    }


def _plant_form(science, head):
    attrs = science.get("item_attributes", {})
    item_id = _unique(attrs.get("FoodOn Ontology ID For FDC Item", set()))
    label = _unique(attrs.get("FoodOn Ontology Name For FDC Item", set()))
    taxon = _unique(attrs.get("NCBI Taxon", set()))
    if (
        not item_id
        or not re.fullmatch(re.escape(_PREFIX) + r"FOODON_[0-9]{8}", item_id)
        or not taxon
        or not re.fullmatch(re.escape(_PREFIX) + r"NCBITaxon_[1-9][0-9]*", taxon)
        or not label
        or attrs.get("NCBI Taxon Parent") != {_PREFIX + "NCBITaxon_35493"}
        or taxon == _PREFIX + "NCBITaxon_35493"
    ):
        return None
    # The item provides specific evidence. Its source class and taxonomic parent
    # can corroborate the category, never substitute for the item's own identity.
    group = science["food"]["food_category_id"]
    source_class = _unique(attrs.get("Ontology Name For Source", set()))
    raw = re.fullmatch(r"([a-z][a-z -]*) \(raw\)", label.casefold())
    item = raw.group(1) if raw else ""
    if (
        group == "9"
        and source_class == "plant fruit food product"
        and _lexical_head(head, item)
    ):
        category, part = "fruit", "fruit"
    elif group == "11" and source_class in (
        "vegetable food product",
        "plant food product",
        "plant leaf vegetable food product",
    ):
        if item.endswith(" head") and _lexical_head(head, item[:-5]):
            category, part = "vegetables", "head"
        elif item.endswith(" sprout") and _lexical_head(head, item):
            category, part = "vegetables", "sprout"
        elif label.endswith(" greens bunch") and (
            _lexical_head(head, label.removesuffix(" greens bunch"))
            or (head.endswith(" greens") and head == label.removesuffix(" bunch"))
        ):
            category, part = "vegetables", "leaf"
        else:
            return None
    else:
        return None
    return category, part, {"item_id": item_id, "item_name": label, "taxon": taxon}


def _source_taxon_consistent(science, ontology):
    # The expected assertions come from the complete immutable primary index,
    # never from other already-projected cards or the candidate itself.
    subjects = science.get("primary_taxonomy")
    fdc = str(science["card"]["fdc_id"])
    own = subjects.get(fdc) if subjects is not None else None
    if own is None or own != PrimaryTaxonomySubject.from_record(
        science["food"], science["item_attributes"]
    ):
        return False
    taxon = ontology["taxon"]
    # Several separate food items may share a species (e.g. distinct plant
    # parts). The scientific category, parent and plant role must still agree.
    plant_classes = {
        "9": {"plant fruit food product"},
        "11": {
            "plant food product",
            "vegetable food product",
            "plant leaf vegetable food product",
            "cruciferous food product",
        },
    }
    item_names = {_words(n) for n in own.item_names}
    description = _words(own.description)
    for peer_id, peer in subjects.items():
        if peer_id == fdc:
            continue
        if taxon in peer.parents or own.item_ids & peer.item_ids:
            return False
        same_subject = description == _words(peer.description or "") or any(
            _words(n) in item_names for n in peer.item_names
        )
        if same_subject and peer.taxa != own.taxa:
            return False
        if taxon in peer.taxa and (
            peer.taxa != own.taxa
            or peer.parents != own.parents
            or peer.category != own.category
            or not peer.source_classes
            or not peer.source_classes <= plant_classes[own.category]
            or len(peer.item_names) != 1
            or len(peer.item_ids) != 1
        ):
            return False
    return True


@dataclass
class PairDecision:
    rows: tuple
    reason: str | None
    proof: dict | None = None
    bundles: tuple = ()


class NdbPairResolver:
    def __init__(self, source, identities):
        self.identities = identities
        self.groups = defaultdict(set)
        self.cards = {}
        self.terms = defaultdict(set)
        self.facets = defaultdict(set)
        self.primary = defaultdict(set)
        self.ontology_owners = defaultdict(set)
        self.rows = defaultdict(list)
        self.source_forms = {}
        self.card_coverage = defaultdict(Counter)
        self.group_coverage = defaultdict(Counter)
        self._ledger = {}
        self._names = {}
        # Read all FI, including records omitted by staging because of a conflict.
        for r in source.execute(
            "SELECT item_id,fdc_id,ndb_code,name_ru,description_en,family_key,product_id FROM foodos_catalog_v7"
        ):
            item, fdc, ndb, name, english, family, product = r
            if ndb:
                self.groups[ndb].add((item, fdc))
            self.cards.setdefault(item, []).append(
                (fdc, name, english, family, product)
            )
        for item, kind, term in source.execute(
            "SELECT item_id,kind,term FROM v7_search_term"
        ):
            if kind in _TERM_KINDS and term:
                self.terms[item].add(_words(term))
        for item, axis, code in source.execute(
            "SELECT item_id,axis,code FROM v7_item_facet"
        ):
            self.facets[item].add((axis, code))
        self._candidate_groups = {n for n, refs in self.groups.items() if len(refs) > 1}

    def capture(self, science):
        card = science["card"]
        fi, fdc = card["item_id"], card["fdc_id"]
        coverage = self.card_coverage[
            science["food"].get("food_category_id") or "UNKNOWN"
        ]
        coverage["cards"] += 1
        coverage.update(_coverage((science,)))
        primary_ndb = science.get("ndb")
        if (
            not science["source_issue"]
            and science["food"].get("description") == card["description_en"]
        ):
            self.source_forms[fi] = (
                science["food"].get("food_category_id"),
                card["state_code"],
            )
        self.primary[primary_ndb].add((fi, fdc))
        for item_id in science.get("item_attributes", {}).get(
            "FoodOn Ontology ID For FDC Item", ()
        ):
            self.ontology_owners[item_id].add(fdc)
        ndb = card.get("ndb_code")
        if science.get("primary_ndb_members"):
            ndb = primary_ndb
        elif ndb not in self._candidate_groups:
            return False
        # The full per-observation trace has already been spooled by the caller.
        self.rows[ndb].append(
            {k: v for k, v in science.items() if k != "observation_decisions"}
        )
        return True

    def verified_pair(self, fdc_id):
        frozen = self._ledger.get(fdc_id)
        return json.loads(frozen) if frozen else None

    def possible_name_match(self, semantic_key, name):
        evidence = self._names.get(semantic_key)
        if not evidence:
            return False
        return _could_name(evidence[0], name)

    def conflicting_name_on_owner(self, semantic_key, name):
        evidence = self._names.get(semantic_key)
        return not evidence or _words(name) not in evidence[1]

    def _source(self, row, ndb):
        c, p = row["card"], row["food"]
        rel = _RELEASES.get(c["release_id"])
        return (
            rel is not None
            and not row["source_issue"]
            and row["ndb"] == c["ndb_code"] == ndb
            and (
                c["data_type"],
                row["source_data_type"],
                row["edition"],
                row["release_sha256"],
            )
            == (rel[0], rel[1], rel[2], rel[4])
            and (
                str(c["fdc_id"]),
                c["description_en"],
                c["data_type"],
                c["publication_date"],
            )
            == (
                p.get("fdc_id"),
                p.get("description"),
                p.get("data_type"),
                p.get("publication_date"),
            )
            and c["composition_basis"] == "reported_edible_food"
            and c["state_code"] == "raw"
            and self.facets[c["item_id"]] == {("thermal", "raw")}
            and c["family_status"] in {"source_family", "catalog_family"}
            and c["family_method"] == "source_head"
            and bool(c["family_key"])
            and not c["unresolved_terms_en"]
            and self.identities.direct_names(c["fdc_id"]) == {c["name_ru"]}
        )

    def _distinct_processed(self, item, record, head, ru, aliases, group):
        # Only a complete, affirmative processed form may clear a raw-food peer.
        fdc, name, english, _, _ = record
        if not isinstance(english, str) or not isinstance(name, str):
            return False
        head_en, *terms = _key(english).split(", ")
        if head_en != head or not terms:
            return False
        facets = set()
        if terms[:1] == ["frozen"]:
            facets.add(("preservation", "frozen"))
            operations = terms[1:]
            if operations[:1] == ["chopped"]:
                operations = operations[1:]
        else:
            operations = terms
        if operations == ["unprepared"] and facets:
            facets.add(("preparation", "unprepared"))
            state = "unprepared"
        elif (
            len(operations) == 4
            and operations[:3] == ["cooked", "boiled", "drained"]
            and operations[-1] in ("with salt", "without salt")
        ):
            state = "cooked"
            facets.update(
                {
                    ("thermal", "cooked"),
                    ("thermal", "boiled"),
                    ("preparation", "drained"),
                }
            )
        else:
            return False
        if (
            self.source_forms.get(item) != (group, state)
            or self.facets[item] != facets
            or self.identities.direct_names(fdc) != {name}
        ):
            return False
        words = [_unique(self.identities.qualifiers.get(term, set())) for term in terms]
        return (
            all(words)
            and _key(name) == ", ".join([ru, *words])
            and self.terms[item] <= aliases | {_words(name), _words(english)}
        )

    def _decision(self, ndb, rows):
        def hold(reason):
            return PairDecision(rows, reason)

        refs = {(r["card"]["item_id"], r["card"]["fdc_id"]) for r in rows}
        expected_primary = {
            (r["source_data_type"], str(r["card"]["fdc_id"])) for r in rows
        }
        if (
            any(r.get("primary_ndb_members") != expected_primary for r in rows)
            or len(rows) != 2
            or len(refs) != 2
            or refs != self.groups[ndb]
            or self.primary[ndb] != refs
            or {r["source_data_type"] for r in rows} != {"Foundation", "SR Legacy"}
        ):
            return hold("NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE")
        rows = tuple(sorted(rows, key=lambda r: r["source_data_type"]))
        first, second = rows
        if not all(self._source(r, ndb) for r in rows):
            return hold("NDB_PAIR_SOURCE_OR_FORM_UNPROVEN")
        c, other = first["card"], second["card"]
        if (
            any(
                c[k] != other[k]
                for k in (
                    "description_en",
                    "name_ru",
                    "family_key",
                    "composition_basis",
                )
            )
            or first["food"]["food_category_id"] != second["food"]["food_category_id"]
        ):
            return hold("NDB_PAIR_FORM_CONFLICT")
        m = re.fullmatch(
            r"([a-z]+(?:[ -][a-z]+)*), raw", c["description_en"].casefold()
        )
        if not m:
            return hold("NDB_PAIR_CLASS_UNSUPPORTED")
        head = m.group(1)
        if any(_key(r["card"]["family_evidence_en"]) != head for r in rows):
            return hold("NDB_PAIR_FAMILY_CONFLICT")
        head_entry = _unique(self.identities.heads.get(head, set()))
        if not head_entry:
            return hold("NDB_PAIR_LEXICON_UNPROVEN")
        ru, synonyms = head_entry
        if not any(
            _key(c["name_ru"]) in (ru + ", " + word, ru + " " + word, word + " " + ru)
            for word in _RAW
            for ru in _russian_heads(head_entry[0])
        ):
            return hold("NDB_PAIR_TRANSLATION_UNPROVEN")
        form = _plant_form(first, head)
        if not form:
            return hold("NDB_PAIR_ITEM_UNPROVEN")
        category, part, ontology = form
        if self.ontology_owners[ontology["item_id"]] != {c["fdc_id"]}:
            return hold("NDB_PAIR_ITEM_SHARED")
        if not _source_taxon_consistent(first, ontology):
            return hold("NDB_PAIR_TAXON_UNPROVEN")
        slug = head.replace("-", " ").replace(" ", "_")
        key = f"plant-pair-v1/{category}/{slug}/{part}/raw/unpreserved/single/edible"
        code = f"{slug.upper()}_RAW"
        if len(code) > 80:
            return hold("NDB_PAIR_PLATFORM_KEY_TOO_LONG")
        members = {r["card"]["item_id"] for r in rows}
        aliases = {_words(s) for s in (head, *_russian_heads(ru), *synonyms) if s}
        for variant, interpretations in self.identities.heads.items():
            if any(base == ru for base, _ in interpretations):
                aliases.add(_words(variant))
        english_commodity = ontology["item_name"].removesuffix(" (raw)")
        aliases.add(_words(english_commodity))
        labels = {_words(c["name_ru"]), _words(c["description_en"]), *aliases}
        for item in members:
            if not self.terms[item] <= labels:
                return hold("NDB_PAIR_ALIAS_UNPROVEN")
        for item, records in self.cards.items():
            if item in members and len(records) == 1:
                continue
            for record in records:
                _, name, english, family, product = record
                possible = (
                    (family and family == c["family_key"])
                    or (product and product in {c["product_id"], other["product_id"]})
                    or labels & self.terms[item]
                    or _could_name(aliases, name or "")
                    or _could_name(aliases, english or "")
                    or any(_could_name(aliases, term) for term in self.terms[item])
                )
                if possible and (
                    len(records) != 1
                    or not self._distinct_processed(
                        item,
                        record,
                        head,
                        ru,
                        aliases,
                        first["food"]["food_category_id"],
                    )
                ):
                    return hold("NDB_PAIR_POSSIBLE_THIRD_OWNER")
        seeds = [
            s for r in rows if (s := self.identities.seed_spec(r["card"]["fdc_id"]))
        ]
        if len(seeds) > 1 or (seeds and seeds[0].category_code != category):
            return hold("NDB_PAIR_PLATFORM_OWNER_CONFLICT")
        spec = (
            seeds[0]
            if seeds
            else ReviewedIngredientSpec(
                PublicationIngredientAction.CREATE_REVIEWED,
                code,
                c["name_ru"],
                category,
                "g",
            )
        )
        members_proof = []
        bundles = []
        for r in rows:
            card = r["card"]
            legacy, old_key, _ = self.identities.resolve(r)
            if self.identities.seed_spec(card["fdc_id"]) and legacy is None:
                return hold("NDB_PAIR_PLATFORM_OWNER_CONFLICT")
            prior = old_key if legacy else None
            try:
                if (
                    legacy is not None
                    and self.identities.seed_edition(card["fdc_id"]) == r["edition"]
                ):
                    raise HeldProfile("SEALED_SOURCE_EDITION")
                if legacy is not None:
                    bundle = build_batch_bundle(r, legacy, prior)
                    status = "HISTORICAL_INDIVIDUAL"
                else:
                    bundle = build_batch_bundle(r, spec, key)
                    status = "ELIGIBLE"
                bundles.append((r, status, bundle))
            except HeldProfile as e:
                status = str(e)
            members_proof.append(
                {
                    "item_id": card["item_id"],
                    "fdc_id": card["fdc_id"],
                    "ndb": ndb,
                    "source_data_type": r["source_data_type"],
                    "edition": r["edition"],
                    "release_sha256": r["release_sha256"],
                    "release_id": card["release_id"],
                    "prior_semantic_key": prior,
                    "profile_status": status,
                }
            )
        if not any(st == "ELIGIBLE" for _, st, _ in bundles):
            return hold("NDB_PAIR_NO_ADDITIONAL_PROFILE")
        proof = {
            "rule": RULE,
            "semantic_key": key,
            "ndb": ndb,
            "food_code": spec.canonical_code,
            "name_ru": spec.canonical_name,
            "category_code": category,
            "description": c["description_en"],
            "food_category_id": first["food"]["food_category_id"],
            "ontology": ontology,
            "form_evidence": {
                "foodos_zip_sha256": FOODOS_V7.zip_sha256,
                "foodos_sqlite_sha256": FOODOS_V7.sqlite_sha256,
                "food_head": head,
                "part": part,
                "source_name_ru": c["name_ru"],
                "supplier_family": c["family_key"],
                "state": c["state_code"],
                "facet": [list(facet) for facet in sorted(self.facets[c["item_id"]])],
                "name_vocabulary": "FoodOS_v7/classifier/{heads,extra_heads}.txt",
            },
            "members": members_proof,
        }
        final = tuple(
            bundle
            if st == "HISTORICAL_INDIVIDUAL"
            else build_batch_bundle(r, spec, key, proven_pair=proof)
            for r, st, bundle in bundles
        )
        self._names[key] = (aliases | labels, labels | {_words(spec.canonical_name)})
        frozen = canonical_json(proof)
        for r in rows:
            self._ledger[r["card"]["fdc_id"]] = frozen
        return PairDecision(rows, None, proof, final)

    def decisions(self):
        for ndb, rows in sorted(self.rows.items()):
            result = self._decision(ndb, tuple(rows))
            group = (
                _unique({r["food"].get("food_category_id") for r in rows})
                or "MIXED_OR_UNKNOWN"
            )
            coverage = self.group_coverage[group]
            coverage["groups"] += 1
            coverage.update(_coverage(rows))
            coverage[result.reason or "PAIR_PROVEN"] += 1
            yield result
