# Changelog

All notable changes to MaxClipper will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v16.0.0] - 2026-12-02

### Added
- **MIT License** cleaned: Copyright 2026 Muhammad Ahmed (4hmed1), Rockstar/GTA disclaimers removed
- **README.md** rewritten from scratch: viral open-source flagship formatting, badges, tagline, features, architecture diagram, prerequisites, project structure
- **pyproject.toml** version upgraded to `16.0.0`
- **requirements.txt** cleaned and aligned with pyproject.toml (13 clean dependencies)
- **.gitignore** optimized: excludes venv/, .env, .venv/, __pycache__/, outputs/, logs/, temp files
- **CONTRIBUTING.md** updated: clear fork/branch/test/PR workflow, development ground rules
- **CHANGELOG.md** created (this file)

### Changed
- **Branding normalized**: All references unified to "MaxClipper" — ClipForge and GTA 6 references removed
- **LICENSE**: Simplified to pure MIT License without unofficial tool disclaimers
- **app/brand.py**: APP_DISCLAIMER updated, Rockstar/Take-Two affiliation removed
- **LICENSE**: Removed "IMPORTANT DISCLAIMER" section about Rockstar Games, Take-Two, and GTA 6

### Fixed
- **License header** copyright year set to 2026 under Muhammad Ahmed (4hmed1)
- **README.md badges**: License (MIT), Release (v16.0.0), Python (3.10+), GitHub Stars/Forks
- **.gitignore**: Added explicit .venv/, .env, and temp file exclusions

### Deprecated
- None

### Removed
- ClipForge references throughout the codebase
- GTA 6 stream clip references in docs/internal/
- Rockstar Games / Take-Two affiliation disclaimers from LICENSE and brand.py
- Unofficial tool disclaimers that violated open-source standards

### Security
- None

## [v15.x.x] - Previous release series
- Please refer to the git tags for previous versions.