#!/usr/bin/env python3
"""
Core (GUI-free) logic for the Google Takeout Metadata Fixer.

Everything that touches files lives here so it can be unit-tested and reused
from a CLI. The Tk GUI in ``main.py`` is a thin layer on top of this module.

Pipeline:
    scan_media()   -> list of media files (skips our own backup folders)
    plan_tasks()   -> match each file to its JSON sidecar, pick destinations
    run_tasks()    -> embed metadata (thread pool), reporting each Result
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

import piexif
from PIL import Image
from PIL.PngImagePlugin import PngInfo

# --------------------------------------------------------------------------
# File types
# --------------------------------------------------------------------------
JPEG_EXTENSIONS = {'.jpg', '.jpeg', '.jpe'}
PNG_EXTENSIONS = {'.png'}
EXIFTOOL_IMAGE_EXTENSIONS = {'.gif', '.heic', '.heif', '.webp', '.tif', '.tiff'}
QUICKTIME_EXTENSIONS = {'.mp4', '.mov', '.m4v'}
# Containers ExifTool cannot write; only the file modified time is set.
TIMES_ONLY_EXTENSIONS = {'.avi', '.mkv', '.webm'}

VIDEO_EXTENSIONS = QUICKTIME_EXTENSIONS | TIMES_ONLY_EXTENSIONS
ALL_IMAGE_EXTENSIONS = JPEG_EXTENSIONS | PNG_EXTENSIONS | EXIFTOOL_IMAGE_EXTENSIONS
ALL_MEDIA_EXTENSIONS = ALL_IMAGE_EXTENSIONS | VIDEO_EXTENSIONS

# In-place runs back files up to <input>/backups/backup_YYYYMMDD_HHMMSS/...
BACKUP_PARENT = "backups"
BACKUP_NAME_RE = re.compile(r"backup_\d{8}_\d{6}")

EXIFTOOL_TIMEOUT = 120


# --------------------------------------------------------------------------
# ExifTool discovery
# --------------------------------------------------------------------------
def _subprocess_flags() -> int:
    return subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0


def find_exiftool() -> Optional[str]:
    """Locate exiftool on PATH or next to this script / the repo root."""
    found = shutil.which('exiftool')
    if found:
        return found
    here = Path(__file__).resolve().parent
    for base in (here, here.parent):
        for name in ('exiftool.exe', 'exiftool'):
            candidate = base / name
            if candidate.is_file():
                return str(candidate)
    return None


def check_exiftool_available() -> Tuple[bool, str]:
    """Check if exiftool is installed and runnable."""
    exe = find_exiftool()
    if not exe:
        return False, "ExifTool not found - install from https://exiftool.org/"
    try:
        result = subprocess.run(
            [exe, '-ver'], capture_output=True, text=True, timeout=10,
            creationflags=_subprocess_flags(),
        )
    except subprocess.TimeoutExpired:
        return False, "ExifTool check timed out"
    except Exception as e:
        return False, f"ExifTool check error: {e}"
    if result.returncode != 0:
        return False, "ExifTool command failed"
    return True, f"ExifTool {result.stdout.strip()}"


@dataclass
class Tools:
    """External tools available to the writers."""
    exiftool: Optional[str] = None

    @classmethod
    def detect(cls) -> Tuple["Tools", str]:
        ok, status = check_exiftool_available()
        return cls(exiftool=find_exiftool() if ok else None), status


# --------------------------------------------------------------------------
# Metadata model
# --------------------------------------------------------------------------
class MetadataError(Exception):
    """Sidecar JSON missing, unreadable or lacking a usable capture time."""


@dataclass(frozen=True)
class PhotoMetadata:
    taken: datetime                                           # timezone-aware, UTC
    geo: Optional[Tuple[float, float, Optional[float]]] = None  # lat, lon, alt
    description: Optional[str] = None


_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def parse_taken_time(raw: Dict) -> datetime:
    """Capture time from ``photoTakenTime.timestamp`` (epoch seconds, UTC).

    The localized ``formatted`` string is deliberately ignored. We never guess:
    a missing or bad timestamp raises instead of falling back to "now".
    """
    taken = raw.get("photoTakenTime")
    if not isinstance(taken, dict) or taken.get("timestamp") in (None, ""):
        raise MetadataError("No photoTakenTime.timestamp in metadata")
    try:
        return _EPOCH + timedelta(seconds=int(taken["timestamp"]))
    except (TypeError, ValueError, OverflowError):
        raise MetadataError(f"Invalid photoTakenTime.timestamp: {taken['timestamp']!r}")


def format_exif_timestamp(dt: datetime) -> str:
    return dt.strftime("%Y:%m:%d %H:%M:%S")


def pick_geo(raw: Dict) -> Optional[Tuple[float, float, Optional[float]]]:
    """Location from ``geoData`` (reflects edits in Google Photos), falling back
    to ``geoDataExif`` (the original file's GPS). 0/0 means "no location"."""
    for key in ("geoData", "geoDataExif"):
        geo = raw.get(key)
        if not isinstance(geo, dict):
            continue
        try:
            lat = float(geo.get("latitude", 0.0))
            lon = float(geo.get("longitude", 0.0))
        except (TypeError, ValueError):
            continue
        if lat == 0.0 and lon == 0.0:
            continue
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            continue
        alt: Optional[float]
        try:
            alt = float(geo["altitude"]) if geo.get("altitude") is not None else None
        except (TypeError, ValueError):
            alt = None
        if alt == 0.0:          # Takeout uses 0.0 for "unknown"
            alt = None
        return lat, lon, alt
    return None


def extract_metadata(raw: Dict) -> PhotoMetadata:
    description = raw.get("description")
    description = description.strip() if isinstance(description, str) else ""
    return PhotoMetadata(
        taken=parse_taken_time(raw),
        geo=pick_geo(raw),
        description=description or None,
    )


def read_metadata(metadata_file: Path) -> Dict:
    """Parse a sidecar JSON file; raises MetadataError with the reason."""
    try:
        with open(metadata_file, 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise MetadataError(f"Unreadable metadata file: {e}")
    if not isinstance(data, dict):
        raise MetadataError("Metadata file is not a JSON object")
    return data


def dms_coordinates(value: float) -> Tuple[Tuple[int, int], Tuple[int, int], Tuple[int, int]]:
    """Decimal degrees -> EXIF rational DMS. Rounds once, in hundredths of an
    arc-second, so minutes/seconds can never overflow to 60."""
    hundredths = int(round(abs(value) * 3600 * 100))
    degrees, rest = divmod(hundredths, 360000)
    minutes, sec100 = divmod(rest, 6000)
    return (degrees, 1), (minutes, 1), (sec100, 100)


def create_gps_ifd(lat: float, lon: float, alt: Optional[float] = None) -> Dict:
    gps = {
        piexif.GPSIFD.GPSVersionID: (2, 3, 0, 0),
        piexif.GPSIFD.GPSLatitudeRef: b'N' if lat >= 0 else b'S',
        piexif.GPSIFD.GPSLatitude: dms_coordinates(lat),
        piexif.GPSIFD.GPSLongitudeRef: b'E' if lon >= 0 else b'W',
        piexif.GPSIFD.GPSLongitude: dms_coordinates(lon),
    }
    if alt is not None:
        gps[piexif.GPSIFD.GPSAltitudeRef] = 0 if alt >= 0 else 1
        gps[piexif.GPSIFD.GPSAltitude] = (int(round(abs(alt) * 100)), 100)
    return gps


# --------------------------------------------------------------------------
# Sidecar matching
# --------------------------------------------------------------------------
_DUP_RE = re.compile(r"^(?P<base>.*)\((?P<n>\d+)\)(?P<ext>\.[^.\\/]+)$")   # IMG_1(1).jpg
_JSON_DUP_RE = re.compile(r"\((?P<n>\d+)\)\.json$", re.IGNORECASE)         # ...(1).json
_EDITED_RE = re.compile(r"^(?P<base>.+)-(?P<tag>[^\W\d_]+)$")              # -edited, -bearbeitet, ...


def _candidates(media: Path) -> List[Tuple[str, int]]:
    """(title, duplicate-index) keys a media file's sidecar may be stored under,
    best match first. Matching is exact on the title Google recorded in the
    JSON, never a substring."""
    stem, ext = media.stem, media.suffix
    bases: List[Tuple[str, int]] = [(stem, 0)]
    dup = _DUP_RE.match(media.name)
    if dup:
        bases.append((dup.group('base'), int(dup.group('n'))))

    out: List[Tuple[str, int]] = [(media.name.lower(), 0)]
    out += [((s + ext).lower(), n) for s, n in bases]
    for s, n in bases:                                  # photo-edited.jpg -> photo.jpg
        edited = _EDITED_RE.match(s)
        if edited:
            out.append(((edited.group('base') + ext).lower(), n))
    if ext.lower() in VIDEO_EXTENSIONS:                 # Live Photo video -> still's sidecar
        for s, n in bases:
            for still in ('.jpg', '.jpeg', '.heic', '.png'):
                out.append(((s + still).lower(), n))

    seen, unique = set(), []
    for key in out:
        if key not in seen:
            seen.add(key)
            unique.append(key)
    return unique


# Album-level files in Takeout that are never a photo sidecar.
_NON_PHOTO_JSON = {'metadata.json', 'print-subscriptions.json', 'shared_album_comments.json',
                   'user-generated-memory-titles.json'}


class MetadataIndex:
    """Lazily indexes the JSON sidecars of each directory by the ``title`` they
    contain, which handles truncated names, ``.supplemental-metadata.json`` and
    legacy ``.json`` naming, ``(n)`` duplicates and ``-edited`` copies."""

    def __init__(self):
        self._dirs: Dict[Path, Tuple[Dict[Tuple[str, int], Path], Dict[str, Path]]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _build(directory: Path):
        titles: Dict[Tuple[str, int], Path] = {}
        names: Dict[str, Path] = {}
        try:
            listing = sorted(os.listdir(directory))
        except OSError:
            return titles, names
        for name in listing:
            if not name.lower().endswith('.json'):
                continue
            path = directory / name
            names[name.lower()] = path
            try:
                raw = read_metadata(path)
            except MetadataError:
                continue
            title = raw.get('title')
            if not isinstance(title, str) or 'photoTakenTime' not in raw:
                continue                       # album metadata.json etc.
            dup = _JSON_DUP_RE.search(name)
            titles.setdefault((title.lower(), int(dup.group('n')) if dup else 0), path)
        return titles, names

    def _get(self, directory: Path):
        with self._lock:
            entry = self._dirs.get(directory)
            if entry is None:
                entry = self._build(directory)
                self._dirs[directory] = entry
            return entry

    def find(self, media: Path) -> Optional[Path]:
        titles, names = self._get(media.parent)
        for key in _candidates(media):
            if key in titles:
                return titles[key]
        lname = media.name.lower()                       # sidecars without a usable title
        for fname in (lname + '.json', lname + '.supplemental-metadata.json',
                      media.stem.lower() + '.json'):
            if fname in names and fname not in _NON_PHOTO_JSON:
                return names[fname]
        return None


def find_metadata_file(media_file: Path, index: Optional[MetadataIndex] = None) -> Optional[Path]:
    return (index or MetadataIndex()).find(Path(media_file))


# --------------------------------------------------------------------------
# Scanning and planning
# --------------------------------------------------------------------------
def _is_run_backup_dir(path: Path, root: Path) -> bool:
    return path.parent == root / BACKUP_PARENT and BACKUP_NAME_RE.fullmatch(path.name) is not None


def scan_media(root: Path, include_videos: bool = True, exclude: Iterable[Path] = ()) -> List[Path]:
    """Single walk of the tree, sorted for deterministic output. Skips previous
    backup runs and any ``exclude`` directory (e.g. the output folder)."""
    root = Path(root)
    exts = ALL_MEDIA_EXTENSIONS if include_videos else ALL_IMAGE_EXTENSIONS
    excluded = {os.path.normcase(os.path.abspath(str(p))) for p in exclude}
    found: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        keep = []
        for d in dirnames:
            child = current / d
            if _is_run_backup_dir(child, root):
                continue
            if os.path.normcase(os.path.abspath(str(child))) in excluded:
                continue
            keep.append(d)
        dirnames[:] = sorted(keep)
        for f in sorted(filenames):
            if os.path.splitext(f)[1].lower() in exts:
                found.append(current / f)
    return found


@dataclass
class Options:
    dry_run: bool = False
    backup: bool = True                  # in-place runs only
    organize_by_year: bool = False       # output-folder runs only
    copy_no_metadata: bool = False       # output-folder runs only
    copy_failed: bool = False            # output-folder runs only: keep unmodified copy on failure
    set_file_times: bool = True          # also set the file's modified time


@dataclass
class Task:
    src: Path
    meta_path: Optional[Path]
    meta: Optional[PhotoMetadata]
    problem: str = ""                    # why ``meta`` is None
    dest: Optional[Path] = None          # output-folder mode
    backup: Optional[Path] = None        # in-place mode


@dataclass
class Result:
    status: str                          # success | no_metadata | failed | cancelled
    message: str = ""
    copied: bool = False                 # a copy WITHOUT embedded metadata ended up in the output


def _relative(path: Path, root: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return Path(path.name)


def _reserve(dest: Path, taken: set) -> Path:
    """Unique destination within this run: name.ext, name (1).ext, ..."""
    candidate, i = dest, 1
    while os.path.normcase(str(candidate)) in taken:
        candidate = dest.with_name(f"{dest.stem} ({i}){dest.suffix}")
        i += 1
    taken.add(os.path.normcase(str(candidate)))
    return candidate


def plan_tasks(media_files: List[Path], input_root: Path, output_root: Optional[Path],
               backup_root: Optional[Path], opts: Options, index: MetadataIndex,
               cancel: Optional[threading.Event] = None,
               progress: Optional[Callable[[int, int], None]] = None) -> List[Task]:
    """Match files to sidecars and decide where everything goes. Sequential on
    purpose: destination names are assigned deterministically and never collide.

    * output mode: the folder structure is mirrored (no flattening), or
      ``<year>/name`` with `` (n)`` suffixes when organising by year.
    * in-place mode: backups mirror the relative path too.
    """
    input_root = Path(input_root)
    taken: set = set()
    tasks: List[Task] = []
    total = len(media_files)
    for i, src in enumerate(media_files):
        if cancel is not None and cancel.is_set():
            break
        meta: Optional[PhotoMetadata] = None
        problem = ""
        meta_path = index.find(src)
        if meta_path is None:
            problem = "No metadata file found"
        else:
            try:
                meta = extract_metadata(read_metadata(meta_path))
            except MetadataError as e:
                problem = str(e)

        dest = backup = None
        rel = _relative(src, input_root)
        if output_root is not None:
            if opts.organize_by_year:
                folder = str(meta.taken.year) if meta else "Unknown"
                dest = _reserve(Path(output_root) / folder / src.name, taken)
            else:
                dest = Path(output_root) / rel
        elif meta is not None and backup_root is not None:
            backup = Path(backup_root) / rel
        tasks.append(Task(src, meta_path, meta, problem, dest, backup))
        if progress is not None and (i + 1) % 250 == 0:
            progress(i + 1, total)
    return tasks


# --------------------------------------------------------------------------
# Writers
# --------------------------------------------------------------------------
class ExifToolError(RuntimeError):
    pass


def build_exiftool_args(ext: str, meta: PhotoMetadata) -> List[str]:
    """Tags for one file. Videos get QuickTime tags (they have no EXIF block);
    stills get EXIF tags plus an explicit UTC offset, because Takeout times are UTC."""
    stamp = format_exif_timestamp(meta.taken)
    args = ["-overwrite_original", "-P", "-m"]
    if ext in QUICKTIME_EXTENSIONS:
        utc = stamp + "+00:00"
        for tag in ("CreateDate", "ModifyDate", "TrackCreateDate", "TrackModifyDate",
                    "MediaCreateDate", "MediaModifyDate"):
            args.append(f"-{tag}={utc}")
        args.append(f"-Keys:CreationDate={utc}")
        if meta.geo:
            lat, lon, alt = meta.geo
            coords = f"{lat:.6f},{lon:.6f}" + (f",{alt:.2f}" if alt is not None else "")
            args += [f"-Keys:GPSCoordinates={coords}", f"-UserData:GPSCoordinates={coords}"]
        return args

    args += [f"-DateTimeOriginal={stamp}", f"-CreateDate={stamp}", f"-ModifyDate={stamp}",
             "-OffsetTimeOriginal=+00:00", "-OffsetTimeDigitized=+00:00", "-OffsetTime=+00:00"]
    if meta.geo:
        lat, lon, alt = meta.geo
        args += [f"-GPSLatitude={abs(lat):.8f}", f"-GPSLatitudeRef={'N' if lat >= 0 else 'S'}",
                 f"-GPSLongitude={abs(lon):.8f}", f"-GPSLongitudeRef={'E' if lon >= 0 else 'W'}"]
        if alt is not None:
            args += [f"-GPSAltitude={abs(alt):.2f}",
                     f"-GPSAltitudeRef={'Above Sea Level' if alt >= 0 else 'Below Sea Level'}"]
    if meta.description:
        args += [f"-ImageDescription={meta.description}", f"-XMP-dc:Description={meta.description}"]
    return args


def run_exiftool(exiftool: str, args: List[str], path: Path) -> None:
    """Run exiftool via a UTF-8 args file so non-ASCII paths/descriptions
    survive on Windows. Raises ExifToolError unless a file was actually updated."""
    fd, argfile = tempfile.mkstemp(suffix='.args', text=False)
    try:
        with os.fdopen(fd, 'wb') as f:
            for line in args + [str(path)]:
                f.write(line.replace('\r', ' ').replace('\n', ' ').encode('utf-8') + b'\n')
        proc = subprocess.run(
            [exiftool, '-charset', 'filename=utf8', '-@', argfile],
            capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=EXIFTOOL_TIMEOUT, creationflags=_subprocess_flags(),
        )
    except subprocess.TimeoutExpired:
        raise ExifToolError("exiftool timed out")
    finally:
        try:
            os.unlink(argfile)
        except OSError:
            pass

    out = (proc.stdout or '') + '\n' + (proc.stderr or '')
    updated = re.search(r'(\d+)\s+(?:image\s+)?files?\s+updated', out)
    if proc.returncode != 0 or not updated or int(updated.group(1)) == 0:
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        errors = [ln for ln in lines if 'error' in ln.lower()]
        raise ExifToolError("exiftool: " + (errors or lines or ["no files updated"])[0][:300])


def _write_exiftool(path: Path, meta: PhotoMetadata, tools: Tools) -> str:
    run_exiftool(tools.exiftool, build_exiftool_args(path.suffix.lower(), meta), path)
    return "ExifTool"


def sanitize_exif_data(exif_dict: Dict) -> Dict:
    """Last-resort cleanup, used ONLY after ``piexif.dump`` rejected the original
    EXIF: drops the thumbnail and the tags that commonly carry wrong types."""
    exif_ifd = exif_dict.get("Exif", {})
    for tag in (41729, 41730):                       # FileSource, SceneType: must be bytes
        if tag in exif_ifd and not isinstance(exif_ifd[tag], bytes):
            value = exif_ifd[tag]
            exif_ifd[tag] = bytes([value]) if isinstance(value, int) and 0 <= value < 256 else b'\x03'
    for tag in (37500, 37510, 41985, 41986, 41987, 41988, 41989,
                41990, 41991, 41992, 41993, 41994):
        exif_ifd.pop(tag, None)
    for tag in (513, 514):                           # thumbnail pointers
        exif_dict.get("0th", {}).pop(tag, None)
    exif_dict["thumbnail"] = None
    exif_dict["1st"] = {}
    return exif_dict


def _apply_exif(exif_dict: Dict, meta: PhotoMetadata) -> str:
    stamp = format_exif_timestamp(meta.taken).encode()
    for ifd in ("0th", "Exif", "GPS"):
        exif_dict.setdefault(ifd, {})
    exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = stamp
    exif_dict["Exif"][piexif.ExifIFD.DateTimeDigitized] = stamp
    exif_dict["0th"][piexif.ImageIFD.DateTime] = stamp
    if meta.geo:
        exif_dict["GPS"].update(create_gps_ifd(*meta.geo))
    note = ""
    if meta.description:
        try:
            exif_dict["0th"][piexif.ImageIFD.ImageDescription] = meta.description.encode('ascii')
        except UnicodeEncodeError:
            note = " (non-ASCII description skipped; install ExifTool to embed it)"
    return note


def _tmp_path(path: Path) -> Path:
    return path.with_name(path.name + '.tmp_fix')


def _write_jpeg_piexif(path: Path, meta: PhotoMetadata, tools: Tools) -> str:
    """Fallback when ExifTool is missing. Existing EXIF is preserved; it is only
    sanitized if piexif refuses to serialize it. Written via temp file + replace."""
    try:
        exif_dict = piexif.load(str(path))
    except Exception:
        exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
    note = _apply_exif(exif_dict, meta)
    try:
        exif_bytes = piexif.dump(exif_dict)
    except Exception:
        exif_dict = sanitize_exif_data(exif_dict)
        exif_bytes = piexif.dump(exif_dict)
    tmp = _tmp_path(path)
    try:
        piexif.insert(exif_bytes, str(path), str(tmp))
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    return "piexif" + note


def _write_png_pillow(path: Path, meta: PhotoMetadata, tools: Tools) -> str:
    """Fallback when ExifTool is missing: re-encode losslessly, keeping existing
    text chunks, ICC profile and DPI, and add an eXIf chunk plus text chunks."""
    tmp = _tmp_path(path)
    try:
        with Image.open(path) as img:
            if getattr(img, "is_animated", False):
                raise ExifToolError("Animated PNG requires ExifTool")
            img.load()
            info = PngInfo()
            ours = {"Creation Time", "Latitude", "Longitude", "Altitude", "Description"}
            for key, value in (getattr(img, "text", None) or {}).items():
                if isinstance(value, str) and key not in ours:
                    info.add_text(key, value)
            info.add_text("Creation Time", meta.taken.strftime("%Y-%m-%dT%H:%M:%SZ"))
            if meta.geo:
                info.add_text("Latitude", str(meta.geo[0]))
                info.add_text("Longitude", str(meta.geo[1]))
                if meta.geo[2] is not None:
                    info.add_text("Altitude", str(meta.geo[2]))
            if meta.description:
                info.add_text("Description", meta.description)
            exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
            _apply_exif(exif_dict, meta)
            save_kwargs = {"format": "PNG", "pnginfo": info, "exif": piexif.dump(exif_dict)}
            if img.info.get("icc_profile"):
                save_kwargs["icc_profile"] = img.info["icc_profile"]
            if img.info.get("dpi"):
                save_kwargs["dpi"] = img.info["dpi"]
            img.save(tmp, **save_kwargs)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    return "Pillow"


def _write_nothing(path: Path, meta: PhotoMetadata, tools: Tools) -> str:
    return "container cannot store metadata; file time only"


def _pick_writer(ext: str, tools: Tools):
    if ext in JPEG_EXTENSIONS:
        return (_write_exiftool if tools.exiftool else _write_jpeg_piexif), None
    if ext in PNG_EXTENSIONS:
        return (_write_exiftool if tools.exiftool else _write_png_pillow), None
    if ext in EXIFTOOL_IMAGE_EXTENSIONS or ext in QUICKTIME_EXTENSIONS:
        if tools.exiftool:
            return _write_exiftool, None
        return None, f"ExifTool is required for {ext} files"
    if ext in TIMES_ONLY_EXTENSIONS:
        return _write_nothing, None
    return None, "Unsupported file type"


def embed_metadata(path: Path, meta: PhotoMetadata, tools: Tools,
                   dry_run: bool = False, ext: Optional[str] = None) -> Tuple[bool, str]:
    """Write ``meta`` into ``path``. Returns (ok, message). ``dry_run`` only
    checks that the file type can be handled."""
    writer, error = _pick_writer((ext or path.suffix).lower(), tools)
    if writer is None:
        return False, error or "Unsupported file type"
    if dry_run:
        return True, "dry run"
    try:
        return True, writer(Path(path), meta, tools)
    except Exception as e:
        return False, str(e) or e.__class__.__name__


# --------------------------------------------------------------------------
# Processing
# --------------------------------------------------------------------------
def _copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _set_file_time(path: Path, dt: datetime) -> None:
    ts = dt.timestamp()
    os.utime(path, (ts, ts))


def _process_task(task: Task, opts: Options, tools: Tools) -> Result:
    src, dest = task.src, task.dest

    if task.meta is None:
        result = Result('no_metadata', task.problem)
        if opts.copy_no_metadata and dest is not None:
            if not opts.dry_run:
                _copy(src, dest)
            result.copied = True
        return result

    target = src
    if dest is not None:                              # output mode: work on the copy
        if not opts.dry_run:
            _copy(src, dest)
        target = dest
    elif task.backup is not None and not opts.dry_run:
        _copy(src, task.backup)                       # in-place: back up first; failure aborts this file

    ok, message = embed_metadata(target, task.meta, tools, dry_run=opts.dry_run, ext=src.suffix)
    if not ok:
        result = Result('failed', message)
        if dest is not None:
            if opts.copy_failed:
                result.copied = True                  # keep the unmodified copy
            elif not opts.dry_run:
                try:
                    dest.unlink()
                except OSError:
                    pass
        return result

    if opts.set_file_times and not opts.dry_run:
        try:
            _set_file_time(target, task.meta.taken)
        except (OSError, OverflowError, ValueError) as e:
            message += f" (file time not set: {e})"
    return Result('success', message)


def process_task(task: Task, opts: Options, tools: Tools,
                 cancel: Optional[threading.Event] = None) -> Result:
    if cancel is not None and cancel.is_set():
        return Result('cancelled')
    try:
        return _process_task(task, opts, tools)
    except Exception as e:
        return Result('failed', str(e) or e.__class__.__name__)


def run_tasks(tasks: List[Task], opts: Options, tools: Tools, cancel: threading.Event,
              workers: int, on_result: Callable[[Task, Result], None]) -> None:
    """Process tasks; ``on_result`` is always called from the calling thread.
    After ``cancel`` is set, queued tasks drain quickly as 'cancelled'."""
    if workers <= 1 or len(tasks) <= 1:
        for task in tasks:
            on_result(task, process_task(task, opts, tools, cancel))
        return
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(process_task, t, opts, tools, cancel): t for t in tasks}
        for future in as_completed(futures):
            try:
                result = future.result()
            except Exception as e:
                result = Result('failed', str(e) or e.__class__.__name__)
            on_result(futures[future], result)


class ProcessingStats:
    """Thread-safe counters."""

    def __init__(self):
        self.lock = threading.Lock()
        self._zero()

    def _zero(self):
        self.total = 0
        self.processed = 0
        self.succeeded = 0
        self.failed = 0
        self.skipped = 0
        self.no_metadata = 0
        self.copied_without_metadata = 0

    def reset(self):
        with self.lock:
            self._zero()

    def set_total(self, total: int):
        with self.lock:
            self.total = total

    def record(self, result: Result):
        with self.lock:
            if result.status == 'cancelled':
                self.skipped += 1
                return
            self.processed += 1
            if result.status == 'success':
                self.succeeded += 1
            elif result.status == 'no_metadata':
                self.no_metadata += 1
            elif result.status == 'failed':
                self.failed += 1
            if result.copied:
                self.copied_without_metadata += 1

    def get_stats(self) -> dict:
        with self.lock:
            return {
                'total': self.total, 'processed': self.processed,
                'succeeded': self.succeeded, 'failed': self.failed,
                'skipped': self.skipped, 'no_metadata': self.no_metadata,
                'copied_without_metadata': self.copied_without_metadata,
            }
