#!/usr/bin/env python3
"""Headless PX4 SITL check for DA5 Mini UAV (WASH 2).

Runs one scenario against a PX4 SITL instance that is already running
(default MAVLink GCS link: PX4 sends to UDP 14550, second link on UDP 14540).

  python sitl_test.py mission   mission.plan   # fly the plan, expect RTL + landing
  python sitl_test.py geofence  mission.plan   # GF_MAX_HOR_DIST=25 m, expect geofence failsafe -> Return
  python sitl_test.py datalink  mission.plan   # stop GCS heartbeats in flight, expect GCS-loss failsafe -> Return

It sets the parameters from safety/params.md, uploads the QGroundControl .plan
file, arms, starts the mission and writes a CSV track + a text log.
Needs: pip install pymavlink
"""
import csv, json, math, sys, threading, time
from pymavlink import mavutil

SCEN = sys.argv[1]
PLAN = sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else f"sitl_{SCEN}"

# Values proposed in safety/params.md (normalised units where PX4 uses 0..1)
PARAMS = {
    "BAT1_CAPACITY": 3000.0, "BAT_LOW_THR": 0.25, "BAT_CRIT_THR": 0.15, "BAT_EMERGEN_THR": 0.08,
    "COM_LOW_BAT_ACT": 3, "COM_FLT_TIME_MAX": 480,
    "NAV_RCL_ACT": 2, "COM_FAIL_ACT_T": 5.0,
    "COM_DL_LOSS_T": 10, "NAV_DLL_ACT": 2,
    "GF_ACTION": 3, "GF_MAX_HOR_DIST": 100.0, "GF_MAX_VER_DIST": 50.0,
    "RTL_RETURN_ALT": 30.0, "RTL_DESCEND_ALT": 10.0,
}
if SCEN in ("geofence", "geofence_manual"):
    PARAMS["GF_MAX_HOR_DIST"] = 25.0

MAIN = {1: "MANUAL", 2: "ALTCTL", 3: "POSCTL", 4: "AUTO", 5: "ACRO", 6: "OFFBOARD", 7: "STABILIZED"}
SUB = {1: "READY", 2: "TAKEOFF", 3: "LOITER(HOLD)", 4: "MISSION", 5: "RTL(RETURN)", 6: "LAND", 8: "FOLLOW", 9: "PRECLAND"}


def mode_name(cm):
    main, sub = (cm >> 16) & 0xFF, (cm >> 24) & 0xFF
    return f"AUTO.{SUB.get(sub, sub)}" if main == 4 else MAIN.get(main, str(main))


stick = {"on": False, "x": 0, "y": 0, "z": 500, "r": 0}
log_f = open(OUT + ".log", "w")
T0 = time.time()


def log(*a):
    s = f"[{time.time() - T0:7.1f}s] " + " ".join(str(x) for x in a)
    print(s, flush=True)
    log_f.write(s + "\n"); log_f.flush()


gcs = mavutil.mavlink_connection("udpin:0.0.0.0:14550", source_system=255, source_component=190)
mon = mavutil.mavlink_connection("udpin:0.0.0.0:14540", source_system=254, source_component=191)
gcs.wait_heartbeat(timeout=60)
log("heartbeat from system", gcs.target_system, "component", gcs.target_component)

send_hb = True


