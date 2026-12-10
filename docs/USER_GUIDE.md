# User Guide

## Table of Contents
1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Quick Start](#quick-start)
4. [Interface Overview](#interface-overview)
5. [Step-by-Step Guide](#step-by-step-guide)
6. [Processing Options](#processing-options)
7. [Common Workflows](#common-workflows)
8. [Troubleshooting](#troubleshooting)
9. [FAQ](#faq)
10. [Tips & Best Practices](#tips--best-practices)

---

## Introduction

### What is Google Takeout Metadata Restoration Tool?

When you export your photos and videos from Google Photos using Google Takeout, the metadata (date taken, location, description) is stored in separate JSON files rather than embedded in the media files themselves. This makes it difficult to:

- Import photos into other applications with correct dates
- Preserve location data
- Maintain photo descriptions
- Sort and organize your media library

This tool automatically finds these JSON metadata files and embeds the information back into your photos and videos, making them portable and compatible with any photo management application.

### What This Tool Does

✅ **Restores timestamps** - Embeds the original photo/video capture date  
✅ **Preserves GPS data** - Adds location information to EXIF  
✅ **Adds descriptions** - Includes photo descriptions  
✅ **Batch processing** - Handles thousands of files automatically  
✅ **Multiple formats** - Supports JPG, PNG, MP4, MOV, and more  
✅ **Safe operation** - Option to backup files before processing  
✅ **Organize by year** - Optional folder organization by capture year

### What You'll Need

- Your Google Takeout export (downloaded and extracted)
- Python 3.8 or newer
- 5 minutes for installation
- ExifTool (recommended; required for videos, HEIC, GIF, WebP and TIFF)

---

## Installation

### Step 1: Install Python

**Windows:**
1. Download Python from [python.org](https://www.python.org/downloads/)
2. Run the installer
3. ✅ **IMPORTANT:** Check "Add Python to PATH" during installation
4. Click "Install Now"

**macOS:**
```bash
# Using Homebrew (recommended)
brew install python

# Or download from python.org
```

**Linux:**
```bash
# Debian/Ubuntu
sudo apt update
sudo apt install python3 python3-pip

# Fedora
sudo dnf install python3 python3-pip

# Arch
sudo pacman -S python python-pip
```

### Step 2: Install Required Python Packages

Open a terminal/command prompt and run:

```bash
pip install -r requirements.txt   # run from the repository folder
```

**If you see an error**, try:
```bash
python3 -m pip install -r requirements.txt
```

### Step 3: Install ExifTool (For Video Processing)

ExifTool is recommended and **required for video files, HEIC/HEIF, GIF, WebP and TIFF**. JPEG and PNG work without it.

**Windows:**
1. Download from [exiftool.org](https://exiftool.org/)
2. Extract the zip file
3. Rename `exiftool(-k).exe` to `exiftool.exe`
4. Move it to a folder in your PATH (or the same folder as the script)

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

### Step 4: Download the Tool

**Option A: Download from GitHub**
1. Go to the [releases page](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/releases)
2. Download the repository (or clone it, below) so you have the `src/` folder and `requirements.txt`

**Option B: Clone with Git**
```bash
git clone https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer.git
cd Google-Photos-MetdaData-Fixer
```

### Verify Installation

Run the tool to verify everything is installed:

```bash
python src/main.py
```

If the GUI window opens, you're ready to go! 🎉

---

## Quick Start

### 5-Minute Quick Start Guide

1. **Export from Google Photos**
   - Go to [Google Takeout](https://takeout.google.com/)
   - Select "Google Photos"
   - Choose export format and click "Create Export"
   - Download the zip file(s)

2. **Extract the Archive**
   - Unzip the downloaded file
   - Your photos and `.json` files should be in the extracted folder

3. **Run the Tool**
   ```bash
   python src/main.py
   ```

4. **Select Your Folder**
   - Click "Browse" or drag and drop your extracted Google Takeout folder
   - The tool will scan and show how many files were found

5. **Choose Options**
   - Choose an output folder (or leave it empty to modify files in place)
   - Enable "Organize by year" if desired
   - Click "Start Processing"

6. **Wait for Completion**
   - Watch the progress bar and log
   - Click "OK" when done

Your photos are now ready with embedded metadata! 🎉

---

## Interface Overview

### Main Window Layout

```
┌─────────────────────────────────────────────────────────┐
│  Google Takeout Metadata Restoration Tool               │
│  Material You Dark Theme                                 │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  📁 Input Directory                                      │
│  [Select folder or drag & drop]         [Browse]        │
│                                                          │
│  📤 Output Directory (Optional)                          │
│  [Select folder or drag & drop]         [Browse]        │
│                                                          │
│  ⚙️ Processing Options                                 │
│  ☑ Create backups (in-place only)                       │
│  ☑ Copy files without metadata (output folder)          │
│  ☑ Keep files that failed (output folder)               │
│  ☑ Set file modified time                               │
│  ☐ Organize by year (output folder)                     │
│  ☐ Dry run (test without modifying)                     │
│  ☐ Skip videos   ☐ Verbose logging                      │
│  Worker threads: [6]                                    │
│                                                          │
│  🔍 Files Found: 0                                       │
│  📊 Stats                                                │
│  • Total: 0                                              │
│  • Processed: 0                                          │
│  • Succeeded: 0                                          │
│  • Failed: 0                                             │
│                                                          │
│  [Start Processing]  [Stop]                              │
│                                                          │
│  Progress: [████████░░░░░░░░░░] 45%                     │
│                                                          │
│  📋 Processing Log                                       │
│  ╔════════════════════════════════════════════════════╗ │
│  ║ ✅ IMG_1234.jpg - Success                          ║ │
│  ║ ⚠️  IMG_5678.jpg - No metadata                     ║ │
│  ║ ✅ VID_9012.mp4 - Success                          ║ │
│  ╚════════════════════════════════════════════════════╝ │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### UI Elements Explained

| Element | Description |
|---------|-------------|
| **Input Directory** | The folder containing your Google Takeout export |
| **Output Directory** | Where processed files will be copied (leave empty for in-place) |
| **Create backups** | In-place runs only: originals are saved under `<input>/backups/` first |
| **Copy files without metadata** | Output folder only: copy files that have no usable JSON |
| **Keep files that failed** | Output folder only: keep an unmodified copy of files that failed |
| **Set file modified time** | Set each file's modified time to its capture time |
| **Worker threads** | Number of files processed in parallel |
| **Organize by Year** | Create YYYY folders based on photo date |
| **Dry Run** | Test the process without making changes |
| **Verbose Logging** | Show detailed progress for each file |
| **Files Found** | Total media files discovered in scan |
| **Stats Panel** | Real-time processing statistics |
| **Processing Log** | Detailed log of operations |

---

## Step-by-Step Guide

### Complete Workflow

#### Step 1: Export Your Google Photos

1. Visit [Google Takeout](https://takeout.google.com/)
2. Click "Deselect all"
3. Scroll down and check only "Google Photos"
4. Click "All photo albums included"
   - Select specific albums if you don't want everything
5. Click "Next step"
6. Choose delivery method:
   - **Send download link via email** (recommended for large libraries)
   - **Add to Drive**
   - **Add to Dropbox/OneDrive**
7. Choose export frequency: "Export once"
8. Choose file type and size:
   - Recommended: `.zip`, 50GB max size
9. Click "Create export"
10. Wait for the email notification (can take hours for large libraries)

#### Step 2: Download and Extract

1. Download the zip file(s) from the email link
2. Extract to a folder on your computer
   - Windows: Right-click → "Extract All"
   - macOS: Double-click the zip
   - Linux: `unzip takeout-xxx.zip`

Your folder structure should look like:
```
Takeout/
├── Google Photos/
│   ├── 2024/
│   │   ├── IMG_1234.jpg
│   │   ├── IMG_1234.jpg.json
│   │   ├── VID_5678.mp4
│   │   └── VID_5678.mp4.json
│   └── 2023/
│       ├── IMG_9012.jpg
│       └── IMG_9012.jpg.json
```

#### Step 3: Prepare Your Workspace

**Recommended folder structure:**

```
Photos-Processing/
├── input/          # Your extracted Takeout
├── output/         # Processed photos will go here
└── backup/         # Optional backup location
```

#### Step 4: Run the Tool

```bash
python src/main.py
```

#### Step 5: Configure Input

1. Click "Browse" next to "Input Directory"
2. Navigate to your extracted Takeout folder
3. Select the "Google Photos" folder
4. Click "Select Folder"

**OR** drag and drop the folder directly into the input field.

The tool will scan and show: `Files Found: XXXX`

#### Step 6: Configure Output

**Option A: Copy to New Location (Recommended)**
1. Click "Browse" next to "Output Directory"
2. Select your output folder
3. This creates a copy, leaving originals untouched

**Option B: In-Place Modification**
1. Leave "Output Directory" empty
2. The tool will modify files in the input folder
3. **Strongly recommended:** Enable backup option

#### Step 7: Choose Processing Options

**Recommended settings for first-time users:**
- ✅ Copy files without metadata
- ✅ Keep files that failed
- ✅ Organize by year
- ✅ Dry run (for first test)

Subfolders are always scanned.

**Settings explanation:**

🔹 **Copy files without metadata** (output folder only)
- Includes photos/videos even if no JSON metadata exists
- Recommended: Keep enabled to not lose any files

🔹 **Keep files that failed** (output folder only)
- Keeps an unmodified copy of files that couldn't be processed
- When off, a failed file is removed from the output folder
- Recommended: Keep enabled for completeness

🔹 **Organize by year**
- Creates folders like `2024/`, `2023/`, etc.
- Based on photo capture date
- Makes organizing easier

🔹 **Dry run**
- Tests everything without making changes
- Shows what would happen
- Recommended for first run
- Disable when ready for real processing

🔹 **Verbose logging**
- Shows progress for every single file
- Can slow down large batches
- Recommended for small batches or debugging

#### Step 8: Start Processing

1. Click "Start Processing"
2. Watch the progress bar and log
3. Processing time depends on:
   - Number of files
   - File sizes
   - Computer speed
   - Disk speed
   - Whether using SSD vs HDD

**Processing speeds (approximate):**
- 1,000 photos: 2-5 minutes
- 10,000 photos: 20-50 minutes
- 50,000+ photos: 2-4 hours

#### Step 9: Review Results

When complete, you'll see a summary:
```
✨ Processing Complete!
─────────────────────────────
Total files: 5,234
Successfully processed: 5,105
Failed: 12
No metadata: 117
Copied without metadata: 117
```

Check the log for any errors or issues.

#### Step 10: Verify and Use Your Photos

1. Navigate to your output folder
2. Check a few photos:
   - **Windows:** Right-click → Properties → Details
   - **macOS:** Get Info → More Info
   - **Linux:** `exiftool filename.jpg`
3. Verify dates and locations are correct
4. Import to your preferred photo manager:
   - Apple Photos
   - Adobe Lightroom
   - Google Photos (re-upload)
   - Any other photo app

---

## Processing Options

### Detailed Options Guide

#### Input/Output Configuration

**Input Directory**
- Required: Yes
- Purpose: Location of your Google Takeout export
- Can be: Root Takeout folder or specific subfolder
- Supports: Drag and drop

**Output Directory**
- Required: No
- Purpose: Destination for processed files
- Empty = In-place modification
- Filled = Copy mode (safer)

#### Processing Modes

##### Copy Mode (Output directory specified)
```
Input/               Output/
├── photo1.jpg  →   ├── photo1.jpg (with metadata)
├── photo1.json     ├── photo2.jpg (with metadata)
├── photo2.jpg      └── photo3.jpg (copied, no metadata)
├── photo2.json
└── photo3.jpg
```

**Advantages:**
- ✅ Safe - originals untouched
- ✅ Can compare before/after
- ✅ Easy to retry if needed
- ❌ Requires disk space for copy

##### In-Place Mode (No output directory)
```
Input/
├── photo1.jpg (modified with metadata)
├── photo1.json
├── photo2.jpg (modified with metadata)
└── photo2.json
```

**Advantages:**
- ✅ No extra disk space needed
- ✅ Faster (no copying)
- ❌ Original files modified
- ❌ Need backup for safety

#### Processing Behavior Options

##### Subfolders
All subfolders of the input folder are always scanned, and the folder structure is mirrored into the output folder (or the backup folder).

##### Copy Files Without Metadata (output folder only)
- **On:** Files without a usable `.json` are still copied to output
- **Off:** Files without a usable `.json` are skipped
- **Use when:** You want to keep your entire library together

##### Keep Files That Failed (output folder only)
- **On:** The unmodified copy of a file that failed processing stays in the output folder
- **Off:** Failed files are removed from the output folder
- **Use when:** You want a complete library, even if some files have issues

##### Organize by Year
```
Output/
├── 2024/
│   ├── IMG_1234.jpg
│   └── IMG_5678.jpg
├── 2023/
│   ├── IMG_9012.jpg
│   └── VID_3456.mp4
└── Unknown/
    └── IMG_0000.jpg (no date metadata)
```
- **On:** Creates YYYY folders based on capture date
- **Off:** Files remain in original structure
- **Use when:** You want chronological organization

##### Dry Run
- **On:** Simulates processing, shows results, changes nothing
- **Off:** Actually processes files
- **Use when:** Testing before real processing

##### Verbose Logging
- **On:** Shows message for every file
- **Off:** Only shows summaries and errors
- **Use when:** Debugging issues or processing small batches

---

## Common Workflows

### Workflow 1: Basic Export Processing

**Scenario:** You just downloaded Google Takeout and want to restore metadata.

**Steps:**
1. Extract your Takeout zip
2. Run the tool
3. Input: Your extracted Takeout folder
4. Output: A new "Processed" folder
5. Options: Enable all checkboxes except "Dry run"
6. Click "Start Processing"
7. Wait for completion
8. Use your processed photos!

**Time estimate:** 2-10 minutes per 1,000 photos

---

### Workflow 2: Safe Testing with Dry Run

**Scenario:** You want to test before making changes.

**Steps:**
1. Run the tool
2. Set input and output folders
3. ✅ Enable "Dry run"
4. Click "Start Processing"
5. Review the log to see what would happen
6. If happy, disable "Dry run" and run again

**Use this when:** First time using the tool, or processing important files

---

### Workflow 3: In-Place Processing with Backup

**Scenario:** Limited disk space, need to modify originals.

**Steps:**
1. **FIRST:** Make a backup of your Takeout folder
   ```bash
   cp -r Takeout/ Takeout-backup/
   ```
2. Run the tool
3. Input: Your Takeout folder
4. Output: Leave empty
5. Options: Enable options as needed
6. Click "Start Processing"

**Warning:** Always have a backup when using in-place mode!

---

### Workflow 4: Selective Album Processing

**Scenario:** Only want to process specific albums.

**Steps:**
1. Locate specific album folders in your Takeout
2. Set Input to that specific album folder
3. Set Output to dedicated folder
4. Process normally

Example:
```
Input:  Takeout/Google Photos/Album - Vacation 2024/
Output: Processed/Vacation-2024/
```

---

### Workflow 5: Processing Very Large Libraries

**Scenario:** You have 50,000+ photos and videos.

**Steps:**
1. **Split processing into batches:**
   - Process by year or album
   - Process 10,000 files at a time
2. Use SSD storage for faster processing
3. Disable verbose logging
4. Monitor the first batch carefully
5. Continue with remaining batches

**Pro tip:** Process videos separately from photos for better performance.

---

### Workflow 6: Video-Only Processing

**Scenario:** Only want to process videos.

**Prerequisites:** ExifTool must be installed

**Steps:**
1. Create a folder with only video files
2. Or use file manager to filter by video extensions
3. Process as normal
4. MP4/MOV/M4V use ExifTool; AVI/MKV/WebM only get their file time set

**Supported formats:** MP4, MOV, M4V (dates + GPS via ExifTool); AVI, MKV, WEBM (only the file modified time is set)

---

### Workflow 7: Organizing by Date

**Scenario:** Want photos organized into year folders.

**Steps:**
1. Set input and output folders
2. ✅ Enable "Organize by year"
3. Process normally

**Result:**
```
Output/
├── 2024/
│   ├── All 2024 photos/videos
├── 2023/
│   ├── All 2023 photos/videos
└── Unknown/
    ├── Files with no date metadata
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue: "No metadata file found" for many files

**Symptoms:**
- Log shows many files with "No metadata file found"
- JSON files are present in the folder

**Causes:**
- JSON files have unexpected naming
- Google Takeout export issue

**Solutions:**
1. Check JSON file names match photo names:
   - Should be: `IMG_1234.jpg` and `IMG_1234.jpg.json`
   - Or the newer: `IMG_1234.jpg.supplemental-metadata.json`
   - Names may be truncated; the tool matches on the `title` inside the JSON
2. Enable "Copy files without metadata" to not lose files
3. Try re-exporting from Google Takeout

---

#### Issue: "ExifTool not available" for videos

**Symptoms:**
- All videos fail processing
- Error message mentions ExifTool

**Solution:**
Install ExifTool (see [Installation](#step-3-install-exiftool-for-video-processing))

**Workaround:**
- Enable "Keep files that failed" (with an output folder)
- Videos will be copied without metadata
- Process them later after installing ExifTool

---

#### Issue: Processing is very slow

**Symptoms:**
- Progress bar moves very slowly
- System seems sluggish

**Causes & Solutions:**

**Too many workers:**
- Lower "Worker threads" in the Processing Options (or untick Multi-threading)

**Slow disk:**
- Use SSD instead of HDD if possible
- Close other programs using disk

**Network drive:**
- Copy files to local disk first
- Process locally, then copy back

**Large video files:**
- Videos take longer to process
- This is normal
- Be patient

---

#### Issue: "Permission denied" errors

**Symptoms:**
- Cannot read or write files
- Processing fails immediately

**Solutions:**

**Windows:**
- Run as Administrator (right-click → Run as Administrator)
- Check file is not read-only (Properties → uncheck Read-only)
- Ensure no other program has files open

**macOS/Linux:**
```bash
# Give read/write permissions
chmod -R u+rw /path/to/takeout

# If needed, change ownership
sudo chown -R $USER:$USER /path/to/takeout
```

---

#### Issue: A JPEG fails with an EXIF error

**Symptoms:**
- Some JPEG files fail with an EXIF/thumbnail message (for example "Given thumbnail is too large")
- Occurs on certain photos only

**Cause:**
- The file's existing EXIF block is malformed or has an oversized thumbnail (piexif fallback only)

**Solutions:**

**Option 1: Install ExifTool (recommended)**
- With ExifTool installed, JPEGs are written by ExifTool, which handles these files

**Option 2: Rely on the built-in retry**
- Without ExifTool, the tool already retries after dropping the thumbnail and the problematic tags

**Option 3: Keep the file and fix it later**
- Enable "Keep files that failed" (with an output folder)
- Handle the remaining files manually

---

#### Issue: Dates are incorrect after processing

**Symptoms:**
- Photos show wrong dates in photo apps
- Dates don't match Google Photos

**Causes:**
- Takeout stores capture times in UTC with no local time zone, so the tool writes UTC (tagged `+00:00` when ExifTool is used); apps that ignore the offset show UTC wall-clock time
- The JSON has no valid `photoTakenTime.timestamp` (the file is then reported as "no metadata" rather than given a guessed date)

**Solutions:**

**Verify JSON metadata:**
```json
{
  "photoTakenTime": {
    "timestamp": "1642262400",
    "formatted": "Jan 15, 2024, 2:30:00 PM UTC"
  }
}
```

**Check processed file:**
```bash
exiftool -DateTimeOriginal -CreateDate photo.jpg
```

**Report issue** if dates are consistently wrong

---

#### Issue: GPS coordinates are missing

**Symptoms:**
- Location data not present after processing
- Maps don't show photo locations

**Causes:**
- No GPS data in JSON metadata
- Location history disabled in Google Photos
- Google removed location data during export

**Check JSON for GPS data:**
```json
{
  "geoData": {
    "latitude": 37.7749,
    "longitude": -122.4194
  }
}
```

**If GPS data is in JSON but not in photo:**
- This is a bug - report it
- Include sample JSON file

**If GPS data is not in JSON:**
- Google didn't include it in export
- Location may have been disabled
- Some photos never had location data

---

#### Issue: Tool crashes or freezes

**Symptoms:**
- Application stops responding
- Python error and crash

**Immediate actions:**
1. Close the application
2. Check the log file (if any errors were saved)
3. Try with a smaller batch first

**Common causes:**

**Out of memory:**
- Processing too many files
- System has insufficient RAM
- Solution: Process in smaller batches

**Corrupted file:**
- A specific file causes crash
- Solution: Enable verbose logging, identify culprit, skip that file

**Python environment issue:**
- Missing dependency
- Wrong Python version
- Solution: Reinstall dependencies

---

#### Issue: "Module not found" errors

**Symptoms:**
```
ModuleNotFoundError: No module named 'PIL'
ModuleNotFoundError: No module named 'piexif'
```

**Solution:**
```bash
# Install all dependencies (from the repository folder)
pip install -r requirements.txt

# Or if pip doesn't work
python3 -m pip install -r requirements.txt

# On Windows with multiple Python versions
py -3 -m pip install -r requirements.txt
```

---

### Getting Help

If you're still stuck:

1. **Check the logs** in the application
2. **Try with a small test batch** (10-20 files)
3. **Enable verbose logging** to see detailed progress
4. **Check the issues page** on GitHub
5. **Create a new issue** with:
   - Your operating system
   - Python version (`python --version`)
   - Exact error message
   - Steps to reproduce
   - Sample files if possible (without personal content)

---

## FAQ

### General Questions

**Q: Is this tool safe to use?**  
A: Yes! The tool reads files and writes standard EXIF metadata. Using "Copy to output" mode leaves originals completely untouched.

**Q: Will this work with iCloud Photos exports?**  
A: No, this tool is specifically designed for Google Takeout format. iCloud uses different export formats.

**Q: Can I use this on Windows/Mac/Linux?**  
A: Yes! The tool is cross-platform and works on all three operating systems.

**Q: How long does processing take?**  
A: Roughly 2-10 minutes per 1,000 photos, depending on your computer speed and disk type (SSD is faster).

**Q: Do I need to install anything else?**  
A: Only ExifTool, which is recommended and required for videos, HEIC, GIF, WebP and TIFF. JPEG/PNG processing works without it.

### Processing Questions

**Q: What happens to my original files?**  
A: In "Copy mode" (with output folder), originals are never touched. In "In-place mode," files are modified directly.

**Q: Can I stop and resume later?**  
A: You can stop anytime with the Stop button. However, you'll need to start fresh - the tool doesn't track partial progress between runs.

**Q: What if some files have no metadata?**  
A: Enable "Copy files without metadata" to include them in your output. They'll be copied but won't have embedded dates.

**Q: Can I process files multiple times?**  
A: Yes, but the tool will overwrite existing EXIF data. Use "Dry run" first to test.

**Q: What's the difference between metadata file patterns?**  
A: Google Takeout creates JSON files like:
- `photo.jpg.json` or `photo.jpg.supplemental-metadata.json` (most common; names may be truncated)
- `photo.jpg(1).json` (duplicates of `photo(1).jpg`)

The tool matches them by the `title` stored inside each JSON.

### Technical Questions

**Q: What file formats are supported?**  
A: **Images:** JPG/JPEG, PNG (built-in writers or ExifTool); HEIC/HEIF, GIF, WebP, TIFF (ExifTool)  
**Videos:** MP4, MOV, M4V (ExifTool); AVI, MKV, WEBM (only the file modified time is set)

**Q: Where is the metadata stored?**  
A: In the file itself:
- JPEG/HEIC/WebP/TIFF: EXIF tags
- PNG: EXIF chunk (+ text chunks without ExifTool)
- GIF: XMP
- MP4/MOV/M4V: QuickTime tags via ExifTool

**Q: Does this work with RAW files?**  
A: Not currently. The tool focuses on common formats from Google Photos exports.

**Q: What GPS format is used?**  
A: Standard EXIF GPS tags with DMS (degrees, minutes, seconds) format, compatible with all photo applications.

**Q: Can I customize which metadata is embedded?**  
A: Not through the GUI. You'd need to modify the code.

### Error Questions

**Q: Why do I see "Given thumbnail is too large" errors?**  
A: Some photos have an oversized embedded thumbnail or malformed EXIF, which only affects the built-in writer. Install ExifTool (JPEGs are then written by it) or enable "Keep files that failed" and handle the rest manually.

**Q: Why aren't my video dates updating?**  
A: Make sure ExifTool is installed and accessible in your PATH.

**Q: What does "No metadata file found" mean?**  
A: The JSON file for that photo/video doesn't exist or couldn't be found. The media will be copied without embedded metadata if you have that option enabled.

---

## Tips & Best Practices

### Before You Start

✅ **Test with a small batch first**
- Process 50-100 photos as a test
- Verify results before processing your entire library

✅ **Always have backups**
- Keep your original Takeout export
- Use "Copy mode" instead of in-place modification

✅ **Check disk space**
- Need 2x space if using copy mode
- Example: 100GB library = 200GB total needed

✅ **Use SSD if available**
- Significantly faster than HDD
- Especially important for large batches

### During Processing

✅ **Don't close the application**
- Let it finish completely
- Use "Stop" button if you need to halt

✅ **Monitor the first few hundred files**
- Check logs for unusual errors
- Verify a few processed files

✅ **Keep your computer plugged in**
- Processing can take hours for large libraries
- Don't want interruption from battery dying

### After Processing

✅ **Verify before deleting originals**
- Check dates in processed files
- Import a few into a photo app to test
- Compare before/after

✅ **Organize thoughtfully**
- Use "Organize by year" for chronological order
- Or keep original folder structure

✅ **Import to your photo manager**
- Apple Photos
- Adobe Lightroom
- DigiKam
- Google Photos (re-upload)
- Any application that reads EXIF

### Performance Tips

🚀 **Process in batches**
- 10,000 files at a time for very large libraries
- Easier to track progress
- Can stop and resume between batches

🚀 **Disable verbose logging**
- For batches over 5,000 files
- Speeds up processing
- Still shows errors and summary

🚀 **Close other applications**
- Free up RAM and CPU
- Especially important for large batches

🚀 **Use local storage**
- Process on local drive, not network
- Copy to network after processing

### Organization Tips

📂 **Create a working directory structure:**
```
Photos-Project/
├── 1-Original-Takeout/    # Your downloaded export
├── 2-Processed/            # Processed photos
├── 3-Failed/               # Files that need manual attention
└── 4-Final/                # Organized final library
```

📂 **Use date organization:**
- Enable "Organize by year"
- Easy to navigate
- Good for photo apps

📂 **Keep failed files separate:**
- Enable "Keep files that failed"
- Review and handle manually later

### Metadata Best Practices

📝 **Understand what's embedded:**
- Date/time of capture
- GPS coordinates
- Description (images)
- Not embedded: titles, camera info, people tags

📝 **Verify critical photos:**
- Check important photos manually
- Ensure dates and locations are correct
- Fix manually if needed with ExifTool

📝 **Document your process:**
- Keep notes on what you processed
- Note any issues for future reference
- Track which folders are done

### Safety First

⚠️ **Multiple backups:**
- Original Takeout export
- Backup of originals before processing
- Backup after successful processing

⚠️ **Test before trusting:**
- Always do a dry run first
- Process a test batch
- Verify results thoroughly

⚠️ **Keep original Takeout:**
- Don't delete until you're 100% sure
- Disk space is cheap
- Peace of mind is priceless

---

## Next Steps

After processing your photos:

1. **Import to Photo Manager**
   - Choose your preferred app
   - Import processed files
   - Verify dates and locations display correctly

2. **Organize Further**
   - Create albums
   - Add tags or ratings
   - Set up facial recognition

3. **Backup**
   - Cloud backup (iCloud, Google Drive, etc.)
   - External hard drive
   - NAS or home server

4. **Share Your Experience**
   - Star the project on GitHub if it helped you!
   - Report any bugs you found
   - Suggest improvements

---

## Additional Resources

- 📚 [API Documentation](API_DOCUMENTATION.md) - For developers
- 🐛 [Report Issues](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues) - Bug reports
- 💬 [Discussions](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions) - Q&A and community
- 📖 [Contributing Guide](CONTRIBUTING.md) - How to contribute

---

**Happy Photo Processing!** 📸✨
