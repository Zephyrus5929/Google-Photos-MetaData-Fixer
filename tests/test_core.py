import json
import os
import shutil
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path

import piexif
import pytest
from PIL import Image

import takeout_core as core

TS = "1705329000"  # 2024-01-15 14:30:00 UTC
TAKEN = datetime(2024, 1, 15, 14, 30, tzinfo=timezone.utc)
NO_TOOLS = core.Tools(exiftool=None)


def write_json(path: Path, title: str, ts: str = TS, **extra):
    data = {"title": title, "photoTakenTime": {"timestamp": ts, "formatted": "irrelevant"}}
    data.update(extra)
    path.write_text(json.dumps(data), encoding="utf-8")


def make_jpeg(path: Path, exif: bytes = b""):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (8, 8), "red")
    if exif:
        img.save(path, "JPEG", exif=exif)
    else:
        img.save(path, "JPEG")


# ---------------------------------------------------------------- metadata
def test_taken_time_uses_epoch_not_formatted_string():
    raw = {"photoTakenTime": {"timestamp": TS, "formatted": "garbage, not a date"}}
    assert core.parse_taken_time(raw) == TAKEN


def test_taken_time_negative_epoch():
    raw = {"photoTakenTime": {"timestamp": "-86400"}}
    assert core.parse_taken_time(raw) == datetime(1969, 12, 31, tzinfo=timezone.utc)


@pytest.mark.parametrize("raw", [{}, {"photoTakenTime": {}}, {"photoTakenTime": {"timestamp": "abc"}}])
def test_taken_time_never_falls_back_to_now(raw):
    with pytest.raises(core.MetadataError):
        core.parse_taken_time(raw)


def test_dms_matches_documented_example():
    assert core.dms_coordinates(37.7749) == ((37, 1), (46, 1), (2964, 100))


def test_dms_never_overflows_to_60():
    assert core.dms_coordinates(10.999999999) == ((11, 1), (0, 1), (0, 100))


def test_pick_geo_rules():
    assert core.pick_geo({"geoData": {"latitude": 0.0, "longitude": 0.0}}) is None
    exif_only = {"geoData": {"latitude": 0, "longitude": 0},
                 "geoDataExif": {"latitude": 1.5, "longitude": -2.5, "altitude": 0.0}}
    assert core.pick_geo(exif_only) == (1.5, -2.5, None)
    assert core.pick_geo({"geoData": {"latitude": 91, "longitude": 0}}) is None
    assert core.pick_geo({"geoData": {"latitude": 1, "longitude": 2, "altitude": 12.5}}) == (1.0, 2.0, 12.5)


# ---------------------------------------------------------------- sidecar matching
def test_no_substring_false_positive(tmp_path):
    (tmp_path / "IMG_1.jpg").touch()
    write_json(tmp_path / "IMG_10.jpg.json", "IMG_10.jpg")
    assert core.MetadataIndex().find(tmp_path / "IMG_1.jpg") is None


def test_supplemental_metadata_naming(tmp_path):
    (tmp_path / "IMG_2.jpg").touch()
    write_json(tmp_path / "IMG_2.jpg.supplemental-metadata.json", "IMG_2.jpg")
    assert core.MetadataIndex().find(tmp_path / "IMG_2.jpg").name == "IMG_2.jpg.supplemental-metadata.json"


def test_truncated_sidecar_name_matched_by_title(tmp_path):
    name = "a_very_long_original_file_name_that_got_truncated_by_google.jpg"
    (tmp_path / name).touch()
    write_json(tmp_path / "a_very_long_original_file_name_that_g.json", name)
    assert core.MetadataIndex().find(tmp_path / name).name == "a_very_long_original_file_name_that_g.json"


@pytest.mark.parametrize("edited", ["IMG_3-edited.jpg", "IMG_3-bearbeitet.jpg", "IMG_3-modifié.jpg"])
def test_edited_copies_use_original_sidecar(tmp_path, edited):
    (tmp_path / edited).touch()
    write_json(tmp_path / "IMG_3.jpg.json", "IMG_3.jpg")
    assert core.MetadataIndex().find(tmp_path / edited).name == "IMG_3.jpg.json"


