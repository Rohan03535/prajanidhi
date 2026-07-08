"""One-click official MPLADS recommendation letter — the deployability artifact.

The document an MP office actually sends to the District Authority: work,
estimated cost, executing-agency slot, justification citing citizen demand +
data, and a paragraph-level admissibility reference.
"""
from datetime import date
from pathlib import Path

from . import adapters


def _ai_justification(work, n_sub, samples):
    """Gemini-drafted justification; falls back to a templated line offline."""
    para = adapters.draft(
        "Write a formal 2-3 sentence justification (neutral government tone, no preamble, "
        "no markdown) for recommending the work below under India's MPLADS scheme.\n"
        f"Work: {work['name']} ({work['category']}) in {work['ward_name']} ward.\n"
        f"Grounds: {n_sub} citizen submissions; ward need-score {work['need']:.2f}; "
        f"deprivation index {work['depr']:.2f}; population {work['pop']} thousand.\n"
        f"Sample citizen voices: {samples or 'various local reports'}."
    )
    if para:
        return " ".join(para.strip().split())
    return ("This work addresses a documented, under-served local need evidenced by citizen "
            "demand and ward-level deprivation data, consistent with MPLADS objectives.")


def generate_letter(work, ward, themes, out_dir="output", ref_no="PN/SEC/2026/001"):
    supporting = [t for t in themes if t["ward"] == work["ward"] and t["category"] == work["category"]]
    n_sub = sum(t["count"] for t in supporting)
    sub_ids = [sid for t in supporting for sid in t["submissions"]]
    samples = "; ".join(t.get("sample", "") for t in supporting[:3])[:280]
    narrative = _ai_justification(work, n_sub, samples)

    text = f"""\
                          RECOMMENDATION UNDER MPLADS
              Member of Parliament Local Area Development Scheme

Ref No: {ref_no}                                        Date: {date.today():%d %B %Y}

To,
    The District Collector / District Authority,
    Hyderabad District, Telangana.

Subject: Recommendation of work under MPLADS — {work['ward_name']} ward.

Sir/Madam,

    I recommend the following work for sanction under my MPLADS entitlement
    for the Secunderabad Parliamentary Constituency:

    Work            : {work['name']}
    Location        : {work['ward_name']} (GHMC ward)
    Category        : {work['category'].title()}
    Estimated cost  : Rs {work['cost']:.2f} lakh
    Executing agency: __________________________ (to be nominated by District Authority)

    Admissibility   : Admissible under MPLADS Guidelines para {work['para']}
                      [PLACEHOLDER paragraph reference — verify against the
                       official MPLADS Guidelines 2023 PDF before dispatch].

JUSTIFICATION (evidence-grounded):
    {narrative}

    - Citizen demand : {n_sub} citizen submission(s) recorded for this need in
                       {work['ward_name']} via IVR / WhatsApp / web intake.
    - Objective need : ward need-score {work['need']:.2f} (deprivation
                       {work['depr']:.2f}); population {work['pop']} thousand.
    - Evidence refs  : {', '.join(sub_ids) if sub_ids else 'see intake register'}

    This recommendation is advisory. Final sanction rests with the District
    Authority per MPLADS procedure.

                                                     Yours faithfully,

                                                     ( Member of Parliament )
                                                     Secunderabad
"""
    Path(out_dir).mkdir(exist_ok=True)
    path = Path(out_dir) / f"recommendation_{work['ward']}_{work['category']}.txt"
    path.write_text(text, encoding="utf-8")
    return str(path), text
