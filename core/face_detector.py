"""
Face Detector — Detect faces in images using OpenCV.

Two detection backends:
1. DNN (primary)  — ResNet-10 SSD model, higher accuracy. Requires model download.
2. Haar Cascade (fallback) — Ships with OpenCV, works offline with zero setup.

The detector automatically falls back to Haar if the DNN model
cannot be downloaded (no internet, firewall, etc.).
"""

import os
import ssl
import urllib.request
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

# ─── Model Paths ──────────────────────────────────────────────────────
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')

# DNN model files (using jsdelivr CDN to bypass GitHub firewall blocks)
PROTOTXT_URL = "https://cdn.jsdelivr.net/gh/opencv/opencv@master/samples/dnn/face_detector/deploy.prototxt"
CAFFEMODEL_URL = "https://cdn.jsdelivr.net/gh/opencv/opencv_3rdparty@dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel"

PROTOTXT_PATH = os.path.join(MODEL_DIR, 'deploy.prototxt')
CAFFEMODEL_PATH = os.path.join(MODEL_DIR, 'res10_300x300_ssd_iter_140000.caffemodel')

# Haar cascade
HAAR_CASCADE_URL = "https://cdn.jsdelivr.net/gh/opencv/opencv@master/data/haarcascades/haarcascade_frontalface_default.xml"
LOCAL_HAAR_CASCADE_PATH = os.path.join(MODEL_DIR, 'haarcascade_frontalface_default.xml')


