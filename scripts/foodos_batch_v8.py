"""Private operator adapter. The reviewed archive is data, never executable code."""

import hashlib
import io
import sqlite3
from contextlib import closing, contextmanager
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ARCHIVE = (28172518, "3c3c0356fd32303912161602aa5b44715801044fca17a0c7dbbd013fc746d13a")
DATABASE = (156868608, "4bb42c65334366f91bdedb8c254beb89b235a4ccc537c440d07b0ea181376985")
MEMBER = "FoodOS_v8_integration/FoodOS_DB_v8_runtime.sqlite"
CODES = {
    "958": (2048, "KCAL"),
    "208": (1008, "KCAL"),
    "203": (1003, "G"),
    "204": (1004, "G"),
    "205": (1005, "G"),
    "291": (1079, "G"),
}


def _verify(data, pin):
    if len(data) != pin[0] or hashlib.sha256(data).hexdigest() != pin[1]:
        raise ValueError("Размер или контрольная сумма FoodOS не совпадает.")


@contextmanager
def open_archive(path):
    with path.open("rb") as src:
        archive = src.read(ARCHIVE[0] + 1)
    _verify(archive, ARCHIVE)
    with ZipFile(io.BytesIO(archive)) as bundle:
        names = bundle.namelist()
        if (
            len(names) != len(set(names))
            or [x for x in names if x.lower().endswith(".sqlite")] != [MEMBER]
            or bundle.getinfo(MEMBER).file_size != DATABASE[0]
        ):
            raise ValueError("Неверный состав архива FoodOS.")
        data = bundle.read(MEMBER)
        _verify(data, DATABASE)
    with TemporaryDirectory() as folder:
        db = Path(folder).resolve() / "runtime.sqlite"
        db.write_bytes(data)
        del data
        uri = db.as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            connection.execute("PRAGMA query_only=ON")
            connection.execute("PRAGMA trusted_schema=OFF")
            yield connection


def _item(db, fdc):
    [(item, release, kind, state, basis)] = db.execute(
        """SELECT item_id,release_id,data_type,state_code,composition_basis
           FROM foodos_catalog_v7 WHERE fdc_id=?""",
        (fdc,),
    )
    observations = {}
    for code, value, unit, nutrient, row, loq in db.execute(
        """SELECT nutrient_code,cast(amount_per_100g AS text),unit,
                  source_nutrient_id,source_row_id,loq
           FROM fdc_nutrient_values WHERE fdc_id=? AND value_status='official_archive_value'
           AND nutrient_code IN ('958','208','203','204','205','291') ORDER BY nutrient_code""",
        (fdc,),
    ):
        if code in observations or (nutrient, unit) != CODES[code] or not row:
            raise ValueError("Неоднозначное значение или единица FoodOS.")
        if value is None or loq is not None:
            continue
        amount = Decimal(value)
        if not amount.is_finite() or amount < 0:
            continue
        observations[code] = dict(
            per_100g=amount, unit=unit, source_row=row, source_nutrient=nutrient
        )
    return dict(
        item=item, fdc=fdc, release=release, kind=kind, state=state,
        basis=basis, observations=observations,
    )


def read_v8(path, lookup):
    """Only collect facts for the bounded crosswalk and isolated control."""
    with open_archive(path) as db:
        ids = {n for x in lookup.values() for n in x["ids"]} | {173424}
        items = {fdc: _item(db, fdc) for fdc in sorted(ids)}
        routes = []
        for key, method, raw, out, before, after, factor, retention in db.execute(
            """SELECT technology_id,method,raw_fdc_id,output_fdc_id,input_basis,
            output_basis,cast(yield_factor AS text),retention_code FROM v8_technologies
            WHERE status='active' ORDER BY technology_id"""
        ):
            routes.append(
                dict(
                    id=key, method=method, raw=raw, output=out, input_basis=before,
                    output_basis=after, yield_factor=factor, retention=retention,
                )
            )
        retained = [
            code
            for (code,) in db.execute(
                "SELECT DISTINCT nutrient_code FROM nutrient_retention_active ORDER BY nutrient_code"
            )
            if code in CODES
        ]
        return dict(routes=routes, items=items, retained=retained)
