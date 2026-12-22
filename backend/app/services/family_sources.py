"""Private companion datasets are read locally and never copied into the distribution."""
from app.services.family_catalogue import read, number, table


def load_local(c, sources):
    for path in sorted((c.cur / "school2022-corpus-prepared-v2").glob("revision-*.json")):
        for r in read(path).get("records", []):
            ref = r["source_recipe_id"]
            if ref in c.seed_ids:
                continue
            lines = [c.line(x["source_label"], number(x["net_g"]), net=True,
                            gross=number(x["gross_g"]), code=x.get("food_code"))
                     for x in r["ingredients"]]
            c.add("School2022", ref, r["canonical_name"], r["meal_type_code"], lines,
                  base=r["base_servings"], output=r["source_output_g"], steps="\n".join(r["steps"]),
                  macros=c.panels.get(r["canonical_code"], {}).get("lexemes", ()))
            c.seed_ids[ref] = next(reversed(c.cards))
    evidence = read(c.cur / "r1f-cooked-nutrition-authority-gate/evidence.json")
    r = evidence["targets"][1]["production_recipe"]
    v = evidence["source_receipts"]["boiled_chicken_75g"]["authority_values"]
    c.add("DC4", r["source_recipe_id"], r["canonical_name"], "main",
          [c.line("Курица II категории", number(v["chicken_net_g"]), net=True,
                  gross=number(v["chicken_gross_g"]), code=r["required_food_ingredient_code"])],
          output=v["output_g"], macros=c.panels[r["canonical_code"]]["lexemes"],
          steps="Курицу отваривают целиком. В карте приведена масса основного продукта без гарнира.")
    names = {r["source_recipe_id"]: r["recipe_name"]
             for path in (c.cur / "v22-13-map-a").glob("recipe-candidates-part*.csv")
             for r in table(path)}
    info = c.stats["СССР-1982"]
    info["cards"] = len(names)
    info["skipped"] = dict.fromkeys(names, "Только индекс, нужны строки исходного комплекта")
    c.stats["School2022"]["expected"] = 265
