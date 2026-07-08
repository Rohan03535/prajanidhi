"""PrajaNidhi — end-to-end demo. Runs the full pipeline on synthetic Secunderabad
data and prints the counterfactual, an official letter, and the eval report.

    python run.py
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from prajanidhi.pipeline import build_state
from prajanidhi.letter import generate_letter
from prajanidhi.evaluate import run as run_eval

BAR = "=" * 74


def hr(title):
    print(f"\n{BAR}\n  {title}\n{BAR}")


def main():
    st = build_state(equity_t=1.0)
    wards = {w["id"]: w for w in st["wards"]}
    ours_f = {w["ward"]: w for w in st["ours"]["funded"]}
    naive_f = {w["ward"]: w for w in st["naive"]["funded"]}

    hr("PRAJANIDHI  ·  Secunderabad PC  ·  Budget Rs 5.00 crore")
    ik = st["intake"]
    print(f"  Intake: {ik['raw']} raw submissions -> {ik['unique']} unique "
          f"({ik['duplicates']} duplicate(s) collapsed, {len(ik['quarantined'])} quarantined)")
    for q in ik["quarantined"]:
        print(f"    [QUARANTINE:{q['reason']:>16}] {q['id']}: {q['raw_text']}")
    if st["inadmissible"]:
        for w in st["inadmissible"]:
            print(f"    [AUTO-REJECT admissibility para {w['para']}] "
                  f"{w['ward_name']}: {w['name']} ({w['category']})")

    hr("THEMES  (clustered citizen demand)")
    for t in st["themes"][:8]:
        print(f"  {wards[t['ward']]['name']:<14} {t['category']:<11} x{t['count']:<2}  \"{t['sample'][:48]}\"")

    hr("THE COUNTERFACTUAL  ·  same Rs 5 cr, sorted by deprivation (neediest first)")
    print(f"  {'Ward':<14}{'Depr':>5}{'Need':>6}   {'Loudest-wins':<26}{'PrajaNidhi (equity)'}")
    print(f"  {'-'*13:<14}{'----':>5}{'-----':>6}   {'-'*24:<26}{'-'*22}")
    for w in sorted(st["wards"], key=lambda x: x["deprivation"], reverse=True):
        n = naive_f.get(w["id"])
        o = ours_f.get(w["id"])
        ns = f"Rs {n['cost']:>2}L {n['name'][:16]}" if n else "-- not funded"
        os_ = f"Rs {o['cost']:>2}L {o['name'][:18]}" if o else "-- not funded"
        flag = "  <-- high-need, unheard" if (w["deprivation"] >= 0.65 and not n) else ""
        print(f"  {w['name']:<14}{w['deprivation']:>5.2f}{w['need_score']:>6.2f}   {ns:<26}{os_}{flag}")

    mn, mo = st["naive"]["metrics"], st["ours"]["metrics"]
    hr("SCORECARD")
    def row(label, a, b, unit="", note=""):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            d = b - a
            note = "same" if d == 0 else (f"+{d}" if d > 0 else f"{d}") + " vs naive"
        print(f"  {label:<28}{str(a)+unit:>10}{str(b)+unit:>12}   ({note})")
    print(f"  {'metric':<28}{'LOUDEST':>10}{'PRAJANIDHI':>12}")
    row("Wards funded", mn["wards_funded"], mo["wards_funded"])
    row("High-need wards funded", f"{mn['high_need_funded']}/{mn['high_need_total']}",
        f"{mo['high_need_funded']}/{mo['high_need_total']}",
        note=f"+{mo['high_need_funded']-mn['high_need_funded']} high-need wards")
    row("Need-coverage score", mn["need_coverage_pct"], mo["need_coverage_pct"], "%")
    row("Population reached", mn["population_reached"], mo["population_reached"], "k")
    print(f"\n  optimiser: {st['algo']}   |   spent: Rs {mo['spent_lakh']}L of {st['budget_lakh']}L")

    hr("THE LENS  (high-need wards the loudest-wins process leaves with nothing)")
    missed = [w for w in st["wards"] if w["deprivation"] >= 0.65 and w["id"] not in naive_f]
    for w in sorted(missed, key=lambda x: -x["deprivation"]):
        print(f"  {w['name']:<14} deprivation {w['deprivation']:.2f} · "
              f"{w['submissions_total']} submissions · need {w['need_score']:.2f} · Rs 0 last cycle")
    print("  -> not a grade of the office; a lens on what a data-blind process cannot see.")

    # official letter for the highest-need funded work
    top = max(st["ours"]["funded"], key=lambda w: w["need"])
    path, _ = generate_letter(top, wards[top["ward"]], st["themes"])
    hr("DEPLOYABILITY  ·  auto-generated official recommendation letter")
    print(f"  Written: {path}  (for '{top['name']}' in {top['ward_name']})")

    hr("EVAL HARNESS  (the anti-wrapper proof)")
    ev = run_eval()
    print(f"  Extraction accuracy   : {ev['extraction_accuracy']*100:.0f}%  (n={ev['extraction_n']})")
    print(f"  Adversarial quarantine: {ev['adversarial_quarantined']}/{ev['adversarial_total']} "
          f"({(ev['quarantine_rate'] or 0)*100:.0f}%)  <- prompt-injection & spam caught")
    print("  Calibration (confidence -> empirical accuracy):")
    for conf, cell in ev["calibration"].items():
        print(f"      conf {conf:<4} -> {cell['empirical_acc']*100:>3.0f}% correct  (n={cell['n']})")
    if ev["misclassifications"]:
        for text, exp, got in ev["misclassifications"]:
            print(f"      miss: \"{text[:40]}\" expected {exp}, got {got}")
    print(f"\n{BAR}\n  \"The MP stays the decision-maker. We make the decision defensible.\"\n{BAR}\n")


if __name__ == "__main__":
    main()
