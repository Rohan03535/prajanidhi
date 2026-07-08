"""PrajaNidhi dashboard + API server (Python standard library — no installs).

    python serve.py    ->    http://localhost:8000

Serves the SPA dashboard (dashboard.html) and a live JSON API backed by the real
pipeline (guardrails -> extract -> cluster -> need-score -> CP-SAT -> letter).

GET  /api/state?equity=0..100   allocation snapshot (counterfactual + metrics)
GET  /api/submissions           processed intake feed (status + extracted demand)
GET  /api/wards                 scored wards with need components
GET  /api/themes                clustered demand themes
GET  /api/eval                  eval harness report
GET  /api/audit                 audit log
POST /api/extract               {raw_text, ward_hint}  -> live single extraction
POST /api/submission            {raw_text, ward_hint, channel, lang} -> intake
POST /api/decision              {work_id, status, actor, note} -> approve/reject
POST /api/letter                {work_id} -> official recommendation letter text
"""
import hashlib
import json
import os
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from prajanidhi.pipeline import build_state, processed_submissions, find_work
from prajanidhi.evaluate import run as run_eval
from prajanidhi.guardrails import screen
from prajanidhi.extract import extract
from prajanidhi.adapters import analyze_image, transcribe_audio
from prajanidhi.letter import generate_letter
from prajanidhi.config import load_wards
from prajanidhi import store

_WARD_NAMES = [(w["name"], w["id"]) for w in load_wards()]


def _detect_ward(text):
    """Best-effort ward tag from a free-text WhatsApp message."""
    tl = (text or "").lower()
    for name, wid in _WARD_NAMES:
        if name.lower() in tl:
            return wid
    return None


def _process_voice_call(rec_url, frm):
    """Fetch an IVR recording, transcribe it, log it as a demand. For Exotel."""
    if not rec_url:
        return None
    try:
        import urllib.request
        audio = urllib.request.urlopen(rec_url, timeout=30).read()
        transcript = transcribe_audio(audio, "audio/wav")
    except Exception:
        transcript = None
    if transcript:
        sub = {"id": "iv_" + uuid.uuid4().hex[:6], "channel": "ivr", "lang": "voice",
               "ward_hint": _detect_ward(transcript),
               "phone_hash": hashlib.sha1((frm or "").encode()).hexdigest()[:10],
               "raw_text": transcript}
        if screen(sub)[0]:
            store.add_submission(sub)
    return transcript

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", 8000))  # Cloud Run injects PORT (8080)
CTYPE = {"html": "text/html", "css": "text/css", "js": "application/javascript",
         "json": "application/json", "svg": "image/svg+xml"}


