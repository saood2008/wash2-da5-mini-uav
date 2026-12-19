#!/usr/bin/env python3
"""
aruco_detect.py - ArUco marker detection + distance estimation (DA5 precision-landing CV module, v0.1).

    from cv.aruco_detect import ArucoDetector
    det = ArucoDetector("camera.yaml", marker_size_m=0.15)
    for d in det.detect(frame):   # frame: BGR uint8
        print(d["id"], d["distance_m"], d["xyz_m"])

Live webcam:   python cv/aruco_detect.py --camera 0 --yaml camera.yaml --size 0.15
Image folder:  python cv/aruco_detect.py --images some_folder --yaml camera.yaml --size 0.15

How it works (5 lines)
  1. OpenCV's ArucoDetector finds the 4 corners of every DICT_4X4_50 marker (thresholding + contour search).
  2. Corners are refined to sub-pixel precision (CORNER_REFINE_SUBPIX), which matters at 3 m.
  3. solvePnP (IPPE_SQUARE) uses the calibrated camera matrix + distortion from camera.yaml and the real
     marker size to compute the marker position (x, y, z) in metres in the camera frame.
  4. distance = length of that position vector; x/y are what the landing controller will use in v0.2.
  5. FPS is measured over all frames in the loop and printed (and drawn on the live window).
"""
import argparse
import glob
import time

import cv2
import numpy as np

DICT = cv2.aruco.DICT_4X4_50


def load_camera(path):
    fs = cv2.FileStorage(path, cv2.FILE_STORAGE_READ)
    K, D = fs.getNode("camera_matrix").mat(), fs.getNode("distortion_coefficients").mat()
    w, h = int(fs.getNode("image_width").real()), int(fs.getNode("image_height").real())
    fs.release()
    return K, D, (w, h)


class ArucoDetector:
    def __init__(self, yaml_path, marker_size_m=0.15):
        self.K, self.D, self.size = load_camera(yaml_path)
        p = cv2.aruco.DetectorParameters()
        p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(DICT), p)
        s = marker_size_m / 2
        self.obj = np.array([[-s, s, 0], [s, s, 0], [s, -s, 0], [-s, -s, 0]], np.float32)   # IPPE_SQUARE order

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
        corners, ids, _ = self.det.detectMarkers(gray)
        out = []
        if ids is None:
            return out
        for c, i in zip(corners, ids.ravel()):
            ok, rvec, tvec = cv2.solvePnP(self.obj, c.reshape(4, 2), self.K, self.D, flags=cv2.SOLVEPNP_IPPE_SQUARE)
            if ok:
                t = tvec.ravel()
                out.append({"id": int(i), "corners": c.reshape(4, 2), "rvec": rvec.ravel(), "xyz_m": t,
                            "distance_m": float(np.linalg.norm(t))})
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="camera.yaml")
    ap.add_argument("--size", type=float, default=0.15, help="marker side length in metres (black border included)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--camera", type=int)
    g.add_argument("--images")
    a = ap.parse_args()
    det = ArucoDetector(a.yaml, a.size)
    n, t0 = 0, time.time()
    if a.images:
        for f in sorted(glob.glob(a.images + "/*.png") + glob.glob(a.images + "/*.jpg")):
            ds = det.detect(cv2.imread(f)); n += 1
            print(f, [(d["id"], round(d["distance_m"], 3)) for d in ds])
        print(f"FPS {n / (time.time() - t0):.1f} over {n} images")
        return
    cap = cv2.VideoCapture(a.camera)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            ds = det.detect(frame); n += 1
            for d in ds:
                cv2.aruco.drawDetectedMarkers(frame, [d["corners"].reshape(1, 4, 2)], np.array([[d["id"]]]))
                cv2.drawFrameAxes(frame, det.K, det.D, d["rvec"], d["xyz_m"], a.size / 2)
                p = d["corners"][0].astype(int)
                cv2.putText(frame, f"id {d['id']}  {d['distance_m']:.2f} m", tuple(p - [0, 10]),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.putText(frame, f"FPS {n / (time.time() - t0):.1f}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.imshow("aruco (q = quit)", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:                         # always release the camera, even after an error
        cap.release()
        cv2.destroyAllWindows()
        print(f"FPS {n / max(1e-6, time.time() - t0):.1f} over {n} frames")


if __name__ == "__main__":
    main()
