# PackIt

> **Organize. Archive. Verify.**
> A zero-dependency, native Windows (and cross-platform) tool that turns any messy folder into clean, time-grouped ZIP archives with searchable inventories and integrity checks.

---

## Table of Contents

- [The Problem](#the-problem)
- [The Idea](#the-idea)
- [What PackIt Does](#what-packit-does)
- [Features](#features)
- [Screenshots](#screenshots)
- [Download](#download)
- [Quick Start](#quick-start)
- [CLI Usage](#cli-usage)
- [GUI Usage](#gui-usage)
- [Configuration](#configuration)
- [Inventories](#inventories)
- [Integrity & Verification](#integrity--verification)
- [Building from Source](#building-from-source)
- [GitHub Actions / CI Release](#github-actions--ci-release)
- [Project Structure](#project-structure)
- [License](#license)

---

## The Problem

Over time, any `Downloads`, `Desktop`, or project folder becomes a chaotic heap of files:
- Hundreds or thousands of files with no structure.
- Mixed file types, dates, and projects.
- Duplicates and forgotten temporary files.
- No easy way to know what is where when you need to retrieve something later.

Manually sorting this is tedious, error-prone, and nobody wants to do it.

## The Idea

PackIt was born from the need to **safely compact** a cluttered folder without losing anything. The core insight:

> **Files already carry their own organization: time.**

Instead of asking the user to manually categorize every file, PackIt groups them by **date** (day, week, month, or year) into neat ZIP archives. It then generates a **searchable inventory** (CSV, JSON, TXT, HTML) so you can instantly find which archive contains any file.

Everything is **local, deterministic, and fully transparent** — no AI, no cloud, no guessing.

## What PackIt Does

1. **Scans** a source folder recursively.
2. **Groups** files by their modification date using your chosen granularity.
3. **Creates** ZIP archives with smart naming (e.g., `packit_2025-W38.zip`).
4. **Generates** inventories telling you exactly where every file landed.
5. **Verifies** integrity using CRC32, MD5, or SHA256.
6. **Packages** everything into a single meta-ZIP if you want one final bundle.

## Features

| Feature | Description |
|---------|-------------|
| **Time grouping** | Day, ISO week, month, year, or no grouping at all |
| **Smart merging** | Small groups automatically merge into "Misc" archives to avoid 1000 tiny ZIPs |
| **Multiple hashes** | None, CRC32 (fast), MD5, SHA256 (secure) |
| **Live inventories** | CSV, JSON, TXT, and a searchable HTML table |
| **Exclusions** | Glob patterns to skip temp files, caches, etc. |
| **Dry-run** | Preview exactly what will happen without touching any file |
| **Meta-package** | One final ZIP containing all archives + inventories |
| **GUI + CLI** | Native Windows GUI for point-and-click, full CLI for scripting |
| **Config profiles** | Save and load JSON presets |
| **Zero external dependencies** | Pure Python + Tkinter (no pip install needed for the `.exe`) |

## Screenshots

### Native Windows GUI
A clean, single-window interface:
- Source / Destination folder pickers
- Granularity, hash, and threshold controls
- Checkboxes for inventory formats
- Live progress bar and scrollable log
- Dry-Run and Run buttons

### HTML Inventory
Open `packit_Inventory.html` in any browser and use the live search box to filter by filename, date, or ZIP container.

## Download

Grab the latest pre-built Windows executable from the [Releases](../../releases) page:

```
packit.exe
```

No installation required. Double-click for GUI, or run from Command Prompt / PowerShell.

## Quick Start

### 1. GUI (easiest)

```powershell
# Just double-click packit.exe, or run without arguments:
.\packit.exe
```

1. Click **Browse...** next to **Source** and pick your folder.
2. Click **Browse...** next to **Destination** and pick where archives will go.
3. Choose **Granularity** (e.g., `week`).
4. Choose **Hash** (e.g., `crc32`).
5. Check the **Inventory Formats** you want.
6. Click **Dry Run** to preview, then **Run Archive** to execute.

### 2. CLI (automation)

```powershell
# Archive Downloads by week, with CRC32 verification
.\packit.exe --source "C:\Users\Me\Downloads" `
             --destination "D:\Backup\Downloads_Archive" `
             --granularity week `
             --hash crc32 `
             --inventory csv json html `
             --meta-package
```

## CLI Usage

```text
usage: packit [-h] [--source SOURCE] [--destination DESTINATION]
              [--prefix PREFIX] [--granularity {none,day,week,month,year}]
              [--threshold-files THRESHOLD_FILES]
              [--threshold-size THRESHOLD_SIZE]
              [--hash {none,crc32,md5,sha256}]
              [--inventory [{csv,json,txt,html,none} ...]]
              [--meta-package] [--dry-run] [--exclude EXCLUDE [EXCLUDE ...]]
              [--config CONFIG] [--save-config SAVE_CONFIG] [--gui]

PackIt - Organized archive tool. Run without arguments to launch GUI.

options:
  -h, --help            show this help message and exit
  --source SOURCE, -s SOURCE
                        Source folder to archive
  --destination DESTINATION, -d DESTINATION
                        Destination folder for ZIPs
  --prefix PREFIX, -p PREFIX
                        ZIP name prefix (default: packit)
  --granularity {none,day,week,month,year}, -g {none,day,week,month,year}
                        Grouping granularity (default: week)
  --threshold-files THRESHOLD_FILES
                        Min files for a standalone ZIP (default: 10)
  --threshold-size THRESHOLD_SIZE
                        Min size in MB for a standalone ZIP (default: 50)
  --hash {none,crc32,md5,sha256}
                        Integrity hash algorithm (default: crc32)
  --inventory [{csv,json,txt,html,none} ...]
                        Inventory output formats (default: csv json)
  --meta-package        Create a final ZIP containing everything
  --dry-run             Simulate without creating files
  --exclude EXCLUDE [EXCLUDE ...]
                        Glob patterns to skip (e.g., *.tmp node_modules/**)
  --config CONFIG       Load configuration from JSON file
  --save-config SAVE_CONFIG
                        Save configuration to JSON file
  --gui                 Force GUI mode
```

### Example commands

```powershell
# Dry-run preview (no files created)
.\packit.exe -s "C:\Users\Me\Downloads" -d "D:\Backup" --dry-run

# Archive by month, exclude temp files, save a config profile
.\packit.exe -s "C:\Users\Me\Downloads" -d "D:\Backup" `
             --granularity month `
             --exclude "*.tmp" "*.bak" "~$*" `
             --save-config "monthly_backup.json"

# Re-run from saved config
.\packit.exe --config "monthly_backup.json"

# No grouping: one giant ZIP + SHA256 verification
.\packit.exe -s "C:\Users\Me\Downloads" -d "D:\Backup" `
             --granularity none `
             --hash sha256
```

## Configuration

PackIt can save and load JSON profiles. Example `my_config.json`:

```json
{
  "source": "C:\\Users\\Me\\Downloads",
  "destination": "D:\\Backup",
  "prefix": "downloads",
  "granularity": "week",
  "threshold_files": 10,
  "threshold_size_mb": 50,
  "hash_algo": "crc32",
  "inventory_formats": ["csv", "json", "html"],
  "meta_package": true,
  "dry_run": false,
  "excludes": ["*.tmp", "*.bak", "~$*"]
}
```

Load it:
```powershell
.\packit.exe --config my_config.json
```

## Inventories

After a run, you get one or more inventory files in the destination folder:

| Format | File | Best for |
|--------|------|----------|
| CSV | `packit_Inventory.csv` | Excel, spreadsheet filters |
| JSON | `packit_Inventory.json` | Scripts, programmatic access |
| TXT | `packit_Inventory.txt` | Quick reading in any text editor |
| HTML | `packit_Inventory.html` | Browser, live search by filename/date |

The CSV contains these columns:
- `filename` — file name
- `extension` — file extension
- `size_bytes` — original size
- `hash` — integrity hash (if enabled)
- `modified` — last modification date
- `created` — creation date
- `relative_path` — path inside the source folder
- `group_key` — time bucket (e.g., `2025-W38`)
- `zip_name` — which ZIP archive contains this file

## Integrity & Verification

PackIt computes a hash for every file **before** archiving and verifies it **after** by reading the ZIP back.

| Algorithm | Speed | Security | Use case |
|-----------|-------|----------|----------|
| `none` | Fastest | None | Trust filesystem |
| `crc32` | Fast | Basic | Default; great for ZIP integrity |
| `md5` | Medium | Medium | General file verification |
| `sha256` | Slow | High | Cryptographic guarantee |

If a hash mismatch is detected, the log will show exactly which file failed.

## Building from Source

Requires **Python 3.10+** and **PyInstaller**.

```bash
# Clone or download the repo
cd packit

# Install build dependency
pip install pyinstaller

# Build the .exe
python build.py
```

The executable appears at:
```
dist/packit.exe
```

### Running tests

```bash
python -m unittest tests.test_archiver -v
```

## GitHub Actions / CI Release

The repository includes `.github/workflows/release.yml`. Every time you push a tag starting with `v`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

GitHub Actions will:
1. Spin up a Windows runner
2. Install Python + PyInstaller
3. Build `packit.exe`
4. Attach it automatically to a new **Release**

You can also manually upload `dist/packit.exe` to any release.

## Project Structure

```
packit/
  src/
    __init__.py              # Package marker
    packit.py                # Entry point (GUI fallback)
    archiver.py              # Core logic: scan, group, zip, verify
    cli.py                   # Command-line argument parsing
    gui.py                   # Native Tkinter interface
    config.py                # JSON profile save/load
  tests/
    test_archiver.py         # Unit tests
  .github/
    workflows/
      release.yml            # Auto-build .exe on tag push
  build.py                  # Local PyInstaller build script
  requirements.txt          # Build dependencies
  .gitignore
  LICENSE                   # MIT
  README.md                 # This file
```

## License

MIT License — see [LICENSE](LICENSE) for details.

Use it, modify it, ship it. No attribution required, but a star on GitHub is always appreciated.

---

**Made with precision, not magic.** No AI, no cloud, no telemetry — just clean Python and your own files.
