#!/usr/bin/env python3
"""
synth_bench.py - SYNTHETIC calibration + ArUco distance-error benchmark (no real camera available yet).

What is synthetic: images are rendered by this script from a known virtual camera (640x480, fx=fy=600 px,
k1=-0.12, k2=0.03) with sensor noise, blur and brightness changes. Because the true pose is known, the
distance error can be measured exactly. Real-camera numbers must be measured with the printed marker
(see README) - they will be worse (print size errors, motion blur, lighting).

Outputs: camera.yaml (calibrated from 20 synthetic chessboard views), results/aruco_error.csv,
results/aruco_summary.json, results/samples/*.png, tools/print_targets/*.png

How it works (5 lines)
  1. Draws a chessboard / ArUco texture and projects it with a random but known 3-D pose (homography).
  2. Adds lens distortion with cv2.remap, Gaussian blur and noise, like a cheap webcam.
  3. Runs cv/calibrate.py's calibrate() on 20 chessboard views -> camera.yaml (compared with the truth).
  4. Renders the 15 cm marker 30 times at 1, 2 and 3 m (random tilt +-25 deg, offset, light) and runs
     cv/aruco_detect.py with the CALIBRATED camera.yaml (not the true one), so calibration error counts too.
  5. Error = estimated distance - true distance; table = detection rate, mean |error|, max |error|, FPS.
"""
import csv
import json
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cv.calibrate import calibrate, write_yaml, PATTERN  # noqa: E402
from cv.aruco_detect import ArucoDetector               # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
rng = np.random.default_rng(7)
W, H = 640, 480
K_TRUE = np.array([[600, 0, 322], [0, 600, 238], [0, 0, 1]], np.float64)
D_TRUE = np.array([-0.12, 0.03, 0.0005, -0.0003, 0.0])
os.makedirs(os.path.join(ROOT, "results", "samples"), exist_ok=True)

# distortion map: for each distorted output pixel, where is it in the ideal pinhole image?
grid = np.stack(np.meshgrid(np.arange(W), np.arange(H)), -1).reshape(-1, 1, 2).astype(np.float64)
und = cv2.undistortPoints(grid, K_TRUE, D_TRUE, P=K_TRUE).reshape(H, W, 2).astype(np.float32)
MAPX, MAPY = und[..., 0], und[..., 1]


def rot(rx, ry, rz):
    return cv2.Rodrigues(np.array([rx, ry, rz], np.float64))[0]


def render(texture, tex_width_m, R, t, bg=200):
    """Project a planar texture (width tex_width_m, height from its aspect ratio, centred, z=0) with pose R,t.
    Plane axes follow the camera convention (x right, y down), so the texture is never mirrored."""
    h, w = texture.shape
    sx, sy = tex_width_m / 2, tex_width_m * h / w / 2
    obj = np.array([[-sx, -sy, 0], [sx, -sy, 0], [sx, sy, 0], [-sx, sy, 0]])      # tl, tr, br, bl
    img_pts = (K_TRUE @ (R @ obj.T + t[:, None])).T
    img_pts = (img_pts[:, :2] / img_pts[:, 2:]).astype(np.float32)
    src = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], np.float32)
    Hm = cv2.getPerspectiveTransform(src, img_pts)
    ideal = cv2.warpPerspective(texture, Hm, (W, H), flags=cv2.INTER_AREA, borderValue=bg)
    img = cv2.remap(ideal, MAPX, MAPY, cv2.INTER_LINEAR, borderValue=bg)
    return img


def camera_effects(img, blur, noise, gain):
    img = cv2.GaussianBlur(img, (0, 0), blur) if blur > 0 else img
    img = img.astype(np.float32) * gain + rng.normal(0, noise, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


# ---- targets
sq = 60
board = np.full(((PATTERN[1] + 3) * sq, (PATTERN[0] + 3) * sq), 255, np.uint8)
for r in range(PATTERN[1] + 1):
    for c in range(PATTERN[0] + 1):
        if (r + c) % 2 == 0:
            board[(r + 1) * sq:(r + 2) * sq, (c + 1) * sq:(c + 2) * sq] = 0
cv2.imwrite(os.path.join(ROOT, "tools", "print_targets", "chessboard_9x6_25mm.png"), board)
marker = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), 7, 600)
quiet = cv2.copyMakeBorder(marker, 100, 100, 100, 100, cv2.BORDER_CONSTANT, value=255)   # white margin
cv2.imwrite(os.path.join(ROOT, "tools", "print_targets", "aruco_4x4_id7_150mm.png"), quiet)