def test_numbered_duplicates(tmp_path):
    for n in ("IMG_4.jpg", "IMG_4(1).jpg"):
        (tmp_path / n).touch()
    write_json(tmp_path / "IMG_4.jpg.json", "IMG_4.jpg", ts="100")
    write_json(tmp_path / "IMG_4.jpg(1).json", "IMG_4.jpg", ts="200")
    idx = core.MetadataIndex()
    assert idx.find(tmp_path / "IMG_4.jpg").name == "IMG_4.jpg.json"
    assert idx.find(tmp_path / "IMG_4(1).jpg").name == "IMG_4.jpg(1).json"


def test_live_photo_video_uses_still_sidecar(tmp_path):
    (tmp_path / "IMG_5.MP4").touch()
    write_json(tmp_path / "IMG_5.HEIC.json", "IMG_5.HEIC")
    assert core.MetadataIndex().find(tmp_path / "IMG_5.MP4").name == "IMG_5.HEIC.json"


def test_album_metadata_json_is_ignored(tmp_path):
    (tmp_path / "metadata.jpg").touch()
    (tmp_path / "metadata.json").write_text(json.dumps({"title": "My Album"}))
    assert core.MetadataIndex().find(tmp_path / "metadata.jpg") is None


# ---------------------------------------------------------------- scan / plan
def test_scan_skips_run_backups_and_output(tmp_path):
    make_jpeg(tmp_path / "a" / "keep.jpg")
    make_jpeg(tmp_path / "backups" / "backup_20240101_120000" / "old.jpg")
    make_jpeg(tmp_path / "backups" / "mine" / "legit.jpg")      # not one of our backup dirs
    make_jpeg(tmp_path / "out" / "done.jpg")
    (tmp_path / "a" / "UPPER.JPG").touch()
    names = [p.name for p in core.scan_media(tmp_path, exclude=[tmp_path / "out"])]
    assert sorted(names) == sorted(["keep.jpg", "UPPER.JPG", "legit.jpg"])


def test_scan_skip_videos(tmp_path):
    (tmp_path / "v.mp4").touch()
    (tmp_path / "p.jpg").touch()
    assert [p.name for p in core.scan_media(tmp_path, include_videos=False)] == ["p.jpg"]


