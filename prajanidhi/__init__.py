"""PrajaNidhi — evidence-grounded MPLADS constituency development planning.

Pipeline:  intake -> guardrails -> extract -> cluster -> need-score
           -> optimise (CP-SAT) -> official letter,  wrapped by an eval harness.

The core runs on the Python standard library (no installs). Live Google Cloud
calls sit behind adapters.py and fall back to deterministic local logic, so the
whole thing runs offline. See README.md for the SWAP seams.
"""
__version__ = "0.1.0"


def _load_dotenv():
    """Load repo-root .env into the environment (no external dependency)."""
    import os
    from pathlib import Path
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()
