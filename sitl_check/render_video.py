#!/usr/bin/env python3
"""
render_video.py - Build the <= 2 min SITL failsafe video from the REAL PX4 SITL logs in sitl_check/logs/.

  python3 render_video.py            # writes sitl_check/da5_px4_sitl_failsafes.mp4

Scenes (both start with takeoff):
  1. sitl_geofence_shrink : mission, fence shrunk 100 m -> 25 m in flight -> Hold 5 s -> Return -> landed
  2. sitl_datalink        : mission, ground-station link cut -> Hold -> Return -> landed

How it works (5 lines)
  1. Reads each scenario's track (.csv: time, lat, lon, altitude, distance, flight mode) and event log (.log).
  2. Converts lat/lon to metres east/north of home and draws the track on a top-view map with the geofence circle
     (the circle shrinks at the exact moment GF_MAX_HOR_DIST was changed in the run).
  3. Draws altitude over time with the 50 m vertical fence, and the latest PX4 messages / mode changes.
  4. Plays 2 s of flight per 1 s of video, so two ~90 s flights fit in under 2 minutes.
  5. matplotlib draws the frames, ffmpeg encodes them to H.264 MP4.
"""
import csv
import math
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
from matplotlib.patches import Circle

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, "logs")
OUT = os.path.join(HERE, "da5_px4_sitl_failsafes.mp4")
SPEED, FPS, CARD_S = 2.0, 10, 3.0

SCENES = [
    ("sitl_geofence_shrink", "Scene 1 - Takeoff + FAILSAFE 1: geofence breach",
     "Mission flying; at 28 m from home GF_MAX_HOR_DIST is cut from 100 m to 25 m.\nExpected: geofence message -> Hold 5 s -> Return -> land at home."),
    ("sitl_datalink", "Scene 2 - Takeoff + FAILSAFE 2: ground-station link lost",
     "Mission flying; at 17 m from home the GCS link is cut (no more heartbeats).\nExpected (NAV_DLL_ACT = 2): Hold -> Return -> land at home."),
]
LINE = re.compile(r"^\[\s*([\d.]+)s\]\s+(.*)$")


def load_scene(name):
    rows = list(csv.DictReader(open(os.path.join(LOGS, name + ".csv"))))
    lat0, lon0 = float(rows[0]["lat"]), float(rows[0]["lon"])
    tel = []
    for r in rows:
        lat, lon = float(r["lat"]), float(r["lon"])
        y = (lat - lat0) * 111320.0
        x = (lon - lon0) * 111320.0 * math.cos(math.radians(lat0))
        tel.append((float(r["t_s"]), x, y, float(r["rel_alt_m"]), float(r["dist_home_m"]), r["mode"]))
    events, fence = [], [(0.0, 100.0)]
    t_arm = None
    for line in open(os.path.join(LOGS, name + ".log"), encoding="utf-8"):
        m = LINE.match(line.rstrip())
        if not m:
            continue
        t, text = float(m.group(1)), m.group(2).replace("\t", "").strip()
        if text.startswith("param GF_MAX_HOR_DIST"):
            fence.append((t, float(text.split("=")[1])))
        if "Armed by external command" in text and t_arm is None:
            t_arm = t
        if text.startswith("STATUSTEXT:"):
            msg = text[len("STATUSTEXT:"):].strip()
            if msg and msg != ")" and "Preflight" not in msg:
                events.append((t, "PX4", msg))
        elif text.startswith("MODE "):
            events.append((t, "MODE", text[5:].split("  armed")[0]))
        elif text.startswith(">>>"):
            events.append((t, "TEST", text[3:].strip()))
        elif text.startswith("param GF_MAX_HOR_DIST") and t > 5:
            events.append((t, "PARAM", text[6:]))
    t_end = max(e[0] for e in events)
    return tel, events, fence, (t_arm or tel[0][0]) - 1.0, t_end + 1.0


def fence_at(fence, t):
    r = fence[0][1]
    for tf, rf in fence:
        if tf <= t:
            r = rf
    return r


