import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class DetectedCard:
    quad: np.ndarray          # 4 corner points [[x, y], [x, y], [x, y], [x, y]] (TL, TR, BR, BL)
    warped_image: np.ndarray  # 400x580 flattened standard card image
    center: Tuple[int, int]   # Center coordinate (x, y)
    area: float               # Area in pixels
    aspect_ratio: float       # Width / Height ratio (~0.686 for OCG standard 59x86mm)
    confidence: float         # 0.0 ~ 1.0 confidence score

class CardDetector:
    """
    High-speed, robust Card Boundary Detector & Perspective Transformer.
    Supports Single-Card Auto-Stability Mode and Multi-Card Mat Scanning.
    """
    
    CARD_WIDTH = 400
    CARD_HEIGHT = 582
    IDEAL_ASPECT_RATIO = CARD_WIDTH / CARD_HEIGHT  # ~0.687
    ASPECT_TOLERANCE = 0.20  # 0.50 ~ 0.88 range tolerance for perspective tilts

    def __init__(self):
        # Stability tracking history (last 10 frames)
        self.stability_history: List[Tuple[int, int]] = []
        self.stability_threshold = 8.0  # Max pixel drift in pixels
        self.stability_frame_count = 8   # Number of stable frames required

    @staticmethod
    def order_points(pts: np.ndarray) -> np.ndarray:
        """
        Orders coordinates: [top-left, top-right, bottom-right, bottom-left].
        """
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]  # Top-left has smallest sum
        rect[2] = pts[np.argmax(s)]  # Bottom-right has largest sum

        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]  # Top-right has smallest diff
        rect[3] = pts[np.argmax(diff)]  # Bottom-left has largest diff
        return rect

    def warp_card(self, image: np.ndarray, pts: np.ndarray) -> np.ndarray:
        """Warps quadrilateral region into flat 400x582 card image."""
        rect = self.order_points(pts)
        dst = np.array([
            [0, 0],
            [self.CARD_WIDTH - 1, 0],
            [self.CARD_WIDTH - 1, self.CARD_HEIGHT - 1],
            [0, self.CARD_HEIGHT - 1]
        ], dtype="float32")

        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (self.CARD_WIDTH, self.CARD_HEIGHT))
        return warped

    def detect_cards(self, frame: np.ndarray, multi_mode: bool = False) -> List[DetectedCard]:
        """
        Detects 1 or multiple cards in the given frame.
        """
        h, w = frame.shape[:2]
        min_card_area = (w * h) * 0.03  # Card must be at least 3% of camera view
        max_card_area = (w * h) * 0.85

        # 1. Grayscale & Noise Reduction
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # 2. Adaptive Canny Edge Detection with Dilation
        edges = cv2.Canny(blurred, 40, 140)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        dilated = cv2.dilate(edges, kernel, iterations=1)

        # 3. Find Contours
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detected_cards: List[DetectedCard] = []

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_card_area or area > max_card_area:
                continue

            # Approximate contour to polygon
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.03 * peri, True)

            # Must be a 4-point convex polygon
            if len(approx) == 4 and cv2.isContourConvex(approx):
                pts = approx.reshape(4, 2)
                ordered = self.order_points(pts)
                
                # Check aspect ratio
                width_a = np.linalg.norm(ordered[0] - ordered[1])
                width_b = np.linalg.norm(ordered[3] - ordered[2])
                height_a = np.linalg.norm(ordered[0] - ordered[3])
                height_b = np.linalg.norm(ordered[1] - ordered[2])
                
                avg_w = (width_a + width_b) / 2.0
                avg_h = (height_a + height_b) / 2.0
                
                if avg_h == 0:
                    continue
                    
                ratio = avg_w / avg_h
                # If held horizontally (ratio ~ 1.45), invert ratio
                if ratio > 1.0:
                    ratio = 1.0 / ratio

                if abs(ratio - self.IDEAL_ASPECT_RATIO) < self.ASPECT_TOLERANCE:
                    warped = self.warp_card(frame, pts)
                    center_x = int(np.mean(ordered[:, 0]))
                    center_y = int(np.mean(ordered[:, 1]))
                    
                    confidence = max(0.0, 1.0 - abs(ratio - self.IDEAL_ASPECT_RATIO) * 2.5)
                    detected_cards.append(DetectedCard(
                        quad=ordered,
                        warped_image=warped,
                        center=(center_x, center_y),
                        area=area,
                        aspect_ratio=ratio,
                        confidence=round(confidence, 2)
                    ))

        # Sort by area descending (largest card first)
        detected_cards.sort(key=lambda c: c.area, reverse=True)

        if not multi_mode and detected_cards:
            return [detected_cards[0]]
        return detected_cards

    def check_stability(self, card: Optional[DetectedCard]) -> bool:
        """
        Returns True if a card has remained in the same position for N consecutive frames.
        Used to trigger automatic shutter/recognition.
        """
        if card is None:
            self.stability_history.clear()
            return False

        self.stability_history.append(card.center)
        if len(self.stability_history) > self.stability_frame_count:
            self.stability_history.pop(0)

        if len(self.stability_history) < self.stability_frame_count:
            return False

        # Calculate max distance drift in history
        centers = np.array(self.stability_history)
        mean_center = np.mean(centers, axis=0)
        max_dist = np.max(np.linalg.norm(centers - mean_center, axis=1))

        if max_dist < self.stability_threshold:
            return True
        return False
