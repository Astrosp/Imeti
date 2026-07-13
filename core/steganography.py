"""
Steganography Scanner — Detect hidden data embedded in images.
Implements LSB (Least Significant Bit) analysis and chi-square
statistical tests to identify potential steganographic content.
"""

import numpy as np
from PIL import Image
from dataclasses import dataclass, field
from typing import Optional, List, Tuple


@dataclass
class StegAnalysisResult:
    """Results from steganography analysis."""
    file_path: str
    is_suspicious: bool
    confidence: float  # 0.0 to 1.0
    lsb_ratio: float  # Ratio of 1s in LSB plane (should be ~0.5 for natural images)
    chi_square_p_value: float  # p-value from chi-square test
    entropy: float  # Shannon entropy of LSB plane
    details: str  # Human-readable explanation
    lsb_visual: Optional[np.ndarray] = field(default=None, repr=False)  # Visual LSB plane


class SteganographyScanner:
    """
    Analyze images for potential steganographic content.
    
    Implements multiple detection methods:
    1. LSB Ratio Analysis — checks distribution of least significant bits
    2. Chi-Square Test — statistical test for non-random LSB patterns
    3. Entropy Analysis — measures randomness of LSB plane
    """

    # Thresholds for detection
    LSB_RATIO_THRESHOLD = 0.03       # Deviation from 0.5
    CHI_SQUARE_THRESHOLD = 0.05      # p-value threshold
    ENTROPY_THRESHOLD = 0.95         # Normalized entropy (high = suspicious)
    CONFIDENCE_THRESHOLD = 0.6       # Overall confidence to flag as suspicious

    @staticmethod
    def analyze(image_path: str) -> StegAnalysisResult:
        """
        Perform comprehensive steganography analysis on an image.

        Args:
            image_path: Path to the image file.

        Returns:
            StegAnalysisResult with detection details.
        """
        img = Image.open(image_path).convert('RGB')
        pixels = np.array(img)

        # Extract LSB plane from all channels
        lsb_plane = pixels & 1  # Get least significant bit

        # 1. LSB Ratio Analysis
        lsb_ratio = SteganographyScanner._lsb_ratio_analysis(lsb_plane)

        # 2. Chi-Square Test
        chi_p_value = SteganographyScanner._chi_square_test(pixels)

        # 3. Entropy Analysis
        entropy = SteganographyScanner._entropy_analysis(lsb_plane)

        # 4. Generate visual LSB plane for display
        lsb_visual = SteganographyScanner._generate_lsb_visual(lsb_plane)

        # Calculate overall confidence
        confidence = SteganographyScanner._calculate_confidence(
            lsb_ratio, chi_p_value, entropy
        )

        is_suspicious = confidence >= SteganographyScanner.CONFIDENCE_THRESHOLD

        # Generate human-readable details
        details = SteganographyScanner._generate_report(
            lsb_ratio, chi_p_value, entropy, confidence, is_suspicious
        )

        return StegAnalysisResult(
            file_path=image_path,
            is_suspicious=is_suspicious,
            confidence=confidence,
            lsb_ratio=lsb_ratio,
            chi_square_p_value=chi_p_value,
            entropy=entropy,
            details=details,
            lsb_visual=lsb_visual,
        )

    @staticmethod
    def _lsb_ratio_analysis(lsb_plane: np.ndarray) -> float:
        """
        Analyze the ratio of 1s to 0s in the LSB plane.
        Natural images tend to have ~50% ratio.
        Steganographic content may shift this ratio.
        
        Returns:
            Ratio of 1-bits (0.0 to 1.0). ~0.5 is normal.
        """
        return float(np.mean(lsb_plane))

    @staticmethod
    def _chi_square_test(pixels: np.ndarray) -> float:
        """
        Perform chi-square test on pixel value pairs.
        
        In natural images, pairs of values (2i, 2i+1) have unequal frequencies.
        LSB embedding tends to equalize these pairs.
        
        Returns:
            p-value (low = more likely stego, high = likely clean).
        """
        # Flatten all channels
        flat = pixels.flatten().astype(np.int32)

        # Count occurrences of each value
        counts = np.bincount(flat, minlength=256)

        # Compare pairs (0,1), (2,3), (4,5), etc.
        chi_square = 0.0
        pairs = 0

        for i in range(0, 256, 2):
            expected = (counts[i] + counts[i + 1]) / 2.0
            if expected > 0:
                chi_square += ((counts[i] - expected) ** 2) / expected
                chi_square += ((counts[i + 1] - expected) ** 2) / expected
                pairs += 1

        if pairs == 0:
            return 1.0

        # Approximate p-value using chi-square distribution
        # degrees of freedom = number of pairs
        # For simplicity, use a normalized score
        normalized = chi_square / pairs
        # Lower normalized score = more suspicious (pairs are equalized)
        p_value = min(1.0, normalized / 2.0)

        return float(p_value)

    @staticmethod
    def _entropy_analysis(lsb_plane: np.ndarray) -> float:
        """
        Calculate Shannon entropy of the LSB plane.
        High entropy in LSB = possibly embedded data (encrypted/compressed data has high entropy).
        
        Returns:
            Normalized entropy (0.0 to 1.0). Higher = more random.
        """
        flat = lsb_plane.flatten()

        # Calculate byte-level entropy by grouping 8 bits
        # For simplicity, calculate bit-level entropy per channel
        total_bits = len(flat)
        ones = np.sum(flat)
        zeros = total_bits - ones

        if ones == 0 or zeros == 0:
            return 0.0

        p1 = ones / total_bits
        p0 = zeros / total_bits

        entropy = -(p1 * np.log2(p1) + p0 * np.log2(p0))
        return float(entropy)  # Max is 1.0 for perfectly random

    @staticmethod
    def _generate_lsb_visual(lsb_plane: np.ndarray) -> np.ndarray:
        """
        Generate a visual representation of the LSB plane.
        Amplifies LSBs to full brightness for visibility.
        
        Returns:
            numpy array (H, W, 3) with LSB visualization.
        """
        # Multiply LSBs by 255 so 0→black, 1→white
        visual = (lsb_plane * 255).astype(np.uint8)
        return visual

    @staticmethod
    def _calculate_confidence(lsb_ratio: float, chi_p_value: float, entropy: float) -> float:
        """
        Calculate overall confidence that steganography is present.
        
        Returns:
            Confidence score (0.0 to 1.0).
        """
        scores = []

        # LSB ratio: deviation from 0.5
        ratio_deviation = abs(lsb_ratio - 0.5)
        if ratio_deviation < SteganographyScanner.LSB_RATIO_THRESHOLD:
            # Very close to 0.5 could be stego (equalized) or natural
            scores.append(0.3)
        else:
            scores.append(0.1)

        # Chi-square: low p-value = suspicious
        if chi_p_value < SteganographyScanner.CHI_SQUARE_THRESHOLD:
            scores.append(0.8)
        elif chi_p_value < 0.1:
            scores.append(0.5)
        else:
            scores.append(0.1)

        # Entropy: very high entropy in LSB is suspicious
        if entropy > SteganographyScanner.ENTROPY_THRESHOLD:
            scores.append(0.7)
        elif entropy > 0.9:
            scores.append(0.4)
        else:
            scores.append(0.1)

        return sum(scores) / len(scores)

    @staticmethod
    def _generate_report(
        lsb_ratio: float,
        chi_p_value: float,
        entropy: float,
        confidence: float,
        is_suspicious: bool,
    ) -> str:
        """Generate a human-readable analysis report."""
        status = "⚠️ SUSPICIOUS" if is_suspicious else "✅ LIKELY CLEAN"

        report = (
            f"Steganography Analysis Report\n"
            f"{'=' * 40}\n"
            f"Status: {status}\n"
            f"Confidence: {confidence:.1%}\n"
            f"\n"
            f"LSB Ratio: {lsb_ratio:.4f} (expected ~0.5000)\n"
            f"  → {'Normal' if abs(lsb_ratio - 0.5) > 0.03 else 'Suspiciously balanced'}\n"
            f"\n"
            f"Chi-Square p-value: {chi_p_value:.4f}\n"
            f"  → {'Suspicious' if chi_p_value < 0.05 else 'Normal'} pattern distribution\n"
            f"\n"
            f"LSB Entropy: {entropy:.4f} (max 1.0)\n"
            f"  → {'High randomness detected' if entropy > 0.95 else 'Normal randomness'}\n"
        )

        return report

    @staticmethod
    def get_lsb_image(image_path: str) -> Image.Image:
        """
        Get a PIL Image showing the LSB plane visualization.
        Useful for displaying in the GUI.
        
        Args:
            image_path: Path to the image.
            
        Returns:
            PIL Image of the LSB visualization.
        """
        result = SteganographyScanner.analyze(image_path)
        if result.lsb_visual is not None:
            return Image.fromarray(result.lsb_visual)
        return Image.new('RGB', (100, 100), (0, 0, 0))
