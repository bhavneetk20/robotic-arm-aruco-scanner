# Robotic Arm Anti-Explosive Scanning System 🦾

Vision-guided **6-DOF robotic arm** that detects and tracks ArUco fiducial markers in real time to scan vehicles for potential threats — built for **EECS 3216 (Digital System Design)** at York University.

> 📄 Full technical report: [Project_Report.pdf](./Project_Report.pdf)

## Overview

The system combines an IoT-connected embedded controller with a five-servo robotic arm to scan vehicles, flag hazardous materials via pre-placed ArUco tags, log environmental data (air quality), and present analytics on an interactive web dashboard — designed to minimize human exposure at border checkpoints.

## System architecture

```
Web UI / Joystick → Flask server (Raspberry Pi 4)
                       ├── USB camera → OpenCV ArUco detection
                       ├── PCA9685 (I²C) → 5× servos (base, shoulder, elbow, wrist, gripper)
                       └── Sensors → cloud logging + anomaly detection
```

- **Platform:** Raspberry Pi 4 (ported from FPGA → Pi Pico → Pi 4 for USB camera + Python support)
- **Servo control:** PCA9685 I²C PWM driver
- **Vision:** OpenCV ArUco marker detection on live USB camera frames
- **Control:** Multi-threaded Flask server — camera capture, joystick (PyGame), and scan routines run concurrently
- **Modeling:** Hybrid model of discrete scan states + continuous servo motion

## Testing & validation

Unit tests, hardware-in-the-loop tests, and performance benchmarks (detailed in the report).

## Tech stack

`Python` · `OpenCV` · `Raspberry Pi 4` · `Flask` · `PCA9685` · `PyGame`

## Source code

```
src/
├── server.py            # Flask server — MJPEG feed, scan routines, progress/history/graph APIs
├── arm_control.py       # PCA9685 servo control — smooth interpolation, calibration, limit-switch e-stop
├── aruco_detection.py   # Threaded camera capture + ArUco 4x4 detection with ID overlays
├── joystick_control.py  # PyGame gamepad manual override (axes → joints, buttons → gripper)
├── scan_logger.py       # Excel scan log (timestamp, plate, detection flag, duration)
├── config.json          # Servo channels, calibration offsets, preset scan positions
└── requirements.txt
```

Run on a Raspberry Pi 4 with the PCA9685 + camera connected:

```bash
pip install -r src/requirements.txt
cd src && python server.py   # dashboard at http://<pi-ip>:5000
```

> The source in this repo was reconstructed from the architecture documented in the [original project report](./Project_Report.pdf) (the original Pi's filesystem was not preserved). Endpoints, motion routines, threading model, and logging format match the reported design.

## Team

Built with Oloruntimilehin Olajonlu, Mavra Muzmmal, Dhwani Soni, and Prabhpreet Singh.
