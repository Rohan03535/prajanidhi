"""End-to-end orchestration. build_state() runs the whole pipeline and returns a
JSON-serialisable snapshot used by both run.py (CLI) and serve.py (dashboard API).
"""
from .config import load_wards, load_submissions, load_rules
from .guardrails import screen, dedup
from .extract import extract
from .cluster import cluster
from .score import score_wards, voice_equity
from .optimize import candidate_works, allocate, naive_allocate, metrics
from .impact import project_impact
from . import store


def _all_submissions():
    """Seed submissions + anything submitted live through the dashboard."""
    return load_submissions() + store.get_live_submissions()


def processed_submissions():
    """Every submission with its guardrail status + extracted demand — for the intake feed."""
    out = []
    for s in _all_submissions():
        ok, reason = screen(s)
        out.append({
            **s,
            "status": "accepted" if ok else "quarantined",
            "reason": reason,
            "demand": extract(s) if ok else None,
        })
    return out


def process_submissions():
    kept, quarantined = [], []
    for s in _all_submissions():
        ok, reason = screen(s)
        if ok:
            kept.append(s)
        else:
            quarantined.append({"id": s.get("id"), "reason": reason,
                                "raw_text": s.get("raw_text", "")[:80]})
    unique, duplicates = dedup(kept)
    records = [(s, extract(s)) for s in unique]
    themes = cluster(records)
    return {
        "themes": themes, "quarantined": quarantined, "duplicates": duplicates,
        "raw_count": len(kept) + len(quarantined), "unique_count": len(unique),
    }


def _scored_and_works():
    proc = process_submissions()
    scored = score_wards(load_wards(), proc["themes"])
    works = candidate_works(scored, load_rules())
    decisions = store.get_decisions()
    for w in works:
        w["status"] = decisions.get(w["id"], {}).get("status", "pending")
    return scored, works, proc


def build_state(equity_t=1.0, pinned=None, excluded=None, budget=500):
    scored, works, proc = _scored_and_works()
    ours, ours_spent, algo = allocate(works, equity_t, budget=budget,
                                      pinned=pinned, excluded=excluded)
    fids = set(w["id"] for w in ours)
    for w in works:
        w["funded"] = w["id"] in fids
    naive, naive_spent = naive_allocate(works, scored, budget=budget)
    return {
        "budget_lakh": budget, "equity_t": equity_t, "algo": algo,
        "pinned": list(pinned or []), "excluded": list(excluded or []),
        "wards": scored, "themes": proc["themes"], "voice_equity": voice_equity(scored),
        "ours":  {"funded": ours,  "spent": ours_spent,  "metrics": metrics(ours, scored),
                  "impact": project_impact(ours, scored)},
        "naive": {"funded": naive, "spent": naive_spent, "metrics": metrics(naive, scored),
                  "impact": project_impact(naive, scored)},
        "intake": {
            "raw": proc["raw_count"], "unique": proc["unique_count"],
            "quarantined": proc["quarantined"], "duplicates": len(proc["duplicates"]),
        },
        "inadmissible": [w for w in works if not w["admissible"]],
        "all_works": works,
    }


def sensitivity_report():
    _scored, works, _proc = _scored_and_works()
    from .optimize import sensitivity
    return sensitivity(works)


LIFECYCLE_STAGES = ["approved", "sanctioned", "in_progress", "completed"]


def lifecycle_report():
    """Track each acted-on work through recommend -> sanction -> execute -> complete,
    with a live utilisation %. Answers the CAG finding on unspent funds + untracked assets."""
    _s, works, _p = _scored_and_works()
    wmap = {w["id"]: w for w in works}
    decisions = store.get_decisions()
    stages = {s: [] for s in LIFECYCLE_STAGES}
    for wid, dec in decisions.items():
        st = dec.get("status")
        if st in stages and wid in wmap:
            stages[st].append({**wmap[wid], "since": dec.get("ts"), "status": st})
    total = sum(w["cost"] for lst in stages.values() for w in lst)
    completed = sum(w["cost"] for w in stages["completed"])
    in_flight = sum(w["cost"] for w in stages["sanctioned"] + stages["in_progress"])
    return {
        "stages": stages,
        "total_value": total, "completed_value": completed, "in_flight_value": in_flight,
        "utilisation_pct": round(completed / total * 100) if total else 0,
        "count": sum(len(v) for v in stages.values()),
    }


def find_work(work_id, equity_t=1.0):
    """Locate a candidate work + surrounding state by id (for letters / decisions)."""
    scored, works, proc = _scored_and_works()
    ward_by_id = {w["id"]: w for w in scored}
    for w in works:
        if w["id"] == work_id:
            return w, ward_by_id.get(w["ward"]), proc["themes"]
    return None, None, proc["themes"]
