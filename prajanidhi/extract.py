"""Raw multilingual text -> structured demand.

Live path: Gemini with a JSON schema (adapters.extract_demand).
Offline fallback: a multilingual keyword classifier with a confidence score
(strength of match) so the eval harness can plot a calibration curve.
"""
from . import adapters

# Keywords across English / romanised Hindi-Telugu / native script.
CATEGORY_KEYWORDS = {
    "water":      ["water", "drinking water", "neeru", "నీళ్ళు", "paani", "pani",
                   "पानी", "borewell", "bore", "tap", "nal", "nalla", "pipeline"],
    "road":       ["road", "రోడ్డు", "सड़क", "sadak", "rasta", "raste", "pothole",
                   "gaddalu", "footpath", "resurfac"],
    "drainage":   ["drain", "drainage", "sewer", "sewage", "nala", "gutter",
                   "overflow", "kaluva", "water logging"],
    "health":     ["hospital", "phc", "clinic", "health", "dawakhana", "doctor",
                   "medicine", "ఆసుపత్రి", "अस्पताल", "patient"],
    "education":  ["school", "college", "teacher", "study", "students", "पाठशाला",
                   "పాఠశాల", "विद्यालय", "padhai"],
    "sanitation": ["toilet", "garbage", "cleaning", "safai", "waste", "dustbin",
                   "sanitation", "kachra"],
    "electricity":["current", "power", "bijli", "vidyut", "electricity", "transformer"],
    "safety":     ["streetlight", "street light", "dark", "unsafe", "crime",
                   "police", "cctv", "safety"],
}


# cache text -> extracted demand (minus ward) so each submission is understood
# once, then reused — keeps the dashboard fast and the Gemini quota low. Backed
# to disk so server restarts don't re-hit the model.
import json as _json
from pathlib import Path as _Path

_CACHE_FILE = _Path(__file__).resolve().parent.parent / "state" / "extract_cache.json"
_SEED_FILE = _Path(__file__).resolve().parent / "data" / "extract_cache_seed.json"
try:
    if _CACHE_FILE.exists():                       # runtime cache (local dev)
        _cache = _json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
    elif _SEED_FILE.exists():                       # warm seed shipped with the package
        _cache = _json.loads(_SEED_FILE.read_text(encoding="utf-8"))
    else:
        _cache = {}
except Exception:
    _cache = {}


def _save_cache():
    try:
        _CACHE_FILE.parent.mkdir(exist_ok=True)
        _CACHE_FILE.write_text(_json.dumps(_cache, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _fallback(text):
    tl = text.lower()
    best, hits = None, 0
    for cat, kws in CATEGORY_KEYWORDS.items():
        h = sum(1 for k in kws if k.lower() in tl)
        if h > hits:
            hits, best = h, cat
    confidence = min(0.95, 0.5 + 0.15 * hits) if best else 0.2
    return {"category": best or "unclassified", "confidence": round(confidence, 2),
            "what": text[:90], "who_benefits": "residents"}


def extract(sub):
    text = sub.get("raw_text", "") or ""
    ward = sub.get("ward_hint")
    if text not in _cache:
        live = adapters.extract_demand(text)          # Gemini (Vertex) if configured
        _cache[text] = live if live else _fallback(text)   # else local fallback
        _save_cache()
    out = dict(_cache[text])
    out["ward"] = ward
    return out
