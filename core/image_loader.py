"""
Image Loader — Handles image loading, validation, and format detection.
Supports JPEG, PNG, TIFF, WebP, BMP formats.
"""

import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List, Tuple
from PIL import Image


# Supported image formats with their extensions
SUPPORTED_FORMATS = {
    '.jpg': 'JPEG',
    '.jpeg': 'JPEG',
    '.png': 'PNG',
    '.tiff': 'TIFF',
    '.tif': 'TIFF',
    '.webp': 'WebP',
    '.bmp': 'BMP',
}

SUPPORTED_EXTENSIONS = set(SUPPORTED_FORMATS.keys())

# File dialog filter string for tkinter
FILE_DIALOG_TYPES = [
    ("All Supported Images", " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)),
    ("JPEG Files", "*.jpg *.jpeg"),
    ("PNG Files", "*.png"),
    ("TIFF Files", "*.tiff *.tif"),
    ("WebP Files", "*.webp"),
    ("BMP Files", "*.bmp"),
    ("All Files", "*.*"),
]


@dataclass
class ImageInfo:
    """Holds information about a loaded image."""
    path: str
    filename: str
    format: str
    width: int
    height: int
    mode: str  # RGB, RGBA, L, etc.
    file_size: int  # bytes
    file_size_human: str  # e.g., "2.4 MB"
    megapixels: float


class ImageLoader:
    """Loads and validates images for processing."""

    @staticmethod
    def is_supported(file_path: str) -> bool:
        """Check if a file has a supported image extension."""
        ext = Path(file_path).suffix.lower()
        return ext in SUPPORTED_EXTENSIONS

    @staticmethod
    def load(file_path: str) -> Image.Image:
        """
        Load an image from disk.

        Args:
            file_path: Absolute path to the image file.

        Returns:
            PIL.Image.Image object.

        Raises:
            FileNotFoundError: If the file doesn't exist.
            ValueError: If the format is not supported.
            PIL.UnidentifiedImageError: If the file is corrupted.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Image file not found: {file_path}")

        if not ImageLoader.is_supported(file_path):
            ext = Path(file_path).suffix.lower()
            raise ValueError(
                f"Unsupported image format: '{ext}'. "
                f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            )

        img = Image.open(file_path)
        # Force load the image data (Pillow lazy-loads by default)
        img.load()
        return img

    @staticmethod
    def get_info(file_path: str) -> ImageInfo:
        """
        Get detailed information about an image file.

        Args:
            file_path: Absolute path to the image file.

        Returns:
            ImageInfo dataclass with all file details.
        """
        img = ImageLoader.load(file_path)
        file_size = os.path.getsize(file_path)

        return ImageInfo(
            path=file_path,
            filename=os.path.basename(file_path),
            format=img.format or SUPPORTED_FORMATS.get(Path(file_path).suffix.lower(), "Unknown"),
            width=img.width,
            height=img.height,
            mode=img.mode,
            file_size=file_size,
            file_size_human=ImageLoader._human_readable_size(file_size),
            megapixels=round((img.width * img.height) / 1_000_000, 2),
        )

    @staticmethod
    def load_for_preview(file_path: str, max_size: Tuple[int, int] = (800, 600)) -> Image.Image:
        """
        Load an image resized for GUI preview (maintains aspect ratio).

        Args:
            file_path: Path to the image.
            max_size: Maximum (width, height) for the preview.

        Returns:
            Resized PIL.Image.Image.
        """
        img = ImageLoader.load(file_path)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        return img

    @staticmethod
    def scan_directory(directory_path: str) -> List[str]:
        """
        Scan a directory for all supported image files.
        Used for batch processing.

        Args:
            directory_path: Path to the directory to scan.

        Returns:
            List of absolute paths to supported image files.
        """
        if not os.path.isdir(directory_path):
            raise NotADirectoryError(f"Not a directory: {directory_path}")

        images = []
        for entry in os.scandir(directory_path):
            if entry.is_file() and ImageLoader.is_supported(entry.path):
                images.append(entry.path)

        return sorted(images)

    @staticmethod
    def _human_readable_size(size_bytes: int) -> str:
        """Convert bytes to human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
