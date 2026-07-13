"""
Metadata Engine — Read, display, strip, and inject image metadata.
Handles EXIF, IPTC, XMP, GPS, ICC color profiles, and thumbnails.
All processing is done locally using Pillow and piexif.
"""

import os
import json
import struct
from io import BytesIO
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Tuple

from PIL import Image, ExifTags
from PIL.ExifTags import TAGS, GPSTAGS

try:
    import piexif
    HAS_PIEXIF = True
except ImportError:
    HAS_PIEXIF = False


# ─── EXIF Tag Categories ─────────────────────────────────────────────

CATEGORY_CAMERA = "📷 Camera Info"
CATEGORY_GPS = "📍 GPS / Location"
CATEGORY_DATETIME = "📅 Date / Time"
CATEGORY_IMAGE = "🖼️ Image Properties"
CATEGORY_SOFTWARE = "🔧 Software / Processing"
CATEGORY_OTHER = "🏷️ Other Tags"

# Sensitive tags that should be highlighted in the UI
SENSITIVE_TAGS = {
    'GPSInfo', 'GPSLatitude', 'GPSLongitude', 'GPSAltitude',
    'GPSLatitudeRef', 'GPSLongitudeRef', 'GPSAltitudeRef',
    'GPSTimeStamp', 'GPSDateStamp', 'GPSSpeed', 'GPSImgDirection',
    'DateTime', 'DateTimeOriginal', 'DateTimeDigitized',
    'CameraSerialNumber', 'BodySerialNumber', 'LensSerialNumber',
    'ImageUniqueID', 'MakerNote',
}

# Tags that identify the camera/device
CAMERA_TAGS = {
    'Make', 'Model', 'LensMake', 'LensModel', 'LensSpecification',
    'BodySerialNumber', 'CameraSerialNumber', 'LensSerialNumber',
    'FocalLength', 'FocalLengthIn35mmFilm', 'FNumber', 'ExposureTime',
    'ISOSpeedRatings', 'ExposureMode', 'MeteringMode', 'Flash',
    'WhiteBalance', 'ShutterSpeedValue', 'ApertureValue',
}

# Date/time related tags
DATETIME_TAGS = {
    'DateTime', 'DateTimeOriginal', 'DateTimeDigitized',
    'OffsetTime', 'OffsetTimeOriginal', 'OffsetTimeDigitized',
    'SubSecTime', 'SubSecTimeOriginal', 'SubSecTimeDigitized',
}

# Software/processing tags
SOFTWARE_TAGS = {
    'Software', 'ProcessingSoftware', 'ImageDescription',
    'Artist', 'Copyright', 'UserComment', 'XPTitle',
    'XPComment', 'XPAuthor', 'XPKeywords', 'XPSubject',
}


@dataclass
class MetadataCategory:
    """A categorized group of metadata tags."""
    name: str
    tags: Dict[str, Any] = field(default_factory=dict)
    is_sensitive: bool = False


@dataclass
class ImageMetadata:
    """Complete parsed metadata for an image."""
    file_path: str
    categories: Dict[str, MetadataCategory] = field(default_factory=dict)
    has_gps: bool = False
    has_thumbnail: bool = False
    has_icc_profile: bool = False
    gps_coordinates: Optional[Tuple[float, float]] = None  # (lat, lon)
    raw_exif: Optional[dict] = None

    @property
    def total_tags(self) -> int:
        return sum(len(cat.tags) for cat in self.categories.values())

    @property
    def sensitive_tags_found(self) -> List[str]:
        found = []
        for cat in self.categories.values():
            for tag_name in cat.tags:
                if tag_name in SENSITIVE_TAGS:
                    found.append(tag_name)
        return found


