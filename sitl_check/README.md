# sitl_check – headless PX4 SITL test (run by Claude on 12/12/2026)

- `sitl_test.py` – the test script (needs `pip install pymavlink` and a running PX4 SITL).
- `mission.plan` – the mission from A2, unchanged.
- `logs/` – one `.log` (mode changes and PX4 messages), `.csv` (track) and `.json` (result) per scenario.
- `sitl_tracks.png` – tracks of the four flying scenarios.

Run it yourself (Ubuntu / WSL), simulator in one window, test in another:
```
cd PX4-Autopilot && make px4_sitl sihsim_quadx        # window 1 (close QGC first: it uses the same port)
python3 sitl_test.py mission mission.plan             # window 2; also: geofence_shrink, geofence_manual, datalink
```
Environment of the logged runs: PX4-Autopilot tag v1.17.0, `px4_sitl_default`, SIH quadrotor (airframe 10040), real-time speed, Linux, 2 vCPU.

Note: the logged runs used `COM_FLT_TIME_MAX` = 600 s. The script now sets 480 s, the value in `safety/params.md`; that limit was not triggered in any run.
