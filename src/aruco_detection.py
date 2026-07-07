"""
aruco_detection.py — Camera capture + ArUco marker detection

Detects 4x4 fiducial markers (IDs 0-3) placed on the test vehicle to
represent potential explosive placement points. Overlays marker IDs
and bounding boxes on each frame (~15 fps detection on Pi 4).

EECS 3216 project — reconstructed from the original project report
(design by Team 14: O. Olajonlu, M. Muzmmal, D. Soni,
B. Kaur, P. Singh).
"""

import threading

import cv2

# Marker IDs 0-3 mark potential explosive placement points
EXPLOSIVE_MARKER_IDS = {0, 1, 2, 3}


class Camera:
    """Threaded camera reader (Logitech C270, 640x480 @ 30 fps)."""

    def __init__(self, index: int = 0, width: int = 640, height: int = 480):
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, 30)

        self._frame = None
        self._lock = threading.Lock()
        self._running = True
        # Daemon thread so camera capture never blocks the Flask server
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while self._running:
            ok, frame = self.cap.read()
            if ok:
                with self._lock:
                    self._frame = frame

    def frame(self):
        with self._lock:
            return None if self._frame is None else self._frame.copy()

    def release(self):
        self._running = False
        self.cap.release()


class ArucoDetector:
    """OpenCV ArUco detection with ID/bounding-box overlay."""

    def __init__(self):
        self.dictionary = cv2.aruco.getPredefinedDictionary(
            cv2.aruco.DICT_4X4_50)
        self.params = cv2.aruco.DetectorParameters()
        self.detector = cv2.aruco.ArucoDetector(self.dictionary, self.params)

    def detect(self, frame):
        """
        Returns (annotated_frame, detected_ids).
        Draws marker outlines + IDs; flags explosive-tagged markers.
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids, _rejected = self.detector.detectMarkers(gray)

        detected = set()
        if ids is not None:
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)
            for marker_id, corner in zip(ids.flatten(), corners):
                detected.add(int(marker_id))
                x, y = corner[0][0].astype(int)
                label = (f"ID {marker_id} - EXPLOSIVE"
                         if int(marker_id) in EXPLOSIVE_MARKER_IDS
                         else f"ID {marker_id}")
                cv2.putText(frame, label, (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        return frame, detected
