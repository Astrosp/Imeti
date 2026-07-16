import os
from typing import Optional, Tuple, Dict
from PIL import Image

from imate.core.image_loader import SUPPORTED_FORMATS


EXPORT_FORMATS = {
    'Same as Original': None,
    'JPEG (.jpg)': 'JPEG',
    'PNG (.png)': 'PNG',
    'WebP (.webp)': 'WebP',
    'TIFF (.tiff)': 'TIFF',
    'BMP (.bmp)': 'BMP',
}

FORMAT_EXTENSIONS = {
    'JPEG': '.jpg',
    'PNG': '.png',
    'WebP': '.webp',
    'TIFF': '.tiff',
    'BMP': '.bmp',
}


class ExportEngine:

    @staticmethod
    def export(
        image: Image.Image,
        output_path: str,
        quality: int = 95,
        output_format: Optional[str] = None,
        strip_metadata: bool = True,
        preserve_icc: bool = False,
    ) -> Dict:

        # Determine output format
        if output_format is None:
            ext = os.path.splitext(output_path)[1].lower()
            output_format = SUPPORTED_FORMATS.get(ext, 'JPEG')

        expected_ext = FORMAT_EXTENSIONS.get(output_format, '.jpg')
        current_ext = os.path.splitext(output_path)[1].lower()
        if current_ext != expected_ext and current_ext not in ('.jpg', '.jpeg'):
            output_path = os.path.splitext(output_path)[0] + expected_ext

        image = ExportEngine._ensure_compatible_mode(image, output_format)

        save_kwargs = ExportEngine._build_save_kwargs(
            output_format, quality, strip_metadata, preserve_icc, image
        )

        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)

        if strip_metadata:
            clean = Image.new(image.mode, image.size)
            clean.putdata(list(image.getdata()))
            clean.save(output_path, format=output_format, **save_kwargs)
        else:
            image.save(output_path, format=output_format, **save_kwargs)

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
        os.makedirs(output_dir, exist_ok=True)
        results = []

        for i, (image, filename) in enumerate(images):
            if progress_callback:
                progress_callback(i + 1, len(images), filename)

            base_name = os.path.splitext(filename)[0]
            if output_format:
                ext = FORMAT_EXTENSIONS.get(output_format, '.jpg')
            else:
                ext = os.path.splitext(filename)[1] or '.jpg'

            output_path = os.path.join(output_dir, f"{base_name}_cleaned{ext}")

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
        if fmt == 'JPEG' and image.mode in ('RGBA', 'P', 'LA'):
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

        if preserve_icc and 'icc_profile' in image.info:
            kwargs['icc_profile'] = image.info['icc_profile']

        return kwargs

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    @staticmethod
    def get_format_options() -> list:
        return list(EXPORT_FORMATS.keys())

    @staticmethod
    def get_format_from_display_name(display_name: str) -> Optional[str]:
        return EXPORT_FORMATS.get(display_name)