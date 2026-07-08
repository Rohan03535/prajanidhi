# PrajaNidhi — SCOPE (FROZEN)

> The MUST list below IS the product. Nothing outside it gets built without a
> **green weekly gate + M4 sign-off**. Claude Code must refuse to build anything
> in `PARKED.md`.

## The Three Laws
1. **AI perceives → OR allocates → Human decides.** The demo must never read as
   "the algorithm decides." The MP sets values (slider) and approves everything.
2. **Nothing fake presented as real.** Synthetic data carries `synthetic: true`.
   Every citation is verified. If we didn't build it, we don't demo it.
3. **Scope is frozen.** Unfreeze requires the current week's gate green + M4 veto-holder approval.

## Locked decisions
| Decision | Value |
|---|---|
| Track | 1 — People's Priorities |
| Name | PrajaNidhi (प्रजानिधि) |
| Constituency | Secunderabad PC (fallback: Malkajgiri) |
| Geographic unit | GHMC ward (fallback: assembly segment) |
| Intake | Telugu + Hindi, code-switched English handled |

## MUST (the whole product)
1. **Data spine + need score** — MPLADS works history + GHMC/Census ward demographics + UDISE+ joined at ward level. Need score with components exposed on screen. *Highest risk — 2 people, starts first.*
2. **Intake** — Exotel IVR + Twilio WhatsApp sandbox + web form. Photos accepted/geotagged/shown as thumbnails.
3. **Understanding** — STT → Gemini extraction `{what, where, who_benefits, category}` → embedding dedup → clustering.
4. **40 real submissions** — collected in Secunderabad wards, weekend 1, 10/member. Synthetic top-up to ~150–200, labeled.
5. **Optimizer + slider** — CP-SAT weighted-coverage knapsack under ₹5cr + admissibility + category caps. Equity↔Reach slider recomposes live.
6. **The counterfactual screen** — naive "loudest wards win" vs equity portfolio, side by side. *THE demo climax.*
7. **Deployability kit** — one-click official letter (curated rules table w/ verified para refs), approve/reject queue, audit log, live Cloud Run link, DPDP line.
8. **Eval harness** — extraction accuracy, clustering quality, calibration curve, adversarial suite incl. prompt-injection quarantine.
9. **The "lens" slide** — deprived wards that got nothing last cycle + the evidence that would have surfaced them. Never "we beat the MP."

## Weekly gates
- **W0:** data pressure test (3 of 4 sources joinable at ward level = GREEN) + collection run.
- **W1:** data spine live; one real Telugu IVR call → structured record; STT bake-off decided.
- **W2:** clustering + scoring + optimizer v1 → defensible ₹5cr portfolio w/ citations; lens numbers computed privately; eval scaffolded.
- **W3:** full dashboard + letter export + audit log; calibration + adversarial captured. *Only now may PARKED #1 unfreeze.*
- **W4:** FREEZE Wednesday. Deploy, record 4-min video, deck, Q&A crib. Bug fixes only.