class MetadataReader:
    """Read and parse all metadata from an image file."""

    @staticmethod
    def read_all(image_path: str) -> ImageMetadata:
        """
        Read all metadata from an image file, organized by category.

        Args:
            image_path: Path to the image file.

        Returns:
            ImageMetadata with all parsed tags.
        """
        img = Image.open(image_path)
        metadata = ImageMetadata(file_path=image_path)

        # Initialize categories
        for cat_name in [CATEGORY_CAMERA, CATEGORY_GPS, CATEGORY_DATETIME,
                         CATEGORY_IMAGE, CATEGORY_SOFTWARE, CATEGORY_OTHER]:
            metadata.categories[cat_name] = MetadataCategory(
                name=cat_name,
                is_sensitive=(cat_name == CATEGORY_GPS),
            )

        # Read EXIF data using Pillow
        exif_data = img.getexif()
        if exif_data:
            MetadataReader._parse_exif(exif_data, metadata)

        # Check for GPS data
        MetadataReader._parse_gps(img, metadata)

        # Check for ICC color profile
        if 'icc_profile' in img.info:
            metadata.has_icc_profile = True
            metadata.categories[CATEGORY_OTHER].tags['ICC Profile'] = "Present (embedded color profile)"

        # Check for embedded thumbnail
        if HAS_PIEXIF:
            try:
                exif_dict = piexif.load(image_path)
                if '1st' in exif_dict and exif_dict['1st']:
                    metadata.has_thumbnail = True
                    metadata.categories[CATEGORY_OTHER].tags['Embedded Thumbnail'] = "Present"
                if 'thumbnail' in exif_dict and exif_dict['thumbnail']:
                    metadata.has_thumbnail = True
                    if 'Embedded Thumbnail' not in metadata.categories[CATEGORY_OTHER].tags:
                        metadata.categories[CATEGORY_OTHER].tags['Embedded Thumbnail'] = "Present"
                metadata.raw_exif = exif_dict
            except Exception:
                pass

        # Add image basic properties
        img_cat = metadata.categories[CATEGORY_IMAGE]
        img_cat.tags['Format'] = img.format or "Unknown"
        img_cat.tags['Dimensions'] = f"{img.width} × {img.height}"
        img_cat.tags['Color Mode'] = img.mode
        img_cat.tags['File Size'] = MetadataReader._format_size(os.path.getsize(image_path))

        # Remove empty categories
        metadata.categories = {
            k: v for k, v in metadata.categories.items()
            if v.tags
        }

        return metadata

    @staticmethod
    def _parse_exif(exif_data, metadata: ImageMetadata):
        """Parse EXIF data and categorize tags."""
        for tag_id, value in exif_data.items():
            tag_name = TAGS.get(tag_id, f"Tag_{tag_id}")

            # Skip IFD pointers and binary blobs
            if tag_name in ('MakerNote', 'PrintImageMatching'):
                continue
            if isinstance(value, bytes) and len(value) > 200:
                continue

            # Format the value for display
            display_value = MetadataReader._format_value(tag_name, value)

            # Categorize the tag
            if tag_name in CAMERA_TAGS:
                metadata.categories[CATEGORY_CAMERA].tags[tag_name] = display_value
            elif tag_name in DATETIME_TAGS:
                metadata.categories[CATEGORY_DATETIME].tags[tag_name] = display_value
            elif tag_name in SOFTWARE_TAGS:
                metadata.categories[CATEGORY_SOFTWARE].tags[tag_name] = display_value
            elif tag_name.startswith('GPS'):
                metadata.categories[CATEGORY_GPS].tags[tag_name] = display_value
            else:
                metadata.categories[CATEGORY_OTHER].tags[tag_name] = display_value

    @staticmethod
    def _parse_gps(img: Image.Image, metadata: ImageMetadata):
        """Extract GPS coordinates from image EXIF."""
        try:
            exif = img.getexif()
            # GPS info is in IFD 0x8825
            gps_ifd = exif.get_ifd(0x8825)

            if not gps_ifd:
                return

            gps_data = {}
            for key, val in gps_ifd.items():
                tag_name = GPSTAGS.get(key, f"GPS_{key}")
                gps_data[tag_name] = val
                metadata.categories[CATEGORY_GPS].tags[tag_name] = str(val)

            # Parse lat/lon
            if 'GPSLatitude' in gps_data and 'GPSLongitude' in gps_data:
                lat = MetadataReader._gps_to_decimal(
                    gps_data['GPSLatitude'],
                    gps_data.get('GPSLatitudeRef', 'N'),
                )
                lon = MetadataReader._gps_to_decimal(
                    gps_data['GPSLongitude'],
                    gps_data.get('GPSLongitudeRef', 'E'),
                )
                if lat is not None and lon is not None:
                    metadata.has_gps = True
                    metadata.gps_coordinates = (lat, lon)
                    metadata.categories[CATEGORY_GPS].tags['Decimal Coordinates'] = f"{lat:.6f}, {lon:.6f}"
        except Exception:
            pass

    @staticmethod
    def _gps_to_decimal(gps_coords, ref: str) -> Optional[float]:
        """Convert GPS coordinates from DMS to decimal degrees."""
        try:
            if isinstance(gps_coords, tuple) and len(gps_coords) == 3:
                d, m, s = gps_coords
                # Handle IFDRational objects
                if hasattr(d, 'numerator'):
                    d = float(d)
                if hasattr(m, 'numerator'):
                    m = float(m)
                if hasattr(s, 'numerator'):
                    s = float(s)

                decimal = float(d) + float(m) / 60.0 + float(s) / 3600.0
                if ref in ('S', 'W'):
                    decimal = -decimal
                return decimal
        except (TypeError, ValueError, ZeroDivisionError):
            pass
        return None

    @staticmethod
    def _format_value(tag_name: str, value) -> str:
        """Format a metadata value for human-readable display."""
        if isinstance(value, bytes):
            try:
                return value.decode('utf-8', errors='replace')
            except Exception:
                return f"<binary data, {len(value)} bytes>"

        if isinstance(value, tuple):
            if tag_name in ('FocalLength', 'FNumber', 'ExposureTime',
                            'ApertureValue', 'ShutterSpeedValue'):
                if len(value) == 2 and value[1] != 0:
                    return f"{value[0] / value[1]:.2f}"
            return str(value)

        if hasattr(value, 'numerator') and hasattr(value, 'denominator'):
            if value.denominator != 0:
                return f"{value.numerator / value.denominator:.4g}"

        return str(value)

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Convert bytes to human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    @staticmethod
    def get_thumbnail(image_path: str) -> Optional[Image.Image]:
        """Extract the embedded EXIF thumbnail if present."""
        if not HAS_PIEXIF:
            return None
        try:
            exif_dict = piexif.load(image_path)
            if 'thumbnail' in exif_dict and exif_dict['thumbnail']:
                return Image.open(BytesIO(exif_dict['thumbnail']))
        except Exception:
            pass
        return None


