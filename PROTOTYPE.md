# DA5 Mini UAV — Prototype v0.1 (control + CV)

> **Simulation and synthetic images only.** No drone was flown, and no real camera was used yet. All numbers come from running the scripts in this repo: the flights in ArduCopter SITL, and the camera numbers on rendered images whose true pose is known.

## Results (run on 19/12/2026)
| Part | Result | File |
|---|---|---|
| Takeoff → hover 10 s at 5 m → land, ArduCopter SITL | **3/3 runs PASS**, hover error ≤ 0.2 m | `results/sitl_runs.json` |
| Error handling (try/finally + timeouts) | Fault injected while flying → finally-block commanded LAND → vehicle disarmed on the ground | `results/sitl_fault_test.json` |
| Camera calibration | RMS 0.18 px; fx 599.3 vs true 600; k1 −0.121 vs true −0.120 (synthetic) | `camera.yaml` |
| ArUco distance error, 15 cm marker | 1 m: 0.3 cm · 2 m: 1.9 cm · 3 m: 4.7 cm mean abs. error, 30/30 detected at each distance (synthetic) | `results/aruco_error.csv`, `results/aruco_summary.json` |
| Detector speed | ≈ 490 FPS at 640×480 on a 2-core cloud CPU (not measured on our laptop) | same |
| Video | `video/da5_v0.1_demo.mp4` (≤ 2 min) | |

## Reproduce
```bash
pip install -r requirements.txt
# 1) SITL: needs ArduPilot built for SITL (https://ardupilot.org/dev/docs/building-setup-linux.html; on Windows use WSL2)
#    then:  ./waf configure --board sitl && ./waf copter
export ARDUCOPTER=~/ardupilot/build/sitl/bin/arducopter
export COPTER_PARM=~/ardupilot/Tools/autotest/default_params/copter.parm
python sitl/takeoff_hover_land.py --runs 3                                        # -> PASSED 3/3
python sitl/takeoff_hover_land.py --runs 1 --inject-fault --out sitl_fault_test.json   # tests the safety path
# 2) CV benchmark (synthetic, no camera needed)
python tools/synth_bench.py          # writes camera.yaml + results/aruco_*.{csv,json}
# 3) Real camera (to do with the real webcam)
python cv/calibrate.py --capture 0 --out calib_imgs          # print tools/print_targets/chessboard_9x6_25mm.png first
python cv/calibrate.py --images calib_imgs --square 0.025 --yaml camera.yaml --note "Logitech webcam"
python cv/aruco_detect.py --camera 0 --yaml camera.yaml --size 0.15   # print aruco_4x4_id7_150mm.png, black square = 15 cm
python tools/render_video.py        # rebuilds the demo video from the results files
```
To measure the real distance error, put the printed marker at 1, 2 and 3 m (measure with a tape from the lens). Note 20 readings at each distance and fill the "real" table in `docs/cv-notes.md`.

## Files
```
sitl/takeoff_hover_land.py   SITL mission with try/finally, per-phase + global timeouts, JSON log
cv/aruco_detect.py           ArucoDetector class (sub-pixel corners + solvePnP IPPE_SQUARE), webcam/image CLI, FPS
cv/calibrate.py              chessboard capture + calibration -> camera.yaml
tools/synth_bench.py         synthetic calibration + 1/2/3 m error benchmark (known ground truth)
tools/render_video.py        demo video from results/
tools/print_targets/         chessboard and ArUco marker to print
camera.yaml                  calibrated camera (synthetic for now)
docs/cv-notes.md             method, tables, limits
```

## How it works (5 lines)
1. SITL runs the real ArduCopter flight code with a simulated quad. Our script talks to it with MAVLink: wait for GPS/EKF fix → GUIDED → arm → take off to 5 m → hover 10 s → LAND.
2. Every step has a timeout. On any error, the `finally` block switches to LAND, waits until the drone is disarmed, and stops the simulator. We tested this by injecting a fault while flying.
3. The camera is calibrated with a chessboard, which gives the focal length and lens distortion saved in `camera.yaml`.
4. OpenCV finds the ArUco marker corners. solvePnP then computes how far away the marker is, using the real marker size and `camera.yaml`.
5. We know the true distance in rendered images, so the error is measured exactly. It grows with distance: 0.3 cm at 1 m and 4.7 cm at 3 m.

## Limits (honest)
- Our S3 work used PX4 SITL. For v0.1 we used ArduCopter 4.6.3 SITL, because our PX4 build broke on this machine. The MAVLink logic is the same; the flight modes differ (PX4: AUTO.TAKEOFF / AUTO.LAND).
- Camera numbers are **synthetic**. A real webcam adds motion blur, rolling shutter, print-size errors and bad light, so expect larger errors. They must be measured before Session 5.
- FPS was measured on a cloud CPU. On the companion computer it is **not measured yet**.
- No flight with real hardware. Any real flight needs the safety rules in `SAFETY.md` (S3).
