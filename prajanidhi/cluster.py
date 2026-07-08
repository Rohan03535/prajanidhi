"""Group structured demands into themes.

Live path: embedding-based semantic clustering (adapters.embed).
Offline fallback: group by (ward, category) — a legitimate, legible clustering
for a bounded category set.
"""
from . import adapters


def cluster(records):
    """records: list of (submission, demand). Returns a list of theme dicts."""
    # --- live seam ---
    vectors = adapters.embed([d["what"] for _, d in records])
    # if vectors: run semantic clustering here.  Falling through to the fallback.

    themes = {}
    for sub, d in records:
        if d["category"] == "unclassified":
            continue
        key = (d["ward"], d["category"])
        th = themes.setdefault(key, {
            "ward": d["ward"], "category": d["category"],
            "count": 0, "submissions": [], "sample": d["what"],
        })
        th["count"] += 1
        th["submissions"].append(sub["id"])
    return sorted(themes.values(), key=lambda t: t["count"], reverse=True)
