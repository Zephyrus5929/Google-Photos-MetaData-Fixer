# API Documentation

All processing logic lives in `src/takeout_core.py` (no Tk dependency). `src/main.py` is only the GUI.

```python
import sys; sys.path.insert(0, "src")
import takeout_core as core
```

## Pipeline

```python
from pathlib import Path
import threading

root = Path("Takeout/Google Photos")
tools, status = core.Tools.detect()            # finds ExifTool (PATH, or next to the repo)
opts = core.Options(dry_run=True)

media = core.scan_media(root)                  # one walk, sorted; skips <root>/backups/backup_YYYYMMDD_HHMMSS
backup = root / core.BACKUP_PARENT / "backup_20260101_120000"
tasks = core.plan_tasks(media, root, None, backup, opts, core.MetadataIndex())

stats = core.ProcessingStats()
core.run_tasks(tasks, opts, tools, threading.Event(), workers=6,
               on_result=lambda task, result: stats.record(result))
print(stats.get_stats())
```

`on_result` is always invoked from the thread that called `run_tasks`. Setting the `threading.Event` passed as `cancel` makes queued tasks finish immediately as `cancelled`.

## Metadata

| Function | Description |
|---|---|
| `read_metadata(path) -> dict` | Parses a sidecar (UTF-8, BOM tolerant). Raises `MetadataError` with the reason. |
| `parse_taken_time(raw) -> datetime` | UTC-aware time from `photoTakenTime.timestamp`. The localized `formatted` string is ignored. Raises `MetadataError` if missing/invalid; **never falls back to "now"**. |
| `pick_geo(raw)` | `(lat, lon, alt\|None)` from `geoData`, else `geoDataExif`. 0/0, out-of-range values and altitude `0.0` count as "unknown". |
| `extract_metadata(raw) -> PhotoMetadata` | `taken`, `geo`, `description`. |
| `dms_coordinates(value)` | Decimal degrees to EXIF DMS rationals; rounds once so seconds can't reach 60. |
| `create_gps_ifd(lat, lon, alt=None)` | piexif GPS IFD dict. |

## Sidecar matching

`MetadataIndex().find(media_path) -> Path | None` indexes each directory's JSON files by the `title` stored inside them, so these all resolve:

- `IMG_1.jpg.json`, `IMG_1.jpg.supplemental-metadata.json`, and truncated sidecar names
- numbered duplicates: `IMG_1(1).jpg` ↔ `IMG_1.jpg(1).json`
- edited copies: `IMG_1-edited.jpg` (and localized suffixes such as `-bearbeitet`) ↔ `IMG_1.jpg`'s sidecar
- Live Photo videos: `IMG_1.MP4` ↔ `IMG_1.HEIC`'s sidecar

Matching is exact; there is no substring search (`IMG_1` never matches `IMG_10`). Album-level files such as `metadata.json` are ignored.

## Planning

`plan_tasks(media, input_root, output_root, backup_root, opts, index, cancel=None, progress=None) -> list[Task]`

- Output folder given: structure is mirrored (`output/<relative path>`), or `output/<year>/<name>` with ` (n)` suffixes when `organize_by_year` is set (files with no date go to `Unknown/`). Files never overwrite each other.
- In place: backups mirror the relative path under `backup_root`.

## Options

| Field | Default | Meaning |
|---|---|---|
| `dry_run` | False | Check what would happen; write and create nothing |
| `backup` | True | In-place runs: the GUI creates a `backup_root` when set |
| `organize_by_year` | False | Output runs only |
| `copy_no_metadata` | False | Output runs only: copy files that have no usable sidecar |
| `copy_failed` | False | Output runs only: keep the unmodified copy when embedding fails (otherwise it is removed) |
| `set_file_times` | True | Set the file's modified time to the capture time |

## Writers

`embed_metadata(path, meta, tools, dry_run=False, ext=None) -> (ok, message)`

| Type | Writer |
|---|---|
| JPEG | ExifTool if available, otherwise piexif (existing EXIF kept; only sanitized if piexif refuses to serialize it; atomic temp-file replace) |
| PNG | ExifTool, otherwise Pillow re-encode (keeps text chunks, ICC profile, DPI; animated PNG needs ExifTool) |
| HEIC/HEIF, GIF, WebP, TIFF | ExifTool only |
| MP4, MOV, M4V | ExifTool, QuickTime tags (`CreateDate`, `Media/TrackCreateDate`, `Keys:CreationDate`, `Keys:GPSCoordinates`), UTC |
| AVI, MKV, WEBM | Nothing embeddable; only the file modified time is set |

Stills get `DateTimeOriginal`, `CreateDate`, `ModifyDate` plus `OffsetTime*` = `+00:00`, because Takeout times are UTC. ExifTool runs through a UTF-8 argument file; a run that reports zero updated files is treated as a failure.

## Results

`Result(status, message, copied)` where `status` is `success`, `no_metadata`, `failed` or `cancelled`. `copied` means a copy *without* embedded metadata is in the output folder. `ProcessingStats.record(result)` maps these onto thread-safe counters (`get_stats()`).

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

ExifTool integration tests are skipped automatically when ExifTool isn't installed.
