"""Impact translation — turn the allocation into human outcomes.

Judges feel people, not coverage scores. This converts a funded portfolio into
plain-language outcome estimates (residents served, children reached, etc.).
Estimates are heuristic and labelled as such (population x category factor).
"""

SCHOOL_AGE_FRAC = 0.18   # ~18% of population is school-age (Census-order estimate)
HIGH_NEED = 0.65


def project_impact(funded, wards):
    pop = {w["id"]: w["population"] * 1000 for w in wards}          # thousands -> people
    depr = {w["id"]: w["deprivation"] for w in wards}
    by_cat = {}
    for w in funded:
        by_cat[w["category"]] = by_cat.get(w["category"], 0) + pop.get(w["ward"], 0)

    people = sum(pop.get(w["ward"], 0) for w in funded)
    high_need_people = sum(pop.get(w["ward"], 0) for w in funded
                           if depr.get(w["ward"], 0) >= HIGH_NEED)

    c, outcomes = by_cat, []
    if c.get("water"):
        outcomes.append(f"~{c['water']:,} residents gain drinking-water access")
    if c.get("education"):
        outcomes.append(f"~{int(c['education']*SCHOOL_AGE_FRAC):,} school-age children get a school within reach")
    if c.get("health"):
        outcomes.append(f"~{c['health']:,} residents get an upgraded health facility")
    if c.get("drainage"):
        n = sum(1 for w in funded if w["category"] == "drainage")
        outcomes.append(f"{n} flood-prone ward(s) get new drainage")
    if c.get("road"):
        outcomes.append(f"~{c['road']:,} residents get better roads & footpaths")
    if c.get("safety"):
        outcomes.append(f"~{c['safety']:,} residents get safer, lit streets")
    if c.get("sanitation"):
        outcomes.append(f"~{c['sanitation']:,} residents get improved sanitation")

    return {
        "people_served": people,
        "high_need_people_served": high_need_people,
        "outcomes": outcomes,
    }
