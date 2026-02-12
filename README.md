<div align="center">

# 🌟 Google Photos Metadata Fixer

### Restore Your Memories, Preserve Your History

*A powerful, beautiful tool to restore metadata from Google Takeout exports*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer)

[Features](#-features) • [Quick Start](#-quick-start) • [Installation](#-installation) • [Documentation](#-documentation) • [Contributing](#-contributing)

<!-- 
<img src="https://user-images.githubusercontent.com/placeholder/screenshot.png" alt="Application Screenshot" width="800"/>
-->

*Modern Material Design 3 interface with beautiful dark theme*

</div>

---

## 🎯 The Problem

When you export photos from Google Photos using Google Takeout, your precious memories come with a frustrating limitation:

- 📅 **Dates are lost** - Photos show file creation date, not when they were taken
- 📍 **Location data missing** - GPS coordinates stored separately in JSON files
- 📝 **Descriptions gone** - All your captions and descriptions not embedded
- 💔 **Import chaos** - Photo apps can't sort or organize properly

**Without embedded metadata, your photo library becomes a disorganized mess.**

---

## ✨ The Solution

This tool automatically restores all metadata from Google Takeout JSON files back into your photos and videos, making them **portable, organized, and compatible with any photo management application**.

### 🚀 Features

<table>
<tr>
<td width="50%">

#### 🔄 Comprehensive Processing
- ✅ Restores original capture dates and times
- ✅ Embeds GPS coordinates for location tagging
- ✅ Adds descriptions, titles, and captions
- ✅ Preserves all available metadata
- ✅ Handles edited photos and duplicates

</td>
<td width="50%">

#### 🎨 Beautiful Interface
- ✨ Material Design 3 dark theme
- 🖱️ Drag-and-drop support
- 📊 Real-time progress tracking
- 📝 Detailed operation logs
- 🎯 Intuitive, user-friendly design

</td>
</tr>
<tr>
<td width="50%">

#### ⚡ Powerful Performance
- 🚄 Multi-threaded batch processing
- 📁 Recursive folder scanning
- 🔄 Automatic file type detection
- 💾 Smart memory management
- ⏱️ Process thousands of files in minutes

</td>
<td width="50%">

#### 🛡️ Safe & Reliable
- 💾 Optional backup creation
- 🧪 Dry-run testing mode
- 📋 Copy mode (non-destructive)
- ⚠️ Comprehensive error handling
- 📊 Detailed processing reports

</td>
</tr>
</table>

### 📂 Supported Formats

| Category | Formats | Notes |
|----------|---------|-------|
| **Photos** | JPG, JPEG, PNG | EXIF and PNG text chunk embedding |
| **Videos** | MP4, MOV, AVI, M4V, MKV, WEBM | Requires ExifTool |

---

## 🚀 Quick Start

### 1. Export from Google Photos

1. Go to [Google Takeout](https://takeout.google.com/)
2. Select **Google Photos**
3. Click **Create Export**
4. Download and extract the zip file

### 2. Install Dependencies

```bash
# Install Python packages
pip install pillow piexif python-dateutil tkinterdnd2

# Install ExifTool (for videos)
# Windows: Download from https://exiftool.org
# macOS: brew install exiftool
# Linux: sudo apt install libimage-exiftool-perl
```

### 3. Run the Tool

```bash
python google-takeout-metadata-tool.py
```

### 4. Process Your Photos

1. **Select Input Folder** - Your extracted Google Takeout directory
2. **Select Output Folder** - Where processed files will go
3. **Choose Options** - Enable recommended settings
4. **Click Start** - Watch the magic happen! ✨

<details>
<summary><b>📸 See it in action (click to expand)</b></summary>

```
Processing: 5,234 / 5,234 files (100.0%)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%

✨ Processing Complete!
═══════════════════════════════════════
Total files: 5,234
Successfully processed: 5,105
Failed: 12
No metadata: 117
Copied without metadata: 117
```

</details>

---

## 📥 Installation

### Prerequisites

- **Python 3.7 or higher**
- **pip** (Python package manager)
- **ExifTool** (optional, for video processing)

### Detailed Installation Steps

#### Windows

```powershell
# Install Python from python.org (check "Add to PATH")

# Install dependencies
pip install pillow piexif python-dateutil tkinterdnd2

# Download ExifTool
# 1. Visit https://exiftool.org
# 2. Extract and rename exiftool(-k).exe to exiftool.exe
# 3. Add to PATH or place in script directory
```

#### macOS

```bash
# Install Homebrew if needed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python and ExifTool
brew install python exiftool

# Install Python dependencies
pip3 install pillow piexif python-dateutil tkinterdnd2
```

#### Linux (Debian/Ubuntu)

```bash
# Install Python and pip
sudo apt update
sudo apt install python3 python3-pip

# Install ExifTool
sudo apt install libimage-exiftool-perl

# Install Python dependencies
pip3 install pillow piexif python-dateutil tkinterdnd2
```

### Download the Tool

**Option 1: Clone the repository**
```bash
git clone https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer.git
cd Google-Photos-MetdaData-Fixer
```
<!--
**Option 2: Download directly**
- Visit the [releases page](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/releases)
- Download the latest version
- Extract and run
-->
---

## 📖 Documentation

### 📚 Available Guides

| Document | Description | Audience |
|----------|-------------|----------|
| [**User Guide**](docs/USER_GUIDE.md) | Complete usage instructions | Everyone |
| [**API Documentation**](docs/API_DOCUMENTATION.md) | Technical reference | Developers |
| [**Contributing Guide**](CONTRIBUTING.md) | How to contribute | Contributors |
| [**FAQ**](docs/FAQ.md) | Frequently asked questions | Everyone |

### 🎓 Quick Links

- [Troubleshooting Common Issues](docs/USER_GUIDE.md#troubleshooting)
- [Processing Options Explained](docs/USER_GUIDE.md#processing-options)
- [Common Workflows](docs/USER_GUIDE.md#common-workflows)
- [Performance Tips](docs/USER_GUIDE.md#tips--best-practices)

---

## 🔧 Usage Examples

### Basic Usage

```bash
# Run with GUI
python google-takeout-metadata-tool.py
```

### Common Workflows

#### 1. Safe Copy Mode (Recommended)
```
✅ Input: Your Takeout folder
✅ Output: New folder for processed files
✅ Enable: Copy files without metadata
✅ Enable: Organize by year
```

#### 2. Test Run First
```
✅ Enable: Dry run
✅ Review: Check the log output
✅ Disable: Dry run when ready
✅ Process: Run for real
```

#### 3. Organize by Date
```
✅ Enable: Organize by year
Result: 2024/, 2023/, 2022/ folders
```

---

## 🛠️ Advanced Features

### Processing Options

| Option | Description | Recommended |
|--------|-------------|-------------|
| **Scan Subdirectories** | Process all folders recursively | ✅ Yes |
| **Copy No Metadata** | Include files without JSON | ✅ Yes |
| **Copy Failed** | Include files that failed | ✅ Yes |
| **Organize by Year** | Create YYYY folders | Optional |
| **Dry Run** | Test without changes | ✅ First time |
| **Verbose Logging** | Show all file progress | Small batches |

### Metadata Support

The tool embeds the following metadata from Google Takeout JSON files:

- 📅 **DateTime** - Original capture date and time
- 📍 **GPS Coordinates** - Latitude, longitude, altitude
- 📝 **Descriptions** - Photo titles and captions
- 📷 **Camera Info** - Device and settings (if available)
- 👥 **People Tags** - Face recognition data (as comments)

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### Ways to Contribute

- 🐛 **Report bugs** - [Open an issue](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues)
- 💡 **Suggest features** - [Start a discussion](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions)
- 📝 **Improve docs** - Submit a PR for documentation
- 💻 **Write code** - Fix bugs or add features
- 🌍 **Translate** - Help translate to other languages

### Quick Start for Contributors

```bash
# Fork and clone
git clone https://github.com/YOUR_USERNAME/Google-Photos-MetdaData-Fixer.git
cd Google-Photos-MetdaData-Fixer

# Create a branch
git checkout -b feature/your-feature-name

# Make changes and test
python google-takeout-metadata-tool.py

# Commit and push
git add .
git commit -m "Add: your feature description"
git push origin feature/your-feature-name

# Open a Pull Request on GitHub
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

---

## 📊 Project Status

### Current Version: 1.0.0

✅ **Stable Features:**
- JPEG EXIF processing
- PNG metadata embedding
- Video processing (via ExifTool)
- Material Design UI
- Batch processing
- Multi-threading

🚧 **Planned Features:**
- HEIC/HEIF support
- RAW file support
<!--
- CLI mode for automation
- Custom metadata templates
- Batch rename options
- Cloud integration
-->
---

## 🙏 Acknowledgments

This project is built with:

- [Pillow](https://python-pillow.org/) - Image processing
- [piexif](https://github.com/hMatoba/Piexif) - EXIF manipulation
- [python-dateutil](https://github.com/dateutil/dateutil) - Date parsing
- [tkinterdnd2](https://github.com/pmgagne/tkinterdnd2) - Drag and drop
- [ExifTool](https://exiftool.org/) - Video metadata processing

Special thanks to all contributors and users who provide feedback!

---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

```
MIT License - Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software.
```

---

## 💬 Support

### Need Help?

- 📖 Read the [User Guide](docs/USER_GUIDE.md)
- 🐛 [Report a bug](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues)
- 💬 [Ask in Discussions](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions)
- 📧 Email: [your-email@example.com]

### Show Your Support

If this tool helped you, consider:

- ⭐ **Star this repository** on GitHub
- 🐦 **Share** with others who might need it
- 💝 **Contribute** to the project
- 📝 **Write a review** or blog post

---

## 🌟 Star History

<div align="center">

[![Star History Chart](https://api.star-history.com/svg?repos=Zephyrus5929/Google-Photos-MetdaData-Fixer&type=Date)](https://star-history.com/#Zephyrus5929/Google-Photos-MetdaData-Fixer&Date)

</div>

---
<!--
## 📸 Screenshots

<details>
<summary><b>Click to view screenshots</b></summary>

### Main Interface
![Main Interface](docs/images/main-interface.png)

### Processing in Progress
![Processing](docs/images/processing.png)

### Completion Summary
![Summary](docs/images/summary.png)

</details>
-->
---

<div align="center">

### Built with ❤️ for the open-source community

**[⬆ Back to Top](#-google-photos-metadata-fixer)**

Made by [Zephyrus5929](https://github.com/Zephyrus5929) | [Report Issue](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues) | [Request Feature](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions)

</div>