def test_plan_mirrors_structure_so_same_names_do_not_collide(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"
    for album in ("2020", "Trip"):
        make_jpeg(src / album / "IMG_0001.jpg")
        write_json(src / album / "IMG_0001.jpg.json", "IMG_0001.jpg")
    files = core.scan_media(src)
    tasks = core.plan_tasks(files, src, out, None, core.Options(), core.MetadataIndex())
    assert len({t.dest for t in tasks}) == 2
    assert {t.dest.parent.name for t in tasks} == {"2020", "Trip"}


def test_plan_year_mode_dedupes_names(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"
    for album in ("a", "b"):
        make_jpeg(src / album / "IMG_0001.jpg")
        write_json(src / album / "IMG_0001.jpg.json", "IMG_0001.jpg")
    tasks = core.plan_tasks(core.scan_media(src), src, out, None,
                            core.Options(organize_by_year=True), core.MetadataIndex())
    assert sorted(t.dest.name for t in tasks) == ["IMG_0001 (1).jpg", "IMG_0001.jpg"]
    assert all(t.dest.parent.name == "2024" for t in tasks)


def test_plan_backup_paths_mirror_relative_path(tmp_path):
    src = tmp_path / "in"
    for album in ("a", "b"):
        make_jpeg(src / album / "IMG_0001.jpg")
        write_json(src / album / "IMG_0001.jpg.json", "IMG_0001.jpg")
    backup = src / "backups" / "backup_20240101_000000"
    tasks = core.plan_tasks(core.scan_media(src), src, None, backup, core.Options(), core.MetadataIndex())
    assert len({t.backup for t in tasks}) == 2


# ---------------------------------------------------------------- writers
def _task(src, dest=None, backup=None, **meta_kwargs):
    meta = core.PhotoMetadata(taken=TAKEN, **meta_kwargs)
    return core.Task(src, None, meta, "", dest, backup)


def test_jpeg_piexif_preserves_existing_exif_and_sets_fields(tmp_path):
    exif = piexif.dump({"0th": {piexif.ImageIFD.Make: b"ACME"},
                        "Exif": {37500: b"MAKERNOTE", piexif.ExifIFD.WhiteBalance: 1},
                        "GPS": {}, "1st": {}, "thumbnail": None})
    path = tmp_path / "p.jpg"
    make_jpeg(path, exif)
    res = core.process_task(_task(path, geo=(37.7749, -122.4194, 10.5), description="Hello"),
                            core.Options(), NO_TOOLS)
    assert res.status == "success", res.message
    out = piexif.load(str(path))
    assert out["0th"][piexif.ImageIFD.Make] == b"ACME"
    assert out["Exif"][37500] == b"MAKERNOTE"                     # not stripped any more
    assert out["Exif"][piexif.ExifIFD.WhiteBalance] == 1
    assert out["Exif"][piexif.ExifIFD.DateTimeOriginal] == b"2024:01:15 14:30:00"
    assert out["0th"][piexif.ImageIFD.ImageDescription] == b"Hello"
    assert out["GPS"][piexif.GPSIFD.GPSLatitudeRef] == b"N"
    assert out["GPS"][piexif.GPSIFD.GPSLongitudeRef] == b"W"
    assert abs(path.stat().st_mtime - TAKEN.timestamp()) < 2
    assert not list(tmp_path.glob("*.tmp_fix"))


def test_png_pillow_fallback_keeps_icc_and_text(tmp_path):
    path = tmp_path / "p.png"
    from PIL.PngImagePlugin import PngInfo
    info = PngInfo()
    info.add_text("Software", "unit-test")
    Image.new("RGB", (4, 4), "blue").save(path, pnginfo=info)
    res = core.process_task(_task(path, geo=(1.0, 2.0, None)), core.Options(), NO_TOOLS)
    assert res.status == "success", res.message
    with Image.open(path) as img:
        assert img.text["Creation Time"] == "2024-01-15T14:30:00Z"
        assert img.text["Software"] == "unit-test"
        assert img.getexif()[306] == "2024:01:15 14:30:00"


def test_dry_run_changes_nothing_and_creates_nothing(tmp_path):
    src = tmp_path / "in" / "p.jpg"
    make_jpeg(src)
    before = src.read_bytes()
    dest = tmp_path / "out" / "sub" / "p.jpg"
    res = core.process_task(_task(src, dest=dest), core.Options(dry_run=True), NO_TOOLS)
    assert res.status == "success"
    assert src.read_bytes() == before
    assert not (tmp_path / "out").exists()


def test_dry_run_png_to_output_does_not_fail(tmp_path):
    src = tmp_path / "p.png"
    Image.new("RGB", (4, 4)).save(src)
    res = core.process_task(_task(src, dest=tmp_path / "out" / "p.png"),
                            core.Options(dry_run=True), NO_TOOLS)
    assert res.status == "success"


def test_in_place_backup_is_made_before_modifying(tmp_path):
    src = tmp_path / "p.jpg"
    make_jpeg(src)
    original = src.read_bytes()
    backup = tmp_path / "backups" / "backup_20240101_000000" / "p.jpg"
    res = core.process_task(_task(src, backup=backup), core.Options(), NO_TOOLS)
    assert res.status == "success"
    assert backup.read_bytes() == original
    assert src.read_bytes() != original


def test_failed_file_removed_from_output_unless_copy_failed(tmp_path):
    src = tmp_path / "in" / "p.heic"          # needs ExifTool, which NO_TOOLS lacks
    src.parent.mkdir()
    src.write_bytes(b"not really heic")
    dest = tmp_path / "out" / "p.heic"

    res = core.process_task(_task(src, dest=dest), core.Options(copy_failed=False), NO_TOOLS)
    assert res.status == "failed" and "ExifTool" in res.message
    assert not dest.exists() and not res.copied

    res = core.process_task(_task(src, dest=dest), core.Options(copy_failed=True), NO_TOOLS)
    assert res.status == "failed" and res.copied and dest.exists()


def test_no_metadata_copy_only_with_option_and_output(tmp_path):
    src = tmp_path / "in" / "p.jpg"
    make_jpeg(src)
    dest = tmp_path / "out" / "p.jpg"
    task = core.Task(src, None, None, "No metadata file found", dest, None)
    res = core.process_task(task, core.Options(copy_no_metadata=False), NO_TOOLS)
    assert res.status == "no_metadata" and not dest.exists()
    res = core.process_task(task, core.Options(copy_no_metadata=True), NO_TOOLS)
    assert res.copied and dest.exists()


def test_times_only_container(tmp_path):
    src = tmp_path / "v.mkv"
    src.write_bytes(b"x")
    res = core.process_task(_task(src), core.Options(), NO_TOOLS)
    assert res.status == "success"
    assert abs(src.stat().st_mtime - TAKEN.timestamp()) < 2


def test_cancel_short_circuits(tmp_path):
    src = tmp_path / "p.jpg"
    make_jpeg(src)
    before = src.read_bytes()
    cancel = threading.Event()
    cancel.set()
    res = core.process_task(_task(src), core.Options(), NO_TOOLS, cancel)
    assert res.status == "cancelled" and src.read_bytes() == before


def test_run_tasks_multithreaded_and_stats(tmp_path):
    tasks = []
    for i in range(12):
        p = tmp_path / f"{i}.jpg"
        make_jpeg(p)
        tasks.append(_task(p))
    tasks.append(core.Task(tmp_path / "x.jpg", None, None, "No metadata file found"))
    stats = core.ProcessingStats()
    core.run_tasks(tasks, core.Options(), NO_TOOLS, threading.Event(), 4,
                   lambda t, r: stats.record(r))
    s = stats.get_stats()
    assert (s["processed"], s["succeeded"], s["no_metadata"], s["failed"]) == (13, 12, 1, 0)


# ---------------------------------------------------------------- ExifTool
def test_quicktime_args_use_quicktime_tags_and_utc():
    meta = core.PhotoMetadata(taken=TAKEN, geo=(-33.8, 151.2, None))
    args = core.build_exiftool_args(".mp4", meta)
    assert "-CreateDate=2024:01:15 14:30:00+00:00" in args
    assert "-Keys:GPSCoordinates=-33.800000,151.200000" in args
    assert not any(a.startswith("-DateTimeOriginal") or a.startswith("-GPSLatitude") for a in args)


def test_still_args_write_unsigned_gps_with_refs():
    meta = core.PhotoMetadata(taken=TAKEN, geo=(-33.8, -151.2, -5.0))
    args = core.build_exiftool_args(".heic", meta)
    assert "-GPSLatitude=33.80000000" in args and "-GPSLatitudeRef=S" in args
    assert "-GPSLongitudeRef=W" in args and "-GPSAltitudeRef=Below Sea Level" in args
    assert "-OffsetTimeOriginal=+00:00" in args


EXIFTOOL = core.find_exiftool()


@pytest.mark.skipif(EXIFTOOL is None, reason="exiftool not installed")
def test_exiftool_roundtrip_jpeg_with_unicode_path_and_description(tmp_path):
    path = tmp_path / "фото ✓.jpg"
    make_jpeg(path)
    tools = core.Tools(exiftool=EXIFTOOL)
    res = core.process_task(_task(path, geo=(-33.8, 151.2, 12.0), description="Ünïcode café"),
                            core.Options(), tools)
    assert res.status == "success", res.message
    out = subprocess.run([EXIFTOOL, "-s", "-n", "-DateTimeOriginal", "-GPSLatitude",
                          "-GPSLatitudeRef", "-OffsetTimeOriginal", "-ImageDescription", str(path)],
                         capture_output=True, text=True, encoding="utf-8").stdout
    assert "2024:01:15 14:30:00" in out
    assert "-33.8" in out                      # sign preserved via the Ref tag
    assert "+00:00" in out
    assert "Ünïcode café" in out


@pytest.mark.skipif(EXIFTOOL is None, reason="exiftool not installed")
def test_exiftool_zero_updates_is_reported_as_failure(tmp_path):
    bad = tmp_path / "broken.jpg"
    bad.write_bytes(b"this is not an image")
    res = core.process_task(_task(bad), core.Options(), core.Tools(exiftool=EXIFTOOL))
    assert res.status == "failed"
