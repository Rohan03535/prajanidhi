# PrajaNidhi (प्रजानिधि)

**Evidence-grounded MPLADS constituency development planning.**
Turns messy multilingual citizen input + public data into an optimised,
auditable ₹5-crore works plan — where even the ward without a single smartphone
gets counted.

> The MP stays the decision-maker. We make the decision defensible.

Hackathon: *Build with AI: Code for Communities* (Google Cloud) — Track 1.
Strategy is frozen in [SCOPE.md](SCOPE.md); parked items in [PARKED.md](PARKED.md).

---

## What runs today (no installs, offline)

```bash
python run.py      # full pipeline end-to-end + eval report, prints to console
python serve.py    # dashboard at http://localhost:8000 + live JSON API
```

`run.py` executes the real pipeline on synthetic Secunderabad data:

```
intake → guardrails → extract → cluster → need-score → OPTIMISE (CP-SAT) → letter
                                                                    └ eval harness
```

It prints: the quarantine/dedup/auto-reject log, clustered themes, **the
counterfactual** (loudest-wins vs equity, same ₹5 cr), the scorecard, the lens,
an auto-generated official recommendation letter (`output/`), and the eval
report (extraction accuracy, adversarial quarantine rate, calibration curve).

The **counterfactual dashboard** ([prajanidhi-counterfactual.html](prajanidhi-counterfactual.html))
is a standalone visual; `serve.py` also feeds it live state from the real
optimiser at `/api/state?equity=<0..100>`.

## The three laws (from SCOPE.md)
1. **AI perceives → OR allocates → Human decides.** Gemini only understands
   messy input; a deterministic integer program (OR-Tools CP-SAT) does the
   allocation; the MP sets values (equity dial) and approves everything.
2. **Nothing fake presented as real.** Synthetic data is labelled. Rule
   paragraph refs are marked `verified: false` — **verify them against the
   official MPLADS Guidelines PDF before any real use.**
3. **Scope is frozen.** Build only the MUST list; refuse PARKED items.

## Architecture

| File | Role |
|---|---|
| `prajanidhi/guardrails.py` | Prompt-injection quarantine, spam filter, dedup |
| `prajanidhi/extract.py` | Text → structured demand (multilingual keyword fallback + Gemini seam) |
| `prajanidhi/cluster.py` | Demands → themes (embedding seam + category fallback) |
| `prajanidhi/score.py` | Ward need-score; components exposed; loudness population-normalised |
| `prajanidhi/optimize.py` | CP-SAT knapsack under budget + category caps; greedy fallback; naive baseline |
| `prajanidhi/letter.py` | One-click official MPLADS recommendation letter |
| `prajanidhi/evaluate.py` | Extraction accuracy, adversarial quarantine, calibration |
| `prajanidhi/adapters.py` | **Google Cloud SWAP seams** (STT / Gemini / embeddings) |
| `prajanidhi/pipeline.py` | End-to-end orchestration → JSON state |
| `prajanidhi/data/*.json` | Synthetic ward spine, submissions, rules table, eval set |

## To go live (the SWAP seams)
Everything below is stubbed to return `None` so the app runs offline. Fill in
the bodies in `prajanidhi/adapters.py` and set `GOOGLE_API_KEY`:

- `transcribe()` → Cloud Speech-to-Text (IVR / WhatsApp voice notes)
- `extract_demand()` → Vertex AI / Gemini structured extraction
- `embed()` → text-embedding-004 for semantic clustering

Then swap the synthetic JSON in `prajanidhi/data/` for the **real data spine**
(MPLADS works history + GHMC/Census ward demographics + UDISE+) — this is the
W0 data pressure test and the highest-risk item.

```bash
pip install -r requirements.txt   # ortools + google-genai + google-cloud-speech
```

## Honest status
This is the **runnable backbone**, not a finished product. Real intake (Exotel
IVR, Twilio WhatsApp), the deployed Cloud Run URL, and the real joined
Secunderabad data are not here yet — they need keys, a phone number, billing,
and the data pressure test. The algorithms, pipeline, and eval harness are real
and run today.
