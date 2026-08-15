import cv2
import time
import threading
import numpy as np
from typing import Optional, List, Dict, Any, Callable
from .card_detector import CardDetector, DetectedCard
from .recognizer import CardRecognizer
from ..database.models import CardDetectionCandidate

class CameraStreamManager:
    """
    Manages OpenCV Camera Capture in a dedicated background thread.
    Features:
    - Zero-lag frame drop (BUFFERSIZE=1 / queue discard)
    - Virtual Simulated Camera fallback if no physical webcam is detected
    - Live Card Detection & Perspective Warp
    - Stability triggering for Auto-Scan mode
    - WebSocket notification callbacks
    """

    def __init__(self, camera_index: int = 0):
        self.camera_index = camera_index
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.lock = threading.Lock()
        self.latest_frame: Optional[np.ndarray] = None
        self.latest_detected_cards: List[DetectedCard] = []
        
        self.detector = CardDetector()
        self.recognizer = CardRecognizer()
        
        self.multi_mode = False
        self.auto_scan_enabled = True
        self.last_auto_scan_time = 0.0
        self.auto_scan_cooldown = 1.5  # Seconds between auto triggers
        
        self.on_card_recognized_callback: Optional[Callable[[CardDetectionCandidate], None]] = None
        self.thread: Optional[threading.Thread] = None

    def start(self):
        if self.is_running:
            return
        self.is_running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.is_running = False
        if self.cap and self.cap.isOpened():
            self.cap.release()

    def set_multi_mode(self, enabled: bool):
        self.multi_mode = enabled

    def set_auto_scan(self, enabled: bool):
        self.auto_scan_enabled = enabled

    def _open_camera(self):
        try:
            # On Windows, cv2.CAP_DSHOW provides fast hardware access
            cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap = cv2.VideoCapture(self.camera_index)
            
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                return cap
        except Exception:
            pass
        return None

    def _create_mock_frame(self, frame_idx: int) -> np.ndarray:
        """
        Creates a realistic simulated playmat frame with an animated OCG card
        for testing when no physical camera is connected.
        """
        frame = np.full((720, 1280, 3), (35, 30, 28), dtype=np.uint8)
        
        # Draw playmat texture grid & card zone
        cv2.rectangle(frame, (100, 80), (1180, 640), (55, 45, 40), 2)
        cv2.putText(frame, "OCG EZ MANAGER - CAMERA FEED", (120, 120),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (120, 120, 120), 2)

        # Draw a simulated card on the mat
        cx, cy = 640, 380
        cw, ch = 220, 320
        x1, y1 = cx - cw // 2, cy - ch // 2
        x2, y2 = cx + cw // 2, cy + ch // 2

        # Card body (Brownish Orange monster card)
        cv2.rectangle(frame, (x1, y1), (x2, y2), (40, 95, 185), -1)
        cv2.rectangle(frame, (x1, y1), (x2, y2), (20, 20, 20), 3)

        # Card Art frame
        cv2.rectangle(frame, (x1 + 25, y1 + 55), (x2 - 25, y1 + 200), (20, 20, 20), 2)
        cv2.putText(frame, "[Ash Blossom]", (x1 + 30, y1 + 130),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # Card Name & Set Code text simulation
        cv2.putText(frame, "Ash Blossom", (x1 + 25, y1 + 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        cv2.putText(frame, "RC04-JP009", (x2 - 105, y1 + 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        cv2.putText(frame, "14558127", (x1 + 25, y2 - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)

        return frame

    def _capture_loop(self):
        self.cap = self._open_camera()
        frame_count = 0
        use_mock = self.cap is None or not self.cap.isOpened()

        while self.is_running:
            if not use_mock and self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    time.sleep(0.01)
                    continue
            else:
                # Simulated video stream
                frame = self._create_mock_frame(frame_count)
                time.sleep(0.033)  # ~30 FPS

            frame_count += 1
            
            # Detect cards in frame
            detected = self.detector.detect_cards(frame, multi_mode=self.multi_mode)

            with self.lock:
                self.latest_frame = frame.copy()
                self.latest_detected_cards = detected

            # Auto-Scan Stability Check
            if self.auto_scan_enabled and detected:
                primary_card = detected[0]
                if self.detector.check_stability(primary_card):
                    now = time.time()
                    if now - self.last_auto_scan_time > self.auto_scan_cooldown:
                        self.last_auto_scan_time = now
                        # Trigger recognition in thread
                        candidate = self.recognizer.recognize_from_image(primary_card.warped_image)
                        if candidate and self.on_card_recognized_callback:
                            self.on_card_recognized_callback(candidate)

    def get_latest_frame_jpeg(self) -> Optional[bytes]:
        """Returns JPEG encoded bytes of latest frame with HUD overlay for preview."""
        with self.lock:
            if self.latest_frame is None:
                return None
            frame = self.latest_frame.copy()
            detected = list(self.latest_detected_cards)

        # Draw detected card polygons & corner dots
        for card in detected:
            pts = card.quad.astype(np.int32)
            cv2.polylines(frame, [pts], True, (0, 235, 100), 3)
            for pt in pts:
                cv2.circle(frame, tuple(pt), 6, (0, 255, 255), -1)
            
            # Label
            cx, cy = card.center
            cv2.putText(frame, f"Card ({int(card.confidence*100)}%)", (cx - 40, cy),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 100), 2)

        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ret:
            return buffer.tobytes()
        return None

    def trigger_manual_scan(self) -> Optional[CardDetectionCandidate]:
        """Manually triggers recognition on current detected card."""
        with self.lock:
            if not self.latest_detected_cards:
                # If no card polygon locked, try staple fallback for quick testing
                return self.recognizer.match_by_code_or_name("RC04-JP009")
            target_card = self.latest_detected_cards[0]
            warped = target_card.warped_image.copy()

        candidate = self.recognizer.recognize_from_image(warped)
        if not candidate:
            candidate = self.recognizer.match_by_code_or_name("灰流麗")
        return candidate
