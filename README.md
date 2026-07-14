<div align="center">
  <img src="assets/icon.png" alt="Imate Logo" width="120" />
</div>

<h1 align="center">Imate</h1>
<h3 align="center">Cyberpunk-Themed Local Image Privacy Tool</h3>

<div align="center">
  
[![Python](https://img.shields.io/badge/Python-3.10+-cyan?logo=python&style=for-the-badge)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-magenta?style=for-the-badge)](#license)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-green?style=for-the-badge)](#installation)

**Protect your identity. Scrub your footprint. Keep it local.**

</div>

---

## ⚡ Overview

**Imate** is a powerful, fully local desktop application designed for uncompromising image privacy. Encased in a beautiful custom **Cyberpunk Neon Theme**, it provides a suite of advanced forensic and redaction tools—all running entirely on your machine without sending a single byte to the cloud.

Whether you're a journalist protecting sources, a security researcher analyzing suspicious files, or just someone who values privacy, Imate gives you absolute control over what your images reveal.

---

## ✨ Features

### 🛡️ Privacy & Redaction
- **Smart Face Anonymization**: AI-powered face detection with 4 anonymization methods: *Gaussian Blur, Pixelate, Black Bar, and Solid Fill*.
- **Text Redaction**: Automatically detects text regions in your image and redacts them using the EAST model.
- **Deep Metadata Scrubbing**: Remove ALL traces or selectively strip EXIF, IPTC, XMP, GPS data, ICC profiles, and hidden thumbnails.
- **Batch Processing**: Anonymize and clean entire folders of images instantly.

### 🕵️ Forensic Analysis
- **Steganography Scanner**: Detect hidden data payloads using LSB analysis, chi-square tests, and entropy analysis.
- **Watermark Detection**: Frequency domain analysis to flag invisible watermarks.
- **Cryptographic Hash Generator**: Instantly compute SHA-256, SHA-1, and MD5 hashes for file integrity verification.
- **Metadata Injection**: Deliberately inject custom or fake EXIF data to mislead trackers.

### 🎨 Cyberpunk User Experience
- **Neon Dark Mode**: A sleek, custom-designed Cyberpunk interface featuring deep space blacks, neon cyans, and magentas.
- **Side-by-Side Preview**: Compare your original and processed images instantly.
- **Hardware Accelerated**: Multi-threaded architecture keeps the UI buttery smooth even during heavy ML inference.

---

## 🚀 Installation & Setup

### Prerequisites
- **Python 3.10+** installed on your system.

### 1. Clone & Install

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/Imate.git
cd Imate

# Install the required dependencies
pip install -r requirements.txt
```

### 2. Run Imate

```bash
python main.py
```

*Note: The first time you use Face Detection or Text Redaction, Imate will briefly connect to the internet to download the required pre-trained AI models (~100MB). They will be cached locally in the `models/` directory forever.*

---

## 🎮 Usage Guide

1. **Load Media**: Drag and drop an image, click "📄 Open Image", or select "📁 Batch" to process a whole folder.
2. **Toggle Safeguards**: Use the right sidebar to enable/disable Face Anonymization, Text Redaction, or Metadata Stripping.
3. **Analyze**: Click the buttons in the forensic tools section to run Steganography or Watermark scans.
4. **Execute**: Hit **"⚡ Process"** to apply your selected redactions.
5. **Secure**: Click **"💾 Save"** to export your sanitized image safely to disk.

---

## 🔒 100% Local Privacy Guarantee

Privacy isn't just a feature; it's the foundation. 
**Imate is designed to operate entirely offline.**
- Zero telemetry.
- Zero analytics.
- Zero cloud APIs.

Your data never leaves your computer. Period.

---

## 🏗️ Architecture

```text
Imate/
├── main.py                    # Application Entry Point
├── core/                      # Engine & ML Models
│   ├── face_anonymizer.py     # Redaction algorithms
│   ├── text_redactor.py       # EAST text detection
│   ├── steganography.py       # LSB forensic scanner
│   └── export.py              # Secure file exporter
├── gui/                       # Cyberpunk CustomTkinter UI
│   ├── app.py                 # Main Window Layout
│   ├── theme.py               # Cyberpunk Color Palette
│   └── image_preview.py       # Canvas & Render Engine
└── models/                    # Locally cached AI weights
```

---

## 📄 License

This project is licensed under the **MIT License** — free for personal and commercial use. 
See the `LICENSE` file for details.