@dataclass
class FaceRegion:
    """Represents a detected face bounding box."""
    x: int       # Top-left x
    y: int       # Top-left y
    w: int       # Width
    h: int       # Height
    confidence: float  # Detection confidence (0.0 to 1.0)

    @property
    def center(self) -> Tuple[int, int]:
        return (self.x + self.w // 2, self.y + self.h // 2)

    @property
    def area(self) -> int:
        return self.w * self.h

    def to_tuple(self) -> Tuple[int, int, int, int]:
        """Return as (x, y, w, h) tuple."""
        return (self.x, self.y, self.w, self.h)

    def to_slice(self) -> Tuple[slice, slice]:
        """Return as numpy array slices for cropping: [y_slice, x_slice]."""
        return (slice(self.y, self.y + self.h), slice(self.x, self.x + self.w))


class FaceDetector:
    """
    Detect faces in images using OpenCV.

    Uses DNN (ResNet-10 SSD) when the model is available for best accuracy.
    Falls back to Haar cascade (ships with OpenCV) if the DNN model
    can't be downloaded — so face detection ALWAYS works offline.
    """

    def __init__(self):
        self._dnn_net = None
        self._haar_cascade = None
        self._backend = None  # 'dnn' or 'haar'
        self._ready = False

    @property
    def backend_name(self) -> str:
        """Return the name of the active detection backend."""
        return self._backend or "none"

    def ensure_model(self, progress_callback=None) -> Tuple[bool, str]:
        """
        Ensure at least one face detection backend is ready.
        Tries DNN first, falls back to Haar cascade.

        Args:
            progress_callback: Optional callable(message: str) for status updates.

        Returns:
            (success_bool, error_message_string)
        """
        if self._ready:
            return True, ""

        errors = []

        # Try DNN model first (better accuracy)
        dnn_ok, dnn_err = self._try_load_dnn(progress_callback)
        if dnn_ok:
            self._backend = 'dnn'
            self._ready = True
            if progress_callback:
                progress_callback("Face detection ready (DNN mode — high accuracy)")
            return True, ""
        else:
            errors.append(f"DNN Error: {dnn_err}")

        # Fallback to Haar cascade (always available with OpenCV)
        haar_ok, haar_err = self._try_load_haar(progress_callback)
        if haar_ok:
            self._backend = 'haar'
            self._ready = True
            if progress_callback:
                progress_callback("Face detection ready (Haar cascade — offline mode)")
            return True, ""
        else:
            errors.append(f"Haar Error: {haar_err}")

        final_error = " | ".join(errors)
        if progress_callback:
            progress_callback(f"❌ No face detection backend available. {final_error}")
        return False, final_error

    def _try_load_dnn(self, progress_callback=None) -> Tuple[bool, str]:
        """Try to load the DNN face detection model."""
        os.makedirs(MODEL_DIR, exist_ok=True)

        # Download prototxt if needed
        if not os.path.exists(PROTOTXT_PATH):
            if progress_callback:
                progress_callback("Downloading DNN face model config...")
            ok, err = self._download_file(PROTOTXT_URL, PROTOTXT_PATH)
            if not ok:
                if progress_callback:
                    progress_callback("DNN model download failed — will use Haar cascade")
                return False, f"Prototxt download failed: {err}"

        # Download caffemodel if needed
        if not os.path.exists(CAFFEMODEL_PATH):
            if progress_callback:
                progress_callback("Downloading DNN face model (~10MB)...")
            ok, err = self._download_file(CAFFEMODEL_URL, CAFFEMODEL_PATH)
            if not ok:
                if progress_callback:
                    progress_callback("DNN model download failed — will use Haar cascade")
                # Clean up partial prototxt
                return False, f"Caffemodel download failed: {err}"

        # Load the network
        try:
            if hasattr(cv2.dnn, 'readNetFromCaffe'):
                self._dnn_net = cv2.dnn.readNetFromCaffe(PROTOTXT_PATH, CAFFEMODEL_PATH)
            else:
                self._dnn_net = cv2.dnn.readNet(PROTOTXT_PATH, CAFFEMODEL_PATH)
            return True, ""
        except Exception as e:
            if progress_callback:
                progress_callback(f"DNN model load failed: {e}")
            return False, f"DNN load failed: {str(e)}"

    def _try_load_haar(self, progress_callback=None) -> Tuple[bool, str]:
        """Load the Haar cascade face detector (ships with OpenCV)."""
        if not hasattr(cv2, 'CascadeClassifier'):
            return False, "CascadeClassifier not supported in this OpenCV build"
            
        try:
            # 1. Try OpenCV built-in by data path
            if hasattr(cv2, 'data') and hasattr(cv2.data, 'haarcascades'):
                cv_haar_path = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
                self._haar_cascade = cv2.CascadeClassifier(cv_haar_path)
                if not self._haar_cascade.empty():
                    return True, ""

            # 1.5 Try OpenCV built-in by filename (OpenCV internal resolution)
            self._haar_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
            if not self._haar_cascade.empty():
                return True, ""

            # 2. Try downloaded fallback
            if not os.path.exists(LOCAL_HAAR_CASCADE_PATH):
                if progress_callback:
                    progress_callback("Downloading Haar cascade fallback...")
                os.makedirs(MODEL_DIR, exist_ok=True)
                ok, err = self._download_file(HAAR_CASCADE_URL, LOCAL_HAAR_CASCADE_PATH)
                if not ok:
                    if progress_callback:
                        progress_callback("Haar cascade download failed")
                    return False, f"Download failed: {err}"
            
            self._haar_cascade = cv2.CascadeClassifier(LOCAL_HAAR_CASCADE_PATH)
            if not self._haar_cascade.empty():
                return True, ""

            if progress_callback:
                progress_callback("Failed to load Haar cascade")
            return False, "Cascade file is invalid or empty"
        except Exception as e:
            if progress_callback:
                progress_callback(f"Haar cascade load failed: {e}")
            return False, f"Exception: {str(e)}"

    @staticmethod
    def _download_file(url: str, dest_path: str) -> Tuple[bool, str]:
        """Download a file with SSL fallback for restrictive environments."""
        last_error = ""
        try:
            # Try normal download first
            urllib.request.urlretrieve(url, dest_path)
            return True, ""
        except Exception as e:
            last_error = str(e)

        try:
            # Fallback: skip SSL verification (some corporate firewalls)
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, context=ctx) as response:
                with open(dest_path, 'wb') as f:
                    f.write(response.read())
            return True, ""
        except Exception as e:
            last_error = f"{last_error} | Fallback failed: {str(e)}"
            # Clean up partial file
            if os.path.exists(dest_path):
                try:
                    os.remove(dest_path)
                except OSError:
                    pass
            return False, last_error

    def detect_faces(
        self,
        image: np.ndarray,
        confidence_threshold: float = 0.5,
        min_face_size: int = 20,
    ) -> List[FaceRegion]:
        """
        Detect faces in an image.

        Args:
            image: OpenCV image (BGR numpy array).
            confidence_threshold: Minimum confidence (0.0-1.0). Used by DNN.
            min_face_size: Minimum face size in pixels.

        Returns:
            List of FaceRegion objects for each detected face.
        """
        if not self._ready:
            ok, err_msg = self.ensure_model()
            if not ok:
                raise RuntimeError(
                    f"No face detection backend available. Details: {err_msg}"
                )

        if self._backend == 'dnn':
            return self._detect_dnn(image, confidence_threshold, min_face_size)
        else:
            return self._detect_haar(image, min_face_size)

    def _detect_dnn(
        self,
        image: np.ndarray,
        confidence_threshold: float,
        min_face_size: int,
    ) -> List[FaceRegion]:
        """Detect faces using DNN backend."""
        h, w = image.shape[:2]

        # Preserve aspect ratio to prevent faces from squishing into ovals.
        # Scale up the resolution slightly (max 800px) so small faces in group
        # photos remain large enough for the AI to recognize with high confidence.
        target_max = 800
        scale = target_max / max(h, w)
        
        # If image is tiny, ensure we at least feed 300px to the network
        if max(h, w) < 300:
            scale = 300 / max(h, w)
            
        blob_w = int(w * scale)
        blob_h = int(h * scale)

        blob = cv2.dnn.blobFromImage(
            image,
            scalefactor=1.0,
            size=(blob_w, blob_h),
            mean=(104.0, 177.0, 123.0),
            swapRB=False,
            crop=False
        )

        self._dnn_net.setInput(blob)
        detections = self._dnn_net.forward()

        faces = []
        for i in range(detections.shape[2]):
            confidence = float(detections[0, 0, i, 2])

            if confidence < confidence_threshold:
                continue

            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            x1, y1, x2, y2 = box.astype(int)

            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(w, x2)
            y2 = min(h, y2)

            face_w = x2 - x1
            face_h = y2 - y1

            if face_w < min_face_size or face_h < min_face_size:
                continue

            faces.append(FaceRegion(
                x=x1, y=y1, w=face_w, h=face_h,
                confidence=confidence,
            ))

        faces.sort(key=lambda f: f.confidence, reverse=True)
        return faces

    def _detect_haar(
        self,
        image: np.ndarray,
        min_face_size: int,
    ) -> List[FaceRegion]:
        """Detect faces using Haar cascade backend."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)

        detections = self._haar_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(min_face_size, min_face_size),
            flags=cv2.CASCADE_SCALE_IMAGE,
        )

        faces = []
        if len(detections) > 0:
            for (x, y, w, h) in detections:
                # Haar doesn't give confidence, use a fixed 0.8
                faces.append(FaceRegion(
                    x=int(x), y=int(y), w=int(w), h=int(h),
                    confidence=0.80,
                ))

        faces.sort(key=lambda f: f.area, reverse=True)
        return faces

    def detect_from_pil(
        self,
        pil_image: Image.Image,
        confidence_threshold: float = 0.5,
    ) -> List[FaceRegion]:
        """
        Detect faces from a PIL Image.
        Convenience wrapper that converts PIL → OpenCV format.
        """
        cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        return self.detect_faces(cv_image, confidence_threshold)

    def detect_from_file(
        self,
        image_path: str,
        confidence_threshold: float = 0.5,
    ) -> List[FaceRegion]:
        """Detect faces from an image file path."""
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        return self.detect_faces(image, confidence_threshold)

    def draw_detections(
        self,
        image: np.ndarray,
        faces: List[FaceRegion],
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2,
        show_confidence: bool = True,
    ) -> np.ndarray:
        """Draw detection bounding boxes on an image (for preview)."""
        result = image.copy()

        for face in faces:
            cv2.rectangle(
                result,
                (face.x, face.y),
                (face.x + face.w, face.y + face.h),
                color,
                thickness,
            )

            if show_confidence:
                label = f"{face.confidence:.0%}"
                label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]

                cv2.rectangle(
                    result,
                    (face.x, face.y - label_size[1] - 10),
                    (face.x + label_size[0] + 6, face.y),
                    color,
                    -1,
                )
                cv2.putText(
                    result,
                    label,
                    (face.x + 3, face.y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 0, 0),
                    1,
                )

        return result


# Singleton instance for the app
_detector_instance = None


def get_face_detector() -> FaceDetector:
    """Get the singleton FaceDetector instance."""
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = FaceDetector()
    return _detector_instance
