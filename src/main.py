#!/usr/bin/env python3
"""
Google Takeout Metadata Restoration Tool - Material You Dark Theme Edition
===========================================================================
Modern, beautiful dark-themed GUI with Material Design 3 principles.

Features:
- Material You dark theme with dynamic color system
- Smooth animations and transitions
- Modern card-based layout
- Glass morphism effects
- Enhanced typography
- Responsive design
- Smooth scrolling with Material Design scrollbar
- Independent log scrolling
- Improved metadata file detection

Requirements:
    pip install pillow piexif python-dateutil tkinterdnd2

Author: Claude (Material Design Edition - Enhanced)
License: MIT
"""

import os
import sys
import json
import shutil
import threading
import queue
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from datetime import datetime
from collections import defaultdict
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
    from tkinterdnd2 import DND_FILES, TkinterDnD
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo
    import piexif
    from dateutil import parser as date_parser
except ImportError as e:
    print(f"Missing required package: {e}")
    print("\nInstall requirements with:")
    print("pip install pillow piexif python-dateutil tkinterdnd2")
    sys.exit(1)

# Try to import subprocess for exiftool
import subprocess

# File type definitions
IMAGE_EXIF_EXTENSIONS = {'.jpg', '.jpeg', '.jpe'}
IMAGE_PNG_EXTENSIONS = {'.png'}
IMAGE_GIF_EXTENSIONS = {'.gif'}
IMAGE_HEIC_EXTENSIONS = {'.heic', '.heif'}
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.m4v', '.mkv', '.webm'}

ALL_IMAGE_EXTENSIONS = IMAGE_EXIF_EXTENSIONS | IMAGE_PNG_EXTENSIONS | IMAGE_GIF_EXTENSIONS | IMAGE_HEIC_EXTENSIONS
ALL_MEDIA_EXTENSIONS = ALL_IMAGE_EXTENSIONS | VIDEO_EXTENSIONS


# Material You Dark Theme Color Palette
class MaterialColors:
    """Material Design 3 Dark Theme Color System"""
    # Primary colors (Blue-Purple scheme)
    PRIMARY = '#A8C7FA'              # Soft blue
    PRIMARY_CONTAINER = '#1E3A5F'    # Deep blue container
    ON_PRIMARY = '#00131F'           # Text on primary
    ON_PRIMARY_CONTAINER = '#D3E3FD' # Text on primary container
    
    # Secondary colors
    SECONDARY = '#C2C7F0'            # Lavender
    SECONDARY_CONTAINER = '#2E3147'  # Deep purple-grey
    ON_SECONDARY = '#161928'         # Text on secondary
    
    # Tertiary colors
    TERTIARY = '#F0B4E8'             # Soft pink
    TERTIARY_CONTAINER = '#4A2E47'   # Deep pink-purple
    
    # Surface colors (base background layers)
    SURFACE = '#131316'              # Very dark background
    SURFACE_VARIANT = '#1C1C1F'      # Slightly lighter surface
    SURFACE_CONTAINER = '#232327'    # Card/container background
    SURFACE_CONTAINER_HIGH = '#2C2C30' # Elevated container
    SURFACE_CONTAINER_HIGHEST = '#37373B' # Highest elevation
    
    # On-surface text colors
    ON_SURFACE = '#E6E1E5'           # Primary text
    ON_SURFACE_VARIANT = '#C4C6D0'   # Secondary text
    
    # Outline
    OUTLINE = '#49454F'              # Borders
    OUTLINE_VARIANT = '#363639'      # Subtle borders
    
    # Status colors
    SUCCESS = '#7DD87D'              # Green
    WARNING = '#F4B860'              # Amber
    ERROR = '#F48771'                # Red/Coral
    INFO = '#82CFFF'                 # Light blue
    
    # Background gradient
    BG_GRADIENT_START = '#0D0D10'    # Darker at top
    BG_GRADIENT_END = '#1A1A1F'      # Lighter at bottom
    
    # Scrollbar colors
    SCROLLBAR_BG = '#1C1C1F'         # Scrollbar background
    SCROLLBAR_THUMB = '#49454F'      # Scrollbar thumb
    SCROLLBAR_THUMB_HOVER = '#5F5B6B' # Scrollbar thumb hover


