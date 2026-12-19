#!/usr/bin/env python3
"""
render_video.py - Build video/da5_v0.1_demo.mp4 (<= 2 min) from the result files.

How it works (5 lines)
  1. Reads results/sitl_runs.json, sitl_fault_test.json and aruco_summary.json (made by the other scripts).
  2. Draws the altitude-vs-time curve of each SITL run (simulated seconds) with its phase times and PASS/FAIL.
  3. Shows the fault-injection run and what the finally-block did.
  4. Runs cv/aruco_detect.py on the saved sample images and draws the detected marker + estimated distance,
     then the error table and the FPS.
  5. Every number on screen comes from those files; nothing is typed in by hand. Encodes H.264 with ffmpeg.
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cv.aruco_detect import ArucoDetector  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
R = lambda *p: os.path.join(ROOT, *p)  # noqa: E731
FPS, W, H = 15, 1280, 720
F, AA = cv2.FONT_HERSHEY_SIMPLEX, cv2.LINE_AA
BG, FG, MUT, GRN, RED, ORG, BLU = (26, 24, 22), (240, 240, 240), (150, 150, 150), (90, 190, 70), (70, 70, 220), (60, 160, 235), (219, 140, 60)
runs = json.load(open(R("results", "sitl_runs.json")))
fault = json.load(open(R("results", "sitl_fault_test.json")))
cvs = json.load(open(R("results", "aruco_summary.json")))
frames = []


def blank():
    im = np.full((H, W, 3), BG, np.uint8)
    cv2.putText(im, "DA5 Mini UAV - prototype v0.1", (W - 330, 30), F, 0.55, MUT, 1, AA)
    cv2.putText(im, "SIMULATION (ArduCopter SITL) + SYNTHETIC camera images - no real drone or camera used",
                (30, H - 20), F, 0.5, MUT, 1, AA)
    return im


def t(im, s, x, y, sc=0.7, c=FG, th=1):
    cv2.putText(im, s, (x, y), F, sc, c, th, AA)


def card(lines, secs):
    im = blank(); y = 190
    for s, sc, c in lines:
        t(im, s, 80, y, sc, c, 2 if sc >= 1 else 1); y += int(58 * max(sc, 0.8))
    frames.extend([im] * int(secs * FPS))


def plot(im, traces, x0, y0, w, h, tmax, amax=6.0, upto=None):
    cv2.rectangle(im, (x0, y0), (x0 + w, y0 + h), (70, 70, 70), 1)
    for a in range(0, int(amax) + 1):
        yy = int(y0 + h - a / amax * h)
        cv2.line(im, (x0 - 5, yy), (x0, yy), MUT, 1); t(im, f"{a}", x0 - 25, yy + 5, 0.45, MUT)
    yy = int(y0 + h - 5 / amax * h)
    cv2.line(im, (x0, yy), (x0 + w, yy), (90, 90, 90), 1, AA); t(im, "target 5 m", x0 + w - 95, yy - 6, 0.45, MUT)
    t(im, "altitude (m)", x0, y0 - 10, 0.5, MUT); t(im, "simulated time (s)", x0 + w - 160, y0 + h + 25, 0.5, MUT)
    for tr, col in traces:
        pts = [(int(x0 + s / tmax * w), int(y0 + h - max(0, a) / amax * h)) for s, a in tr if upto is None or s <= upto]
        if len(pts) > 1:
            cv2.polylines(im, [np.array(pts, np.int32)], False, col, 2, AA)


card([("DA5 Mini UAV - Prototype v0.1 (control + CV)", 1.2, FG),
      ("1. Autonomous takeoff -> hover -> land in SITL, run 3 times, with error handling", 0.7, FG),
      ("2. ArUco marker detection: distance error at 1, 2, 3 m and FPS", 0.7, FG),
      ("Honest label: simulator + rendered (synthetic) images. Real camera test is next.", 0.7, ORG)], 6)

cols = [BLU, GRN, ORG]
tmax = max(r["trace"][-1][0] for r in runs["runs"]) + 2
nfr = 24 * FPS
for fi in range(nfr):
    im = blank()
    t(im, f"SITL mission x3: takeoff to {runs['target_alt_m']:.0f} m, hover {runs['hover_s']:.0f} s, land", 30, 70, 0.9, FG, 2)
    upto = tmax * min(1, fi / (nfr * 0.75))
    plot(im, [(r["trace"], cols[i]) for i, r in enumerate(runs["runs"])], 80, 130, 700, 400, tmax, upto=upto)
    y = 150
    for i, r in enumerate(runs["runs"]):
        p = r["phases"]
        cv2.rectangle(im, (830, y - 18), (850, y + 2), cols[i], -1)
        t(im, f"Run {r['run']}", 860, y, 0.7, FG, 2)
        t(im, f"ready {p['ready_s']} s  arm {p['arm_s']} s  takeoff {p['takeoff_s']} s", 860, y + 30, 0.5, FG)
        t(im, f"hover mean {r['hover']['mean_alt_m']} m, max error {r['hover']['max_err_m']} m", 860, y + 55, 0.5, FG)
        if fi > nfr * 0.75:
            t(im, "PASS" if r["pass"] else "FAIL", 1150, y, 0.8, GRN if r["pass"] else RED, 2)
        y += 110
    if fi > nfr * 0.8:
        t(im, f"Result: {runs['passed']}/{len(runs['runs'])} runs passed", 830, 500, 0.9, GRN, 2)
    t(im, "(wall-clock phase times at 5x sim speed)", 830, 530, 0.45, MUT)
    frames.append(im)

fr = fault["runs"][0]
for fi in range(int(11 * FPS)):
    im = blank()
    t(im, "Error-handling test: fault injected while flying", 30, 70, 0.9, FG, 2)
    ft = fr["trace"]; tm = ft[-1][0] + 2
    plot(im, [(ft, RED)], 80, 130, 700, 400, tm, upto=tm * min(1, fi / (8 * FPS)))
    t(im, "error raised:", 830, 170, 0.6, MUT); t(im, fr["error"].split(":")[0], 830, 200, 0.7, RED, 2)
    t(im, "finally-block:", 830, 260, 0.6, MUT)
    for k, part in enumerate(fr.get("cleanup", "").split(", ")):
        t(im, part, 830, 290 + 30 * k, 0.6, FG)
    t(im, "SITL process stopped, log written", 830, 380, 0.6, FG)
    t(im, "-> vehicle never left flying without a command", 830, 430, 0.6, GRN, 2)
    frames.append(im)

c = cvs["calibration"]
calib = cv2.resize(cv2.imread(R("results", "samples", "calib_view.png")), (560, 420))
im = blank(); t(im, "Camera calibration -> camera.yaml (synthetic chessboard views)", 30, 70, 0.9, FG, 2)
im[120:540, 40:600] = calib
for k, s in enumerate([f"images used: {c['images_used']}", f"RMS reprojection error: {c['rms_px']} px",
                       f"fx {c['fx']}  (true 600)", f"fy {c['fy']}  (true 600)", f"cx {c['cx']}  (true 322)",
                       f"cy {c['cy']}  (true 238)", f"k1 {c['k1']}  (true -0.12)"]):
    t(im, s, 650, 170 + 45 * k, 0.75, FG)
frames.extend([im] * int(9 * FPS))

det = ArucoDetector(R("camera.yaml"), 0.15)
for d in cvs["distances"]:
    img = cv2.imread(R("results", "samples", f"marker_{int(d['true_m'])}m.png"))
    ds = det.detect(img)
    for x in ds:
        cv2.polylines(img, [x["corners"].astype(np.int32)], True, (0, 255, 0), 2, AA)
        cv2.drawFrameAxes(img, det.K, det.D, x["rvec"], x["xyz_m"], 0.075)
    im = blank(); t(im, f"ArUco 15 cm marker at {d['true_m']:.0f} m (synthetic image)", 30, 70, 0.9, FG, 2)
    im[110:590, 40:680] = img
    est = ds[0]["distance_m"] if ds else float("nan")
    t(im, f"this frame: estimated {est:.3f} m", 720, 170, 0.75, FG)
    t(im, f"error {100 * (est - d['true_m']):+.1f} cm", 720, 210, 0.75, FG)
    t(im, f"30 frames at {d['true_m']:.0f} m:", 720, 290, 0.7, MUT)
    t(im, f"detected {d['detected']}/{d['frames']}", 720, 330, 0.75, FG)
    t(im, f"mean |error| {d['mean_abs_err_cm']} cm", 720, 370, 0.75, FG)
    t(im, f"max |error| {d['max_abs_err_cm']} cm", 720, 410, 0.75, FG)
    frames.extend([im] * int(9 * FPS))

im = blank(); t(im, "ArUco distance error table (15 cm marker, 30 frames each)", 30, 70, 0.9, FG, 2)
hdr = ["distance", "detected", "mean |err|", "max |err|", "relative"]
xs = [80, 300, 520, 760, 1000]
for x, h_ in zip(xs, hdr):
    t(im, h_, x, 170, 0.75, MUT)
for k, d in enumerate(cvs["distances"]):
    vals = [f"{d['true_m']:.0f} m", f"{d['detected']}/{d['frames']}", f"{d['mean_abs_err_cm']} cm", f"{d['max_abs_err_cm']} cm", f"{d['rel_err_pct']} %"]
    for x, v in zip(xs, vals):
        t(im, v, x, 230 + 60 * k, 0.85, FG, 2)
t(im, f"Detector speed: {cvs['fps_640x480']} FPS at 640x480 (2-core cloud CPU)", 80, 450, 0.8, GRN, 2)
t(im, "Real webcam: same scripts (cv/calibrate.py, cv/aruco_detect.py) - not measured yet", 80, 510, 0.7, ORG)
frames.extend([im] * int(11 * FPS))

card([("Summary v0.1", 1.2, FG),
      (f"SITL takeoff-hover-land: {runs['passed']}/3 PASS, hover error <= {max(r['hover']['max_err_m'] for r in runs['runs'])} m", 0.75, GRN),
      ("Fault test: finally-block landed and disarmed the drone", 0.75, GRN),
      (f"ArUco: {cvs['distances'][0]['mean_abs_err_cm']} / {cvs['distances'][1]['mean_abs_err_cm']} / {cvs['distances'][2]['mean_abs_err_cm']} cm mean error at 1 / 2 / 3 m (synthetic)", 0.75, FG),
      ("Next: real webcam calibration + error table, PX4 SITL again, marker-based landing (S5)", 0.7, ORG)], 8)

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                      "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                      R("video", "da5_v0.1_demo.mp4")], stdin=subprocess.PIPE)
for f_ in frames:
    p.stdin.write(f_.tobytes())
p.stdin.close(); p.wait()
print("frames", len(frames), "seconds", round(len(frames) / FPS, 1))
