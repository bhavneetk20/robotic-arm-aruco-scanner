"""
joystick_control.py — Manual override via USB gamepad (PyGame)

Analog axes map to Base / Shoulder / Elbow / Wrist joints; buttons
open and close the gripper. Used for troubleshooting, precise
alignment, and calibration.

EECS 3216 project — reconstructed from the original project report
(design by Team 14: O. Olajonlu, M. Muzmmal, D. Soni,
B. Kaur, P. Singh).
"""

import threading
import time

import pygame

# axis index -> joint
AXIS_MAP = {0: "base", 1: "shoulder", 2: "elbow", 3: "wrist"}
BTN_GRIPPER_OPEN = 0
BTN_GRIPPER_CLOSE = 1

DEADZONE = 0.15
DEG_PER_TICK = 2.0   # joint speed per loop iteration at full deflection
LOOP_HZ = 20


def _joystick_loop(arm) -> None:
    pygame.init()
    pygame.joystick.init()
    if pygame.joystick.get_count() == 0:
        print("No joystick detected — manual override disabled")
        return

    js = pygame.joystick.Joystick(0)
    js.init()
    print(f"Joystick connected: {js.get_name()}")

    while True:
        pygame.event.pump()

        for axis, joint in AXIS_MAP.items():
            value = js.get_axis(axis)
            if abs(value) > DEADZONE:
                arm.set_joint(joint,
                              arm.current[joint] + value * DEG_PER_TICK)

        if js.get_button(BTN_GRIPPER_OPEN):
            arm.gripper(open_=True)
        elif js.get_button(BTN_GRIPPER_CLOSE):
            arm.gripper(open_=False)

        time.sleep(1 / LOOP_HZ)


def start_joystick_thread(arm) -> None:
    """Run the joystick loop as a daemon thread (never blocks Flask)."""
    threading.Thread(target=_joystick_loop, args=(arm,), daemon=True).start()