# ---- calibration images (board side = 12 squares * 25 mm = 0.30 m)
calib_dir = "/tmp/da5_calib"; os.makedirs(calib_dir, exist_ok=True)
files = []
for i in range(20):
    R = rot(*rng.uniform(-0.6, 0.6, 2), rng.uniform(-0.3, 0.3))
    t = np.array([rng.uniform(-0.08, 0.08), rng.uniform(-0.06, 0.06), rng.uniform(0.45, 0.8)])
    img = camera_effects(render(board, board.shape[1] / sq * 0.025, R, t), 0.7, 2.0, rng.uniform(0.8, 1.1))
    f = os.path.join(calib_dir, f"c{i:02d}.png"); cv2.imwrite(f, img); files.append(f)
rms, K, D, size, n = calibrate(files, 0.025)
write_yaml(os.path.join(ROOT, "camera.yaml"), K, D, size, rms, n,
           "SYNTHETIC calibration (rendered images, known true camera) - replace with real webcam calibration")
cv2.imwrite(os.path.join(ROOT, "results", "samples", "calib_view.png"), cv2.imread(files[0]))
calib = {"rms_px": round(float(rms), 3), "images_used": n, "fx": round(K[0, 0], 1), "fy": round(K[1, 1], 1),
         "cx": round(K[0, 2], 1), "cy": round(K[1, 2], 1), "k1": round(float(D.ravel()[0]), 4),
         "true": {"fx": 600, "fy": 600, "cx": 322, "cy": 238, "k1": -0.12}}
print("calibration", calib)

# ---- marker benchmark
det = ArucoDetector(os.path.join(ROOT, "camera.yaml"), 0.15)
rows, frames = [], []
mk_side_total = 0.15 * quiet.shape[0] / marker.shape[0]          # texture includes white margin
for dist in (1.0, 2.0, 3.0):
    for k in range(30):
        R = rot(rng.uniform(-0.44, 0.44), rng.uniform(-0.44, 0.44), rng.uniform(-np.pi, np.pi))
        direction = np.array([rng.uniform(-0.25, 0.25), rng.uniform(-0.18, 0.18), 1.0])
        t = direction / np.linalg.norm(direction) * dist                   # marker centre exactly `dist` away
        img = render(quiet, mk_side_total, R, t, bg=int(rng.integers(120, 220)))
        img = camera_effects(img, rng.uniform(0.5, 1.2), rng.uniform(2, 5), rng.uniform(0.6, 1.2))
        frames.append(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR))
        ds = [d for d in det.detect(frames[-1]) if d["id"] == 7]
        est = ds[0]["distance_m"] if ds else None
        rows.append({"true_m": dist, "frame": k, "detected": bool(ds),
                     "est_m": None if est is None else round(est, 4),
                     "error_m": None if est is None else round(est - dist, 4)})
        if k == 0:
            cv2.imwrite(os.path.join(ROOT, "results", "samples", f"marker_{int(dist)}m.png"), img)

# FPS: detector on all 90 frames, 5 passes
t0 = time.time()
for _ in range(5):
    for f in frames:
        det.detect(f)
fps = 5 * len(frames) / (time.time() - t0)

with open(os.path.join(ROOT, "results", "aruco_error.csv"), "w", newline="") as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
summary = []
for dist in (1.0, 2.0, 3.0):
    r = [x for x in rows if x["true_m"] == dist]
    e = np.array([x["error_m"] for x in r if x["detected"]])
    summary.append({"true_m": dist, "frames": len(r), "detected": int(len(e)),
                    "mean_abs_err_cm": round(100 * float(np.abs(e).mean()), 2),
                    "max_abs_err_cm": round(100 * float(np.abs(e).max()), 2),
                    "mean_err_cm": round(100 * float(e.mean()), 2),
                    "rel_err_pct": round(100 * float(np.abs(e).mean()) / dist, 2)})
out = {"calibration": calib, "distances": summary, "fps_640x480": round(fps, 1),
       "cpu": "cloud container, 2 cores (UNVERIFIED on the laptop / Raspberry Pi)", "synthetic": True}
json.dump(out, open(os.path.join(ROOT, "results", "aruco_summary.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
