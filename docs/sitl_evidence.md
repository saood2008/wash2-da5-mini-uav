# SITL evidence and video plan – DA5 Mini UAV

SITL = "software in the loop": the real PX4 flight software runs on a PC and flies a simulated quadrotor. No aircraft is involved.

## Part 1 – What is already verified (by Claude, not by a team member)

On 12/12/2026 Claude built **PX4 v1.17.0** from source and flew our `mission.plan` in the SIH quadrotor simulator, headless, on a cloud Linux machine, with the values from `safety/params.md`. Script, logs and tracks are in `sitl_check/`. Picture: `sitl_check/sitl_tracks.png`.

| # | Scenario | What was done | Result |
|---|---|---|---|
| 1 | Mission | Upload `mission.plan`, arm, start | Takeoff to about 10 m, 30 m square, Return, landed 0.3 m from home, 73 s |
| 2 | Geofence, first idea | Fence 25 m, then the 30 m mission | **PX4 refused: "Geofence violation for waypoint 2", arming denied.** Nothing flies |
| 3 | Geofence option A | Fence 100 m, start mission, set `GF_MAX_HOR_DIST` = 25 when 28 m out | "Geofence: exceeding maximum distance to Home" → Hold 5 s → Return → landed 0.3 m from home |
| 4 | Geofence option B | Fence 25 m, take off, Position mode, fly north with the stick | Breach message at about 25 m → Hold 5 s → Return → landed 0.5 m from home |
| 5 | Link loss | During the mission, stop the ground-station heartbeats | Hold about 12 s after the cut → Return 5 s later → climbed to 31 m → landed 0.8 m from home |

Two things we learned: the vehicle coasts about 6 m past the fence before it turns back (plan the fence smaller than the permitted area), and in the first try of option B a still-pushed stick cancelled the Return (log `sitl_geofence_manual_override.log`).

**This does not earn the "≥ 3 members" points.** Those need screenshots from three team members' own machines (Part 2) and the video (Part 3).

## Part 2 – Each member runs SITL (rubric: 30 points, ≥ 3 members, screenshots)

For Windows 10/11. Steps 1–4 are from the official PX4 guide "Windows Development Environment (WSL2-Based)". Allow 1–2 hours the first time.

1. Open **PowerShell as administrator**, type `wsl --install`, press Enter, restart the PC. Ubuntu opens and asks you to create a user name and password.
2. In the Ubuntu window type:
   `git clone https://github.com/PX4/PX4-Autopilot.git --recursive`
3. Then: `bash ./PX4-Autopilot/Tools/setup/ubuntu.sh` and answer the prompts. When it finishes, close Ubuntu, and in PowerShell type `wsl --shutdown`. Open Ubuntu again.
4. Start the simulator: `cd PX4-Autopilot` then `make px4_sitl sihsim_quadx` (light, no 3D window) or `make px4_sitl gz_x500` (3D Gazebo view, heavier). The first build takes a long time. You are ready when you see `pxh>`.
5. Install **QGroundControl** (QGC) for Windows from qgroundcontrol.com and open it.
6. Connect QGC to the simulator: in Ubuntu type `ip addr | grep eth0` and copy the address after `inet` (like `172.x.x.x`). In QGC: **Q icon → Application Settings → Comm Links → Add**. Type: UDP, port `18570`, server address: the address you copied. Press Connect. (Repeat after each Windows restart; the address changes.)
7. QGC shows "Ready To Fly". In **Plan** view: File → Open → `mission.plan` → **Upload**. In **Fly** view: slide to start the mission.
8. While it flies, press **Win + Shift + S** and capture the whole QGC window plus the Ubuntu window. Save as `evidence/member1.png` (then `member2.png`, `member3.png`).

| Member (name) | PC / Windows version | PX4 version shown at start | Screenshot file | Done |
|---|---|---|---|---|
| | | | `evidence/member1.png` | ☐ |
| | | | `evidence/member2.png` | ☐ |
| | | | `evidence/member3.png` | ☐ |

A good screenshot shows: the member's name (Windows user name or a Notepad window with name + date), QGC with the vehicle in the air on the map, and the PX4 terminal.
UNVERIFIED: the steps were not run on Windows by Claude (only on Linux). If a step fails, follow the PX4 guide page; the commands above are copied from it.

## Part 3 – Video ≤ 2 minutes (rubric: 25 points)

**Ready-made video (added 12/12/2026):** `sitl_check/da5_px4_sitl_failsafes.mp4`, 95 s. Scene 1 = takeoff + geofence breach (fence cut to 25 m at 28 m from home → "Geofence: exceeding maximum distance to Home" → Hold 5 s → Return → landed 0.3 m from home). Scene 2 = takeoff + ground-station link lost → Hold → Return → landed 0.8 m from home. It is drawn from the logged telemetry of the real PX4 v1.17.0 SITL runs above (`sitl_check/render_video.py`), played at 2× speed, and it says so on screen. Upload it as an **unlisted** YouTube video or a Google Drive link. If a member has time, the screen recording below is still better evidence, because it shows a team member's PC.

**Screen recording by a member (optional, better):**

Record with **Win + G** (Xbox Game Bar) or OBS. One member records; say the member's name at the start. Set the parameters from `safety/params.md` first.

| Time | Show on screen | Say |
|---|---|---|
| 0:00–0:15 | QGC Parameters: search `GF_`, `NAV_DLL_ACT`, `COM_DL_LOSS_T` so the values are visible (`GF_ACTION` Return, `GF_MAX_HOR_DIST` 100, `NAV_DLL_ACT` Return) | "These are our failsafe settings" |
| 0:15–0:40 | Upload `mission.plan`, start the mission, takeoff | "Takeoff and mission in PX4 SITL" |
| 0:40–1:10 | **Failsafe 1 – geofence (option A):** when the vehicle is on the far side of the square, change `GF_MAX_HOR_DIST` to 25. QGC shows the geofence message; the vehicle holds 5 s, then returns and lands | "Outside the fence, PX4 returns by itself" |
| 1:10–1:50 | Set `GF_MAX_HOR_DIST` back to 100. Start the mission again. **Failsafe 2 – link loss:** close QGC completely for 20 s, then open it and connect again: the vehicle is already in Return | "With no ground station for 10 s, PX4 returns" |
| 1:50–2:00 | The legal conclusion on screen (`docs/legal_summary.md`, section "Conclusion") | "Our drone is Type 2, research use; real flights need registration, licence and permit" |

Tips: speed up the boring parts in an editor rather than cutting the failsafe moments. Upload as an **unlisted** YouTube video or a Google Drive link (anyone with the link can view) and paste the link in the LMS.

## How it works (5 lines)
1. PX4 runs on the PC exactly as it would on the drone; a physics model replaces the real world.
2. QGC talks to it over the network, the same way it would talk to a real drone by radio.
3. We load the same parameters and the same mission we would use in the field.
4. We break something on purpose (fence, link) and watch PX4 react.
5. If it reacts correctly here, we have evidence before any real flight.