def main():
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    writer = FFMpegWriter(fps=FPS, codec="libx264",
                          extra_args=["-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "23"])
    total = 0
    with writer.saving(fig, OUT, dpi=100):
        for name, title, desc in SCENES:
            tel, events, fence, t0, t1 = load_scene(name)
            # --- title card
            fig.clf()
            fig.text(0.5, 0.62, title, ha="center", fontsize=22, fontweight="bold")
            fig.text(0.5, 0.48, desc, ha="center", fontsize=13, linespacing=1.6)
            fig.text(0.5, 0.30, "DA5 Mini UAV  |  PX4 v1.17.0 SITL, SIH quadrotor  |  real run on 12/12/2026\n"
                                "Video rendered from the run's logged telemetry (sitl_check/logs/" + name + ".csv/.log)  |  playback 2x",
                     ha="center", fontsize=10.5, color="#555", linespacing=1.6)
            for _ in range(int(CARD_S * FPS)):
                writer.grab_frame(); total += 1
            # --- flight
            fig.clf()
            gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1], height_ratios=[1, 1.15], wspace=0.18, hspace=0.35,
                                  left=0.06, right=0.98, top=0.87, bottom=0.07)
            axm, axa, axt = fig.add_subplot(gs[:, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
            fig.suptitle(title, fontsize=15, fontweight="bold")
            fig.text(0.5, 0.905, "PX4 v1.17.0 SITL (SIH quadrotor) - real run 12/12/2026 - rendered from telemetry - playback 2x",
                     ha="center", fontsize=10, color="#555")
            axm.set_title("Top view, metres from home")
            circ = Circle((0, 0), 100, fill=False, ls="--", color="#d62728", lw=1.6)
            axm.add_patch(circ)
            ftxt = axm.text(-58, 56, "", color="#d62728", fontsize=10)
            axm.plot(0, 0, marker="H", color="#2ca02c", ms=12); axm.text(1.5, -4.5, "HOME", color="#2ca02c", fontsize=9)
            axm.set_xlim(-60, 60); axm.set_ylim(-60, 60); axm.set_aspect("equal"); axm.grid(alpha=0.3)
            axm.set_xlabel("east (m)"); axm.set_ylabel("north (m)")
            trail, = axm.plot([], [], color="#1f77b4", lw=1.6)
            dot, = axm.plot([], [], marker="o", ms=11, color="#1f77b4")
            axa.set_title("Altitude above home (m)")
            axa.axhline(50, ls="--", color="#d62728", lw=1); axa.text(t0 + 1, 46.5, "vertical fence 50 m", color="#d62728", fontsize=8)
            axa.set_xlim(t0, t1); axa.set_ylim(-1, 55); axa.grid(alpha=0.3); axa.set_xlabel("sim time (s)")
            altl, = axa.plot([], [], color="#1f77b4")
            axt.axis("off")
            status = axt.text(0, 1.0, "", va="top", family="DejaVu Sans Mono", fontsize=12, transform=axt.transAxes, fontweight="bold")
            log = axt.text(0, 0.80, "", va="top", family="DejaVu Sans Mono", fontsize=8.8, transform=axt.transAxes)
            ts = [r[0] for r in tel]
            j = 0
            n = int((t1 - t0) / (SPEED / FPS)) + 1
            for k in range(n):
                tc = t0 + k * SPEED / FPS
                while j < len(tel) - 1 and ts[j + 1] <= tc:
                    j += 1
                seg = tel[:j + 1]
                trail.set_data([r[1] for r in seg], [r[2] for r in seg]); dot.set_data([tel[j][1]], [tel[j][2]])
                altl.set_data([r[0] for r in seg], [r[3] for r in seg])
                rf = fence_at(fence, tc); circ.set_radius(rf); ftxt.set_text(f"geofence GF_MAX_HOR_DIST = {rf:g} m")
                mode = next((e[2].split("-> ")[-1] for e in reversed(events) if e[1] == "MODE" and e[0] <= tc), "-")
                col = "#d62728" if "RTL" in mode else ("#ff7f0e" if "HOLD" in mode else "#1f77b4")
                dot.set_color(col); status.set_color(col)
                status.set_text(f"mode {mode}\nt {tc:5.1f} s  alt {tel[j][3]:5.1f} m  dist {tel[j][4]:5.1f} m")
                recent = [e for e in events if e[0] <= tc][-12:]
                log.set_text("\n".join(f"{e[0]:6.1f}s {e[1]:5s} {e[2][:50]}" for e in recent))
                writer.grab_frame(); total += 1
    print(f"wrote {OUT}: {total} frames = {total / FPS:.1f} s")


if __name__ == "__main__":
    sys.exit(main())
