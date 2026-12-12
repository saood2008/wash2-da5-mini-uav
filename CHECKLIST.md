# CHECKLIST – Session 3 · A1 · Simulation readiness & safety commitment (**DA5 Mini UAV**)

Due **12/12/2026 (today)**.

## What to submit → file
| Required item | File | Status |
|---|---|---|
| Repo link containing `SAFETY.md` and `safety/params.md` | `SAFETY.md`, `safety/params.md` (+ `safety/test_log.md`) | Files done. **You must put them in the DA5 team repo and paste its link** (no repo link was given to Claude) |
| Video ≤ 2 min: takeoff + 2 failsafe scenarios in SITL | **`sitl_check/da5_px4_sitl_failsafes.mp4` (95 s)**: takeoff + geofence breach → Hold → Return → land, then takeoff + GCS-link loss → Hold → Return → land. Rendered from the real PX4 SITL logs in `sitl_check/logs/` (script `sitl_check/render_video.py`). Optional better version: a member records the QGC screen (Part 3 of `docs/sitl_evidence.md`) | **Done (added 12/12, 10:50)** · upload as unlisted YouTube / Drive link |
| Summary table of Decree 288/2025/NĐ-CP and Circular 78/2026/TT-BCA | `docs/legal_summary.md` | Done |

## Rubric → where it is earned → self-grade
| Rubric line | Max | Where | Self-grade today | Why |
|---|---|---|---|---|
| SITL runs on machines of ≥ 3 members (screenshots) | 30 | `docs/sitl_evidence.md` Part 2 (steps) + `evidence/` (empty) | **0** | No member screenshots exist. Claude's own cloud run (`sitl_check/`) proves the setup works but is not a member's machine |
| Failsafe/geofence configured correctly and verified in the video | 25 | `safety/params.md` (values checked against PX4 v1.17.0 source and run in SITL) | **21** | Configuration is right; the video shows both failsafes acting (mode changes, fence radius, PX4 messages). Minus points: it is a telemetry render of Claude's run, not a screen recording from a member's PC |
| SAFETY.md: 4-stage procedure, kill switch, LiPo procedure, fire response | 25 | `SAFETY.md` sections 1–4 | 23 | Lab's own fire rules and extinguisher types are unverified |
| Legal summary: correct document numbers, clear conclusion on the case | 20 | `docs/legal_summary.md`: article-by-article table, "Conclusion – which case are we?" | 18 | Read from the Vietnamese text; one point (Class B for automatic missions) is our interpretation |
| **Total** | **100** | | **about 62 now** (video added) | **about 90+ once 3 member screenshots exist** (30 pts — only the team can do this) |

## What was actually run
PX4 v1.17.0 SITL, 5 scenarios, logs in `sitl_check/logs/`: mission (pass), geofence smaller than the mission (PX4 refuses to arm – expected), geofence option A (pass), geofence option B (pass), link loss (pass).
Not run: battery failsafe, RC-loss failsafe, flight-time limit, vertical fence, kill switch (needs a real RC).

## 3 weakest points found in the draft, and what was done
1. The draft video plan (25 m fence + 30 m mission) **cannot work**: PX4 rejects the mission. → Found in SITL; replaced by options A and B, both run.
2. Draft parameter values had wrong or vague units ("~50 % (check unit)", "25 %"). → Rewritten with PX4's real units, defaults and option numbers; `NAV_DLL_ACT` default is "disabled" and must be changed.
3. Draft LiPo disposal advice (salt-water bath) is disputed. → Replaced by charger discharge + collection point. Flight-time limit lowered from 600 s to 480 s to sit below the pessimistic endurance estimate.

## What changed compared with the draft in `deliverables/pending/da5_a1/`
Legal table re-checked article by article in Vietnamese (added Art. 18.3a, 21.1đ, 27.1, Circular Art. 8 and 14, the draft amendment notice; removed one source that was not opened); params table rebuilt; SAFETY.md gains stick-override warning, sign-off table; SITL evidence file gains real results and exact Windows steps.
