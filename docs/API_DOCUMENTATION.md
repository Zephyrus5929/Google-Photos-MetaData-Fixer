# API Documentation

## Table of Contents
- [Overview](#overview)
- [Core Functions](#core-functions)
- [Classes](#classes)
- [File Type Support](#file-type-support)
- [Metadata Processing](#metadata-processing)
- [Error Handling](#error-handling)

## Overview

This document provides detailed technical documentation for the Google Takeout Metadata Restoration Tool's internal API. The tool is designed to restore EXIF and metadata information to photos and videos exported from Google Photos via Google Takeout.

## Core Functions

### Metadata Reading

#### `read_metadata(metadata_file: Path) -> Optional[Dict]`

Reads and parses Google Takeout JSON metadata files.

**Parameters:**
- `metadata_file` (Path): Path to the `.json` metadata file

**Returns:**
- `Dict`: Parsed metadata dictionary
- `None`: If the file cannot be read or parsed

**Supported Formats:**
- Standard JSON metadata (`.json`)
- Binary metadata files (`.json.bin`) - attempts to extract UTF-8 text

**Example:**
```python
metadata = read_metadata(Path("/path/to/photo.jpg.json"))
if metadata:
    photo_time = metadata.get("photoTakenTime", {})
    print(f"Photo taken: {photo_time.get('formatted')}")
```

---

#### `find_metadata_file(media_file: Path) -> Optional[Path]`

Locates the corresponding metadata file for a media file using multiple search patterns.

**Parameters:**
- `media_file` (Path): Path to the media file (photo or video)

**Returns:**
- `Path`: Path to the metadata file if found
- `None`: If no metadata file is found

**Search Patterns (in order):**
1. `{filename}.json`
2. `{filename}-edited.json`
3. `{name_without_extension}.json`
4. `{name_without_extension}({number}).json`
5. Files starting with the base name

**Example:**
```python
photo = Path("/path/to/IMG_1234.jpg")
metadata_file = find_metadata_file(photo)
# Searches for:
# - IMG_1234.jpg.json
# - IMG_1234.jpg-edited.json
# - IMG_1234.json
# - IMG_1234(1).json
# etc.
```

---

### Timestamp Processing

#### `format_timestamp(ts_str: str) -> str`

Converts ISO 8601 timestamp strings to EXIF-compatible format.

**Parameters:**
- `ts_str` (str): ISO 8601 timestamp string (e.g., `"2024-01-15T14:30:00Z"`)

**Returns:**
- `str`: EXIF-formatted timestamp (`"YYYY:MM:DD HH:MM:SS"`)

**Example:**
```python
exif_time = format_timestamp("2024-01-15T14:30:00Z")
# Returns: "2024:01:15 14:30:00"
```

---

### GPS Coordinate Conversion

#### `dms_coordinates(value: float) -> Tuple[Tuple[int, int], Tuple[int, int], Tuple[int, int]]`

Converts decimal degrees to degrees, minutes, seconds (DMS) format for EXIF GPS data.

**Parameters:**
- `value` (float): Decimal degree coordinate (e.g., `37.7749`)

**Returns:**
- `Tuple`: Three tuples representing degrees, minutes, and seconds as rational numbers
  - Format: `((degrees, 1), (minutes, 1), (seconds_x100, 100))`

**Example:**
```python
dms = dms_coordinates(37.7749)
# Returns: ((37, 1), (46, 1), (2964, 100))
# Represents: 37° 46' 29.64"
```

---

#### `create_gps_ifd(geo_data: Dict) -> Dict`

Creates a GPS IFD (Image File Directory) from Google Takeout geo data.

**Parameters:**
- `geo_data` (Dict): Dictionary containing GPS information
  - `latitude` (float): Latitude in decimal degrees
  - `longitude` (float): Longitude in decimal degrees
  - `altitude` (float, optional): Altitude in meters

**Returns:**
- `Dict`: EXIF GPS IFD dictionary with the following tags:
  - `GPSLatitudeRef`: 'N' or 'S'
  - `GPSLatitude`: DMS tuple
  - `GPSLongitudeRef`: 'E' or 'W'
  - `GPSLongitude`: DMS tuple
  - `GPSAltitude`: Rational altitude value
  - `GPSAltitudeRef`: 0 (above sea level) or 1 (below)

**Example:**
```python
geo_data = {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "altitude": 10.5
}
gps_ifd = create_gps_ifd(geo_data)
```

---

### Image Processing

#### `process_jpeg_exif(file_path: Path, metadata: Dict, dry_run: bool = False) -> Tuple[bool, str]`

Processes JPEG files and embeds EXIF metadata.

**Parameters:**
- `file_path` (Path): Path to the JPEG file
- `metadata` (Dict): Metadata dictionary from JSON file
- `dry_run` (bool): If True, simulates processing without modifying files

**Returns:**
- `Tuple[bool, str]`: Success status and error message (empty if successful)

**EXIF Tags Written:**
- `DateTimeOriginal` (36867): Original capture date
- `CreateDate` (36868): Creation date
- `ModifyDate` (306): Modification date
- GPS IFD: Location data if available
- `ImageDescription` (270): Photo description
- `UserComment` (37510): Additional comments

**Example:**
```python
metadata = read_metadata(Path("photo.jpg.json"))
success, error = process_jpeg_exif(
    Path("photo.jpg"), 
    metadata, 
    dry_run=False
)
if success:
    print("EXIF data embedded successfully")
else:
    print(f"Error: {error}")
```

---

#### `process_png_metadata(file_path: Path, metadata: Dict, dry_run: bool = False) -> Tuple[bool, str]`

Processes PNG files and embeds metadata as PNG text chunks.

**Parameters:**
- `file_path` (Path): Path to the PNG file
- `metadata` (Dict): Metadata dictionary from JSON file
- `dry_run` (bool): If True, simulates processing without modifying files

**Returns:**
- `Tuple[bool, str]`: Success status and error message

**PNG Text Chunks Written:**
- `Creation Time`: ISO 8601 formatted timestamp
- `Description`: Photo description
- `Comment`: Additional metadata information

**Example:**
```python
success, error = process_png_metadata(
    Path("image.png"),
    metadata,
    dry_run=False
)
```

---

### Video Processing

#### `process_video_exiftool(file_path: Path, metadata: Dict, dry_run: bool = False) -> Tuple[bool, str]`

Processes video files using ExifTool to embed metadata.

**Parameters:**
- `file_path` (Path): Path to the video file
- `metadata` (Dict): Metadata dictionary from JSON file
- `dry_run` (bool): If True, simulates processing without modifying files

**Returns:**
- `Tuple[bool, str]`: Success status and error message

**Requirements:**
- ExifTool must be installed and accessible in system PATH
- Download from: https://exiftool.org/

**Metadata Tags Written:**
- `CreateDate`: Original creation date
- `DateTimeOriginal`: Capture timestamp
- `ModifyDate`: Modification date
- GPS coordinates if available
- Description and title metadata

**Example:**
```python
success, error = process_video_exiftool(
    Path("video.mp4"),
    metadata,
    dry_run=False
)
```

---

### Utility Functions

#### `check_exiftool_available() -> Tuple[bool, str]`

Checks if ExifTool is installed and accessible on the system.

**Returns:**
- `Tuple[bool, str]`: (availability status, version string or error message)

**Example:**
```python
available, message = check_exiftool_available()
if available:
    print(f"ExifTool found: {message}")
else:
    print(f"ExifTool not available: {message}")
```

---

## Classes

### `MaterialColors`

Material Design 3 color palette for the dark theme UI.

**Color Categories:**
- Primary colors: Main brand colors
- Secondary colors: Supporting colors
- Surface colors: Background layers
- Status colors: Success, warning, error indicators

**Usage:**
```python
primary_color = MaterialColors.PRIMARY
surface_bg = MaterialColors.SURFACE
error_color = MaterialColors.ERROR
```

---

### `ProcessingStats`

Thread-safe statistics tracking for batch processing operations.

**Attributes:**
- `total` (int): Total files to process
- `processed` (int): Files processed so far
- `succeeded` (int): Successfully processed files
- `failed` (int): Failed processing attempts
- `skipped` (int): Skipped files
- `no_metadata` (int): Files without metadata
- `copied_without_metadata` (int): Files copied despite missing metadata
- `errors` (List[str]): List of error messages

**Methods:**

#### `reset()`
Resets all statistics to zero.

#### `increment(field: str, value: int = 1)`
Thread-safe increment of a specific field.

**Parameters:**
- `field` (str): Name of the field to increment
- `value` (int): Amount to increment (default: 1)

#### `add_error(error: str)`
Adds an error message to the error list (thread-safe).

#### `get_stats() -> dict`
Returns a thread-safe snapshot of current statistics.

**Example:**
```python
stats = ProcessingStats()
stats.increment('total', 100)
stats.increment('succeeded')
stats.add_error("Failed to process file X")

current = stats.get_stats()
print(f"Processed: {current['processed']}/{current['total']}")
```

---

### `GoogleTakeoutGUI`

Main GUI application class built with Tkinter and Material Design 3 principles.

**Initialization:**
```python
root = TkinterDnD.Tk()
app = GoogleTakeoutGUI(root)
root.mainloop()
```

**Key Features:**
- Drag-and-drop support for folders
- Real-time processing progress
- Multi-threaded file processing
- Material Design 3 dark theme
- Comprehensive logging

**Public Methods:**

#### `scan_directory(directory: Path, recursive: bool = True) -> List[Tuple[Path, Optional[Path]]]`

Scans a directory for media files and their metadata.

**Parameters:**
- `directory` (Path): Directory to scan
- `recursive` (bool): Whether to scan subdirectories

**Returns:**
- `List[Tuple[Path, Optional[Path]]]`: List of (media_file, metadata_file) tuples

#### `start_processing()`

Initiates the batch processing operation in a separate thread.

#### `stop_processing()`

Signals the processing operation to stop gracefully.

#### `log_message(message: str, level: str = 'info')`

Logs a message to the GUI console.

**Parameters:**
- `message` (str): Message to log
- `level` (str): Log level ('info', 'success', 'warning', 'error')

---

## File Type Support

### Supported Image Formats

| Extension | Handler Function | Metadata Format |
|-----------|-----------------|-----------------|
| `.jpg`, `.jpeg`, `.jpe` | `process_jpeg_exif` | EXIF IFD |
| `.png` | `process_png_metadata` | PNG text chunks |
| `.gif` | Not implemented | N/A |
| `.heic`, `.heif` | Not implemented | N/A |

### Supported Video Formats

| Extension | Handler Function | Requirements |
|-----------|-----------------|--------------|
| `.mp4` | `process_video_exiftool` | ExifTool |
| `.mov` | `process_video_exiftool` | ExifTool |
| `.avi` | `process_video_exiftool` | ExifTool |
| `.m4v` | `process_video_exiftool` | ExifTool |
| `.mkv` | `process_video_exiftool` | ExifTool |
| `.webm` | `process_video_exiftool` | ExifTool |

---

## Metadata Processing

### Metadata JSON Structure

Google Takeout provides metadata in JSON format. Expected structure:

```json
{
  "title": "IMG_1234.jpg",
  "description": "Photo description",
  "photoTakenTime": {
    "timestamp": "1642262400",
    "formatted": "Jan 15, 2024, 2:30:00 PM UTC"
  },
  "geoData": {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "altitude": 10.5,
    "latitudeSpan": 0.0,
    "longitudeSpan": 0.0
  },
  "geoDataExif": {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "altitude": 10.5,
    "latitudeSpan": 0.0,
    "longitudeSpan": 0.0
  },
  "people": [
    {
      "name": "Person Name"
    }
  ]
}
```

### Priority Order for Metadata Sources

The tool uses the following priority when multiple metadata sources are available:

1. **Timestamps:**
   - `photoTakenTime.formatted`
   - `photoTakenTime.timestamp`
   - File modification time (fallback)

2. **GPS Data:**
   - `geoDataExif` (preferred - EXIF-corrected coordinates)
   - `geoData` (fallback)

3. **Descriptions:**
   - `description` field
   - `title` field (if no description)

---

## Error Handling

### Common Error Scenarios

#### 1. Missing Metadata File

**Error:** `"No metadata file found"`

**Cause:** No corresponding `.json` file exists for the media file

**Resolution:**
- Enable "Copy files without metadata" option
- Metadata may have been lost during export

#### 2. ExifTool Not Available

**Error:** `"ExifTool not available"`

**Cause:** ExifTool is not installed or not in system PATH

**Resolution:**
- Download and install ExifTool from https://exiftool.org/
- Add ExifTool to system PATH
- Restart the application

#### 3. File Permission Errors

**Error:** `"Permission denied"`

**Cause:** Insufficient permissions to read/write files

**Resolution:**
- Run with appropriate permissions
- Check file/folder permissions
- Ensure files are not locked by other applications

#### 4. Corrupted EXIF Data

**Error:** `"Given thumbnail is too large"`

**Cause:** Existing EXIF data is malformed or oversized

**Resolution:**
- Enable "Backup original files" option
- Use ExifTool to strip existing EXIF data first
- Report as a bug if persistent

#### 5. Invalid JSON Metadata

**Error:** `"Failed to read metadata"`

**Cause:** Malformed or corrupted JSON file

**Resolution:**
- Manually inspect the JSON file
- Re-export from Google Takeout if possible
- Skip the file or process manually

### Error Recovery Strategies

The tool implements several automatic recovery strategies:

1. **Automatic Fallbacks:**
   - If ExifTool fails, attempts Python-based methods
   - If GPS data is invalid, continues without location
   - If timestamps are missing, uses file timestamps

2. **Safe Mode Options:**
   - Dry run mode to test without modifications
   - Backup creation before processing
   - Copy files even if metadata processing fails

3. **Graceful Degradation:**
   - Processes what's possible even with partial metadata
   - Logs errors without stopping batch operations
   - Continues processing remaining files after failures

---

## Processing Options

### Batch Processing Options

```python
options = {
    'dry_run': False,              # Test without modifying files
    'backup_dir': None,            # Path for backup copies
    'copy_no_metadata': True,      # Copy files without metadata
    'copy_failed': True,           # Copy files that failed processing
    'organize_date': False,        # Organize into YYYY folders
    'use_exiftool': True          # Use ExifTool for videos
}
```

### Thread Pool Configuration

```python
max_workers = min(32, (os.cpu_count() or 4) * 2)
```

The tool automatically adjusts thread pool size based on available CPU cores, with a maximum of 32 concurrent workers.

---

## Performance Considerations

### Optimization Tips

1. **Large Batch Processing:**
   - Use SSD storage for better I/O performance
   - Adjust `max_workers` based on system capabilities
   - Process in smaller batches for very large datasets

2. **Memory Management:**
   - The tool processes files individually to minimize memory usage
   - Large video files are not loaded into memory entirely
   - Metadata JSON files are read and parsed on-demand

3. **Network Drives:**
   - Local processing is significantly faster
   - Copy files locally before processing if on network storage
   - Network latency affects ExifTool operations

---

## Version Compatibility

### Python Version
- **Minimum:** Python 3.7
- **Recommended:** Python 3.9+

### Dependency Versions
- `Pillow` >= 9.0.0
- `piexif` >= 1.1.3
- `python-dateutil` >= 2.8.2
- `tkinterdnd2` >= 0.3.0

### ExifTool Version
- **Minimum:** 11.0
- **Recommended:** 12.0+

---

## Thread Safety

All processing operations are thread-safe:

- `ProcessingStats` uses locks for all mutations
- File operations are atomic where possible
- Logging queue prevents race conditions in GUI updates
- Thread pool executor manages concurrent file processing

---

## Future API Extensions

Planned additions to the API:

1. **Batch Metadata Export:**
   - Export processed metadata to CSV/JSON
   - Generate processing reports

2. **Custom Metadata Handlers:**
   - Plugin system for additional file formats
   - User-defined metadata transformations

3. **Cloud Integration:**
   - Direct Google Photos API integration
   - Automatic metadata synchronization

4. **Advanced GPS Features:**
   - Reverse geocoding
   - Location privacy filtering
   - GPS track generation

---

## Contributing

When extending this API:

1. Maintain type hints for all functions
2. Follow existing error handling patterns
3. Add comprehensive docstrings
4. Update this documentation
5. Write unit tests for new functionality

For more information, see [CONTRIBUTING.md](CONTRIBUTING.md).
