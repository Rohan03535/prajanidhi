"""Need score per ward — legible, not authoritative.

Every component is exposed so the MP can see WHY a ward ranks where it does and
overrule it. Citizen demand is population-normalised so raw volume (loudness)
cannot buy priority.
"""
from .config import NEED_WEIGHTS


def need_score(w):
    comp = {
        "deprivation": w["deprivation"],
        "facility_gap": w["facility_gap"],
        "recency": 1 - w["past_spend_norm"],
    }
    s = sum(NEED_WEIGHTS[k] * comp[k] for k in NEED_WEIGHTS)
    return round(s, 3), {k: round(v, 3) for k, v in comp.items()}


def demand_by_ward(themes, wards):
    raw = {w["id"]: 0 for w in wards}
    for t in themes:
        raw[t["ward"]] = raw.get(t["ward"], 0) + t["count"]
    # population-normalise: loudness cannot buy priority
    per_capita = {w["id"]: raw.get(w["id"], 0) / max(w["population"], 1) for w in wards}
    mx = max(per_capita.values()) or 1
    return {k: round(v / mx, 3) for k, v in per_capita.items()}, raw


def voice_equity(scored_wards):
    """Per-ward: is a ward's share of citizen submissions far below its share of
    population? If so and it's high-need, flag it as UNHEARD (recommend outreach)."""
    total_sub = sum(w["demand_raw"] for w in scored_wards) or 1
    total_pop = sum(w["population"] for w in scored_wards) or 1
    out = []
    for w in scored_wards:
        sub_share = w["demand_raw"] / total_sub
        pop_share = w["population"] / total_pop
        out.append({
            "id": w["id"], "name": w["name"], "deprivation": w["deprivation"],
            "sub_share": round(sub_share, 3), "pop_share": round(pop_share, 3),
            "unheard": w["deprivation"] >= 0.6 and sub_share < pop_share * 0.6,
        })
    return sorted(out, key=lambda x: (not x["unheard"], -x["deprivation"]))


def score_wards(wards, themes):
    dpc, raw = demand_by_ward(themes, wards)
    out = []
    for w in wards:
        ns, comp = need_score(w)
        out.append({
            **w,
            "need_score": ns,
            "need_components": comp,
            "demand_per_capita": dpc[w["id"]],
            "demand_raw": raw.get(w["id"], 0),
            "submissions_total": w.get("submissions_recorded", 0),
        })
    return out
