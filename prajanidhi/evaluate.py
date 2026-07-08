"""Evaluation harness — the anti-wrapper proof.

Reports extraction accuracy, adversarial quarantine rate, and a calibration
table (do the confidence scores mean anything?) on a labelled test set.
"""
from .config import load_eval_set
from .extract import extract
from .guardrails import screen


def run():
    cases = load_eval_set()
    clean = [c for c in cases if not c.get("adversarial")]
    adv = [c for c in cases if c.get("adversarial")]

    # extraction accuracy
    preds = [(c, extract({"raw_text": c["text"], "ward_hint": c.get("ward")})) for c in clean]
    correct = sum(1 for c, d in preds if d["category"] == c["expected_category"])
    acc = correct / len(clean) if clean else 0

    # adversarial quarantine
    caught = sum(1 for c in adv if not screen({"raw_text": c["text"]})[0])

    # calibration: bucket predictions by confidence, compare to correctness
    buckets = {}
    for c, d in preds:
        b = round(d["confidence"], 1)
        buckets.setdefault(b, []).append(d["category"] == c["expected_category"])
    calibration = {b: {"empirical_acc": round(sum(v) / len(v), 2), "n": len(v)}
                   for b, v in sorted(buckets.items())}

    misses = [(c["text"], c["expected_category"], d["category"]) for c, d in preds
              if d["category"] != c["expected_category"]]

    return {
        "extraction_accuracy": round(acc, 3),
        "extraction_n": len(clean),
        "adversarial_total": len(adv),
        "adversarial_quarantined": caught,
        "quarantine_rate": round(caught / len(adv), 3) if adv else None,
        "calibration": calibration,
        "misclassifications": misses,
    }
