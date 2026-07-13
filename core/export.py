"""
Export Engine — Save processed images with quality control and format conversion.
Handles metadata stripping on export, format conversion, and quality settings.
"""

import os
from typing import Optional, Tuple, Dict
from PIL import Image

from core.image_loader import SUPPORTED_FORMATS


# Export format options
EXPORT_FORMATS = {
    'Same as Original': None,
    'JPEG (.jpg)': 'JPEG',
    'PNG (.png)': 'PNG',
    'WebP (.webp)': 'WebP',
    'TIFF (.tiff)': 'TIFF',
    'BMP (.bmp)': 'BMP',
}

# Format to file extension mapping
FORMAT_EXTENSIONS = {
    'JPEG': '.jpg',
    'PNG': '.png',
    'WebP': '.webp',
    'TIFF': '.tiff',
    'BMP': '.bmp',
}


class ExportEngine:
    """Export processed images with full control over format, quality, and metadata."""

    @staticmethod
    def export(
        image: Image.Image,
        output_path: str,
        quality: int = 95,
        output_format: Optional[str] = None,
        strip_metadata: bool = True,
        preserve_icc: bool = False,
    ) -> Dict:
        """
        Export an image with specified settings.

        Args:
            image: PIL Image to save.
            output_path: Destination file path.
            quality: JPEG/WebP quality (1-100).
            output_format: Target format ('JPEG', 'PNG', etc.) or None for auto.
            strip_metadata: If True, strip all metadata from output.
            preserve_icc: If True, preserve ICC color profile even when stripping.

        Returns:
            Dict with export details:
                - path: Output file path
                - format: Format used
                - file_size: Output file size in bytes
                - dimensions: (width, height)
        """
        # Determine output format
        if output_format is None:
            ext = os.path.splitext(output_path)[1].lower()
            output_format = SUPPORTED_FORMATS.get(ext, 'JPEG')

        # Ensure correct file extension
        expected_ext = FORMAT_EXTENSIONS.get(output_format, '.jpg')
        current_ext = os.path.splitext(output_path)[1].lower()
        if current_ext != expected_ext and current_ext not in ('.jpg', '.jpeg'):
            output_path = os.path.splitext(output_path)[0] + expected_ext

        # Handle color mode conversions
        image = ExportEngine._ensure_compatible_mode(image, output_format)

        # Build save kwargs
        save_kwargs = ExportEngine._build_save_kwargs(
            output_format, quality, strip_metadata, preserve_icc, image
        )

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)

        # Save the image
        if strip_metadata:
            # Create a clean copy without metadata
            clean = Image.new(image.mode, image.size)
            clean.putdata(list(image.getdata()))
            clean.save(output_path, format=output_format, **save_kwargs)
        else:
            image.save(output_path, format=output_format, **save_kwargs)

        # Get output file info
        file_size = os.path.getsize(output_path)

        return {
            'path': output_path,
            'format': output_format,
            'file_size': file_size,
            'file_size_human': ExportEngine._human_size(file_size),
            'dimensions': (image.width, image.height),
        }

    @staticmethod
    def estimate_size(
        image: Image.Image,
        output_format: str,
        quality: int = 95,
    ) -> int:
        """
        Estimate output file size without actually saving.

        Args:
            image: PIL Image.
            output_format: Target format.
            quality: Quality setting.

        Returns:
            Estimated file size in bytes.
        """
        from io import BytesIO

        image = ExportEngine._ensure_compatible_mode(image, output_format)
        save_kwargs = ExportEngine._build_save_kwargs(
            output_format, quality, True, False, image
        )

        buffer = BytesIO()
        try:
            clean = Image.new(image.mode, image.size)
            clean.putdata(list(image.getdata()))
            clean.save(buffer, format=output_format, **save_kwargs)
            return buffer.tell()
        except Exception:
            # Rough estimation
            pixels = image.width * image.height
            if output_format == 'JPEG':
                return int(pixels * 0.3 * (quality / 100))
            elif output_format == 'PNG':
                return int(pixels * 1.5)
            else:
                return int(pixels * 3)

    @staticmethod
    def batch_export(
        images: list,
        output_dir: str,
        quality: int = 95,
        output_format: Optional[str] = None,
        strip_metadata: bool = True,
        progress_callback=None,
    ) -> list:
        """
        Export multiple images (batch processing).

        Args:
            images: List of tuples (PIL.Image, original_filename).
            output_dir: Output directory.
            quality: Quality setting.
            output_format: Target format or None for original.
            strip_metadata: Strip metadata from outputs.
            progress_callback: Optional callable(current, total, filename).

        Returns:
            List of export result dicts.
        """
        os.makedirs(output_dir, exist_ok=True)
        results = []

        for i, (image, filename) in enumerate(images):
            if progress_callback:
                progress_callback(i + 1, len(images), filename)

            # Build output path
            base_name = os.path.splitext(filename)[0]
            if output_format:
                ext = FORMAT_EXTENSIONS.get(output_format, '.jpg')
            else:
                ext = os.path.splitext(filename)[1] or '.jpg'

            output_path = os.path.join(output_dir, f"{base_name}_cleaned{ext}")

            # Avoid overwriting
            counter = 1
            while os.path.exists(output_path):
                output_path = os.path.join(output_dir, f"{base_name}_cleaned_{counter}{ext}")
                counter += 1

            try:
                result = ExportEngine.export(
                    image, output_path, quality, output_format, strip_metadata
                )
                result['status'] = 'success'
                result['original_filename'] = filename
            except Exception as e:
                result = {
                    'status': 'error',
                    'error': str(e),
                    'original_filename': filename,
                }

            results.append(result)

        return results

    @staticmethod
    def _ensure_compatible_mode(image: Image.Image, fmt: str) -> Image.Image:
        """Ensure image color mode is compatible with the target format."""
        if fmt == 'JPEG' and image.mode in ('RGBA', 'P', 'LA'):
            # JPEG doesn't support transparency
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if 'A' in image.mode else None)
            return background
        elif fmt == 'BMP' and image.mode not in ('RGB', 'L', '1', 'P'):
            return image.convert('RGB')
        return image

    @staticmethod
    def _build_save_kwargs(
        fmt: str,
        quality: int,
        strip_metadata: bool,
        preserve_icc: bool,
        image: Image.Image,
    ) -> dict:
        """Build format-specific save parameters."""
        kwargs = {}

        if fmt == 'JPEG':
            kwargs['quality'] = quality
            kwargs['optimize'] = True
            kwargs['subsampling'] = 0  # Best quality
        elif fmt == 'PNG':
            kwargs['optimize'] = True
        elif fmt == 'WebP':
            kwargs['quality'] = quality
            kwargs['method'] = 4  # Balanced compression
        elif fmt == 'TIFF':
            kwargs['compression'] = 'tiff_lzw'

        # ICC profile handling
        if preserve_icc and 'icc_profile' in image.info:
            kwargs['icc_profile'] = image.info['icc_profile']

        return kwargs

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        """Convert bytes to human-readable."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    @staticmethod
    def get_format_options() -> list:
        """Get list of available export format display names."""
        return list(EXPORT_FORMATS.keys())

    @staticmethod
    def get_format_from_display_name(display_name: str) -> Optional[str]:
        """Convert display name to PIL format string."""
        return EXPORT_FORMATS.get(display_name)