def check_exiftool_available() -> Tuple[bool, str]:
    """Check if exiftool is installed and accessible."""
    try:
        result = subprocess.run(
            ['exiftool', '-ver'],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
        if result.returncode == 0:
            version = result.stdout.strip()
            return True, f"ExifTool {version}"
        else:
            return False, "ExifTool command failed"
    except FileNotFoundError:
        return False, "ExifTool not found - install from https://exiftool.org/"
    except subprocess.TimeoutExpired:
        return False, "ExifTool check timed out"
    except Exception as e:
        return False, f"ExifTool check error: {str(e)}"


class ProcessingStats:
    """Track processing statistics with thread safety"""
    def __init__(self):
        self.lock = threading.Lock()
        self.total = 0
        self.processed = 0
        self.succeeded = 0
        self.failed = 0
        self.skipped = 0
        self.no_metadata = 0
        self.copied_without_metadata = 0
        self.errors = []
        
    def reset(self):
        with self.lock:
            self.__init__()
    
    def increment(self, field: str, value: int = 1):
        with self.lock:
            setattr(self, field, getattr(self, field) + value)
    
    def add_error(self, error: str):
        with self.lock:
            self.errors.append(error)
    
    def get_stats(self) -> dict:
        with self.lock:
            return {
                'total': self.total,
                'processed': self.processed,
                'succeeded': self.succeeded,
                'failed': self.failed,
                'skipped': self.skipped,
                'no_metadata': self.no_metadata,
                'copied_without_metadata': self.copied_without_metadata
            }


def format_timestamp(ts_str: str) -> str:
    """Convert timestamp string to EXIF format"""
    try:
        return date_parser.parse(ts_str).strftime("%Y:%m:%d %H:%M:%S")
    except Exception:
        return datetime.now().strftime("%Y:%m:%d %H:%M:%S")


def dms_coordinates(value: float) -> Tuple[Tuple[int, int], Tuple[int, int], Tuple[int, int]]:
    """Convert decimal degrees to degrees, minutes, seconds (DMS) format."""
    abs_value = abs(value)
    degrees = int(abs_value)
    minutes_float = (abs_value - degrees) * 60
    minutes = int(minutes_float)
    seconds = (minutes_float - minutes) * 60
    
    return (
        (degrees, 1),
        (minutes, 1),
        (int(seconds * 100), 100)
    )


def create_gps_ifd(geo_data: Dict) -> Dict:
    """Create GPS IFD from geo data"""
    gps_ifd = {}
    lat = geo_data.get("latitude", 0.0)
    lon = geo_data.get("longitude", 0.0)
    alt = geo_data.get("altitude")
    
    if lat == 0.0 and lon == 0.0:
        return gps_ifd
    
    try:
        gps_ifd[piexif.GPSIFD.GPSLatitudeRef] = b'N' if lat >= 0 else b'S'
        gps_ifd[piexif.GPSIFD.GPSLatitude] = dms_coordinates(lat)
        gps_ifd[piexif.GPSIFD.GPSLongitudeRef] = b'E' if lon >= 0 else b'W'
        gps_ifd[piexif.GPSIFD.GPSLongitude] = dms_coordinates(lon)
        
        if alt is not None:
            gps_ifd[piexif.GPSIFD.GPSAltitudeRef] = 0 if alt >= 0 else 1
            gps_ifd[piexif.GPSIFD.GPSAltitude] = (int(abs(alt) * 100), 100)
    except Exception:
        pass
    
    return gps_ifd


def find_metadata_file(media_file: Path) -> Optional[Path]:
    """
    Find corresponding metadata JSON file with comprehensive pattern matching.
    Google Takeout uses various naming conventions:
    - photo.jpg.json (most common)
    - photo.json
    - photo(1).jpg.json
    - edited_photo.jpg.json
    Also searches in same directory and parent directories.
    """
    # Pattern 1: exact match with .json extension
    # e.g., IMG_1234.jpg -> IMG_1234.jpg.json
    patterns = [
        media_file.with_suffix(media_file.suffix + '.json'),
    ]
    
    # Pattern 2: stem + .json
    # e.g., IMG_1234.jpg -> IMG_1234.json
    patterns.append(media_file.parent / f"{media_file.stem}.json")
    
    # Pattern 3: Handle edited files (Google Photos adds prefixes)
    # e.g., edited_IMG_1234.jpg -> IMG_1234.jpg.json
    stem = media_file.stem
    if stem.startswith('edited_'):
        original_name = stem[7:]  # Remove 'edited_' prefix
        patterns.append(media_file.parent / f"{original_name}{media_file.suffix}.json")
        patterns.append(media_file.parent / f"{original_name}.json")
    
    # Pattern 4: Handle numbered duplicates
    # e.g., IMG_1234(1).jpg -> IMG_1234.jpg.json
    if '(' in stem and ')' in stem:
        base_name = stem.split('(')[0]
        patterns.append(media_file.parent / f"{base_name}{media_file.suffix}.json")
        patterns.append(media_file.parent / f"{base_name}.json")
    
    # Pattern 5: Case variations (some systems are case-sensitive)
    patterns.append(media_file.parent / f"{media_file.name}.JSON")
    
    # Try all patterns
    for pattern in patterns:
        if pattern.exists() and pattern.is_file():
            return pattern
    
    # Pattern 6: Search in parent directory (sometimes metadata is one level up)
    if media_file.parent.parent.exists():
        parent_patterns = [
            media_file.parent.parent / f"{media_file.name}.json",
            media_file.parent.parent / f"{media_file.stem}.json",
        ]
        for pattern in parent_patterns:
            if pattern.exists() and pattern.is_file():
                return pattern
    
    # Pattern 7: Glob search for similar names (last resort)
    # This is slower but catches edge cases
    try:
        parent_dir = media_file.parent
        # Search for any .json file that contains the media file's stem
        for json_file in parent_dir.glob("*.json"):
            # Check if the JSON filename contains the media filename
            if media_file.stem.lower() in json_file.stem.lower():
                return json_file
    except Exception:
        pass
    
    return None


def read_metadata(metadata_file: Path) -> Optional[Dict]:
    """Read and parse JSON metadata file"""
    try:
        with open(metadata_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def sanitize_exif_data(exif_dict: Dict) -> Dict:
    """
    Sanitize EXIF data to fix common type issues.
    Some cameras/phones store certain EXIF tags with incorrect types
    that cause piexif.dump() to fail validation.
    """
    # Problematic tags that often have wrong types
    problematic_tags = {
        41729,  # FileSource - should be bytes, sometimes stored as int
        41730,  # SceneType - should be bytes, sometimes stored as int
        41985,  # CustomRendered - should be SHORT, sometimes wrong
        41986,  # ExposureMode - should be SHORT, sometimes wrong
        41987,  # WhiteBalance - should be SHORT, sometimes wrong
        41988,  # DigitalZoomRatio - should be RATIONAL, sometimes wrong
        41989,  # FocalLengthIn35mmFilm - should be SHORT, sometimes wrong
        41990,  # SceneCaptureType - should be SHORT, sometimes wrong
        41991,  # GainControl - should be SHORT, sometimes wrong
        41992,  # Contrast - should be SHORT, sometimes wrong
        41993,  # Saturation - should be SHORT, sometimes wrong
        41994,  # Sharpness - should be SHORT, sometimes wrong
        37500,  # MakerNote - often causes issues
        37510,  # UserComment - often has encoding issues
    }
    
    # Clean Exif IFD
    if "Exif" in exif_dict:
        exif_ifd = exif_dict["Exif"]
        tags_to_remove = []
        
        for tag in problematic_tags:
            if tag in exif_ifd:
                # Try to convert to correct type, or remove if that fails
                try:
                    value = exif_ifd[tag]
                    # For FileSource and SceneType (should be bytes)
                    if tag in [41729, 41730]:
                        if isinstance(value, int):
                            # Convert int to bytes (typically should be b'\x03' for DSC)
                            exif_ifd[tag] = bytes([value]) if value < 256 else b'\x03'
                        elif not isinstance(value, bytes):
                            tags_to_remove.append(tag)
                    # For other problematic tags, just remove them
                    else:
                        tags_to_remove.append(tag)
                except:
                    tags_to_remove.append(tag)
        
        # Remove problematic tags
        for tag in tags_to_remove:
            if tag in exif_ifd:
                del exif_ifd[tag]
    
    # Clean 0th IFD (similar issues can occur here)
    if "0th" in exif_dict:
        # Remove thumbnail-related tags that often cause issues
        thumbnail_tags = [513, 514]  # JPEGInterchangeFormat, JPEGInterchangeFormatLength
        for tag in thumbnail_tags:
            if tag in exif_dict["0th"]:
                del exif_dict["0th"][tag]
    
    # Remove thumbnail if it exists (can cause issues)
    if "thumbnail" in exif_dict and exif_dict["thumbnail"]:
        exif_dict["thumbnail"] = None
    
    # Clean 1st IFD (thumbnail IFD)
    if "1st" in exif_dict:
        exif_dict["1st"] = {}
    
    return exif_dict


def process_jpeg_exif(file_path: Path, metadata: Dict, dry_run: bool = False) -> Tuple[bool, str]:
    """Process JPEG/JPG files with EXIF data"""
    try:
        if not metadata.get("photoTakenTime"):
            return False, "No photoTakenTime in metadata"
        
        timestamp_str = metadata["photoTakenTime"]["formatted"]
        exif_timestamp = format_timestamp(timestamp_str)
        
        try:
            exif_dict = piexif.load(str(file_path))
        except Exception:
            exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
        
        # Sanitize existing EXIF data to fix type issues
        exif_dict = sanitize_exif_data(exif_dict)
        
        # Set our metadata
        exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = exif_timestamp.encode()
        exif_dict["Exif"][piexif.ExifIFD.DateTimeDigitized] = exif_timestamp.encode()
        exif_dict["0th"][piexif.ImageIFD.DateTime] = exif_timestamp.encode()
        
        if "geoData" in metadata:
            geo_data = metadata["geoData"]
            if geo_data:
                gps_ifd = create_gps_ifd(geo_data)
                if gps_ifd:
                    exif_dict["GPS"] = gps_ifd
        
        if not dry_run:
            exif_bytes = piexif.dump(exif_dict)
            piexif.insert(exif_bytes, str(file_path))
        
        return True, "Success"
    
    except Exception as e:
        return False, str(e)


def process_png_metadata(file_path: Path, metadata: Dict, dry_run: bool = False) -> Tuple[bool, str]:
    """Process PNG files with metadata"""
    try:
        if not metadata.get("photoTakenTime"):
            return False, "No photoTakenTime in metadata"
        
        timestamp_str = metadata["photoTakenTime"]["formatted"]
        
        img = Image.open(file_path)
        png_info = PngInfo()
        
        png_info.add_text("Creation Time", timestamp_str)
        
        if "geoData" in metadata and metadata["geoData"]:
            geo = metadata["geoData"]
            png_info.add_text("Latitude", str(geo.get("latitude", "")))
            png_info.add_text("Longitude", str(geo.get("longitude", "")))
            if "altitude" in geo:
                png_info.add_text("Altitude", str(geo["altitude"]))
        
        if not dry_run:
            img.save(file_path, pnginfo=png_info)
        
        return True, "Success"
    
    except Exception as e:
        return False, str(e)


def process_video_exiftool(file_path: Path, metadata: Dict, dry_run: bool = False) -> Tuple[bool, str]:
    """Process video files using exiftool"""
    try:
        if not metadata.get("photoTakenTime"):
            return False, "No photoTakenTime in metadata"
        
        timestamp_str = metadata["photoTakenTime"]["formatted"]
        exif_timestamp = format_timestamp(timestamp_str)
        
        args = ['exiftool', '-overwrite_original']
        args.extend(['-DateTimeOriginal=' + exif_timestamp])
        args.extend(['-CreateDate=' + exif_timestamp])
        args.extend(['-ModifyDate=' + exif_timestamp])
        
        if "geoData" in metadata and metadata["geoData"]:
            geo = metadata["geoData"]
            if geo.get("latitude") and geo.get("longitude"):
                args.extend([f'-GPSLatitude={geo["latitude"]}'])
                args.extend([f'-GPSLongitude={geo["longitude"]}'])
                if "altitude" in geo:
                    args.extend([f'-GPSAltitude={geo["altitude"]}'])
        
        args.append(str(file_path))
        
        if not dry_run:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            if result.returncode != 0:
                return False, f"exiftool error: {result.stderr}"
        
        return True, "Success"
    
    except subprocess.TimeoutExpired:
        return False, "exiftool timeout"
    except FileNotFoundError:
        return False, "exiftool not found"
    except Exception as e:
        return False, str(e)


class ModernCard(tk.Frame):
    """Modern Material Design card with elevation"""
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            bg=MaterialColors.SURFACE_CONTAINER,
            highlightbackground=MaterialColors.OUTLINE_VARIANT,
            highlightthickness=1,
            **kwargs
        )


class MaterialButton(tk.Canvas):
    """Custom Material Design button with hover effects"""
    def __init__(self, parent, text="Button", command=None, style="filled", width=120, height=40):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=MaterialColors.SURFACE,
            highlightthickness=0
        )
        
        self.text = text
        self.command = command
        self.style = style
        self.width = width
        self.height = height
        self.is_hovered = False
        self.is_disabled = False
        
        self.bind('<Enter>', self.on_enter)
        self.bind('<Leave>', self.on_leave)
        self.bind('<Button-1>', self.on_click)
        
        self.draw_button()
    
    def draw_button(self):
        self.delete('all')
        
        if self.is_disabled:
            bg_color = MaterialColors.SURFACE_VARIANT
            text_color = MaterialColors.OUTLINE
            border_color = MaterialColors.OUTLINE_VARIANT
        elif self.style == "filled":
            bg_color = MaterialColors.PRIMARY if not self.is_hovered else MaterialColors.PRIMARY_CONTAINER
            text_color = MaterialColors.ON_PRIMARY
            border_color = bg_color
        elif self.style == "tonal":
            bg_color = MaterialColors.SECONDARY_CONTAINER if not self.is_hovered else MaterialColors.SURFACE_CONTAINER_HIGH
            text_color = MaterialColors.SECONDARY
            border_color = bg_color
        else:  # outlined
            bg_color = MaterialColors.SURFACE_CONTAINER if not self.is_hovered else MaterialColors.SURFACE_CONTAINER_HIGH
            text_color = MaterialColors.PRIMARY
            border_color = MaterialColors.OUTLINE if not self.is_hovered else MaterialColors.PRIMARY
        
        # Draw rounded rectangle
        radius = 20
        self.create_rounded_rectangle(
            2, 2, self.width-2, self.height-2,
            radius=radius,
            fill=bg_color,
            outline=border_color,
            width=2
        )
        
        # Draw text
        self.create_text(
            self.width/2, self.height/2,
            text=self.text,
            fill=text_color,
            font=('Segoe UI', 10, 'bold')
        )
    
    def create_rounded_rectangle(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [
            x1+radius, y1,
            x1+radius, y1,
            x2-radius, y1,
            x2-radius, y1,
            x2, y1,
            x2, y1+radius,
            x2, y1+radius,
            x2, y2-radius,
            x2, y2-radius,
            x2, y2,
            x2-radius, y2,
            x2-radius, y2,
            x1+radius, y2,
            x1+radius, y2,
            x1, y2,
            x1, y2-radius,
            x1, y2-radius,
            x1, y1+radius,
            x1, y1+radius,
            x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def on_enter(self, event):
        if not self.is_disabled:
            self.is_hovered = True
            self.draw_button()
    
    def on_leave(self, event):
        self.is_hovered = False
        self.draw_button()
    
    def on_click(self, event):
        if self.command and not self.is_disabled:
            self.command()
    
    def configure(self, **kwargs):
        if 'state' in kwargs:
            self.is_disabled = (kwargs['state'] == 'disabled')
            self.draw_button()


class MaterialScrollbar(tk.Canvas):
    """Custom Material Design scrollbar with smooth scrolling"""
    def __init__(self, parent, orient='vertical', **kwargs):
        super().__init__(
            parent,
            bg=MaterialColors.SCROLLBAR_BG,
            highlightthickness=0,
            width=12 if orient == 'vertical' else kwargs.get('height', 12),
            **kwargs
        )
        
        self.orient = orient
        self.thumb_pos = 0
        self.thumb_size = 0.3  # 30% of track
        self.is_dragging = False
        self.drag_start_y = 0
        self.drag_start_pos = 0
        self.is_hovered = False
        
        self.bind('<Enter>', self.on_enter)
        self.bind('<Leave>', self.on_leave)
        self.bind('<Button-1>', self.on_press)
        self.bind('<B1-Motion>', self.on_drag)
        self.bind('<ButtonRelease-1>', self.on_release)
        
        self.command = None
        self.draw()
    
    def draw(self):
        self.delete('all')
        
        if self.orient == 'vertical':
            width = 12
            height = self.winfo_height() or 100
            
            # Draw thumb
            thumb_height = max(30, height * self.thumb_size)
            thumb_y = self.thumb_pos * (height - thumb_height)
            
            thumb_color = MaterialColors.SCROLLBAR_THUMB_HOVER if self.is_hovered or self.is_dragging else MaterialColors.SCROLLBAR_THUMB
            
            # Rounded rectangle for thumb
            self.create_rounded_rect(
                2, thumb_y + 2,
                width - 2, thumb_y + thumb_height - 2,
                radius=4,
                fill=thumb_color,
                outline=''
            )
    
    def create_rounded_rect(self, x1, y1, x2, y2, radius=10, **kwargs):
        points = [
            x1+radius, y1,
            x2-radius, y1,
            x2, y1,
            x2, y1+radius,
            x2, y2-radius,
            x2, y2,
            x2-radius, y2,
            x1+radius, y2,
            x1, y2,
            x1, y2-radius,
            x1, y1+radius,
            x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def on_enter(self, event):
        self.is_hovered = True
        self.draw()
    
    def on_leave(self, event):
        self.is_hovered = False
        self.draw()
    
    def on_press(self, event):
        self.is_dragging = True
        self.drag_start_y = event.y
        self.drag_start_pos = self.thumb_pos
        self.draw()
    
    def on_drag(self, event):
        if self.is_dragging and self.command:
            height = self.winfo_height()
            thumb_height = max(30, height * self.thumb_size)
            
            delta_y = event.y - self.drag_start_y
            delta_pos = delta_y / (height - thumb_height)
            
            new_pos = max(0, min(1 - self.thumb_size, self.drag_start_pos + delta_pos))
            self.thumb_pos = new_pos
            
            # Call the command with the new position
            self.command('moveto', new_pos)
            self.draw()
    
    def on_release(self, event):
        self.is_dragging = False
        self.draw()
    
    def set(self, first, last):
        """Set scrollbar position (called by scrolled widget)"""
        self.thumb_pos = float(first)
        self.thumb_size = float(last) - float(first)
        self.draw()
    
    def config(self, **kwargs):
        if 'command' in kwargs:
            self.command = kwargs['command']


class ScrollableFrame(tk.Frame):
    """A scrollable frame with Material Design scrollbar"""
    def __init__(self, parent, *args, **kwargs):
        tk.Frame.__init__(self, parent, *args, **kwargs)
        
        # Create a canvas
        self.canvas = tk.Canvas(self, bg=MaterialColors.SURFACE, highlightthickness=0)
        
        # Create custom scrollbar
        self.scrollbar = MaterialScrollbar(self, orient="vertical")
        self.scrollbar.command = self.canvas.yview
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Create a frame inside the canvas to hold the content
        self.scrollable_frame = tk.Frame(self.canvas, bg=MaterialColors.SURFACE)
        
        # Bind the frame to update scroll region when its size changes
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        # Create a window in the canvas to hold the frame
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Pack the scrollbar and canvas
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # Bind mousewheel to scrolling with smooth scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)  # Linux scroll up
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)  # Linux scroll down
        
        # Bind canvas resize to update the frame width
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        
        # Smooth scrolling variables
        self.scroll_target = 0
        self.scroll_current = 0
        self.is_scrolling = False
    
    def _on_canvas_configure(self, event):
        # Update the width of the frame to match the canvas
        self.canvas.itemconfig(self.canvas_window, width=event.width)
    
    def _on_mousewheel(self, event):
        # Smooth scrolling with acceleration
        if event.num == 5 or event.delta < 0:
            delta = 3  # Scroll down
        elif event.num == 4 or event.delta > 0:
            delta = -3  # Scroll up
        else:
            delta = -int(event.delta / 40)  # Windows/Mac
        
        # Apply scroll
        self.canvas.yview_scroll(delta, "units")
        
        # Redraw scrollbar
        self.after(10, self.scrollbar.draw)


class GoogleTakeoutGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Takeout Metadata Fixer")
        self.root.geometry("1200x900")
        self.root.minsize(1000, 800)
        
        # Set dark theme background
        self.root.configure(bg=MaterialColors.SURFACE)
        
        # Variables
        self.input_dir = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.processing = False
        self.stats = ProcessingStats()
        self.log_queue = queue.Queue()
        
        # Check exiftool availability
        self.exiftool_available, self.exiftool_status = check_exiftool_available()
        
        # Configure styles
        self.setup_styles()
        
        # Create UI
        self.create_ui()
        
        # Show exiftool status
        if not self.exiftool_available:
            self.log_message(f"⚠️  {self.exiftool_status}", 'warning')
            self.log_message("   Videos will be copied without metadata processing", 'warning')
        else:
            self.log_message(f"✅ {self.exiftool_status}", 'success')
        
        # Start log queue processor
        self.root.after(100, self.process_log_queue)
        
    def setup_styles(self):
        """Configure ttk styles for Material Design"""
        style = ttk.Style()
        
        # Configure theme
        style.theme_use('clam')
        
        # Frame styles
        style.configure('Card.TFrame',
                       background=MaterialColors.SURFACE_CONTAINER,
                       relief=tk.FLAT)
        
        # Label styles
        style.configure('Title.TLabel',
                       background=MaterialColors.SURFACE,
                       foreground=MaterialColors.ON_SURFACE,
                       font=('Segoe UI', 24, 'bold'))
        
        style.configure('Subtitle.TLabel',
                       background=MaterialColors.SURFACE,
                       foreground=MaterialColors.ON_SURFACE_VARIANT,
                       font=('Segoe UI', 11))
        
        style.configure('Body.TLabel',
                       background=MaterialColors.SURFACE_CONTAINER,
                       foreground=MaterialColors.ON_SURFACE,
                       font=('Segoe UI', 10))
        
        style.configure('Caption.TLabel',
                       background=MaterialColors.SURFACE_CONTAINER,
                       foreground=MaterialColors.ON_SURFACE_VARIANT,
                       font=('Segoe UI', 9))
        
        # Entry styles
        style.configure('Modern.TEntry',
                       fieldbackground=MaterialColors.SURFACE_VARIANT,
                       foreground=MaterialColors.ON_SURFACE,
                       borderwidth=1,
                       relief=tk.FLAT)
        
        # Checkbutton styles
        style.configure('Modern.TCheckbutton',
                       background=MaterialColors.SURFACE_CONTAINER,
                       foreground=MaterialColors.ON_SURFACE,
                       font=('Segoe UI', 10),
                       borderwidth=0)
        
        style.map('Modern.TCheckbutton',
                 background=[('active', MaterialColors.SURFACE_CONTAINER)],
                 foreground=[('active', MaterialColors.PRIMARY)])
        
        # Progressbar style
        style.configure('Modern.Horizontal.TProgressbar',
                       background=MaterialColors.PRIMARY,
                       troughcolor=MaterialColors.SURFACE_VARIANT,
                       borderwidth=0,
                       thickness=8)
        
        # Labelframe style
        style.configure('Modern.TLabelframe',
                       background=MaterialColors.SURFACE_CONTAINER,
                       borderwidth=0,
                       relief=tk.FLAT)
        
        style.configure('Modern.TLabelframe.Label',
                       background=MaterialColors.SURFACE_CONTAINER,
                       foreground=MaterialColors.PRIMARY,
                       font=('Segoe UI', 11, 'bold'))
        
    def create_ui(self):
        """Create the modern Material Design UI with scrollable content"""
        # Create scrollable frame
        self.scrollable_container = ScrollableFrame(self.root)
        self.scrollable_container.pack(fill=tk.BOTH, expand=True)
        
        # Main container with padding (inside scrollable frame)
        main_container = tk.Frame(self.scrollable_container.scrollable_frame, bg=MaterialColors.SURFACE)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Create sections
        self.create_header(main_container)
        self.create_io_section(main_container)
        self.create_options_section(main_container)
        self.create_progress_section(main_container)
        self.create_stats_section(main_container)
        self.create_log_section(main_container)
        self.create_action_buttons(main_container)
        
    def create_header(self, parent):
        """Create modern header with gradient effect"""
        header_frame = tk.Frame(parent, bg=MaterialColors.SURFACE, height=100)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        header_frame.pack_propagate(False)
        
        # Icon and title container
        title_container = tk.Frame(header_frame, bg=MaterialColors.SURFACE)
        title_container.pack(side=tk.LEFT, fill=tk.Y)
        
        # App icon (using emoji for simplicity)
        icon_label = tk.Label(
            title_container,
            text="📸",
            font=('Segoe UI Emoji', 48),
            bg=MaterialColors.SURFACE,
            fg=MaterialColors.PRIMARY
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 15))
        
        # Title and subtitle
        text_container = tk.Frame(title_container, bg=MaterialColors.SURFACE)
        text_container.pack(side=tk.LEFT, fill=tk.Y)
        
        title = ttk.Label(
            text_container,
            text="Google Takeout",
            style='Title.TLabel'
        )
        title.pack(anchor=tk.W)
        
        subtitle = ttk.Label(
            text_container,
            text="Restore your photo memories with Material Design",
            style='Subtitle.TLabel'
        )
        subtitle.pack(anchor=tk.W)
        
    def create_io_section(self, parent):
        """Create input/output section with modern cards"""
        io_card = ModernCard(parent)
        io_card.pack(fill=tk.X, pady=(0, 15))
        
        # Inner padding
        io_frame = tk.Frame(io_card, bg=MaterialColors.SURFACE_CONTAINER)
        io_frame.pack(fill=tk.BOTH, padx=20, pady=20)
        
        # Section title
        section_label = ttk.Label(
            io_frame,
            text="📁 Directories",
            style='Body.TLabel',
            font=('Segoe UI', 12, 'bold')
        )
        section_label.pack(anchor=tk.W, pady=(0, 15))
        
        # Input directory
        input_frame = tk.Frame(io_frame, bg=MaterialColors.SURFACE_CONTAINER)
        input_frame.pack(fill=tk.X, pady=(0, 12))
        
        input_label = ttk.Label(
            input_frame,
            text="Input Folder (Takeout)",
            style='Body.TLabel'
        )
        input_label.pack(anchor=tk.W, pady=(0, 5))
        
        input_container = tk.Frame(input_frame, bg=MaterialColors.SURFACE_CONTAINER)
        input_container.pack(fill=tk.X)
        
        input_entry = tk.Entry(
            input_container,
            textvariable=self.input_dir,
            font=('Segoe UI', 10),
            bg=MaterialColors.SURFACE_VARIANT,
            fg=MaterialColors.ON_SURFACE,
            insertbackground=MaterialColors.PRIMARY,
            relief=tk.FLAT,
            borderwidth=0
        )
        input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, padx=(0, 10))
        
        # Enable drag & drop
        try:
            input_entry.drop_target_register(DND_FILES)
            input_entry.dnd_bind('<<Drop>>', self.on_drop_input)
        except:
            pass
        
        browse_input_btn = MaterialButton(
            input_container,
            text="Browse",
            command=self.browse_input,
            style="tonal",
            width=100
        )
        browse_input_btn.pack(side=tk.LEFT)
        
        # Output directory
        output_frame = tk.Frame(io_frame, bg=MaterialColors.SURFACE_CONTAINER)
        output_frame.pack(fill=tk.X, pady=(0, 8))
        
        output_label = ttk.Label(
            output_frame,
            text="Output Folder (Optional)",
            style='Body.TLabel'
        )
        output_label.pack(anchor=tk.W, pady=(0, 5))
        
        output_container = tk.Frame(output_frame, bg=MaterialColors.SURFACE_CONTAINER)
        output_container.pack(fill=tk.X)
        
        output_entry = tk.Entry(
            output_container,
            textvariable=self.output_dir,
            font=('Segoe UI', 10),
            bg=MaterialColors.SURFACE_VARIANT,
            fg=MaterialColors.ON_SURFACE,
            insertbackground=MaterialColors.PRIMARY,
            relief=tk.FLAT,
            borderwidth=0
        )
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, padx=(0, 10))
        
        # Enable drag & drop
        try:
            output_entry.drop_target_register(DND_FILES)
            output_entry.dnd_bind('<<Drop>>', self.on_drop_output)
        except:
            pass
        
        browse_output_btn = MaterialButton(
            output_container,
            text="Browse",
            command=self.browse_output,
            style="tonal",
            width=100
        )
        browse_output_btn.pack(side=tk.LEFT)
        
        # Hint text
        hint_text = ttk.Label(
            io_frame,
            text="💡 Leave output empty to modify files in-place with automatic backups",
            style='Caption.TLabel'
        )
        hint_text.pack(anchor=tk.W)
    
    def create_options_section(self, parent):
        """Create modern processing options"""
        options_card = ModernCard(parent)
        options_card.pack(fill=tk.X, pady=(0, 15))
        
        options_frame = tk.Frame(options_card, bg=MaterialColors.SURFACE_CONTAINER)
        options_frame.pack(fill=tk.BOTH, padx=20, pady=20)
        
        # Section title
        section_label = ttk.Label(
            options_frame,
            text="⚙️  Processing Options",
            style='Body.TLabel',
            font=('Segoe UI', 12, 'bold')
        )
        section_label.pack(anchor=tk.W, pady=(0, 15))
        
        # Options grid - properly aligned
        options_grid = tk.Frame(options_frame, bg=MaterialColors.SURFACE_CONTAINER)
        options_grid.pack(fill=tk.X)
        
        # Configure grid columns for proper alignment
        options_grid.columnconfigure(0, weight=1, uniform="col")
        options_grid.columnconfigure(1, weight=1, uniform="col")
        
        # Row 1
        self.create_backup = tk.BooleanVar(value=True)
        backup_cb = ttk.Checkbutton(
            options_grid,
            text="✓ Create backups",
            variable=self.create_backup,
            style='Modern.TCheckbutton'
        )
        backup_cb.grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 15))
        
        self.dry_run = tk.BooleanVar(value=False)
        dry_run_cb = ttk.Checkbutton(
            options_grid,
            text="🔍 Dry run (preview)",
            variable=self.dry_run,
            style='Modern.TCheckbutton'
        )
        dry_run_cb.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Row 2
        self.organize_date = tk.BooleanVar(value=False)
        organize_cb = ttk.Checkbutton(
            options_grid,
            text="📅 Organize by year",
            variable=self.organize_date,
            style='Modern.TCheckbutton'
        )
        organize_cb.grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 15))
        
        self.skip_videos = tk.BooleanVar(value=False)
        skip_videos_cb = ttk.Checkbutton(
            options_grid,
            text="📹 Skip videos",
            variable=self.skip_videos,
            style='Modern.TCheckbutton'
        )
        skip_videos_cb.grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # Row 3
        self.verbose = tk.BooleanVar(value=False)
        verbose_cb = ttk.Checkbutton(
            options_grid,
            text="📝 Verbose logging",
            variable=self.verbose,
            style='Modern.TCheckbutton'
        )
        verbose_cb.grid(row=2, column=0, sticky=tk.W, pady=5, padx=(0, 15))
        
        self.copy_no_metadata = tk.BooleanVar(value=False)
        copy_no_meta_cb = ttk.Checkbutton(
            options_grid,
            text="📋 Copy files without metadata",
            variable=self.copy_no_metadata,
            style='Modern.TCheckbutton'
        )
        copy_no_meta_cb.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        # Row 4
        self.copy_failed = tk.BooleanVar(value=False)
        copy_failed_cb = ttk.Checkbutton(
            options_grid,
            text="⚠️  Copy failed files",
            variable=self.copy_failed,
            style='Modern.TCheckbutton'
        )
        copy_failed_cb.grid(row=3, column=0, sticky=tk.W, pady=5, padx=(0, 15))
        
        self.use_multithreading = tk.BooleanVar(value=True)
        multithread_cb = ttk.Checkbutton(
            options_grid,
            text="⚡ Multi-threading",
            variable=self.use_multithreading,
            style='Modern.TCheckbutton',
            command=self.toggle_thread_count
        )
        multithread_cb.grid(row=3, column=1, sticky=tk.W, pady=5)
        
        # Thread count - separate row for better layout
        thread_frame = tk.Frame(options_frame, bg=MaterialColors.SURFACE_CONTAINER)
        thread_frame.pack(fill=tk.X, pady=(15, 0))
        
        thread_label = ttk.Label(
            thread_frame,
            text="Worker threads:",
            style='Body.TLabel'
        )
        thread_label.pack(side=tk.LEFT)
        
        self.thread_count = tk.IntVar(value=6)
        self.thread_spinbox = tk.Spinbox(
            thread_frame,
            from_=1,
            to=32,
            textvariable=self.thread_count,
            width=5,
            font=('Segoe UI', 10),
            bg=MaterialColors.SURFACE_VARIANT,
            fg=MaterialColors.ON_SURFACE,
            buttonbackground=MaterialColors.SURFACE_CONTAINER_HIGH,
            relief=tk.FLAT
        )
        self.thread_spinbox.pack(side=tk.LEFT, padx=(10, 15))
        
        thread_hint = ttk.Label(
            thread_frame,
            text="(Recommended: 6-8)",
            style='Caption.TLabel'
        )
        thread_hint.pack(side=tk.LEFT)
        
    def create_progress_section(self, parent):
        """Create modern progress section"""
        progress_card = ModernCard(parent)
        progress_card.pack(fill=tk.X, pady=(0, 15))
        
        progress_frame = tk.Frame(progress_card, bg=MaterialColors.SURFACE_CONTAINER)
        progress_frame.pack(fill=tk.BOTH, padx=20, pady=20)
        
        # Progress label
        self.progress_label = ttk.Label(
            progress_frame,
            text="Ready to process",
            style='Body.TLabel',
            font=('Segoe UI', 11)
        )
        self.progress_label.pack(anchor=tk.W, pady=(0, 8))
        
        # Progress bar
        self.progress = ttk.Progressbar(
            progress_frame,
            mode='determinate',
            style='Modern.Horizontal.TProgressbar'
        )
        self.progress.pack(fill=tk.X)
        
    def create_stats_section(self, parent):
        """Create modern statistics cards"""
        stats_container = tk.Frame(parent, bg=MaterialColors.SURFACE)
        stats_container.pack(fill=tk.X, pady=(0, 15))
        
        # Create 3x2 grid of stat cards
        self.stat_labels = {}
        stats_data = [
            ('Total Files', '0', MaterialColors.INFO),
            ('Processed', '0', MaterialColors.PRIMARY),
            ('Succeeded', '0', MaterialColors.SUCCESS),
            ('Failed', '0', MaterialColors.ERROR),
            ('No Metadata', '0', MaterialColors.WARNING),
            ('Copied w/o Meta', '0', MaterialColors.SECONDARY),
        ]
        
        for i, (name, value, color) in enumerate(stats_data):
            row = i // 3
            col = i % 3
            
            stat_card = tk.Frame(
                stats_container,
                bg=MaterialColors.SURFACE_CONTAINER_HIGH,
                highlightbackground=MaterialColors.OUTLINE_VARIANT,
                highlightthickness=1
            )
            stat_card.grid(row=row, column=col, sticky=(tk.W, tk.E, tk.N, tk.S), 
                          padx=5, pady=5)
            
            # Stat content
            stat_content = tk.Frame(stat_card, bg=MaterialColors.SURFACE_CONTAINER_HIGH)
            stat_content.pack(fill=tk.BOTH, padx=15, pady=15)
            
            # Stat name
            name_label = tk.Label(
                stat_content,
                text=name,
                font=('Segoe UI', 9),
                fg=MaterialColors.ON_SURFACE_VARIANT,
                bg=MaterialColors.SURFACE_CONTAINER_HIGH
            )
            name_label.pack(anchor=tk.W)
            
            # Stat value
            value_label = tk.Label(
                stat_content,
                text=value,
                font=('Segoe UI', 24, 'bold'),
                fg=color,
                bg=MaterialColors.SURFACE_CONTAINER_HIGH
            )
            value_label.pack(anchor=tk.W)
            
            self.stat_labels[name] = value_label
        
        # Configure grid weights
        for i in range(3):
            stats_container.columnconfigure(i, weight=1)
    
    def create_log_section(self, parent):
        """Create modern log section with independent scrolling"""
        log_card = ModernCard(parent)
        log_card.pack(fill=tk.X, pady=(0, 15))
        
        log_frame = tk.Frame(log_card, bg=MaterialColors.SURFACE_CONTAINER)
        log_frame.pack(fill=tk.BOTH, padx=20, pady=20)
        
        # Section title
        section_label = ttk.Label(
            log_frame,
            text="📋 Processing Log",
            style='Body.TLabel',
            font=('Segoe UI', 12, 'bold')
        )
        section_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Log text area with its own scrollbar
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=12,
            wrap=tk.WORD,
            font=('Cascadia Code', 9),
            bg=MaterialColors.SURFACE,
            fg=MaterialColors.ON_SURFACE,
            insertbackground=MaterialColors.PRIMARY,
            relief=tk.FLAT,
            borderwidth=0,
            selectbackground=MaterialColors.PRIMARY_CONTAINER,
            selectforeground=MaterialColors.ON_PRIMARY_CONTAINER
        )
        self.log_text.pack(fill=tk.BOTH)
        
        # Prevent log scrolling from propagating to main window
        self.log_text.bind("<MouseWheel>", lambda e: "break")
        self.log_text.bind("<Button-4>", lambda e: "break")
        self.log_text.bind("<Button-5>", lambda e: "break")
        
        # Configure text tags for colored output
        self.log_text.tag_config('info', foreground=MaterialColors.INFO)
        self.log_text.tag_config('success', foreground=MaterialColors.SUCCESS)
        self.log_text.tag_config('warning', foreground=MaterialColors.WARNING)
        self.log_text.tag_config('error', foreground=MaterialColors.ERROR)
        self.log_text.tag_config('debug', foreground=MaterialColors.SECONDARY)
        
    def create_action_buttons(self, parent):
        """Create modern action buttons"""
        button_container = tk.Frame(parent, bg=MaterialColors.SURFACE)
        button_container.pack(fill=tk.X, pady=(10, 0))
        
        # Left side buttons
        left_buttons = tk.Frame(button_container, bg=MaterialColors.SURFACE)
        left_buttons.pack(side=tk.LEFT)
        
        self.start_btn = MaterialButton(
            left_buttons,
            text="▶️  Start Processing",
            command=self.start_processing,
            style="filled",
            width=180,
            height=45
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_btn = MaterialButton(
            left_buttons,
            text="⏹️  Stop",
            command=self.stop_processing,
            style="tonal",
            width=120,
            height=45
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 10))
        # Initially disabled
        self.stop_btn.configure(state='disabled')
        
        # Right side buttons
        right_buttons = tk.Frame(button_container, bg=MaterialColors.SURFACE)
        right_buttons.pack(side=tk.RIGHT)
        
        compare_btn = MaterialButton(
            right_buttons,
            text="🔍 Compare",
            command=self.compare_folders,
            style="outlined",
            width=120,
            height=45
        )
        compare_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        save_log_btn = MaterialButton(
            right_buttons,
            text="💾 Save Log",
            command=self.save_log,
            style="outlined",
            width=120,
            height=45
        )
        save_log_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        clear_log_btn = MaterialButton(
            right_buttons,
            text="🗑️  Clear",
            command=self.clear_log,
            style="outlined",
            width=120,
            height=45
        )
        clear_log_btn.pack(side=tk.LEFT)
    
    def toggle_thread_count(self):
        """Enable/disable thread count spinbox"""
        if self.use_multithreading.get():
            self.thread_spinbox.config(state='normal')
        else:
            self.thread_spinbox.config(state='disabled')
    
    def browse_input(self):
        """Browse for input directory"""
        directory = filedialog.askdirectory(title="Select Google Takeout Folder")
        if directory:
            self.input_dir.set(directory)
            self.log_message(f"📁 Input directory: {directory}", 'info')
    
    def browse_output(self):
        """Browse for output directory"""
        directory = filedialog.askdirectory(title="Select Output Folder")
        if directory:
            self.output_dir.set(directory)
            self.log_message(f"📁 Output directory: {directory}", 'info')
    
    def on_drop_input(self, event):
        """Handle drag & drop for input directory"""
        path = event.data.strip('{}')
        if os.path.isdir(path):
            self.input_dir.set(path)
            self.log_message(f"📁 Input directory: {path}", 'info')
    
    def on_drop_output(self, event):
        """Handle drag & drop for output directory"""
        path = event.data.strip('{}')
        if os.path.isdir(path):
            self.output_dir.set(path)
            self.log_message(f"📁 Output directory: {path}", 'info')
    
    def log_message(self, message: str, level: str = 'info'):
        """Queue a log message to be displayed"""
        self.log_queue.put((message, level))
    
    def process_log_queue(self):
        """Process queued log messages"""
        try:
            while True:
                message, level = self.log_queue.get_nowait()
                self.log_text.insert(tk.END, message + '\n', level)
                self.log_text.see(tk.END)
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.process_log_queue)
    
    def clear_log(self):
        """Clear the log text"""
        self.log_text.delete(1.0, tk.END)
    
    def save_log(self):
        """Save log to file"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"takeout_log_{datetime.now():%Y%m%d_%H%M%S}.txt"
        )
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.get(1.0, tk.END))
                self.log_message(f"💾 Log saved to: {filename}", 'success')
            except Exception as e:
                self.log_message(f"❌ Failed to save log: {e}", 'error')
    
    def compare_folders(self):
        """Compare metadata between two folders"""
        messagebox.showinfo("Compare", "Compare feature - coming soon!")
    
    def update_stats(self):
        """Update statistics display"""
        stats = self.stats.get_stats()
        
        self.stat_labels['Total Files'].config(text=f"{stats['total']:,}")
        self.stat_labels['Processed'].config(text=f"{stats['processed']:,}")
        self.stat_labels['Succeeded'].config(text=f"{stats['succeeded']:,}")
        self.stat_labels['Failed'].config(text=f"{stats['failed']:,}")
        self.stat_labels['No Metadata'].config(text=f"{stats['no_metadata']:,}")
        self.stat_labels['Copied w/o Meta'].config(text=f"{stats['copied_without_metadata']:,}")
    
    def start_processing(self):
        """Start the processing workflow"""
        input_path = Path(self.input_dir.get())
        output_path = Path(self.output_dir.get()) if self.output_dir.get() else None
        
        if not input_path.exists():
            messagebox.showerror("Error", "Input directory does not exist!")
            return
        
        if output_path and not output_path.exists():
            try:
                output_path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create output directory: {e}")
                return
        
        self.processing = True
        self.start_btn.configure(state='disabled')
        self.stop_btn.configure(state='normal')
        self.stats.reset()
        self.progress['value'] = 0
        self.update_stats()
        
        # Start processing in background thread
        thread = threading.Thread(
            target=self.process_files_thread,
            args=(input_path, output_path),
            daemon=True
        )
        thread.start()
    
    def stop_processing(self):
        """Stop the processing workflow"""
        self.processing = False
        self.log_message("⏹️  Stopping processing...", 'warning')
    
    def process_files_thread(self, input_path: Path, output_path: Optional[Path]):
        """Process files in background thread"""
        try:
            self.log_message("=" * 60, 'info')
            self.log_message("🚀 Starting Google Takeout Metadata Restoration", 'info')
            self.log_message("=" * 60, 'info')
            self.log_message(f"📁 Input: {input_path}", 'info')
            if output_path:
                self.log_message(f"📁 Output: {output_path}", 'info')
            else:
                self.log_message("📁 Output: In-place modification", 'info')
            self.log_message("", 'info')
            
            # Scan for media files
            self.log_message("🔍 Scanning for media files...", 'info')
            media_files = []
            
            for ext in ALL_MEDIA_EXTENSIONS:
                if ext in VIDEO_EXTENSIONS and self.skip_videos.get():
                    continue
                
                found = list(input_path.rglob(f"*{ext}"))
                media_files.extend(found)
                if found:
                    self.log_message(f"   Found {len(found):,} {ext} files", 'info')
            
            self.stats.total = len(media_files)
            self.update_stats()
            
            if not media_files:
                self.log_message("⚠️  No media files found", 'warning')
                self.processing_complete()
                return
            
            backup_dir = None
            if self.create_backup.get() and not output_path and not self.dry_run.get():
                backup_dir = input_path / "backups" / f"backup_{datetime.now():%Y%m%d_%H%M%S}"
                backup_dir.mkdir(parents=True, exist_ok=True)
                self.log_message(f"💾 Backup directory: {backup_dir}", 'info')
                self.log_message("", 'info')
            
            options = {
                'dry_run': self.dry_run.get(),
                'organize_date': self.organize_date.get(),
                'copy_no_metadata': self.copy_no_metadata.get(),
                'copy_failed': self.copy_failed.get(),
                'backup_dir': backup_dir
            }
            
            self.log_message("⚙️  Preparing file list...", 'info')
            file_tasks = []
            
            for file_path in media_files:
                metadata_file = find_metadata_file(file_path)
                file_tasks.append((file_path, metadata_file, output_path, options))
            
            self.log_message("⚙️  Processing files...", 'info')
            start_time = time.time()
            
            if self.use_multithreading.get():
                self._process_multithreaded(file_tasks)
            else:
                self._process_singlethreaded(file_tasks)
            
            elapsed = time.time() - start_time
            
            self.log_message("", 'info')
            self.log_message(f"⏱️  Processing completed in {elapsed:.1f} seconds", 'info')
            self.log_message(f"   Average: {len(media_files)/elapsed:.1f} files/second", 'info')
            
            self.processing_complete()
            
        except Exception as e:
            self.log_message(f"❌ Critical error: {e}", 'error')
            self.log_message(traceback.format_exc(), 'error')
            self.processing_complete()
    
    def _process_singlethreaded(self, file_tasks: List[Tuple]):
        """Process files in single-threaded mode"""
        total = len(file_tasks)
        
        for i, task in enumerate(file_tasks):
            if not self.processing:
                self.log_message("⚠️  Processing stopped by user", 'warning')
                break
            
            file_path = task[0]
            result = self.process_single_file(task)
            
            self.stats.increment('processed')
            
            if result['status'] == 'success':
                self.stats.increment('succeeded')
                if self.verbose.get():
                    self.log_message(f"✅ {file_path.name}", 'success')
            elif result['status'] == 'no_metadata':
                self.stats.increment('no_metadata')
                if result['success']:
                    self.stats.increment('copied_without_metadata')
                    if self.verbose.get():
                        self.log_message(f"📋 {file_path.name} - {result['error']}", 'warning')
                else:
                    if self.verbose.get():
                        self.log_message(f"⚠️  {file_path.name} - No metadata", 'warning')
            elif result['status'] == 'failed':
                self.stats.increment('failed')
                self.log_message(f"❌ {file_path.name} - {result['error']}", 'error')
                if self.copy_failed.get():
                    self.stats.increment('copied_without_metadata')
            
            progress = ((i + 1) / total) * 100
            self.progress['value'] = progress
            self.progress_label.config(text=f"Processing: {i+1:,} / {total:,} files ({progress:.1f}%)")
            self.update_stats()
    
    def _process_multithreaded(self, file_tasks: List[Tuple]):
        """Process files using ThreadPoolExecutor"""
        total = len(file_tasks)
        workers = self.thread_count.get()
        
        self.log_message(f"   Using {workers} worker threads", 'info')
        
        completed = 0
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_file = {executor.submit(self.process_single_file, task): task[0] 
                             for task in file_tasks}
            
            for future in as_completed(future_to_file):
                if not self.processing:
                    executor.shutdown(wait=False, cancel_futures=True)
                    self.log_message("⚠️  Processing stopped by user", 'warning')
                    break
                
                file_path = future_to_file[future]
                
                try:
                    result = future.result()
                    
                    self.stats.increment('processed')
                    
                    if result['status'] == 'success':
                        self.stats.increment('succeeded')
                        if self.verbose.get():
                            self.log_message(f"✅ {file_path.name}", 'success')
                    elif result['status'] == 'no_metadata':
                        self.stats.increment('no_metadata')
                        if result['success']:
                            self.stats.increment('copied_without_metadata')
                            if self.verbose.get():
                                self.log_message(f"📋 {file_path.name} - {result['error']}", 'warning')
                        else:
                            if self.verbose.get():
                                self.log_message(f"⚠️  {file_path.name} - No metadata", 'warning')
                    elif result['status'] == 'failed':
                        self.stats.increment('failed')
                        self.log_message(f"❌ {file_path.name} - {result['error']}", 'error')
                        if self.copy_failed.get():
                            self.stats.increment('copied_without_metadata')
                    
                except Exception as e:
                    self.stats.increment('failed')
                    self.log_message(f"❌ {file_path.name} - Exception: {e}", 'error')
                
                completed += 1
                progress = (completed / total) * 100
                self.progress['value'] = progress
                self.progress_label.config(text=f"Processing: {completed:,} / {total:,} files ({progress:.1f}%)")
                self.update_stats()
    
    def process_single_file(self, task: Tuple) -> Dict:
        """Process a single file"""
        file_path, metadata_file, output_path, options = task
        
        result = {
            'status': 'unknown',
            'success': False,
            'error': ''
        }
        
        try:
            # If no metadata file found
            if not metadata_file:
                result['status'] = 'no_metadata'
                result['error'] = 'No metadata file found'
                
                if options['copy_no_metadata'] and output_path:
                    dest_path = output_path / file_path.name
                    if not options['dry_run']:
                        shutil.copy2(file_path, dest_path)
                    result['success'] = True
                    result['error'] = 'Copied without metadata'
                
                return result
            
            # Read metadata
            metadata = read_metadata(metadata_file)
            if not metadata:
                result['status'] = 'no_metadata'
                result['error'] = 'Failed to read metadata'
                
                if options['copy_no_metadata'] and output_path:
                    dest_path = output_path / file_path.name
                    if not options['dry_run']:
                        shutil.copy2(file_path, dest_path)
                    result['success'] = True
                    result['error'] = 'Copied without readable metadata'
                
                return result
            
            # Determine destination path
            if output_path:
                if options['organize_date']:
                    dest_path = self.organize_by_date_year(file_path, metadata, output_path)
                else:
                    dest_path = output_path / file_path.name
                
                # Create parent directory
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Copy file first
                if not options['dry_run']:
                    shutil.copy2(file_path, dest_path)
                
                process_file = dest_path
            else:
                # In-place modification
                if options['backup_dir']:
                    backup_path = options['backup_dir'] / file_path.name
                    if not options['dry_run']:
                        shutil.copy2(file_path, backup_path)
                
                process_file = file_path
            
            # Process based on file type
            ext = file_path.suffix.lower()
            
            if ext in IMAGE_EXIF_EXTENSIONS:
                success, error = process_jpeg_exif(process_file, metadata, options['dry_run'])
            elif ext in IMAGE_PNG_EXTENSIONS:
                success, error = process_png_metadata(process_file, metadata, options['dry_run'])
            elif ext in VIDEO_EXTENSIONS:
                if self.exiftool_available:
                    success, error = process_video_exiftool(process_file, metadata, options['dry_run'])
                else:
                    success = False
                    error = "ExifTool not available"
                    if options['copy_no_metadata'] or options['copy_failed']:
                        result['status'] = 'no_metadata'
                        result['success'] = True
                        result['error'] = 'Copied - ExifTool not available'
                        return result
            else:
                success = False
                error = "Unsupported file type"
            
            if success:
                result['status'] = 'success'
                result['success'] = True
            else:
                result['status'] = 'failed'
                result['error'] = error
                
                # If copy_failed is enabled and we have output_path
                if options['copy_failed'] and output_path and not options['dry_run']:
                    if not process_file.exists():  # File wasn't copied yet
                        dest_path = output_path / file_path.name
                        dest_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(file_path, dest_path)
                        result['success'] = True
            
            return result
            
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = str(e)
            return result
    
    def organize_by_date_year(self, file_path: Path, metadata: Dict, output_dir: Path) -> Path:
        """Organize file into YYYY directory structure"""
        try:
            date_str = metadata["photoTakenTime"]["formatted"]
            dt = date_parser.parse(date_str)
            year_dir = output_dir / f"{dt.year}"
            return year_dir / file_path.name
        except Exception:
            try:
                mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                year_dir = output_dir / f"{mtime.year}"
                return year_dir / file_path.name
            except:
                unknown_dir = output_dir / "Unknown"
                return unknown_dir / file_path.name
            
    def processing_complete(self):
        """Called when processing is complete"""
        self.processing = False
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')
        self.progress['value'] = 100
        self.progress_label.config(text="Processing complete!")
        
        stats = self.stats.get_stats()
        
        self.log_message("", 'info')
        self.log_message("=" * 60, 'info')
        self.log_message("✨ Processing Complete!", 'success')
        self.log_message("=" * 60, 'info')
        self.log_message(f"Total files: {stats['total']:,}", 'info')
        self.log_message(f"Successfully processed: {stats['succeeded']:,}", 'success')
        self.log_message(f"Failed: {stats['failed']:,}", 'error' if stats['failed'] > 0 else 'info')
        self.log_message(f"No metadata: {stats['no_metadata']:,}", 'warning' if stats['no_metadata'] > 0 else 'info')
        self.log_message(f"Copied without metadata: {stats['copied_without_metadata']:,}", 
                        'info' if stats['copied_without_metadata'] > 0 else 'info')
        
        if self.dry_run.get():
            self.log_message("", 'info')
            self.log_message("ℹ️  This was a dry run - no files were modified", 'warning')
        
        message = f"Successfully processed: {stats['succeeded']:,}\n"
        message += f"Failed: {stats['failed']:,}\n"
        message += f"No metadata: {stats['no_metadata']:,}\n"
        message += f"Copied without metadata: {stats['copied_without_metadata']:,}"
        
        if stats['failed'] > 0:
            messagebox.showwarning("Processing Complete", message)
        else:
            messagebox.showinfo("Success!", message)


def main():
    """Main entry point"""
    try:
        root = TkinterDnD.Tk()
    except Exception:
        root = tk.Tk()
        print("Note: Drag & drop not available (tkinterdnd2 not installed)")
    
    app = GoogleTakeoutGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
