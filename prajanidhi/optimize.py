"""The allocation engine — this is what makes PrajaNidhi a decision tool, not a
chatbot. A deterministic integer program allocates the fixed budget across a
shelf of admissible works to maximise need-weighted citizen benefit.

Uses OR-Tools CP-SAT when installed; otherwise a transparent greedy
weighted-knapsack that respects the same budget + category-cap constraints.
"""
from .config import BUDGET_LAKH, CATEGORY_CAP_FRAC, HIGH_NEED_THRESHOLD

try:
    from ortools.sat.python import cp_model
    HAS_ORTOOLS = True
except Exception:
    HAS_ORTOOLS = False


def candidate_works(scored_wards, rules):
    """Flatten each ward's candidate works and tag admissibility from the rules table."""
    works = []
    for w in scored_wards:
        for cw in w["candidate_works"]:
            adm = rules.get(cw["category"], {"admissible": False, "para": "?", "note": "unlisted"})
            works.append({
                "id": f"{w['id']}::{cw['category']}",
                "ward": w["id"], "ward_name": w["name"], "name": cw["name"],
                "category": cw["category"], "cost": cw["cost"],
                "need": w["need_score"], "pop": w["population"], "depr": w["deprivation"],
                "admissible": adm["admissible"], "para": adm["para"],
            })
    return works


def benefit(work, equity_t):
    """equity_t in [0,1]: 1 = pure need-weighted equity, 0 = pure reach."""
    return work["pop"] * (equity_t * work["need"] + (1 - equity_t) * 0.5)


def _greedy(works, budget, equity_t, cap, pinned, excluded):
    elig = [w for w in works if w["admissible"] and w["id"] not in excluded]
    pins = [w for w in elig if w["id"] in pinned]
    rest = sorted([w for w in elig if w["id"] not in pinned],
                  key=lambda w: benefit(w, equity_t) / w["cost"], reverse=True)
    funded, spent, cat_spend = list(pins), sum(w["cost"] for w in pins), {}
    for w in pins:  # pinned works are honoured even past caps — the MP overrides
        cat_spend[w["category"]] = cat_spend.get(w["category"], 0) + w["cost"]
    cap_amt = cap * budget
    for w in rest:
        if spent + w["cost"] <= budget and cat_spend.get(w["category"], 0) + w["cost"] <= cap_amt:
            funded.append(w)
            spent += w["cost"]
            cat_spend[w["category"]] = cat_spend.get(w["category"], 0) + w["cost"]
    return funded, spent


def _cpsat(works, budget, equity_t, cap, pinned, excluded):
    elig = [w for w in works if w["admissible"] and w["id"] not in excluded]
    m = cp_model.CpModel()
    x = [m.NewBoolVar(f"x{i}") for i in range(len(elig))]
    for i, w in enumerate(elig):
        if w["id"] in pinned:
            m.Add(x[i] == 1)
    m.Add(sum(x[i] * elig[i]["cost"] for i in range(len(elig))) <= budget)
    for c in set(w["category"] for w in elig):
        m.Add(sum(x[i] * elig[i]["cost"] for i in range(len(elig)) if elig[i]["category"] == c)
              <= int(cap * budget))
    m.Maximize(sum(int(benefit(elig[i], equity_t) * 100) * x[i] for i in range(len(elig))))
    solver = cp_model.CpSolver()
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None  # e.g. pins exceed budget -> let greedy honour the override
    funded = [elig[i] for i in range(len(elig)) if solver.Value(x[i]) == 1]
    return funded, sum(w["cost"] for w in funded)


def allocate(works, equity_t, budget=BUDGET_LAKH, cap=CATEGORY_CAP_FRAC,
             pinned=None, excluded=None):
    pinned, excluded = set(pinned or []), set(excluded or [])
    if HAS_ORTOOLS:
        try:
            r = _cpsat(works, budget, equity_t, cap, pinned, excluded)
            if r is not None:
                return r[0], r[1], "cp-sat"
        except Exception:
            pass
    f, s = _greedy(works, budget, equity_t, cap, pinned, excluded)
    return f, s, "greedy"


def sensitivity(works, budget=BUDGET_LAKH, cap=CATEGORY_CAP_FRAC, steps=11):
    """Run the optimiser across all equity settings; find the works that hold
    (robust core) vs the marginal tail that reshuffles. Defends the score."""
    counts, byid = {}, {w["id"]: w for w in works}
    for i in range(steps):
        funded, _, _ = allocate(works, i / (steps - 1), budget, cap)
        for w in funded:
            counts[w["id"]] = counts.get(w["id"], 0) + 1

    def info(wid):
        w = byid[wid]
        return {"id": wid, "name": w["name"], "ward": w["ward_name"],
                "cost": w["cost"], "need": w["need"], "fraction": round(counts[wid] / steps, 2)}
    core = sorted([i for i, c in counts.items() if c == steps], key=lambda i: -byid[i]["need"])
    swing = sorted([i for i, c in counts.items() if 0 < c < steps], key=lambda i: -counts[i])
    return {"steps": steps, "robust_core": [info(i) for i in core],
            "swing": [info(i) for i in swing]}


def naive_allocate(works, scored_wards, budget=BUDGET_LAKH):
    """The counterfactual: fund whoever petitions loudest, ignore need."""
    subs = {w["id"]: w["submissions_total"] for w in scored_wards}
    elig = sorted([w for w in works if w["admissible"]],
                  key=lambda w: subs.get(w["ward"], 0), reverse=True)
    funded, spent = [], 0
    for w in elig:
        if spent + w["cost"] <= budget:
            funded.append(w)
            spent += w["cost"]
    return funded, spent


def metrics(funded, scored_wards):
    fw = set(w["ward"] for w in funded)
    high = [w for w in scored_wards if w["deprivation"] >= HIGH_NEED_THRESHOLD]
    total_need = sum(w["population"] * w["deprivation"] for w in scored_wards) or 1
    cov = sum(w["population"] * w["deprivation"] for w in scored_wards if w["id"] in fw) / total_need
    return {
        "wards_funded": len(fw),
        "high_need_total": len(high),
        "high_need_funded": sum(1 for w in high if w["id"] in fw),
        "need_coverage_pct": round(cov * 100),
        "population_reached": sum(w["population"] for w in scored_wards if w["id"] in fw),
        "spent_lakh": sum(w["cost"] for w in funded),
    }
