# SAFETY.md – DA5 Mini UAV (F450-class quad, PX4)

Applies to every test of this project. Read it before touching the vehicle.
Parameters: `safety/params.md`. Law: `docs/legal_summary.md`. Simulator evidence: `docs/sitl_evidence.md`.

## 1. Four-stage testing procedure

A stage may start only when the previous stage is passed and signed in the test log (`safety/test_log.md`: date, names, result).

| Stage | Where | Props | What we do | Pass criteria |
|---|---|---|---|---|
| **1 Bench** | Table, vehicle strapped down, battery connected | **Off** | Check sensors in QGroundControl (QGC), arm, spin each motor, test the kill switch, set failsafe parameters | Sensors green in QGC; each motor spins the right way; **kill switch stops all motors**; every row of `safety/params.md` ticked |
| **2 Simulation (SITL)** | PC only | Virtual | Fly `mission.plan` in PX4 SITL; trigger two failsafes (geofence breach, ground-station link loss) | Takeoff, mission, Return and landing work; both failsafes end in Return; video recorded; ≥ 3 members have run it |
| **3 Low hover** | Open, empty area, **only after registration and permit** (see legal summary) | On | Hover at ≤ 2 m for 30 s | No drift or oscillation; pilot's finger on the kill switch; everyone ≥ 10 m away |
| **4 Field flight** | Permitted area, daylight, light wind | On | Fly the mission inside the geofence | Vehicle stays inside the fence; lands with ≥ 30 % battery; flight shorter than `COM_FLT_TIME_MAX` |

Rules for every stage:
- One pilot in command, one spotter, one safety officer. The pilot decides; anyone may call "ABORT".
- Line of sight at all times. Nobody under or near the vehicle.
- Pre-flight checklist: frame and props tight, props undamaged, battery charged and not swollen, GPS lock, home point set, failsafes shown in QGC, kill switch tested.
- If anything fails, go back one stage.

## 2. Kill switch

- **Level 1 – RC kill switch.** One two-position switch on the RC transmitter is mapped to PX4's kill function (`RC_MAP_KILL_SW`, see `safety/params.md`). It stops all motors at once. It is tested in Stage 1 with props off, before every flight day.
- PX4 lets you undo the kill by flipping the switch back within a few seconds; after that the vehicle disarms. So: flip it and keep it flipped.
- **Level 2 – battery disconnect.** On the ground, pull the XT60 connector. Never reach in while props spin.
- **When to kill:** only when the vehicle is a danger (flyaway, flip, fire, heading for people). Killing in the air drops the vehicle.
- **Who:** the pilot keeps a finger on the switch during Stages 3–4. Anyone may shout "KILL"; the pilot acts at once.
- A moving stick takes control back from an automatic Return (PX4 "stick override", seen in our SITL test). In an emergency use the kill switch, not the sticks.

## 3. LiPo procedure

| Step | Rule |
|---|---|
| Charging | Balance charger only, at ≤ 1C (3 A for our 3000 mAh pack). Inside a LiPo bag or metal box, on a non-flammable surface, with a person present the whole time. Never charge a swollen, punctured, hot or damaged pack |
| Before flight | Check voltage and that no cell is swollen. Do not arm below 50 % (`COM_ARM_BAT_MIN`) |
| In flight | PX4 warns at 25 %, returns at 15 %, lands at 8 % (`BAT_LOW_THR`, `BAT_CRIT_THR`, `BAT_EMERGEN_THR`). Plan to land at ≥ 30 % |
| After flight | Let the pack cool before charging. Do not leave it connected |
| Storage / transport | Storage charge (about 3.8 V per cell), cool dry place, in a LiPo bag, terminals covered, away from flammable items |
| After a crash | Do not touch the pack for 15 minutes. Then check for heat, swelling or smell before moving it into a LiPo bag. A dented or swollen pack is retired |
| Disposal | Discharge with the charger's discharge function, tape the terminals, hand it to a battery collection point. Never puncture it or put it in household waste |

## 4. Fire response (LiPo)

1. Shout **"FIRE"**. Move everyone away and upwind. Do not breathe the smoke.
2. Do not pick up or carry a burning pack. Do not unplug it by hand.
3. If the fire is small and you are trained: cover it with dry sand, or use the extinguisher on the fire around the pack.
4. If it grows or you are unsure: leave and call **114** (fire and rescue, Vietnam). For injuries call **115**.
5. Keep the area clear until the pack is cold (it can re-ignite). Report to the lab or instructor and write it in the test log.

Equipment at every powered test: sand bucket or fire extinguisher, LiPo bag, first-aid kit, phone, this page printed.
UNVERIFIED: which extinguisher types the HaUI lab has, and the lab's own fire rules – ask the lab and add them here.

## 5. Roles and sign-off

| Role | Name | Signature |
|---|---|---|
| Pilot in command | ______ | ______ |
| Spotter | ______ | ______ |
| Safety officer | ______ | ______ |

By signing, each member confirms they have read this file and `docs/legal_summary.md`, and commits to: simulation first, props off on the bench, no real flight without registration, licence and permit.

## How it works (5 lines)
1. We test in four steps: bench, simulator, low hover, field. Each step must pass before the next.
2. PX4 failsafes bring the vehicle home by itself when the battery is low, the link is lost or it leaves the fence.
3. The kill switch is the last resort: it stops the motors immediately.
4. LiPo batteries are the main fire risk, so charging, storage and crashes have fixed rules.
5. Real flights are regulated by Decree 288/2025; until we have the papers, everything stays in the simulator.
