# 🛡️ Imate — Image Privacy Tool

A powerful, **fully local** desktop application for image privacy protection. Remove metadata, anonymize faces, detect steganography, and more — all without sending your data to any cloud service.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## ✨ Features

### Core Privacy Tools
| Feature | Description |
|---------|-------------|
| 🗑️ **Metadata Removal** | Strip ALL or selective EXIF, IPTC, XMP, GPS, ICC profiles, thumbnails |
| 👤 **Face Anonymization** | Detect & anonymize faces with 4 methods: blur, pixelate, black bar, solid fill |
| 📝 **Text Redaction** | Optional OCR-based detection and blurring of visible text |
| 📂 **Batch Processing** | Process entire folders of images at once |
| 🔄 **Format Conversion** | Convert between JPEG, PNG, WebP, TIFF, BMP |

### Analysis Tools
| Feature | Description |
|---------|-------------|
| 🕵️ **Steganography Scanner** | Detect hidden data using LSB analysis, chi-square test, entropy analysis |
| 💧 **Watermark Detection** | Frequency domain analysis to identify potential watermarks |
| #️⃣ **Hash Generator** | SHA-256, SHA-1, MD5 hash generation for forensic integrity |
| ✏️ **Custom Metadata Injection** | Inject fake EXIF data for enhanced privacy |

### User Experience
- 🌙 Premium dark theme
- 📷 Side-by-side before/after preview
- 🔍 Color-coded metadata inspector with sensitive data highlighting
- ⚡ Multi-threaded processing (UI stays responsive)
- 📊 Real-time file size estimation on export

---

## 🚀 Installation

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)

### Setup

```bash
# Clone or navigate to the project directory
cd Imate

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

### Optional: Text Redaction
To enable the text redaction feature, install EasyOCR:
```bash
pip install easyocr
```

---

## 🎮 Usage

1. **Open an Image**: Click "📄 Open Image" or "📁 Open Folder" for batch mode
2. **Configure Settings**: Use the sidebar toggles to select what to process
3. **Process**: Click "⚡ Process & Preview" to see results
4. **Export**: Click "💾 Save Cleaned Image" to export with your preferred settings

### Face Anonymization Methods
| Method | Effect |
|--------|--------|
| **Gaussian Blur** | Smooth blur over the face region |
| **Pixelate** | Mosaic/pixelation effect |
| **Black Bar** | Black rectangle over the eye area |
| **Solid Fill** | Elliptical solid color fill over face |

---

## 🏗️ Project Structure

```
Imate/
├── main.py                    # Entry point
├── requirements.txt           # Dependencies
├── core/                      # Processing modules
│   ├── image_loader.py        # Image loading & validation
│   ├── metadata.py            # EXIF read/strip/inject
│   ├── face_detector.py       # OpenCV DNN face detection
│   ├── face_anonymizer.py     # Face blur/pixelate/bar/fill
│   ├── hash_generator.py      # SHA-256/MD5/SHA-1
│   ├── steganography.py       # LSB stego scanner
│   ├── watermark.py           # Watermark detection
│   ├── text_redactor.py       # Text detection & redaction
│   └── export.py              # Export engine
├── gui/                       # GUI modules
│   ├── app.py                 # Main application window
│   ├── sidebar.py             # Controls panel
│   ├── image_preview.py       # Before/after preview
│   ├── metadata_viewer.py     # Metadata display
│   ├── export_dialog.py       # Export settings modal
│   └── theme.py               # Colors & fonts
└── models/                    # Auto-downloaded ML models
    └── (downloaded on first run)
```

---

## 🔒 Privacy

**Everything runs locally.** No data is ever sent to any server. The only network requests are:
- One-time download of the face detection model (~10MB) from OpenCV's GitHub
- One-time download of the text detection model (~100MB) if text redaction is enabled

Both models are cached locally in the `models/` directory after download.

---

## 📄 License

MIT License — free for personal and commercial use.
