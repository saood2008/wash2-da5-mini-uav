#!/usr/bin/env python3
"""
calibrate.py - Camera calibration from chessboard images -> camera.yaml (OpenCV format).

Real camera:  1) print tools/print_targets/chessboard_9x6_25mm.png at 100 % scale, glue it flat, MEASURE one square
              2) python cv/calibrate.py --capture 0 --out calib_imgs     (press SPACE ~20 times, different angles, q to stop)
              3) python cv/calibrate.py --images calib_imgs --square 0.025 --yaml camera.yaml

How it works (5 lines)
  1. Finds the 9x6 inner corners of the chessboard in every image and refines them to sub-pixel.
  2. The real 3-D corner positions are known (square size), so every image gives 54 3-D <-> 2-D pairs.
  3. cv2.calibrateCamera solves for focal lengths, image centre and lens distortion (k1, k2, p1, p2, k3).
  4. RMS reprojection error (pixels) tells how good it is: < 0.5 px is good, > 1 px means redo the images.
  5. Writes camera.yaml (camera_matrix, distortion_coefficients, size, RMS, number of images, date).
"""
import argparse
import glob
import os
import time

import cv2
import numpy as np

PATTERN = (9, 6)


def calibrate(files, square):
    objp = np.zeros((PATTERN[0] * PATTERN[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:PATTERN[0], 0:PATTERN[1]].T.reshape(-1, 2) * square
    objs, imgs, size, used = [], [], None, 0
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    for f in files:
        g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        size = g.shape[::-1]
        ok, c = cv2.findChessboardCorners(g, PATTERN, cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
        if ok:
            c = cv2.cornerSubPix(g, c, (11, 11), (-1, -1), crit)
            objs.append(objp); imgs.append(c); used += 1
    rms, K, D, _, _ = cv2.calibrateCamera(objs, imgs, size, None, None)
    return rms, K, D, size, used


def write_yaml(path, K, D, size, rms, n, note):
    fs = cv2.FileStorage(path, cv2.FILE_STORAGE_WRITE)
    fs.write("calibration_date", time.strftime("%Y-%m-%d %H:%M"))
    fs.write("note", note)
    fs.write("image_width", size[0]); fs.write("image_height", size[1])
    fs.write("camera_matrix", K); fs.write("distortion_coefficients", D)
    fs.write("rms_reprojection_error_px", float(rms)); fs.write("images_used", n)
    fs.release()


def capture(cam, out):
    os.makedirs(out, exist_ok=True)
    cap, k = cv2.VideoCapture(cam), 0
    try:
        while True:
            ok, f = cap.read()
            if not ok:
                break
            cv2.imshow("SPACE = save, q = quit", f)
            key = cv2.waitKey(1) & 0xFF
            if key == ord(" "):
                cv2.imwrite(os.path.join(out, f"calib_{k:02d}.png"), f); k += 1; print("saved", k)
            elif key == ord("q"):
                break
    finally:
        cap.release(); cv2.destroyAllWindows()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", type=int); ap.add_argument("--out", default="calib_imgs")
    ap.add_argument("--images"); ap.add_argument("--square", type=float, default=0.025)
    ap.add_argument("--yaml", default="camera.yaml"); ap.add_argument("--note", default="real webcam")
    a = ap.parse_args()
    if a.capture is not None:
        capture(a.capture, a.out)
    else:
        files = sorted(glob.glob(os.path.join(a.images, "*.png")) + glob.glob(os.path.join(a.images, "*.jpg")))
        rms, K, D, size, n = calibrate(files, a.square)
        write_yaml(a.yaml, K, D, size, rms, n, a.note)
        print(f"RMS {rms:.3f} px from {n}/{len(files)} images -> {a.yaml}")
