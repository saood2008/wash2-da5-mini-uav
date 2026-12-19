#!/usr/bin/env python3
"""
takeoff_hover_land.py - Autonomous takeoff -> hover -> land in ArduCopter SITL, repeated N times.

Safety / error handling
  * every phase has its own timeout; the whole run has a global timeout
  * try/finally: if anything fails (exception, timeout, Ctrl+C) the script commands LAND,
    waits for disarm (max 60 s) and always stops the SITL process it started
  * result of every run (pass/fail, max altitude, hover error, times) goes to results/sitl_runs.json

How it works (5 lines)
  1. Starts ArduCopter SITL (software-in-the-loop: the real flight code + a physics model, no drone).
  2. Connects with pymavlink over TCP, waits for a GPS/EKF position fix (pre-arm checks pass).
  3. GUIDED mode -> arm -> MAV_CMD_NAV_TAKEOFF to 5 m -> waits until altitude >= 4.75 m.
  4. Holds position 10 s and records the altitude every 0.2 s (hover error = |alt - 5 m|).
  5. LAND mode -> waits until landed and disarmed. PASS only if every step finished before its timeout.

Usage: python sitl/takeoff_hover_land.py --runs 3 [--sitl ~/ardupilot/build/sitl/bin/arducopter]
"""
import argparse
import json
import os
import subprocess
import time

from pymavlink import mavutil

ALT, HOVER_S = 5.0, 10.0
ROOT = os.path.join(os.path.dirname(__file__), "..")


class PhaseTimeout(Exception):
    pass


def wait(cond, timeout, what):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = cond()
        if r:
            return r
        time.sleep(0.05)
    raise PhaseTimeout(f"timeout ({timeout} s) while waiting for: {what}")


TRACE = []          # (wall time, relative altitude m) of the current run, for the plot/video


def rel_alt(m):
    msg = m.recv_match(type="GLOBAL_POSITION_INT", blocking=True, timeout=1)
    if msg is None:
        return None
    TRACE.append((time.time(), msg.relative_alt / 1000.0))
    return msg.relative_alt / 1000.0


def landed(m):
    msg = m.recv_match(type=["HEARTBEAT", "GLOBAL_POSITION_INT"], blocking=True, timeout=1)
    if msg is not None and msg.get_type() == "GLOBAL_POSITION_INT":
        TRACE.append((time.time(), msg.relative_alt / 1000.0))
    return msg is not None and msg.get_type() == "HEARTBEAT" and not m.motors_armed()


