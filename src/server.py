"""
server.py — Flask control server for the robotic arm scanner

Endpoints (per original design):
  /            main control page: MJPEG video feed + scan buttons
  /video_feed  streams annotated camera frames
  /move        triggers a scan routine in a background thread
  /progress    reports scan progress and detection state
  /history     displays the scan log
  /graph       safe vs explosive scan counts (for the web chart)

Camera capture, joystick input, and scan routines each run in daemon
threads so the server never blocks.

EECS 3216 project — reconstructed from the original project report
(design by Team 14: O. Olajonlu, M. Muzmmal, D. Soni,
B. Kaur, P. Singh).
"""

import json
import threading
import time
from datetime import datetime

import cv2
from flask import Flask, Response, jsonify, render_template, request

from arm_control import RoboticArm, setup_limit_switches
from aruco_detection import ArucoDetector, Camera
from scan_logger import ScanLogger

app = Flask(__name__)

arm = RoboticArm()
camera = Camera()
detector = ArucoDetector()
logger = ScanLogger("robotic_arm_scans.xlsx")

with open("config.json") as f:
    CONFIG = json.load(f)

# Scan state shared with /progress
scan_state = {
    "running": False,
    "position": None,
    "progress": 0,
    "detected_ids": [],
    "explosive": False,
}
_state_lock = threading.Lock()


# ----------------------------------------------------------------------
# Scan routine (runs in a daemon thread)
# ----------------------------------------------------------------------
def run_scan(positions: list, plate: str) -> None:
    """Move through preset positions, sweep the wrist, detect markers."""
    started = time.time()
    all_detected = set()

    with _state_lock:
        scan_state.update(running=True, progress=0,
                          detected_ids=[], explosive=False)

    for i, name in enumerate(positions):
        with _state_lock:
            scan_state["position"] = name

        # Move to the preset scan position (front / back / left / right)
        arm.move_smoothly_to_position(CONFIG["scan_positions"][name])

        # Sweep wrist while sampling frames for markers
        arm.smooth_wrist_movement(sweep_deg=30, cycles=2)
        deadline = time.time() + 2.0
        while time.time() < deadline:
            frame = camera.frame()
            if frame is not None:
                _, ids = detector.detect(frame)
                all_detected |= ids
            time.sleep(1 / 15)  # ~15 fps detection budget

        with _state_lock:
            scan_state["progress"] = int((i + 1) / len(positions) * 100)
            scan_state["detected_ids"] = sorted(all_detected)
            scan_state["explosive"] = bool(all_detected)

    # Return home and log the result
    arm.move_smoothly_to_position(CONFIG["scan_positions"]["home"])
    logger.log(
        timestamp=datetime.now(),
        plate=plate,
        explosive_detected=bool(all_detected),
        duration_s=round(time.time() - started, 2),
    )
    with _state_lock:
        scan_state["running"] = False


# ----------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    def generate():
        while True:
            frame = camera.frame()
            if frame is None:
                time.sleep(0.05)
                continue
            annotated, _ = detector.detect(frame)
            ok, jpeg = cv2.imencode(".jpg", annotated)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
                       + jpeg.tobytes() + b"\r\n")
    return Response(generate(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/move", methods=["POST"])
def move():
    if scan_state["running"]:
        return jsonify(error="scan already in progress"), 409

    data = request.get_json(force=True)
    plate = data.get("plate", "UNKNOWN")
    # "Scan All" runs all four presets sequentially
    positions = (["front", "back", "left", "right"]
                 if data.get("scan_all")
                 else [data.get("position", "front")])

    threading.Thread(target=run_scan, args=(positions, plate),
                     daemon=True).start()
    return jsonify(status="scan started", positions=positions)


@app.route("/progress")
def progress():
    with _state_lock:
        return jsonify(scan_state)


@app.route("/history")
def history():
    return jsonify(logger.entries())


@app.route("/graph")
def graph():
    entries = logger.entries()
    explosive = sum(1 for e in entries if e["explosive_detected"])
    return jsonify(total=len(entries), explosive=explosive,
                   safe=len(entries) - explosive)


if __name__ == "__main__":
    try:
        setup_limit_switches(arm)   # emergency stop ISRs (~50 ms halt)
    except (ImportError, RuntimeError):
        print("GPIO unavailable — running without limit switches (dev mode)")

    try:
        from joystick_control import start_joystick_thread
        start_joystick_thread(arm)  # manual override (daemon thread)
    except Exception as exc:
        print(f"Joystick unavailable: {exc}")

    app.run(host="0.0.0.0", port=5000, threaded=True)
