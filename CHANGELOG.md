# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- New features that are work in progress

### Changed
- Changes to existing functionality

### Deprecated
- Features that will be removed in upcoming releases

### Removed
- Features that have been removed

### Fixed
- Bug fixes

### Security
- Security vulnerability fixes

---

## [1.0.0] - 2026-02-12

### Added
- 🎨 Material Design 3 dark theme interface
- 📁 Drag-and-drop folder selection
- 🔄 Multi-threaded batch processing
- 📊 Real-time progress tracking
- 📝 Comprehensive processing logs
- 🔍 Recursive directory scanning
- 📸 JPEG/EXIF metadata embedding
- 🖼️ PNG metadata support (text chunks)
- 🎥 Video metadata support (via ExifTool)
- 📍 GPS coordinate embedding (DMS format)
- 📅 Date/time restoration from JSON
- 📝 Description and title embedding
- 🗂️ Optional year-based organization (YYYY folders)
- 💾 Backup option for in-place processing
- 🧪 Dry-run mode for testing
- 📋 Copy files without metadata option
- ⚠️ Copy failed files option
- 📊 Detailed processing statistics
- 🔧 ExifTool integration for videos
- 🌐 Cross-platform support (Windows, macOS, Linux)

### Features
- **Metadata Processing:**
  - Reads Google Takeout JSON metadata files
  - Supports multiple metadata file naming patterns
  - Handles edited photos and duplicates
  - Preserves all available metadata fields
  - GPS data with altitude support
  - Timestamp formatting and conversion

- **User Interface:**
  - Modern Material You dark theme
  - Glass morphism effects
  - Smooth animations and transitions
  - Independent log scrolling
  - Color-coded log messages
  - Interactive progress indicators

- **Processing Options:**
  - In-place or copy-to-output modes
  - Recursive subfolder processing
  - Optional year-based organization
  - Dry-run testing
  - Verbose logging toggle
  - Backup creation

- **File Support:**
  - Images: JPG, JPEG, PNG
  - Videos: MP4, MOV, AVI, M4V, MKV, WEBM
  - Automatic file type detection
  - Format-specific metadata handling

### Technical
- Thread-safe statistics tracking
- Concurrent file processing with thread pool
- Automatic CPU core detection for worker threads
- Memory-efficient file processing
- Error handling and recovery
- ExifTool availability checking

### Documentation
- Comprehensive user guide
- Detailed API documentation
- Contributing guidelines
- FAQ section
- Installation instructions
- Troubleshooting guide

---

## Version History Template

Use this template for future releases:

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- New feature 1
- New feature 2

### Changed
- Change to existing feature

### Deprecated
- Feature that will be removed

### Removed
- Removed feature

### Fixed
- Bug fix #123
- Bug fix #456

### Security
- Security patch for vulnerability
```

---

## Versioning Guidelines

### Major Version (X.0.0)
- Breaking API changes
- Significant architectural changes
- Incompatible with previous versions
- Requires user action to migrate

**Example:** 2.0.0
- Complete UI redesign
- Different command-line interface
- New configuration format

### Minor Version (0.X.0)
- New features (backward compatible)
- Significant enhancements
- New file format support
- No breaking changes

**Example:** 1.1.0
- Add HEIC file support
- Add CLI mode
- Add batch rename feature

### Patch Version (0.0.X)
- Bug fixes
- Minor improvements
- Documentation updates
- Performance optimizations

**Example:** 1.0.1
- Fix EXIF thumbnail error
- Update dependencies
- Fix typos in documentation

---

## Links

[Unreleased]: https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/releases/tag/v1.0.0