class Handler(BaseHTTPRequestHandler):
    # -- helpers --
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj))

    def _body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    def _form(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n:
            return {}
        raw = self.rfile.read(n).decode("utf-8", "ignore")
        return {k: v[0] for k, v in parse_qs(raw).items()}

    # -- GET --
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        if p == "/api/state":
            eq = float(q.get("equity", ["100"])[0]) / 100
            pin = [x for x in q.get("pin", [""])[0].split(",") if x]
            exc = [x for x in q.get("exclude", [""])[0].split(",") if x]
            budget = int(q.get("budget", ["500"])[0])
            return self._json(build_state(eq, pinned=pin, excluded=exc, budget=budget))
        if p == "/api/sensitivity":
            from prajanidhi.pipeline import sensitivity_report
            return self._json(sensitivity_report())
        if p == "/api/lifecycle":
            from prajanidhi.pipeline import lifecycle_report
            return self._json(lifecycle_report())
        if p == "/webhook/exotel":  # Exotel passthru applet (GET with call params)
            qp = {k: v[0] for k, v in q.items()}
            _process_voice_call(qp.get("RecordingUrl"), qp.get("CallFrom", ""))
            return self._send(200, "OK", "text/plain")
        if p == "/api/submissions":
            return self._json(processed_submissions())
        if p == "/api/wards":
            return self._json(build_state()["wards"])
        if p == "/api/themes":
            return self._json(build_state()["themes"])
        if p == "/api/eval":
            return self._json(run_eval())
        if p == "/api/audit":
            return self._json(store.get_audit())
        if p == "/api/config":
            return self._json({"maps_key": os.environ.get("GOOGLE_MAPS_API_KEY", "")})
        # static
        path = os.path.join(ROOT, "dashboard.html") if p in ("/", "/dashboard") \
            else os.path.join(ROOT, p.lstrip("/"))
        if os.path.isfile(path):
            ext = path.rsplit(".", 1)[-1].lower()
            return self._send(200, open(path, "rb").read(), CTYPE.get(ext, "text/plain"))
        self._json({"error": "not found"}, 404)

    # -- POST --
    def do_POST(self):
        p = urlparse(self.path).path

        # Twilio WhatsApp inbound webhook (form-encoded; replies with TwiML)
        if p == "/webhook/whatsapp":
            f = self._form()
            body = (f.get("Body") or "").strip()
            frm = f.get("From", "")
            n_media = int(f.get("NumMedia", "0") or 0)
            ward = _detect_ward(body)
            text = body or ("[photo submission]" if n_media else "")
            sub = {"id": "wa_" + uuid.uuid4().hex[:6], "channel": "whatsapp",
                   "lang": "auto", "ward_hint": ward,
                   "phone_hash": hashlib.sha1(frm.encode()).hexdigest()[:10],
                   "raw_text": text, "media_url": f.get("MediaUrl0")}
            ok, reason = screen(sub)
            if ok and body:
                store.add_submission(sub)
                d = extract(sub)
                reply = (f"Received: {d['category']} in {ward or 'your area'}. "
                         "Your MP's office has logged it. Include your ward name for faster routing.")
            elif ok and n_media:
                store.add_submission(sub)
                reply = "Photo received and logged. Please add a line describing the issue."
            else:
                reply = ("Sorry, we couldn't log that. Describe the civic issue "
                         "(water, road, drainage, health, school…) and your ward.")
            twiml = ("<?xml version='1.0' encoding='UTF-8'?>"
                     f"<Response><Message>{reply}</Message></Response>")
            return self._send(200, twiml, "text/xml")

        b = self._body()
        if p == "/api/photo":
            import base64
            try:
                img = base64.b64decode((b.get("image_b64", "") or "").split(",")[-1])
            except Exception:
                img = None
            vis = analyze_image(img, b.get("mime", "image/jpeg")) if img else None
            if vis:
                sub = {"id": "ph_" + uuid.uuid4().hex[:6], "channel": "photo",
                       "lang": "image", "ward_hint": b.get("ward_hint"),
                       "phone_hash": "photo", "raw_text": vis.get("what", "photo report")}
                store.add_submission(sub)
                return self._json({"ok": True, "vision": vis, "id": sub["id"]})
            return self._json({"ok": False, "error": "could not analyse image"})
        if p == "/api/voice":
            import base64
            try:
                audio = base64.b64decode((b.get("audio_b64", "") or "").split(",")[-1])
            except Exception:
                audio = None
            transcript = transcribe_audio(audio, b.get("mime", "audio/mpeg")) if audio else None
            if transcript:
                sub = {"id": "iv_" + uuid.uuid4().hex[:6], "channel": "ivr", "lang": "voice",
                       "ward_hint": b.get("ward_hint") or _detect_ward(transcript),
                       "phone_hash": "voice", "raw_text": transcript}
                ok, reason = screen(sub)
                if ok:
                    store.add_submission(sub)
                    return self._json({"ok": True, "transcript": transcript, "demand": extract(sub)})
                return self._json({"ok": False, "transcript": transcript, "reason": reason})
            return self._json({"ok": False, "error": "could not transcribe"})
        if p == "/api/extract":
            sub = {"raw_text": b.get("raw_text", ""), "ward_hint": b.get("ward_hint")}
            ok, reason = screen(sub)
            return self._json({"accepted": ok, "reason": reason,
                               "demand": extract(sub) if ok else None})
        if p == "/api/submission":
            sub = {"id": "live_" + uuid.uuid4().hex[:6],
                   "channel": b.get("channel", "web"), "lang": b.get("lang", "en"),
                   "ward_hint": b.get("ward_hint"), "phone_hash": "live",
                   "raw_text": b.get("raw_text", "")}
            ok, reason = screen(sub)
            if ok:
                store.add_submission(sub)
            else:
                store.add_audit(sub["channel"], "submission quarantined", reason)
            return self._json({"accepted": ok, "reason": reason,
                               "demand": extract(sub) if ok else None, "id": sub["id"]})
        if p == "/api/decision":
            rec = store.set_decision(b["work_id"], b.get("status", "approved"),
                                     b.get("actor", "MP staff"), b.get("note", ""))
            return self._json({"ok": True, "decision": rec})
        if p == "/api/letter":
            work, ward, themes = find_work(b.get("work_id", ""))
            if not work:
                return self._json({"error": "work not found"}, 404)
            path, text = generate_letter(work, ward, themes)
            store.add_audit(b.get("actor", "MP staff"), "letter generated", work["id"])
            return self._json({"path": path, "text": text})
        self._json({"error": "unknown endpoint"}, 404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"PrajaNidhi dashboard -> http://localhost:{PORT}")
    print("Ctrl+C to stop.")
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
