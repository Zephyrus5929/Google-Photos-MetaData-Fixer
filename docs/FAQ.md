# Frequently Asked Questions (FAQ)

## Table of Contents

- [General Questions](#general-questions)
- [Installation & Setup](#installation--setup)
- [Usage & Features](#usage--features)
- [Metadata & Processing](#metadata--processing)
- [Troubleshooting](#troubleshooting)
- [Technical Questions](#technical-questions)
- [Contributing & Development](#contributing--development)

---

## General Questions

### What is this tool?

This tool restores metadata from Google Takeout exports back into your photos and videos. When you export from Google Photos, metadata (dates, locations, descriptions) is stored in separate JSON files rather than embedded in the media files. This tool reads those JSON files and embeds the metadata back into your photos and videos.

### Why do I need this?

Without embedded metadata:
- Photos import with wrong dates (file creation date instead of capture date)
- Location information is lost
- Descriptions and captions are missing
- Photo management apps can't properly sort or organize your library

This tool fixes all of these issues.

### Is this tool safe to use?

Yes! The tool:
- Has a "copy mode" that leaves your originals completely untouched
- Includes a "dry run" option to test without making changes
- Uses standard, well-tested libraries (Pillow, piexif, ExifTool)
- Only writes standard EXIF metadata that any photo app can read
- Has an automated test suite covering the core logic

**Recommendation:** Always use copy mode and test with a small batch first.

### Is this tool free?

Yes! This is free and open-source software released under the MIT License. You can:
- Use it for personal or commercial purposes
- Modify it to fit your needs
- Share it with others
- View and audit the source code

### What operating systems are supported?

- ✅ Windows 10/11
- ✅ macOS (10.14+)
- ✅ Linux (all major distributions)

The tool is written in Python and works on any platform that supports Python 3.8+.

### Do I need to keep the JSON files after processing?

After successfully processing your photos, you can delete the JSON files. The metadata is now embedded in your media files. However, we recommend:
1. Verify your processed photos first
2. Check a few files to ensure dates/locations are correct
3. Keep a backup of your original Takeout export until you're 100% sure

---

## Installation & Setup

### What are the system requirements?

**Minimum:**
- Python 3.8 or newer
- 2GB RAM
- 100MB free disk space (plus space for your photos)

**Recommended:**
- Python 3.9 or newer
- 8GB RAM (for large batches)
- SSD storage (significantly faster)
- ExifTool (for video processing)

### How do I install Python?

**Windows:**
1. Visit [python.org/downloads](https://www.python.org/downloads/)
2. Download the latest Python 3.x installer
3. Run the installer
4. ✅ **IMPORTANT:** Check "Add Python to PATH"
5. Click "Install Now"

**macOS:**
```bash
# Using Homebrew (recommended)
brew install python

# Or download from python.org
```

**Linux:**
```bash
# Debian/Ubuntu
sudo apt install python3 python3-pip

# Fedora
sudo dnf install python3 python3-pip

# Arch
sudo pacman -S python python-pip
```

### Do I need ExifTool?

**For JPEG and PNG photos:** Recommended, not required. Without it, built-in writers are used.

**For videos, HEIC/HEIF, GIF, WebP and TIFF:** Yes, ExifTool is required.

Without ExifTool:
- JPEG and PNG photos still process (built-in writers)
- Files that need ExifTool are reported as failed (and kept as unmodified copies only if "Keep files that failed" is on with an output folder)

### How do I install ExifTool?

**Windows:**
1. Download from [exiftool.org](https://exiftool.org/)
2. Extract the zip file
3. Rename `exiftool(-k).exe` to `exiftool.exe`
4. Move it to a folder in your PATH or the same folder as the script

**macOS:**
```bash
brew install exiftool
```

**Linux:**
```bash
# Debian/Ubuntu
sudo apt install libimage-exiftool-perl

# Fedora
sudo dnf install perl-Image-ExifTool

# Arch
sudo pacman -S perl-image-exiftool
```

### I'm getting "pip: command not found"

Try these alternatives:
```bash
pip install -r requirements.txt   # run from the repository folder

# or
python3 -m pip install -r requirements.txt

# or (Windows)
py -3 -m pip install -r requirements.txt
```

### Can I run this without installing Python?

Not directly. The tool is a Python script that requires Python to run. However, you could:
1. Ask someone to create a standalone executable (PyInstaller, etc.)
2. Use a pre-built executable if one is released
3. Run it in a Docker container (advanced)

---

## Usage & Features

### How long does processing take?

**Approximate times:**
- 1,000 photos: 2-5 minutes
- 10,000 photos: 20-50 minutes
- 50,000+ photos: 2-4 hours

**Factors affecting speed:**
- Computer CPU speed
- Disk speed (SSD vs HDD)
- File sizes
- Number of threads
- Whether processing videos

### Can I stop and resume processing?

You can stop at any time using the "Stop" button. However:
- The tool doesn't save progress between runs
- You'll need to start fresh if you stop
- Reprocessing is safe: in output mode files are overwritten at the same paths

**Recommendation:** Process in batches if you need to stop/resume.

### What does "Copy to output" mode do?

**Copy Mode (recommended):**
- Original files remain untouched
- Processed files go to a new folder
- Safe and reversible
- Requires double the disk space temporarily

**In-place Mode (no output folder):**
- Modifies files directly
- Doesn't require extra disk space
- Backup option available
- More risky if something goes wrong

### What does "Organize by year" do?

Creates folders based on photo capture date:

```
Output/
├── 2024/
│   ├── All photos from 2024
├── 2023/
│   ├── All photos from 2023
├── 2022/
│   ├── All photos from 2022
└── Unknown/
    ├── Photos with no date metadata
```

**Benefits:**
- Easy to navigate chronologically
- Good for importing into photo apps
- Clear organization

**Note:** Year is determined from metadata, not filename.

### What does "Dry run" do?

Tests the process without making any changes:
- Scans all files
- Shows what would happen
- Reports potential issues
- No files are modified
- No files are copied

**Use dry run to:**
- Test before processing
- Estimate processing time
- Identify potential problems
- Verify file detection

### What is "Verbose logging"?

**Verbose ON:**
- Shows progress for every single file
- Useful for small batches
- Helpful for debugging
- Can slow down large batches

**Verbose OFF (default):**
- Shows summaries and errors only
- Faster for large batches
- Cleaner log output

### Can I process specific folders only?

Yes! Just:
1. Select the specific folder as your input
2. The tool will process only that folder and its subfolders

Example:
```
Input: Takeout/Google Photos/Vacation 2024/
Output: Processed/Vacation-2024/
```

---

## Metadata & Processing

### What metadata gets embedded?

**For images (JPEG/PNG/HEIC/GIF/WebP/TIFF):**
- ✅ Capture date (`DateTimeOriginal`, `CreateDate`, `ModifyDate`) plus a `+00:00` offset tag (Takeout times are UTC)
- ✅ GPS coordinates (latitude, longitude, altitude)
- ✅ Description (`ImageDescription`; with ExifTool also XMP `Description` and non-ASCII text)

**For PNG without ExifTool:** an `eXIf` chunk plus text chunks (`Creation Time`, `Latitude`, `Longitude`, `Description`).

**For MP4/MOV/M4V videos (ExifTool):** QuickTime `CreateDate`/`ModifyDate`, track and media dates, `Keys:CreationDate`, GPS coordinates.

**For AVI/MKV/WebM:** only the file modified time is set.

Titles, camera info and people tags are not embedded.

### What if a photo has no JSON metadata file?

The tool can handle this in several ways:

1. **Copy without metadata** (if enabled)
   - File is copied to output
   - No metadata is embedded
   - At least you have the file

2. **Skip the file**
   - File is not processed
   - Not copied to output
   - Listed as "no metadata" in stats

3. **Keep files that failed** (if enabled, output folder only)
   - Files that fail processing keep their unmodified copy in the output folder
   - Better than losing the files

**Recommendation:** Enable both "Copy files without metadata" and "Keep files that failed" to ensure you don't lose any files.

### Why do some files have no metadata?

Common reasons:
1. Google didn't export metadata for that file
2. File was added to Google Photos without metadata
3. Metadata file was deleted or lost
4. File naming mismatch (JSON doesn't match photo name)

### Will this overwrite existing EXIF data?

Yes, the tool writes new EXIF data which may overwrite existing metadata. If your files already have EXIF data:

**Option 1: Test first**
- Use dry run to see what happens
- Check a few files manually

**Option 2: Backup**
- Enable backup option
- Or use copy mode

**Option 3: Selective processing**
- Only process files that need it
- Skip files with existing metadata

### Can I process edited photos?

Yes! Google names edited copies like `photo-edited.jpg` (localized, e.g. `-bearbeitet`). They don't have their own sidecar, so the tool uses the original `photo.jpg`'s metadata.

### Are time zones handled correctly?

The tool uses the UTC timestamp (`photoTakenTime.timestamp`) from the JSON. Google doesn't store the photo's local time zone in Takeout, so times are written as UTC and, with ExifTool, tagged with an explicit `+00:00` offset. Apps that ignore the offset tag will show UTC wall-clock time, which can differ from the local time you remember by a few hours.

---

## Troubleshooting

### "No module named 'PIL'" or similar errors

**Solution:**
```bash
pip install -r requirements.txt   # run from the repository folder

# If pip doesn't work:
python3 -m pip install -r requirements.txt
```

### "ExifTool not available" for videos

**Cause:** ExifTool is not installed or not in PATH.

**Solution:**
1. Install ExifTool (see [installation instructions](#how-do-i-install-exiftool))
2. Restart the application
3. Check by running: `exiftool -ver` in terminal

**Workaround:** Enable "Keep files that failed" (with an output folder) to copy videos without metadata.

### Processing is very slow

**Common causes:**

1. **Hard disk (HDD) instead of SSD**
   - Solution: Copy files to SSD temporarily

2. **Network drive**
   - Solution: Process on local disk

3. **Too many workers**
   - Solution: Lower "Worker threads" in the Processing Options

4. **Large video files**
   - Solution: This is normal, videos take longer

### A JPEG fails with an EXIF / "thumbnail too large" error

**Cause:** The file's existing EXIF block is malformed or has an oversized thumbnail. This only affects the built-in (piexif) writer.

**Solution 1: Install ExifTool** - JPEGs are then written by ExifTool.

**Solution 2: Keep the file**
- Enable "Keep files that failed" (with an output folder)
- Process the remaining files manually

### "Permission denied" errors

**Windows:**
- Run as Administrator
- Check if file is read-only
- Close any programs that might have files open

**macOS/Linux:**
```bash
# Give read/write permissions
chmod -R u+rw /path/to/photos

# Change ownership if needed
sudo chown -R $USER:$USER /path/to/photos
```

### Dates are incorrect after processing

**Check the metadata:**
```bash
exiftool -DateTimeOriginal -CreateDate photo.jpg
```

**Possible issues:**
1. Timezone differences
2. JSON metadata has wrong timestamps
3. Tool bug (please report)

**Solution:**
- Verify dates in Google Photos before export
- Check the JSON file manually
- Report issue with example files

### GPS coordinates are missing

**Check if GPS data exists in JSON:**
```json
{
  "geoData": {
    "latitude": 37.7749,
    "longitude": -122.4194
  }
}
```

**If GPS data is in JSON but not in photo:**
- This is a bug - please report it

**If GPS data is not in JSON:**
- Google didn't include location data
- Original photo may not have had GPS
- Location history may have been disabled

---

## Technical Questions

### What programming language is this written in?

Python 3.8+

The tool uses:
- Tkinter for GUI
- Pillow for image processing
- piexif for EXIF manipulation
- ExifTool (external) for video processing

### How does the tool find metadata files?

It indexes each folder's JSON files by the `title` stored inside them and looks the media file up by exact name, handling:
1. `photo.jpg.json` and the newer `photo.jpg.supplemental-metadata.json` (including truncated names)
2. Numbered duplicates: `photo(1).jpg` ↔ `photo.jpg(1).json`
3. Edited copies: `photo-edited.jpg` (and localized suffixes) → `photo.jpg`
4. Live Photo videos using the still image's sidecar
5. Plain `photo.json` as a last resort

There is no substring matching, so `IMG_1` can never pick up `IMG_10`'s metadata.

### Can I use this programmatically?

Yes! The core is GUI-free (`src/takeout_core.py`):

```python
import sys; sys.path.insert(0, "src")
import takeout_core as core
from pathlib import Path

raw = core.read_metadata(Path("photo.jpg.json"))
meta = core.extract_metadata(raw)
tools, _ = core.Tools.detect()
ok, message = core.embed_metadata(Path("photo.jpg"), meta, tools)
```

See [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) for details.

### Is there a command-line interface?

Not currently. The tool has a GUI interface only. However:
- A CLI version is planned for future releases
- You can modify the code to run headless
- Core functions work without the GUI

### Can I contribute to this project?

Yes! Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for:
- How to report bugs
- How to suggest features
- How to submit code
- Coding standards
- Development setup

### What license is this under?

MIT License - you can:
- ✅ Use commercially
- ✅ Modify
- ✅ Distribute
- ✅ Private use

See [LICENSE](LICENSE) for full details.

### Will this work with other photo services?

**Currently:**
- ✅ Google Photos (via Google Takeout)
- ❌ iCloud Photos
- ❌ Amazon Photos
- ❌ Flickr

**Reason:** Each service has different export formats and metadata structures.

**Future:** Support for other services could be added if there's demand.

---

## Contributing & Development

### How can I help?

Many ways to contribute:
- 🐛 Report bugs
- 💡 Suggest features
- 📝 Improve documentation
- 💻 Write code
- 🌍 Translate to other languages
- ⭐ Star the project on GitHub
- 📢 Share with others who might need it

### I found a bug, what should I include in my report?

**Essential information:**
1. Your operating system and version
2. Python version (`python --version`)
3. Exact error message
4. Steps to reproduce
5. What you expected to happen

**Helpful extras:**
- Log output
- Sample files (without personal content)
- Screenshots
- Whether dry run works

See our [bug report template](.github/ISSUE_TEMPLATE/bug_report.md).

### I have a feature idea, how do I suggest it?

1. Check if it's already been suggested
2. Open a new issue or discussion
3. Describe the use case
4. Explain the desired behavior
5. Consider alternatives

See our [feature request template](.github/ISSUE_TEMPLATE/feature_request.md).

### Where can I ask questions?

- 💬 [GitHub Discussions](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions) - Best for general questions
- 🐛 [GitHub Issues](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues) - For bugs and specific problems
- 📧 Email the maintainers
- 📖 Read the [User Guide](docs/USER_GUIDE.md)

---

## Still Have Questions?

If your question isn't answered here:

1. Check the [User Guide](docs/USER_GUIDE.md) for detailed instructions
2. Check the [API Documentation](docs/API_DOCUMENTATION.md) for technical details
3. Search [existing issues](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues)
4. Ask in [Discussions](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions)
5. [Open a new issue](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues/new)

We're here to help! 🎉
