"""Tiny JSON-file persistence for human-in-the-loop state: approve/reject
decisions, the audit log, and live-submitted citizen demands.

Stands in for Firestore in the offline build. SWAP: back these with Firestore
collections (decisions, audit, submissions) in production.
"""
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / "state"
STATE.mkdir(exist_ok=True)
_lock = threading.Lock()


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _read(name, default):
    p = STATE / name
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return default


def _write(name, data):
    (STATE / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# --- decisions ---------------------------------------------------------------
def get_decisions():
    return _read("decisions.json", {})


def set_decision(work_id, status, actor, note=""):
    with _lock:
        d = get_decisions()
        d[work_id] = {"status": status, "actor": actor, "note": note, "ts": _now()}
        _write("decisions.json", d)
    add_audit(actor, f"{status.upper()} work", f"{work_id} {note}".strip())
    return d[work_id]


# --- audit log ---------------------------------------------------------------
def get_audit():
    return _read("audit.json", [])


def add_audit(actor, action, detail=""):
    with _lock:
        a = get_audit()
        a.insert(0, {"ts": _now(), "actor": actor, "action": action, "detail": detail})
        _write("audit.json", a[:250])


# --- live citizen submissions ------------------------------------------------
def get_live_submissions():
    return _read("submissions_live.json", [])


def add_submission(sub):
    with _lock:
        s = get_live_submissions()
        s.append(sub)
        _write("submissions_live.json", s)
    add_audit(sub.get("channel", "web"), "new submission", f"{sub.get('id')} ({sub.get('ward_hint')})")
    return sub


def reset():
    for f in ("decisions.json", "audit.json", "submissions_live.json"):
        p = STATE / f
        if p.exists():
            p.unlink()
