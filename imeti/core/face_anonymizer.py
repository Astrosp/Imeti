import cv2
import numpy as np
from typing import List, Tuple, Optional
from enum import Enum

from imeti.core.face_detector import FaceRegion


class AnonymizeMethod(Enum):
    GAUSSIAN_BLUR = "Gaussian Blur"
    PIXELATE = "Pixelate"
    BLACK_BAR = "Black Bar"
    SOLID_FILL = "Solid Fill"


class FaceAnonymizer:

    @staticmethod
    def anonymize(
        image: np.ndarray,
        faces: List[FaceRegion],
        method: AnonymizeMethod = AnonymizeMethod.GAUSSIAN_BLUR,
        intensity: int = 51,
        fill_color: Tuple[int, int, int] = (0, 0, 0),
    ) -> np.ndarray:

        result = image.copy()

        for face in faces:
            if method == AnonymizeMethod.GAUSSIAN_BLUR:
                result = FaceAnonymizer._apply_blur(result, face, intensity)
            elif method == AnonymizeMethod.PIXELATE:
                result = FaceAnonymizer._apply_pixelate(result, face, intensity)
            elif method == AnonymizeMethod.BLACK_BAR:
                result = FaceAnonymizer._apply_black_bar(result, face)
            elif method == AnonymizeMethod.SOLID_FILL:
                result = FaceAnonymizer._apply_solid_fill(result, face, fill_color)

        return result

    @staticmethod
    def _apply_blur(
        image: np.ndarray,
        face: FaceRegion,
        kernel_size: int = 51,
    ) -> np.ndarray:

        result = image.copy()

        kernel_size = max(3, kernel_size)
        if kernel_size % 2 == 0:
            kernel_size += 1

        y_slice, x_slice = face.to_slice()
        face_roi = result[y_slice, x_slice]

        if face_roi.size == 0:
            return result

        blurred = cv2.GaussianBlur(face_roi, (kernel_size, kernel_size), 30)
        result[y_slice, x_slice] = blurred

        return result

    @staticmethod
    def _apply_pixelate(
        image: np.ndarray,
        face: FaceRegion,
        block_size: int = 10,
    ) -> np.ndarray:
    
        result = image.copy()
        block_size = max(2, block_size)

        y_slice, x_slice = face.to_slice()
        face_roi = result[y_slice, x_slice]

        if face_roi.size == 0:
            return result

        h, w = face_roi.shape[:2]

        small = cv2.resize(face_roi, (max(1, w // block_size), max(1, h // block_size)),
                           interpolation=cv2.INTER_LINEAR)
        pixelated = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)

        result[y_slice, x_slice] = pixelated
        return result

    @staticmethod
    def _apply_black_bar(
        image: np.ndarray,
        face: FaceRegion,
    ) -> np.ndarray:
    
        result = image.copy()

        # Eye region: approximately 25%-50% from top of face bounding box
        bar_y1 = face.y + int(face.h * 0.2)
        bar_y2 = face.y + int(face.h * 0.5)
        bar_x1 = face.x - int(face.w * 0.05)  # Slightly wider than face
        bar_x2 = face.x + face.w + int(face.w * 0.05)

        # Clamp to image boundaries
        h, w = result.shape[:2]
        bar_x1 = max(0, bar_x1)
        bar_y1 = max(0, bar_y1)
        bar_x2 = min(w, bar_x2)
        bar_y2 = min(h, bar_y2)

        # Draw black rectangle
        cv2.rectangle(result, (bar_x1, bar_y1), (bar_x2, bar_y2), (0, 0, 0), -1)

        return result

    @staticmethod
    def _apply_solid_fill(
        image: np.ndarray,
        face: FaceRegion,
        color: Tuple[int, int, int] = (0, 0, 0),
    ) -> np.ndarray:
    
        result = image.copy()

        # Use ellipse for a more natural face shape
        center = face.center
        axes = (face.w // 2, face.h // 2)

        cv2.ellipse(result, center, axes, 0, 0, 360, color, -1)

        return result

    @staticmethod
    def anonymize_pil(
        pil_image,
        faces: List[FaceRegion],
        method: AnonymizeMethod = AnonymizeMethod.GAUSSIAN_BLUR,
        intensity: int = 51,
        fill_color: Tuple[int, int, int] = (0, 0, 0),
    ):
        from PIL import Image as PILImage

        # Convert PIL (RGB) → OpenCV (BGR)
        cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

        # Convert fill color from RGB to BGR for OpenCV
        bgr_color = (fill_color[2], fill_color[1], fill_color[0])

        # Apply anonymization
        result = FaceAnonymizer.anonymize(
            cv_image, faces, method, intensity, bgr_color
        )

        # Convert back OpenCV (BGR) → PIL (RGB)
        result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
        return PILImage.fromarray(result_rgb)
