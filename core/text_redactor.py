"""
Text Redactor — Detect and redact text in images.
Uses OpenCV's EAST text detector for text region detection,
then applies blur/fill to obscure detected text.

This is an OPTIONAL feature — if the EAST model is not available,
the feature is gracefully disabled.
"""

import os
import urllib.request
from dataclasses import dataclass
from typing import List, Tuple, Optional

import cv2
import numpy as np

# EAST text detection model
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
EAST_MODEL_URL = "https://github.com/oyyd/frozen_east_text_detection/raw/master/frozen_east_text_detection.pb"
EAST_MODEL_PATH = os.path.join(MODEL_DIR, 'frozen_east_text_detection.pb')


@dataclass
class TextRegion:
    """A detected text region."""
    x: int
    y: int
    w: int
    h: int
    confidence: float
    angle: float = 0.0


class TextRedactor:
    """
    Detect and redact text regions in images.
    Uses OpenCV's EAST (Efficient and Accurate Scene Text) detector.
    """

    def __init__(self):
        self._net = None
        self._available = False

    def ensure_model(self, progress_callback=None) -> bool:
        """
        Ensure the EAST text detection model is downloaded.

        Args:
            progress_callback: Optional callable(message: str) for status updates.

        Returns:
            True if model is ready.
        """
        if self._available and self._net is not None:
            return True

        os.makedirs(MODEL_DIR, exist_ok=True)

        if not os.path.exists(EAST_MODEL_PATH):
            if progress_callback:
                progress_callback("Downloading EAST text detection model (~100MB)...")
            try:
                urllib.request.urlretrieve(EAST_MODEL_URL, EAST_MODEL_PATH)
            except Exception as e:
                if progress_callback:
                    progress_callback(f"Text detection model download failed: {e}")
                return False

        try:
            self._net = cv2.dnn.readNet(EAST_MODEL_PATH)
            self._available = True
            if progress_callback:
                progress_callback("Text detection model loaded!")
            return True
        except Exception as e:
            if progress_callback:
                progress_callback(f"Failed to load text model: {e}")
            return False

    @property
    def is_available(self) -> bool:
        """Check if text detection is available."""
        return self._available

    def detect_text(
        self,
        image: np.ndarray,
        confidence_threshold: float = 0.5,
        nms_threshold: float = 0.4,
    ) -> List[TextRegion]:
        """
        Detect text regions in an image.

        Args:
            image: OpenCV image (BGR).
            confidence_threshold: Minimum confidence for detection.
            nms_threshold: Non-maximum suppression threshold.

        Returns:
            List of TextRegion objects.
        """
        if not self._available:
            return []

        orig_h, orig_w = image.shape[:2]

        # EAST requires dimensions to be multiples of 32
        new_w = (orig_w // 32) * 32
        new_h = (orig_h // 32) * 32

        # Ensure minimum size
        new_w = max(32, min(new_w, 1280))
        new_h = max(32, min(new_h, 1280))

        ratio_w = orig_w / float(new_w)
        ratio_h = orig_h / float(new_h)

        resized = cv2.resize(image, (new_w, new_h))

        # EAST model output layers
        layer_names = [
            "feature_fusion/Conv_7/Sigmoid",
            "feature_fusion/concat_3",
        ]

        blob = cv2.dnn.blobFromImage(
            resized, 1.0, (new_w, new_h),
            (123.68, 116.78, 103.94),
            swapRB=True, crop=False
        )

        self._net.setInput(blob)

        try:
            scores, geometry = self._net.forward(layer_names)
        except Exception:
            return []

        # Decode predictions
        rects, confidences = self._decode_predictions(scores, geometry)

        if len(rects) == 0:
            return []

        # Apply non-maximum suppression
        indices = cv2.dnn.NMSBoxesRotated(
            rects, confidences, confidence_threshold, nms_threshold
        )

        text_regions = []

        if len(indices) > 0:
            for i in indices.flatten():
                center, size, angle = rects[i]
                # Scale back to original image size
                cx = int(center[0] * ratio_w)
                cy = int(center[1] * ratio_h)
                w = int(size[0] * ratio_w)
                h = int(size[1] * ratio_h)

                x = max(0, cx - w // 2)
                y = max(0, cy - h // 2)

                text_regions.append(TextRegion(
                    x=x, y=y, w=w, h=h,
                    confidence=float(confidences[i]),
                    angle=float(angle),
                ))

        return text_regions

    def _decode_predictions(
        self,
        scores: np.ndarray,
        geometry: np.ndarray,
    ) -> Tuple[list, list]:
        """Decode EAST model output into bounding boxes."""
        num_rows, num_cols = scores.shape[2:4]
        rects = []
        confidences = []

        for y in range(num_rows):
            scores_data = scores[0, 0, y]
            x_data0 = geometry[0, 0, y]
            x_data1 = geometry[0, 1, y]
            x_data2 = geometry[0, 2, y]
            x_data3 = geometry[0, 3, y]
            angles_data = geometry[0, 4, y]

            for x in range(num_cols):
                score = float(scores_data[x])

                if score < 0.5:
                    continue

                offset_x = x * 4.0
                offset_y = y * 4.0

                angle = float(angles_data[x])
                cos = np.cos(angle)
                sin = np.sin(angle)

                h = float(x_data0[x] + x_data2[x])
                w = float(x_data1[x] + x_data3[x])

                end_x = offset_x + cos * x_data1[x] + sin * x_data2[x]
                end_y = offset_y - sin * x_data1[x] + cos * x_data2[x]

                start_x = end_x - w
                start_y = end_y - h

                center = ((start_x + end_x) / 2.0, (start_y + end_y) / 2.0)

                rects.append((center, (w, h), -angle * 180.0 / np.pi))
                confidences.append(score)

        return rects, confidences

    def redact_text(
        self,
        image: np.ndarray,
        regions: Optional[List[TextRegion]] = None,
        method: str = 'blur',
        intensity: int = 51,
        fill_color: Tuple[int, int, int] = (0, 0, 0),
    ) -> np.ndarray:
        """
        Redact detected text regions.

        Args:
            image: OpenCV image (BGR).
            regions: Pre-detected text regions, or None to detect automatically.
            method: 'blur' or 'fill'.
            intensity: Blur kernel size.
            fill_color: Color for fill method (BGR).

        Returns:
            Image with redacted text.
        """
        if regions is None:
            regions = self.detect_text(image)

        result = image.copy()

        for region in regions:
            y1 = max(0, region.y)
            y2 = min(result.shape[0], region.y + region.h)
            x1 = max(0, region.x)
            x2 = min(result.shape[1], region.x + region.w)

            if method == 'blur':
                kernel = max(3, intensity)
                if kernel % 2 == 0:
                    kernel += 1
                roi = result[y1:y2, x1:x2]
                if roi.size > 0:
                    result[y1:y2, x1:x2] = cv2.GaussianBlur(
                        roi, (kernel, kernel), 30
                    )
            else:  # fill
                cv2.rectangle(result, (x1, y1), (x2, y2), fill_color, -1)

        return result

    def draw_detections(
        self,
        image: np.ndarray,
        regions: List[TextRegion],
        color: Tuple[int, int, int] = (0, 165, 255),
        thickness: int = 2,
    ) -> np.ndarray:
        """Draw text detection boxes on image for preview."""
        result = image.copy()

        for region in regions:
            cv2.rectangle(
                result,
                (region.x, region.y),
                (region.x + region.w, region.y + region.h),
                color,
                thickness,
            )
            label = f"Text {region.confidence:.0%}"
            cv2.putText(
                result, label,
                (region.x, region.y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1,
            )

        return result


# Singleton
_redactor_instance = None


def get_text_redactor() -> TextRedactor:
    """Get the singleton TextRedactor instance."""
    global _redactor_instance
    if _redactor_instance is None:
        _redactor_instance = TextRedactor()
    return _redactor_instance
