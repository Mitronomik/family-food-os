"""Private reference data. Read only the pinned SQLite member, never code from the bundle."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool


class Reference:
    def __init__(self, path):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != "3c3c0356fd32303912161602aa5b44715801044fca17a0c7dbbd013fc746d13a":
            raise ValueError("Другая редакция FoodOS")
        self.directory = TemporaryDirectory()
        target = Path(self.directory.name).resolve()/"v8.sqlite"
        with ZipFile(BytesIO(raw)) as archive:
            target.write_bytes(archive.read("FoodOS_v8_integration/FoodOS_DB_v8_runtime.sqlite"))
        self.engine = create_engine("sqlite+pysqlite:///"+target.as_uri()+
                                    "?mode=ro&immutable=1&uri=true",poolclass=NullPool)
        with self.engine.connect() as db:
            self.foods = [(i, name, english, f"{i} {name} {english}".casefold().replace("ё","е"))
                          for i,name,english in db.execute(text("""
                SELECT f.fdc_id,s.term,f.description_en FROM fdc_foods f
                JOIN catalog_food_items i USING(fdc_id) JOIN v7_search_term s USING(item_id)
                WHERE s.kind='name_ru' AND f.eligible=1 ORDER BY length(s.term), f.fdc_id"""))]
            self.routes = {}
            for ident, data, cold in db.execute(text("""
                SELECT t.technology_id,t.data_json,y.cold_yield FROM v8_technologies t
                LEFT JOIN food_yields y ON y.record_id=t.source_record_id WHERE t.status='active'""")):
                self.routes[ident] = dict(json.loads(data),cold=cold)

    def search(self, q):
        words = q.casefold().replace("ё","е").split()
        result = []
        for i,name,english,index in self.foods:
            if all(word in index for word in words):
                result.append(dict(id=i,name=name,original=english))
                if len(result)==40:
                    break
        return result

    def profile(self, ident):
        with self.engine.connect() as db:
            return {k:dict(name=name,unit=unit,value=value) for k,name,unit,value in
                    db.execute(text("""SELECT nutrient_code,nutrient_name,unit,amount_per_100g
                            FROM fdc_nutrient_values WHERE fdc_id=:i
                            AND value_status='official_archive_value' AND amount_per_100g IS NOT NULL
                            ORDER BY nutrient_code"""),dict(i=ident))}

    def factors(self, code):
        with self.engine.connect() as db:
            return {k:(name,value) for k,name,value in db.execute(text("""
                SELECT nutrient_code,nutrient_ru,retention_factor FROM nutrient_retention
                WHERE profile_code=:code AND retention_factor IS NOT NULL"""), dict(code=code))}
