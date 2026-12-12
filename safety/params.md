# safety/params.md – PX4 failsafe and geofence parameters (DA5 Mini UAV)

Names, units, defaults and option numbers below were read from the **PX4 v1.17.0 source code** (parameter definitions) and the PX4 Safety page. Set them in QGroundControl (QGC): **Vehicle Setup → Parameters → search the name**. PX4 stores percentages as 0–1 (0.25 = 25 %).

"SITL result" = what happened when Claude set the value in a headless PX4 v1.17.0 SITL run on 12/12/2026 (logs in `sitl_check/`). The team must still repeat it on their own PCs and tick "Team check".

| Group | Parameter | Meaning | PX4 default | **Our value** | Why | SITL result | Team check |
|---|---|---|---|---|---|---|---|
| Battery | `BAT1_CAPACITY` | Pack capacity (mAh) | −1 (unknown) | **3000** | Matches the BOM battery | Accepted | ☐ |
| Battery | `BAT_LOW_THR` | Low level → warning | 0.15 | **0.25** | Earlier warning | Accepted | ☐ |
| Battery | `BAT_CRIT_THR` | Critical level → Return | 0.07 | **0.15** | Leaves energy to fly home | Accepted | ☐ |
| Battery | `BAT_EMERGEN_THR` | Emergency level → Land | 0.05 | **0.08** | Land at once | Accepted | ☐ |
| Battery | `COM_LOW_BAT_ACT` | Battery failsafe action. 0 = warning, 2 = land, **3 = return at critical, land at emergency** | 0 (SITL start-up sets 3) | **3** | Staged response | Accepted; not triggered | ☐ |
| Battery | `COM_ARM_BAT_MIN` | No arming below this level (0–0.9; −1 = use `BAT_CRIT_THR`) | −1 | **0.50** | Never take off half-empty | Not run | ☐ |
| Time | `COM_FLT_TIME_MAX` | Max flight time (s), then Return. −1 = off | −1 | **480** | Hover estimate is 8.1 min (pessimistic) to 12.6 min (`uav_calcs.xlsx`); 8 min stays below both | 600 was accepted in the run; not triggered | ☐ |
| RC loss | `COM_RC_LOSS_T` | Time without RC before failsafe (s) | 0.5 | **0.5** | Fast reaction | Default kept | ☐ |
| RC loss | `NAV_RCL_ACT` | RC-loss action. 1 = hold, **2 = return**, 3 = land, 5 = terminate, 6 = disarm | 2 | **2** | Come home | Accepted; not triggered | ☐ |
| All failsafes | `COM_FAIL_ACT_T` | Hold this long before the action, so the pilot can react (s) | 5 | **5** | Time to notice | **Seen: 5 s Hold before Return in both scenarios** | ☐ |
| Data link | `COM_DL_LOSS_T` | Time without ground station before failsafe (s, minimum 5) | 10 | **10** | Telemetry drops are common | **Seen: Hold about 12 s after the link was cut** | ☐ |
| Data link | `NAV_DLL_ACT` | Link-loss action. **0 = disabled**, 1 = hold, **2 = return**, 3 = land, 5 = terminate, 6 = disarm | **0** | **2** | The default does nothing – must be changed | **Seen: Return, landed 0.8 m from home** | ☐ |
| Geofence | `GF_ACTION` | Breach action. 0 = none, 1 = warning, 2 = hold, **3 = return**, 4 = terminate, 5 = land | 2 | **3** | Come home | **Seen: "Geofence: exceeding maximum distance to Home" → Return** | ☐ |
| Geofence | `GF_MAX_HOR_DIST` | Max horizontal distance from home (m). 0 = off | 0 | **100** (real) / **25** (video demo) | Keeps the vehicle in the permitted area | **Seen: breach at 25 m; Return** | ☐ |
| Geofence | `GF_MAX_VER_DIST` | Max height above home (m). 0 = off | 0 | **50** | Stays under the 50 m forecast threshold of Decree 288/2025 Art. 25.3 | Accepted; not triggered | ☐ |
| Return | `RTL_RETURN_ALT` | Climb to this height before flying home (m) | 60 | **30** | Clears obstacles, stays below the 50 m fence | **Seen: climbed to about 31 m during Return** | ☐ |
| Return | `RTL_DESCEND_ALT` | Height where it pauses before landing (m) | 30 | **10** | Gentle approach | Accepted | ☐ |
| Kill | `RC_MAP_KILL_SW` | RC channel of the kill switch (0 = unassigned, 1–18 = channel) | 0 | **the channel of a 2-position switch** (e.g. 7) | Level-1 kill switch in `SAFETY.md` | Needs a real RC – Stage 1 bench test | ☐ |

## What the simulator run taught us (read before recording the video)

1. **A fence smaller than the mission blocks the mission.** With `GF_MAX_HOR_DIST = 25` and our 30 m square, PX4 answered "Geofence violation for waypoint 2" and refused to arm. This proves the fence is active, but nothing flies. So the failsafe demo must use option A or B below.
2. **Option A (easiest, repeatable):** start with `GF_MAX_HOR_DIST = 100`, start the mission, and when the vehicle is about 30 m from home change `GF_MAX_HOR_DIST` to 25 in QGC. Result in our run: breach message at 30.5 m, 5 s Hold, Return, landing 0.3 m from home.
3. **Option B (manual):** set the fence to 25 m, take off, switch to Position mode and fly straight out with the QGC virtual joystick. Result in our run: breach at about 25 m, 5 s Hold, Return. **Let go of the stick when the message appears** – a moving stick takes control back (stick override).
4. **Link loss:** `NAV_DLL_ACT` is 0 (disabled) by default. With 2 (Return): closing QGC during the mission gave Hold after about 12 s and Return 5 s later.
5. After the video, set `GF_MAX_HOR_DIST` back to 100.
6. Never choose "Terminate" (value 4 or 5 depending on the parameter) for a field flight: it stops the motors in the air.

## How it works (5 lines)
1. Each parameter is one switch or number inside PX4; QGC is where we change it.
2. Battery, RC link, ground-station link and geofence each have a trigger (threshold or time) and an action.
3. We chose "Return" for every action, so the vehicle flies home and lands by itself.
4. Before any action PX4 waits 5 s in Hold (`COM_FAIL_ACT_T`) so the pilot can react.
5. The kill switch is separate: it is a pilot decision, not an automatic failsafe.

## Sources
- PX4 Safety (Failsafe) Configuration page: https://docs.px4.io/main/en/config/safety.html (opened 12/12/2026).
- PX4-Autopilot source, tag v1.17.0: https://github.com/PX4/PX4-Autopilot/tree/v1.17.0 – files `src/modules/commander/commander_params.c`, `src/modules/navigator/geofence_params.c`, `src/modules/navigator/rtl_params.c`, `src/modules/rc_update/params.c`, `src/lib/battery/module.yaml` (cloned and read).
- If your PX4 version is different, check each name in QGC: the option numbers can change between versions.
