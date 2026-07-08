# Data provenance — what is real vs modelled

Honesty is a feature (Law 2). This states exactly what in the demo is real and
what is a placeholder, so nothing synthetic is ever presented as real.

## Real (verified)
- **Constituency:** Secunderabad Parliamentary Constituency.
- **Sitting MP:** G. Kishan Reddy (BJP), Union Minister — won 2024 by 49,944 votes
  (source: ETV Bharat / Wikipedia).
- **Assembly segments:** Musheerabad, Secunderabad, Amberpet, Khairatabad,
  Jubilee Hills, Sanatnagar, Nampally.
- **Ward names:** real Hyderabad localities (Marredpally, Musheerabad, Sitaphalmandi,
  Tarnaka, Bholakpur, Ramgopalpet, etc.).
- **MPLADS entitlement:** ₹5 crore/year per MP (Ministry of Statistics & PI).
- **Admissibility rules:** categories map to the real MPLADS Guidelines; **paragraph
  numbers are placeholders marked `verified:false`** in `mplads_rules.json` and MUST
  be checked against the official Guidelines PDF before any real dispatch.
- **AI pipeline & optimiser:** real — Vertex AI Gemini (extraction, Vision, voice,
  letters) + OR-Tools CP-SAT allocation. Nothing simulated.

## Modelled (placeholder — clearly synthetic)
- **Per-ward figures** — deprivation index, facility-gap, past-spend, population,
  and submission counts are illustrative placeholders, **not** real Census/GHMC/UDISE+
  values. They exist so the live prototype has something to optimise over.
- **Citizen submissions** in `submissions.json` are synthetic-but-realistic samples.
  Live submissions (WhatsApp/voice/web/photo) are real.

## The remaining data task (W0 pressure test)
To make ward figures real, swap `prajanidhi/data/wards.json` for a join of:
- GHMC / Telangana open data — ward population, SC/ST %, literacy
  (https://data.telangana.gov.in)
- Census 2011 ward/locality amenities (https://censusindia.gov.in)
- UDISE+ school locations (https://udiseplus.gov.in)
- MPLADS past works — recommended/sanctioned/spent
  (https://mplads.gov.in, https://mplads.mospi.gov.in)

Everything else in the app already runs on real AI; only these numbers are the
last swap from modelled to real.