def hb_loop():
    while True:
        if send_hb:
            gcs.mav.heartbeat_send(mavutil.mavlink.MAV_TYPE_GCS, mavutil.mavlink.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        time.sleep(1)


threading.Thread(target=hb_loop, daemon=True).start()


def set_param(name, value):
    is_int = isinstance(value, int)
    ptype = mavutil.mavlink.MAV_PARAM_TYPE_INT32 if is_int else mavutil.mavlink.MAV_PARAM_TYPE_REAL32
    if is_int:  # PX4 expects the raw int32 bytes inside the float field
        import struct
        fval = struct.unpack("<f", struct.pack("<i", value))[0]
    else:
        fval = float(value)
    for _ in range(5):
        gcs.mav.param_set_send(gcs.target_system, 1, name.encode(), fval, ptype)
        t = time.time()
        while time.time() - t < 2:
            m = gcs.recv_match(type="PARAM_VALUE", blocking=True, timeout=2)
            if m and m.param_id.strip("\x00") == name:
                import struct
                got = struct.unpack("<i", struct.pack("<f", m.param_value))[0] if is_int else round(m.param_value, 4)
                log(f"param {name} = {got}")
                return got
    raise RuntimeError("param set failed: " + name)


for k, v in PARAMS.items():
    set_param(k, v)

# ---- load the QGroundControl plan and upload it -------------------------------
plan = json.load(open(PLAN))
items = plan["mission"]["items"]
home = plan["mission"]["plannedHomePosition"]
log(f"plan: {len(items)} items, planned home {home}")


def upload(items):
    gcs.mav.mission_count_send(gcs.target_system, 1, len(items), mavutil.mavlink.MAV_MISSION_TYPE_MISSION)
    sent = set()
    t = time.time()
    while time.time() - t < 30:
        m = gcs.recv_match(type=["MISSION_REQUEST_INT", "MISSION_REQUEST", "MISSION_ACK"], blocking=True, timeout=5)
        if not m:
            continue
        if m.get_type() == "MISSION_ACK":
            return m.type
        it = items[m.seq]
        p = [0 if x is None else x for x in it["params"]]
        if it["params"][3] is None:
            p[3] = float("nan")
        gcs.mav.mission_item_int_send(
            gcs.target_system, 1, m.seq, it["frame"], it["command"], 0, 1 if it.get("autoContinue", True) else 0,
            p[0], p[1], p[2], p[3], int(round(p[4] * 1e7)), int(round(p[5] * 1e7)), p[6],
            mavutil.mavlink.MAV_MISSION_TYPE_MISSION)
        sent.add(m.seq)
    return -1


if SCEN == "geofence_manual":
    items = []          # manual flight: no mission needed
ack = upload(items) if items else 0
log("mission upload ack =", ack, "(0 = MAV_MISSION_ACCEPTED)")
if ack != 0:
    sys.exit("mission rejected")

def stick_loop():   # emulates the QGC virtual joystick (MANUAL_CONTROL, 20 Hz)
    while True:
        if stick["on"]:
            gcs.mav.manual_control_send(gcs.target_system, stick["x"], stick["y"], stick["z"], stick["r"], 0)
        time.sleep(0.05)


threading.Thread(target=stick_loop, daemon=True).start()

# ---- wait until the estimator is ready, then arm and start the mission ---------
def cmd(command, *p, timeout=5):
    p = list(p) + [0] * (7 - len(p))
    gcs.mav.command_long_send(gcs.target_system, 1, command, 0, *p)
    t = time.time()
    while time.time() - t < timeout:
        m = gcs.recv_match(type="COMMAND_ACK", blocking=True, timeout=timeout)
        if m and m.command == command:
            return m.result
    return -1


state = {"mode": "?", "armed": False, "lat": None, "lon": None, "rel": 0.0, "texts": []}
track = []
lat0 = lon0 = None


def dist_home():
    if state["lat"] is None or lat0 is None:
        return 0.0
    dn = (state["lat"] - lat0) * 111320.0
    de = (state["lon"] - lon0) * 111320.0 * math.cos(math.radians(lat0))
    return math.hypot(dn, de)


def pump(conn, dur):
    """Read messages for `dur` seconds, update state, print mode changes and status texts."""
    global lat0, lon0
    t = time.time()
    while time.time() - t < dur:
        m = conn.recv_match(blocking=True, timeout=0.5)
        if not m:
            continue
        ty = m.get_type()
        if ty == "HEARTBEAT" and m.get_srcComponent() == 1:
            mode = mode_name(m.custom_mode)
            armed = bool(m.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
            if mode != state["mode"] or armed != state["armed"]:
                log(f"MODE {state['mode']} -> {mode}  armed={armed}  dist_home={dist_home():.1f} m  alt={state['rel']:.1f} m")
                state["mode"], state["armed"] = mode, armed
        elif ty == "GLOBAL_POSITION_INT":
            state["lat"], state["lon"], state["rel"] = m.lat / 1e7, m.lon / 1e7, m.relative_alt / 1000.0
            if lat0 is None:
                lat0, lon0 = state["lat"], state["lon"]
            if not track or time.time() - track[-1][0] > 0.5:
                track.append((time.time(), state["lat"], state["lon"], state["rel"], dist_home(), state["mode"]))
        elif ty == "STATUSTEXT":
            log("STATUSTEXT:", m.text)
            state["texts"].append(m.text)
            if "Geofence" in m.text and stick["x"]:
                stick.update(x=0)          # let go of the stick as soon as the fence triggers (a moving stick overrides Return)
                log(">>> stick released (centred)")
        elif ty == "MISSION_ITEM_REACHED":
            log("reached mission item", m.seq, f"dist_home={dist_home():.1f} m")


pump(gcs, 15)  # let EKF settle, capture the home position
log(f"start position lat={lat0} lon={lon0}")

armed_ok = False
for attempt in range(20):
    sub = 2 if SCEN == "geofence_manual" else 4                    # AUTO.TAKEOFF or AUTO.MISSION
    r = cmd(mavutil.mavlink.MAV_CMD_DO_SET_MODE, 1 | 128, 4, sub)
    r2 = cmd(mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 1)
    log(f"set mode ack={r}, arm ack={r2}")
    pump(gcs, 2)
    if state["armed"]:
        armed_ok = True
        break
    pump(gcs, 3)
if not armed_ok:
    sys.exit("could not arm")

result = {"scenario": SCEN, "max_dist_home_m": 0.0, "max_alt_m": 0.0, "rtl_seen": False, "landed": False, "rtl_at_dist_m": None}
t_start = time.time()
dl_cut = False
shrunk = False
manual_started = False
conn = gcs
while time.time() - t_start < 420:
    pump(conn, 1)
    d = dist_home()
    result["max_dist_home_m"] = max(result["max_dist_home_m"], d)
    result["max_alt_m"] = max(result["max_alt_m"], state["rel"])
    if "RTL" in state["mode"] and not result["rtl_seen"]:
        result["rtl_seen"] = True
        result["rtl_at_dist_m"] = round(d, 1)
        result["rtl_after_s"] = round(time.time() - t_start, 1)
    if SCEN == "geofence_shrink" and not shrunk and "MISSION" in state["mode"] and d > 28:
        log(f">>> shrinking the fence in flight: GF_MAX_HOR_DIST 100 -> 25 m while at dist_home={d:.1f} m")
        set_param("GF_MAX_HOR_DIST", 25.0)
        shrunk = True
    if SCEN == "geofence_manual" and not manual_started and state["rel"] > 2.0 and time.time() - t_start > 12:
        stick.update(on=True, x=0, z=500)
        pump(conn, 1)
        r = cmd(mavutil.mavlink.MAV_CMD_DO_SET_MODE, 1 | 128, 3, 0)   # POSCTL (Position mode)
        log(f">>> Position mode ack={r}; pushing the stick forward (north) towards the 25 m fence")
        stick.update(x=700)
        manual_started = True
        pump(conn, 0.2)
    if SCEN == "geofence_manual" and manual_started and result["rtl_seen"]:
        stick.update(x=0)
    if SCEN == "datalink" and not dl_cut and "MISSION" in state["mode"] and d > 15:
        log(f">>> cutting the GCS link now (no more GCS heartbeats), dist_home={d:.1f} m")
        send_hb = False
        dl_cut = True
        result["link_cut_at_s"] = round(time.time() - t_start, 1)
        while mon.recv_match(blocking=False) is not None:
            pass                # drop stale buffered messages
        conn = mon  # keep watching on the second (onboard) link without sending anything
    if result["rtl_seen"] or SCEN == "mission":
        if not state["armed"] and time.time() - t_start > 20:
            result["landed"] = True
            break

result["final_dist_home_m"] = round(dist_home(), 1)
result["max_dist_home_m"] = round(result["max_dist_home_m"], 1)
result["max_alt_m"] = round(result["max_alt_m"], 1)
result["duration_s"] = round(time.time() - t_start, 1)
result["failsafe_texts"] = [t for t in state["texts"] if any(k in t.lower() for k in ("failsafe", "geofence", "connection", "rtl", "return", "data link", "gcs"))]
log("RESULT", json.dumps(result))
with open(OUT + ".csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["t_s", "lat", "lon", "rel_alt_m", "dist_home_m", "mode"])
    for r in track:
        w.writerow([round(r[0] - T0, 1), r[1], r[2], round(r[3], 2), round(r[4], 2), r[5]])
json.dump(result, open(OUT + ".json", "w"), indent=1)