def one_run(sitl_bin, parm, instance, speedup, log, inject_fault=False):
    port = 5760 + 10 * instance
    proc = subprocess.Popen([sitl_bin, "--model", "+", "--speedup", str(speedup), "-I", str(instance), "-w",
                             "--defaults", parm, "--home", "21.0535,105.7350,20,0"],     # HaUI campus area (approx.)
                            cwd=f"/tmp/sitl{instance}", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    m = None
    res = {"pass": False, "phases": {}, "error": None}
    t_start = time.time()
    TRACE.clear()
    try:
        time.sleep(2)
        m = mavutil.mavlink_connection(f"tcp:127.0.0.1:{port}", source_system=255, retries=30)
        wait(lambda: m.wait_heartbeat(timeout=1), 30, "heartbeat")
        m.mav.request_data_stream_send(m.target_system, m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)
        t = time.time()

        def ekf_ok():
            msg = m.recv_match(type="EKF_STATUS_REPORT", blocking=True, timeout=1)
            return msg is not None and (msg.flags & 0x10) and (msg.flags & 0x08)   # POS_HORIZ_ABS + VERT_ABS
        wait(ekf_ok, 120, "EKF position fix")
        time.sleep(3)
        res["phases"]["ready_s"] = round(time.time() - t, 1)

        m.set_mode("GUIDED")
        t = time.time()
        for _ in range(30):                                   # pre-arm checks can need a few more seconds
            m.arducopter_arm()
            try:
                wait(lambda: m.motors_armed() if m.recv_match(type="HEARTBEAT", blocking=True, timeout=1) else False, 2, "arm")
                break
            except PhaseTimeout:
                continue
        if not m.motors_armed():
            raise PhaseTimeout("could not arm in 60 s")
        res["phases"]["arm_s"] = round(time.time() - t, 1)

        t = time.time()
        m.mav.command_long_send(m.target_system, m.target_component, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
                                0, 0, 0, 0, 0, 0, 0, ALT)
        wait(lambda: (a := rel_alt(m)) is not None and a >= 0.95 * ALT, 60, f"altitude >= {0.95*ALT} m")
        res["phases"]["takeoff_s"] = round(time.time() - t, 1)

        if inject_fault:                                      # test of the error path: fail while flying
            raise RuntimeError("injected fault during hover (--inject-fault)")
        samples, t = [], time.time()
        while time.time() - t < HOVER_S / speedup:            # 10 s of simulated time
            a = rel_alt(m)
            if a is not None:
                samples.append(a)
        res["hover"] = {"samples": len(samples), "mean_alt_m": round(sum(samples) / len(samples), 2),
                        "max_err_m": round(max(abs(s - ALT) for s in samples), 2)}

        t = time.time()
        m.set_mode("LAND")
        wait(lambda: landed(m), 120, "landed and disarmed")
        res["phases"]["land_s"] = round(time.time() - t, 1)
        res["pass"] = res["hover"]["max_err_m"] < 1.0
    except Exception as e:                                    # noqa: BLE001 - we log every failure
        res["error"] = f"{type(e).__name__}: {e}"
    finally:
        if m is not None:
            try:                                              # safe state first: land and wait for disarm
                if m.motors_armed():
                    res["cleanup"] = "LAND commanded by finally-block"
                    m.set_mode("LAND")
                    wait(lambda: (m.recv_match(type="HEARTBEAT", blocking=True, timeout=1) is not None)
                         and not m.motors_armed(), 60, "emergency land")
                    res["cleanup"] += f", disarmed at {rel_alt(m)} m"
            except Exception as e2:                           # noqa: BLE001
                res["cleanup_error"] = str(e2)
            m.close()
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        res["wall_s"] = round(time.time() - t_start, 1)
        if TRACE:   # simulated seconds = wall seconds x speedup
            t0 = TRACE[0][0]
            res["trace"] = [[round((t - t0) * speedup, 2), round(a, 2)] for t, a in TRACE[::5]]
        log({k: v for k, v in res.items() if k != "trace"})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--sitl", default=os.environ.get("ARDUCOPTER", "/home/claude/ardupilot/build/sitl/bin/arducopter"))
    ap.add_argument("--parm", default=os.environ.get("COPTER_PARM", "/home/claude/ardupilot/Tools/autotest/default_params/copter.parm"))
    ap.add_argument("--speedup", type=int, default=5)
    ap.add_argument("--global-timeout", type=float, default=900)
    ap.add_argument("--inject-fault", action="store_true", help="raise an error after takeoff to test try/finally")
    ap.add_argument("--out", default="sitl_runs.json")
    a = ap.parse_args()
    runs, t0 = [], time.time()
    for i in range(a.runs):
        if time.time() - t0 > a.global_timeout:
            print("global timeout reached - stopping")
            break
        os.makedirs(f"/tmp/sitl{i}", exist_ok=True)
        r = one_run(a.sitl, a.parm, i, a.speedup, lambda r: print(f"run {i + 1}: {json.dumps(r)}", flush=True),
                    a.inject_fault)
        r["run"] = i + 1
        runs.append(r)
    ok = sum(r["pass"] for r in runs)
    out = {"vehicle": "ArduCopter SITL (quad +)", "target_alt_m": ALT, "hover_s": HOVER_S, "speedup": a.speedup,
           "passed": ok, "runs": runs, "date": time.strftime("%Y-%m-%d %H:%M")}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out["inject_fault"] = a.inject_fault
    json.dump(out, open(os.path.join(ROOT, "results", a.out), "w"), indent=1)
    print(f"PASSED {ok}/{len(runs)}")


if __name__ == "__main__":
    main()
