"""
scan_logger.py — Excel scan log (robotic_arm_scans.xlsx)

Each entry records: timestamp, vehicle plate number, whether an
explosive marker was detected, and scan duration in seconds.
The /history and /graph web pages read from this log.

EECS 3216 project — reconstructed from the original project report
(design by Team 14: O. Olajonlu, M. Muzmmal, D. Soni,
B. Kaur, P. Singh).
"""

import os
from datetime import datetime

from openpyxl import Workbook, load_workbook

HEADERS = ["timestamp", "plate", "explosive_detected", "duration_s"]


class ScanLogger:
    def __init__(self, path: str = "robotic_arm_scans.xlsx"):
        self.path = path
        if not os.path.exists(path):
            wb = Workbook()
            wb.active.append(HEADERS)
            wb.save(path)

    def log(self, timestamp: datetime, plate: str,
            explosive_detected: bool, duration_s: float) -> None:
        wb = load_workbook(self.path)
        wb.active.append([
            timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            plate,
            explosive_detected,
            duration_s,
        ])
        wb.save(self.path)

    def entries(self) -> list:
        wb = load_workbook(self.path, read_only=True)
        rows = list(wb.active.iter_rows(min_row=2, values_only=True))
        return [dict(zip(HEADERS, row)) for row in rows]
