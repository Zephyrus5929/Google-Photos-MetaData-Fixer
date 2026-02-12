# Contributing to Google Photos Metadata Fixer

First off, thank you for considering contributing to Google Photos Metadata Fixer! It's people like you that make this tool better for everyone.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Coding Standards](#coding-standards)
- [Commit Guidelines](#commit-guidelines)
- [Pull Request Process](#pull-request-process)
- [Testing](#testing)
- [Documentation](#documentation)

---

## Code of Conduct

This project and everyone participating in it is governed by our commitment to providing a welcoming and inspiring community for all.

### Our Standards

**Positive behavior includes:**
- Using welcoming and inclusive language
- Being respectful of differing viewpoints
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

**Unacceptable behavior includes:**
- Trolling, insulting/derogatory comments, and personal attacks
- Public or private harassment
- Publishing others' private information without permission
- Other conduct which could reasonably be considered inappropriate

---

## How Can I Contribute?

### 🐛 Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates.

**How to submit a good bug report:**

1. **Use a clear and descriptive title**
2. **Describe the exact steps to reproduce the problem**
3. **Provide specific examples** (sample files if possible)
4. **Describe the behavior you observed** and what you expected
5. **Include details about your configuration:**
   - OS and version
   - Python version
   - Installed package versions
   - ExifTool version (if applicable)

**Bug Report Template:**

```markdown
### Description
A clear description of the bug.

### Steps to Reproduce
1. Open the application
2. Select folder '...'
3. Click '...'
4. See error

### Expected Behavior
What you expected to happen.

### Actual Behavior
What actually happened.

### Environment
- OS: [e.g., Windows 11, macOS 14, Ubuntu 22.04]
- Python Version: [e.g., 3.9.7]
- Package Versions: [from `pip list`]
- ExifTool Version: [if applicable]

### Additional Context
Add any other context, screenshots, or log files.
```

### 💡 Suggesting Features

Feature suggestions are welcome! Please:

1. **Check existing feature requests** to avoid duplicates
2. **Provide a clear use case** - why is this feature needed?
3. **Describe the proposed solution** in detail
4. **Consider alternatives** you've thought of
5. **Include mockups or examples** if applicable

**Feature Request Template:**

```markdown
### Problem Statement
What problem does this feature solve?

### Proposed Solution
How would you like this to work?

### Alternatives Considered
What other solutions have you considered?

### Additional Context
Any other context, screenshots, or examples.
```

### 📝 Improving Documentation

Documentation improvements are always appreciated:

- Fix typos or clarify confusing sections
- Add missing information
- Improve examples
- Translate documentation
- Create tutorials or guides

---

## Getting Started

### Fork and Clone

```bash
# Fork the repository on GitHub, then clone your fork
git clone https://github.com/YOUR_USERNAME/Google-Photos-MetdaData-Fixer.git
cd Google-Photos-MetdaData-Fixer

# Add upstream remote
git remote add upstream https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer.git
```

### Create a Branch

```bash
# Update your fork
git checkout main
git pull upstream main

# Create a new branch
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-number-description
```

**Branch Naming Conventions:**
- `feature/feature-name` - New features
- `fix/issue-description` - Bug fixes
- `docs/what-changed` - Documentation
- `refactor/what-changed` - Code refactoring
- `test/what-added` - Test additions

---

## Development Setup

### Prerequisites

```bash
# Python 3.7+
python --version

# Install dependencies
pip install pillow piexif python-dateutil tkinterdnd2

# Install development dependencies
pip install pylint black pytest pytest-cov mypy
```

### Recommended Development Tools

- **IDE:** VS Code, PyCharm, or your preference
- **Linter:** pylint or flake8
- **Formatter:** black
- **Type Checker:** mypy

### VS Code Settings (Recommended)

Create `.vscode/settings.json`:

```json
{
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black",
  "python.formatting.blackArgs": ["--line-length", "100"],
  "editor.formatOnSave": true,
  "editor.rulers": [100],
  "files.trimTrailingWhitespace": true
}
```

---

## Coding Standards

### Python Style Guide

We follow [PEP 8](https://pep8.org/) with some modifications:

- **Line length:** 100 characters (not 79)
- **Indentation:** 4 spaces (never tabs)
- **Imports:** Group and sort imports
- **Docstrings:** Use for all public functions and classes
- **Type hints:** Use for function parameters and return values

### Code Formatting

Use `black` for automatic formatting:

```bash
# Format all Python files
black .

# Check without making changes
black --check .
```

### Type Hints

Use type hints for better code documentation:

```python
from typing import Optional, List, Dict, Tuple
from pathlib import Path

def process_file(
    file_path: Path, 
    metadata: Dict, 
    dry_run: bool = False
) -> Tuple[bool, str]:
    """
    Process a single file with metadata.
    
    Args:
        file_path: Path to the media file
        metadata: Parsed metadata dictionary
        dry_run: If True, simulate without changes
    
    Returns:
        Tuple of (success status, error message)
    """
    pass
```

### Docstring Format

Use Google-style docstrings:

```python
def example_function(param1: str, param2: int) -> bool:
    """
    Brief description of what the function does.
    
    Longer description with more details if needed.
    Can span multiple lines.
    
    Args:
        param1: Description of param1
        param2: Description of param2
    
    Returns:
        Description of return value
    
    Raises:
        ValueError: When param2 is negative
    
    Example:
        >>> example_function("test", 5)
        True
    """
    pass
```

### Naming Conventions

```python
# Constants
MAX_WORKERS = 32
DEFAULT_TIMEOUT = 60

# Classes (PascalCase)
class MetadataProcessor:
    pass

# Functions and variables (snake_case)
def process_jpeg_file():
    file_path = Path("/path/to/file")
    is_valid = True
```

### Error Handling

Be explicit with error handling:

```python
# Good
try:
    result = process_file(path)
except FileNotFoundError as e:
    logger.error(f"File not found: {e}")
    return False, "File not found"
except PermissionError as e:
    logger.error(f"Permission denied: {e}")
    return False, "Permission denied"
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    return False, str(e)

# Avoid bare except
try:
    result = process_file(path)
except:  # Bad - too broad
    return False
```

---

## Commit Guidelines

### Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

### Examples

```
feat(processing): Add HEIC file support

Implement HEIC/HEIF image processing using pyheif library.
Adds detection and processing pipeline for HEIC files.

Closes #123
```

```
fix(exif): Handle large thumbnail data

Fix "Given thumbnail is too large" error by stripping
oversized thumbnails before processing.

Fixes #456
```

```
docs(readme): Update installation instructions

Add Windows-specific steps and troubleshooting section.
Clarify ExifTool installation process.
```

### Commit Best Practices

✅ **Do:**
- Write clear, descriptive commit messages
- Make atomic commits (one logical change per commit)
- Reference issue numbers when applicable
- Test before committing

❌ **Don't:**
- Commit broken code
- Make massive commits with unrelated changes
- Use vague messages like "fix stuff" or "update"
- Commit commented-out code or debug statements

---

## Pull Request Process

### Before Submitting

- [ ] Code follows project style guidelines
- [ ] All tests pass locally
- [ ] Added tests for new functionality
- [ ] Updated documentation as needed
- [ ] Commit messages follow conventions
- [ ] Branch is up to date with main

### Submitting a Pull Request

1. **Push your branch to your fork:**
   ```bash
   git push origin feature/your-feature-name
   ```

2. **Open a Pull Request on GitHub**

3. **Fill out the PR template:**

```markdown
### Description
Brief description of changes.

### Related Issue
Closes #123

### Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Code refactoring

### Testing
Describe how you tested these changes.

### Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests added/updated
- [ ] All tests passing
```

### Review Process

1. **Automated checks** will run (if configured)
2. **Maintainers will review** your code
3. **Address feedback** by pushing new commits
4. **Once approved**, a maintainer will merge

### After Merge

```bash
# Update your local main branch
git checkout main
git pull upstream main

# Delete your feature branch
git branch -d feature/your-feature-name
git push origin --delete feature/your-feature-name
```

---

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_metadata.py

# Run with verbose output
pytest -v
```

### Writing Tests

Create tests in the `tests/` directory:

```python
# tests/test_metadata.py
import pytest
from pathlib import Path
from google_takeout_tool import read_metadata, format_timestamp

def test_read_valid_metadata():
    """Test reading a valid metadata file."""
    metadata_file = Path("tests/fixtures/sample.json")
    result = read_metadata(metadata_file)
    
    assert result is not None
    assert "photoTakenTime" in result
    assert "geoData" in result

def test_format_timestamp():
    """Test timestamp formatting."""
    result = format_timestamp("2024-01-15T14:30:00Z")
    assert result == "2024:01:15 14:30:00"

def test_invalid_metadata_file():
    """Test handling of invalid metadata file."""
    result = read_metadata(Path("nonexistent.json"))
    assert result is None
```

### Test Coverage Goals

- **Critical functions:** 90%+ coverage
- **Overall project:** 70%+ coverage
- **UI code:** Best effort (GUI testing is complex)

---

## Documentation

### What to Document

- **Code:** Docstrings for public functions/classes
- **API:** Update API_DOCUMENTATION.md
- **User Guide:** Update USER_GUIDE.md for user-facing changes
- **README:** Update for major features
- **CHANGELOG:** Add entry for each release

### Documentation Style

- **Be clear and concise**
- **Use examples** where helpful
- **Include code samples** with proper formatting
- **Update existing docs** when making changes
- **Add screenshots** for UI changes

### Documentation Structure

```
docs/
├── API_DOCUMENTATION.md    # Technical API reference
├── USER_GUIDE.md          # End-user documentation
├── CONTRIBUTING.md        # This file
├── FAQ.md                 # Frequently asked questions
├── CHANGELOG.md           # Version history
└── images/                # Screenshots and diagrams
```

---

## Release Process

### Version Numbering

We follow [Semantic Versioning](https://semver.org/):

- `MAJOR.MINOR.PATCH` (e.g., `1.2.3`)
- **MAJOR:** Incompatible API changes
- **MINOR:** New features (backward compatible)
- **PATCH:** Bug fixes (backward compatible)

### Creating a Release

1. **Update version number** in relevant files
2. **Update CHANGELOG.md** with changes
3. **Create a git tag:**
   ```bash
   git tag -a v1.2.3 -m "Release version 1.2.3"
   git push origin v1.2.3
   ```
4. **Create GitHub release** with notes
5. **Update documentation** as needed

---

## Questions?

- 💬 [Open a discussion](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/discussions)
- 📧 Email the maintainers
- 🐛 [Open an issue](https://github.com/Zephyrus5929/Google-Photos-MetdaData-Fixer/issues)

---

## Recognition

Contributors will be recognized in:
- README.md contributors section
- CHANGELOG.md for significant contributions
- GitHub contributors page

---

Thank you for contributing! 🎉

Your efforts help make this tool better for everyone. Every contribution, no matter how small, is valuable and appreciated.