class MetadataStripper:
    """Remove metadata from images."""

    @staticmethod
    def strip_all(image_path: str, output_path: str) -> str:
        """
        Remove ALL metadata from an image.

        Args:
            image_path: Input image path.
            output_path: Output image path.

        Returns:
            Path to the cleaned image.
        """
        img = Image.open(image_path)

        # Create a clean copy without any metadata
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))

        # Determine format from output extension
        fmt = MetadataStripper._get_format(output_path, img.format)
        save_kwargs = MetadataStripper._get_save_kwargs(fmt)

        clean.save(output_path, format=fmt, **save_kwargs)
        return output_path

    @staticmethod
    def strip_selective(
        image_path: str,
        output_path: str,
        remove_gps: bool = True,
        remove_camera: bool = False,
        remove_datetime: bool = False,
        remove_thumbnail: bool = True,
        remove_icc_profile: bool = False,
        remove_software: bool = False,
    ) -> str:
        """
        Selectively remove metadata categories.

        Args:
            image_path: Input image path.
            output_path: Output path.
            remove_gps: Remove GPS/location data.
            remove_camera: Remove camera make/model/serial.
            remove_datetime: Remove date/time stamps.
            remove_thumbnail: Remove embedded thumbnail.
            remove_icc_profile: Remove ICC color profile.
            remove_software: Remove software tags.

        Returns:
            Path to the cleaned image.
        """
        if not HAS_PIEXIF:
            # Fallback: strip everything if piexif isn't available
            return MetadataStripper.strip_all(image_path, output_path)

        img = Image.open(image_path)
        fmt = img.format

        # Only JPEG/TIFF support EXIF via piexif
        if fmt not in ('JPEG', 'TIFF'):
            return MetadataStripper.strip_all(image_path, output_path)

        try:
            exif_dict = piexif.load(image_path)
        except Exception:
            return MetadataStripper.strip_all(image_path, output_path)

        # Remove GPS
        if remove_gps:
            exif_dict['GPS'] = {}

        # Remove camera info
        if remove_camera:
            camera_tags_piexif = [
                piexif.ImageIFD.Make,
                piexif.ImageIFD.Model,
            ]
            for tag in camera_tags_piexif:
                exif_dict['0th'].pop(tag, None)

            exif_camera_tags = [
                piexif.ExifIFD.LensMake,
                piexif.ExifIFD.LensModel,
                piexif.ExifIFD.BodySerialNumber,
                piexif.ExifIFD.CameraOwnerName,
                piexif.ExifIFD.LensSerialNumber,
            ]
            for tag in exif_camera_tags:
                exif_dict['Exif'].pop(tag, None)

        # Remove datetime
        if remove_datetime:
            dt_tags_0th = [
                piexif.ImageIFD.DateTime,
            ]
            for tag in dt_tags_0th:
                exif_dict['0th'].pop(tag, None)

            dt_tags_exif = [
                piexif.ExifIFD.DateTimeOriginal,
                piexif.ExifIFD.DateTimeDigitized,
                piexif.ExifIFD.OffsetTime,
                piexif.ExifIFD.OffsetTimeOriginal,
                piexif.ExifIFD.OffsetTimeDigitized,
                piexif.ExifIFD.SubSecTime,
                piexif.ExifIFD.SubSecTimeOriginal,
                piexif.ExifIFD.SubSecTimeDigitized,
            ]
            for tag in dt_tags_exif:
                exif_dict['Exif'].pop(tag, None)

        # Remove thumbnail
        if remove_thumbnail:
            exif_dict['1st'] = {}
            exif_dict['thumbnail'] = None

        # Remove software info
        if remove_software:
            exif_dict['0th'].pop(piexif.ImageIFD.Software, None)
            exif_dict['0th'].pop(piexif.ImageIFD.ProcessingSoftware, None)
            exif_dict['0th'].pop(piexif.ImageIFD.Artist, None)
            exif_dict['0th'].pop(piexif.ImageIFD.Copyright, None)
            exif_dict['0th'].pop(piexif.ImageIFD.ImageDescription, None)
            exif_dict['Exif'].pop(piexif.ExifIFD.UserComment, None)

        # Save with modified EXIF
        try:
            exif_bytes = piexif.dump(exif_dict)
        except Exception:
            # If EXIF dump fails, strip everything
            return MetadataStripper.strip_all(image_path, output_path)

        out_fmt = MetadataStripper._get_format(output_path, fmt)
        save_kwargs = MetadataStripper._get_save_kwargs(out_fmt)

        if remove_icc_profile:
            img.info.pop('icc_profile', None)
        else:
            if 'icc_profile' in img.info:
                save_kwargs['icc_profile'] = img.info['icc_profile']

        if out_fmt == 'JPEG':
            img.save(output_path, format=out_fmt, exif=exif_bytes, **save_kwargs)
        else:
            img.save(output_path, format=out_fmt, **save_kwargs)

        return output_path

    @staticmethod
    def inject_metadata(
        image_path: str,
        output_path: str,
        custom_tags: Dict[str, str] = None,
    ) -> str:
        """
        Inject custom/fake metadata into an image.
        Useful for privacy — replace real metadata with fake data.

        Args:
            image_path: Input image path.
            output_path: Output path.
            custom_tags: Dict of tag names to values. Supported keys:
                - 'Make': Camera manufacturer
                - 'Model': Camera model
                - 'Software': Software used
                - 'Artist': Photographer name
                - 'Copyright': Copyright notice
                - 'DateTime': Date/time string (YYYY:MM:DD HH:MM:SS)
                - 'ImageDescription': Description

        Returns:
            Path to the modified image.
        """
        if not HAS_PIEXIF:
            raise RuntimeError("piexif is required for metadata injection")

        if custom_tags is None:
            custom_tags = {}

        img = Image.open(image_path)

        # Build EXIF dict
        exif_dict = {
            '0th': {},
            'Exif': {},
            'GPS': {},
            '1st': {},
        }

        tag_mapping = {
            'Make': (piexif.ImageIFD.Make, '0th'),
            'Model': (piexif.ImageIFD.Model, '0th'),
            'Software': (piexif.ImageIFD.Software, '0th'),
            'Artist': (piexif.ImageIFD.Artist, '0th'),
            'Copyright': (piexif.ImageIFD.Copyright, '0th'),
            'DateTime': (piexif.ImageIFD.DateTime, '0th'),
            'ImageDescription': (piexif.ImageIFD.ImageDescription, '0th'),
            'DateTimeOriginal': (piexif.ExifIFD.DateTimeOriginal, 'Exif'),
            'DateTimeDigitized': (piexif.ExifIFD.DateTimeDigitized, 'Exif'),
        }

        for key, value in custom_tags.items():
            if key in tag_mapping:
                tag_id, ifd = tag_mapping[key]
                exif_dict[ifd][tag_id] = value.encode('utf-8') if isinstance(value, str) else value

        try:
            exif_bytes = piexif.dump(exif_dict)
        except Exception as e:
            raise RuntimeError(f"Failed to create EXIF data: {e}")

        out_fmt = MetadataStripper._get_format(output_path, img.format)
        save_kwargs = MetadataStripper._get_save_kwargs(out_fmt)

        if out_fmt == 'JPEG':
            img.save(output_path, format=out_fmt, exif=exif_bytes, **save_kwargs)
        else:
            img.save(output_path, format=out_fmt, **save_kwargs)

        return output_path

    @staticmethod
    def _get_format(output_path: str, fallback: Optional[str] = None) -> str:
        """Determine image format from file extension."""
        from core.image_loader import SUPPORTED_FORMATS
        ext = os.path.splitext(output_path)[1].lower()
        return SUPPORTED_FORMATS.get(ext, fallback or 'JPEG')

    @staticmethod
    def _get_save_kwargs(fmt: str) -> dict:
        """Get format-specific save parameters."""
        kwargs = {}
        if fmt == 'JPEG':
            kwargs['quality'] = 95
            kwargs['optimize'] = True
        elif fmt == 'PNG':
            kwargs['optimize'] = True
        elif fmt == 'WebP':
            kwargs['quality'] = 90
        return kwargs
