"""Central config + data loaders."""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data"

BUDGET_LAKH = 500                 # MPLADS annual entitlement: Rs 5.00 crore
CATEGORY_CAP_FRAC = 0.45          # no single category may exceed 45% of the budget
HIGH_NEED_THRESHOLD = 0.65        # deprivation index at/above which a ward is "high-need"
NEED_WEIGHTS = {                  # exposed on screen; the MP can re-weight or overrule
    "deprivation": 0.45,
    "facility_gap": 0.35,
    "recency": 0.20,              # applied to (1 - past_spend_norm): under-funded wards rank up
}


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def load_wards():        return _load("wards.json")
def load_submissions(): return _load("submissions.json")
def load_rules():       return _load("mplads_rules.json")
def load_eval_set():    return _load("eval_set.json")
