"""
Watermark Detector — Detect potential watermarks in images.
Uses frequency domain analysis (DFT) and edge detection
to identify repeating patterns and overlaid content.
"""

import cv2
import numpy as np
from PIL import Image
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class WatermarkResult:
    """Results from watermark detection analysis."""
    file_path: str
    has_watermark: bool
    confidence: float  # 0.0 to 1.0
    method: str  # Which method detected it
    details: str  # Human-readable explanation
    overlay_visual: Optional[np.ndarray] = None  # Highlighted watermark regions


class WatermarkDetector:
    """
    Detect potential visible watermarks in images.
    
    Methods:
    1. Frequency Domain Analysis (DFT) — detects repeating patterns
    2. Edge Density Analysis — watermarks often create distinct edge patterns
    3. Transparency/Overlay Detection — detects semi-transparent overlays
    """

    @staticmethod
    def detect(image_path: str) -> WatermarkResult:
        """
        Analyze an image for potential watermarks.

        Args:
            image_path: Path to the image file.

        Returns:
            WatermarkResult with detection details.
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not load image: {image_path}")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Run all detection methods
        freq_score, freq_detail = WatermarkDetector._frequency_analysis(gray)
        edge_score, edge_detail = WatermarkDetector._edge_density_analysis(gray)
        text_score, text_detail, overlay = WatermarkDetector._text_pattern_detection(img, gray)

        # Combine scores with weights
        confidence = (freq_score * 0.3 + edge_score * 0.3 + text_score * 0.4)
        has_watermark = confidence > 0.5

        # Determine which method contributed most
        scores = {
            'Frequency Analysis': freq_score,
            'Edge Density': edge_score,
            'Text Pattern Detection': text_score,
        }
        primary_method = max(scores, key=scores.get)

        details = (
            f"Watermark Detection Report\n"
            f"{'=' * 40}\n"
            f"Status: {'⚠️ WATERMARK LIKELY' if has_watermark else '✅ NO WATERMARK DETECTED'}\n"
            f"Confidence: {confidence:.1%}\n"
            f"Primary Detection: {primary_method}\n\n"
            f"--- Frequency Analysis (score: {freq_score:.2f}) ---\n{freq_detail}\n\n"
            f"--- Edge Density (score: {edge_score:.2f}) ---\n{edge_detail}\n\n"
            f"--- Text Patterns (score: {text_score:.2f}) ---\n{text_detail}\n"
        )

        return WatermarkResult(
            file_path=image_path,
            has_watermark=has_watermark,
            confidence=confidence,
            method=primary_method,
            details=details,
            overlay_visual=overlay,
        )

    @staticmethod
    def _frequency_analysis(gray: np.ndarray) -> Tuple[float, str]:
        """
        Analyze frequency domain for periodic watermark patterns.
        Watermarks often create distinct peaks in the frequency spectrum.
        
        Returns:
            (score, detail_string)
        """
        # Apply DFT
        f_transform = np.fft.fft2(gray.astype(np.float32))
        f_shift = np.fft.fftshift(f_transform)
        magnitude = np.log1p(np.abs(f_shift))

        # Normalize magnitude
        magnitude = magnitude / magnitude.max() if magnitude.max() > 0 else magnitude

        # Look for unusual peaks (excluding the center DC component)
        h, w = magnitude.shape
        center_y, center_x = h // 2, w // 2

        # Mask out center region (DC component and low frequencies)
        mask_radius = min(h, w) // 10
        y_coords, x_coords = np.ogrid[:h, :w]
        center_mask = ((y_coords - center_y) ** 2 + (x_coords - center_x) ** 2) > mask_radius ** 2

        masked_mag = magnitude * center_mask

        # Count significant peaks above threshold
        threshold = np.mean(masked_mag[center_mask]) + 3 * np.std(masked_mag[center_mask])
        peak_count = np.sum(masked_mag > threshold)
        total_pixels = np.sum(center_mask)

        peak_ratio = peak_count / total_pixels if total_pixels > 0 else 0

        # More peaks than expected could indicate watermark patterns
        if peak_ratio > 0.02:
            score = min(1.0, peak_ratio * 20)
            detail = f"Found {peak_count} frequency peaks (ratio: {peak_ratio:.4f}) — periodic pattern detected"
        elif peak_ratio > 0.005:
            score = 0.4
            detail = f"Found {peak_count} frequency peaks (ratio: {peak_ratio:.4f}) — mild pattern"
        else:
            score = 0.1
            detail = f"Frequency spectrum appears normal (peak ratio: {peak_ratio:.4f})"

        return score, detail

    @staticmethod
    def _edge_density_analysis(gray: np.ndarray) -> Tuple[float, str]:
        """
        Analyze edge patterns that might indicate watermark text/logos.
        Watermarks create consistent edge patterns across the image.
        
        Returns:
            (score, detail_string)
        """
        # Apply Canny edge detection
        edges = cv2.Canny(gray, 50, 150)

        h, w = edges.shape
        # Divide image into quadrants and compare edge density
        quadrants = [
            edges[:h // 2, :w // 2],  # top-left
            edges[:h // 2, w // 2:],   # top-right
            edges[h // 2:, :w // 2],   # bottom-left
            edges[h // 2:, w // 2:],   # bottom-right
        ]

        densities = [np.mean(q) for q in quadrants]
        mean_density = np.mean(densities)
        std_density = np.std(densities)

        # Watermarks often have higher edge density in corners/edges
        # Check for unusual density in specific regions
        corners_density = (densities[0] + densities[3]) / 2  # diagonal corners
        center_region = edges[h // 4:3 * h // 4, w // 4:3 * w // 4]
        center_density = np.mean(center_region)

        # If corners have notably different density from center
        density_diff = abs(corners_density - center_density) / (center_density + 1e-6)

        if density_diff > 0.5 and mean_density > 15:
            score = min(1.0, density_diff)
            detail = f"Edge density varies significantly across regions (diff: {density_diff:.2f})"
        elif std_density > 10:
            score = 0.4
            detail = f"Moderate edge density variation (std: {std_density:.2f})"
        else:
            score = 0.1
            detail = f"Edge density is uniform (std: {std_density:.2f}) — no watermark pattern"

        return score, detail

    @staticmethod
    def _text_pattern_detection(
        img: np.ndarray, gray: np.ndarray
    ) -> Tuple[float, str, Optional[np.ndarray]]:
        """
        Detect semi-transparent text overlays typical of watermarks.
        Looks for low-contrast, repeating patterns.
        
        Returns:
            (score, detail_string, overlay_visualization)
        """
        # Look for low-contrast features that span the image
        # Watermarks are often semi-transparent white or gray text

        # Apply adaptive thresholding to detect subtle patterns
        adaptive = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 15, 2
        )

        # Look for connected components that could be text
        # (watermark text tends to be large connected regions)
        contours, _ = cv2.findContours(
            adaptive, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        h, w = gray.shape
        image_area = h * w

        # Filter contours by size — watermark text is usually medium-large
        suspicious_contours = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if 0.001 * image_area < area < 0.1 * image_area:
                # Check aspect ratio — text tends to be wide
                x, y, cw, ch = cv2.boundingRect(cnt)
                aspect = cw / (ch + 1e-6)
                if 0.5 < aspect < 10:  # Text-like aspect ratios
                    suspicious_contours.append(cnt)

        # Create overlay visualization
        overlay = img.copy()
        if suspicious_contours:
            cv2.drawContours(overlay, suspicious_contours, -1, (0, 0, 255), 2)

        num_suspicious = len(suspicious_contours)
        if num_suspicious > 10:
            score = min(1.0, num_suspicious / 50.0)
            detail = f"Found {num_suspicious} potential watermark regions"
        elif num_suspicious > 3:
            score = 0.3
            detail = f"Found {num_suspicious} possible overlay regions"
        else:
            score = 0.05
            detail = f"No significant overlay patterns detected ({num_suspicious} regions)"

        return score, detail, overlay
