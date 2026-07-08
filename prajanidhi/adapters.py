"""Google Cloud seams.

Real Gemini via Vertex AI (service account) when GOOGLE_CLOUD_PROJECT +
GOOGLE_APPLICATION_CREDENTIALS are set, with the AI Studio GOOGLE_API_KEY as an
automatic fallback. If neither is available (or the SDK isn't installed), every
function returns None and the pipeline uses its deterministic local logic.

    pip install google-genai
"""
import json
import os
import threading

CATEGORIES = ["water", "road", "drainage", "health", "education",
              "sanitation", "electricity", "safety"]

_clients = None  # list of (mode, client)
_clients_lock = threading.Lock()


def _build_clients():
    """Build available Gemini clients once (thread-safe): Vertex first, then API key."""
    global _clients
    if _clients is not None:
        return _clients
    with _clients_lock:
        if _clients is not None:  # another thread built it while we waited
            return _clients
        return _build_clients_locked()


def _build_clients_locked():
    global _clients
    built = []
    try:
        from google import genai
    except Exception:
        _clients = built  # SDK not installed -> offline, don't retry
        return _clients
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    key = os.environ.get("GOOGLE_API_KEY")
    if project:  # Vertex via ADC — local key file OR Cloud Run runtime service account
        try:
            built.append(("vertex", genai.Client(vertexai=True, project=project, location=location)))
        except Exception:
            pass
    if key:
        try:
            built.append(("api_key", genai.Client(api_key=key)))
        except Exception:
            pass
    _clients = built
    return _clients


def _model():
    return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


def _generate(prompt, as_json=True):
    """Try each client in order; return text, or raise the last error."""
    from google.genai import types
    cfg = types.GenerateContentConfig(
        temperature=0,
        response_mime_type="application/json" if as_json else "text/plain")
    last = None
    for _mode, c in _build_clients():
        try:
            return c.models.generate_content(model=_model(), contents=prompt, config=cfg).text
        except Exception as e:
            last = e
    if last:
        raise last
    return None


def probe():
    """Diagnostic: which AI path is actually live? -> list of (mode, ok, detail)."""
    out = []
    for mode, c in _build_clients():
        try:
            from google.genai import types
            r = c.models.generate_content(
                model=_model(), contents="Reply with just: ok",
                config=types.GenerateContentConfig(temperature=0))
            out.append((mode, True, (r.text or "").strip()[:40]))
        except Exception as e:
            out.append((mode, False, str(e)[:180]))
    if not out:
        out.append(("offline", False, "no SDK or credentials — using local fallback"))
    return out


def transcribe(audio_path, lang="te-IN"):
    """Speech -> text. SWAP: google.cloud.speech / Gemini native audio."""
    return None


def extract_demand(text):
    """Text -> structured demand via Gemini. None -> local keyword fallback."""
    if not _build_clients() or not (text or "").strip():
        return None
    prompt = (
        "You classify an Indian citizen's civic complaint for an MP's office. "
        "The text may be Telugu, Hindi or English, often mixed or romanised.\n"
        f"Pick exactly ONE category from: {', '.join(CATEGORIES)}.\n"
        'Return ONLY JSON: {"category": <one of the list>, "confidence": <0..1>, '
        '"what": <=12-word English summary, "who_benefits": <short phrase>}.\n\n'
        f"Complaint: {text}"
    )
    try:
        data = json.loads(_generate(prompt, as_json=True))
        cat = str(data.get("category", "")).lower()
        if cat not in CATEGORIES:
            return None
        return {
            "category": cat,
            "confidence": round(float(data.get("confidence", 0.8)), 2),
            "what": data.get("what", text[:90]),
            "who_benefits": data.get("who_benefits", "residents"),
        }
    except Exception:
        return None


def draft(prompt):
    """Free-text generation via Gemini (Vertex or API key). None if unavailable."""
    if not _build_clients() or not (prompt or "").strip():
        return None
    try:
        return _generate(prompt, as_json=False)
    except Exception:
        return None


def analyze_image(image_bytes, mime="image/jpeg"):
    """Gemini Vision: classify a citizen's civic-issue photo. None if unavailable."""
    if not _build_clients() or not image_bytes:
        return None
    try:
        from google.genai import types
        prompt = ("This is a photo from an Indian citizen reporting a civic problem to their MP. "
                  f"Classify it into exactly ONE category: {', '.join(CATEGORIES)}. "
                  'Return ONLY JSON: {"category": <one>, "confidence": <0..1>, '
                  '"what": <=12-word description of what the photo shows}.')
        part = types.Part.from_bytes(data=image_bytes, mime_type=mime)
        for _mode, c in _build_clients():
            try:
                r = c.models.generate_content(
                    model=_model(), contents=[prompt, part],
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
                d = json.loads(r.text)
                cat = str(d.get("category", "")).lower()
                if cat in CATEGORIES:
                    d["category"] = cat
                    d["confidence"] = round(float(d.get("confidence", 0.8)), 2)
                    return d
            except Exception:
                continue
    except Exception:
        return None
    return None


def transcribe_audio(audio_bytes, mime="audio/mpeg"):
    """Gemini native audio -> transcript. Handles Telugu/Hindi/English voice notes.
    This powers IVR and WhatsApp voice intake. None if unavailable."""
    if not _build_clients() or not audio_bytes:
        return None
    try:
        from google.genai import types
        prompt = ("Transcribe this short voice message from an Indian citizen reporting a "
                  "civic issue. It may be in Telugu, Hindi or English (often mixed). "
                  "Return ONLY the transcript text, no preamble, no translation.")
        part = types.Part.from_bytes(data=audio_bytes, mime_type=mime)
        for _mode, c in _build_clients():
            try:
                r = c.models.generate_content(
                    model=_model(), contents=[prompt, part],
                    config=types.GenerateContentConfig(temperature=0))
                t = (r.text or "").strip()
                if t:
                    return t
            except Exception:
                continue
    except Exception:
        return None
    return None


def embed(texts):
    """List[str] -> embedding vectors via Vertex/API; None -> local clustering."""
    clients = _build_clients()
    if not clients or not texts:
        return None
    model = os.environ.get("EMBED_MODEL", "text-embedding-004")
    for _mode, c in clients:
        try:
            r = c.models.embed_content(model=model, contents=list(texts))
            return [e.values for e in r.embeddings]
        except Exception:
            continue
    return None
