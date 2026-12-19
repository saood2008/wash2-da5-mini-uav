# CV notes — ArUco distance error (DA5 v0.1)

**All numbers below are SYNTHETIC.** The images were rendered by `tools/synth_bench.py` from a known virtual camera (640×480, fx = fy = 600 px, k1 = −0.12), with blur, noise and light changes added. The real-webcam table at the end is still empty.

## How it works (5 lines)
1. A virtual camera 'photographs' a chessboard 20 times. We calibrate from those photos, without using the true values.
2. The 15 cm marker (DICT_4X4_50, id 7) is rendered 30 times at exactly 1, 2 and 3 m. Each time it has a random tilt (up to ±25°), position, rotation, brightness, blur and noise.
3. `cv/aruco_detect.py` estimates the distance using the **calibrated** camera.yaml, so calibration errors count too.
4. Error = estimated distance − true distance (centre of the marker).
5. FPS = all 90 frames run 5 times through the detector, divided by the time it took.

## Calibration (camera.yaml)
| | fx | fy | cx | cy | k1 | RMS |
|---|---|---|---|---|---|---|
| calibrated | 599.3 | 599.9 | 321.6 | 240.4 | -0.121 | 0.182 px (20 images) |
| truth | 600 | 600 | 322 | 238 | −0.12 | – |

## Distance error table (synthetic, 15 cm marker)
| True distance | Frames | Detected | Mean abs. error | Max abs. error | Mean (signed) | Relative |
|---|---|---|---|---|---|---|
| 1 m | 30 | 30 | 0.29 cm | 0.88 cm | +0.25 cm | 0.29 % |
| 2 m | 30 | 30 | 1.89 cm | 4.27 cm | +1.88 cm | 0.95 % |
| 3 m | 30 | 30 | 4.67 cm | 15.13 cm | +4.23 cm | 1.56 % |

FPS (640×480, detection + pose): **492.0** on a 2-core cloud CPU. Our laptop and companion computer: not measured yet.

**Why the error grows with distance:** at 3 m the marker is only about 30 px wide. A 0.1 px corner error then becomes a few cm of distance. The signed mean is positive, so the estimate is slightly too far, most likely from the blur rounding the corners. For landing, a bigger marker (e.g. 30 cm) at 3 m, or a nested small marker for the last metre, would help.

## Real webcam (to fill in — not done yet)
| True distance (tape) | Readings | Mean abs. error | Max abs. error | FPS |
|---|---|---|---|---|
| 1 m | | | | |
| 2 m | | | | |
| 3 m | | | | |
