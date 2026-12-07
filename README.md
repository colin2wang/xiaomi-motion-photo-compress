# Xiaomi Motion Photo Compressor

![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white) ![FFmpeg](https://img.shields.io/badge/FFmpeg-9+-green?logo=ffmpeg&logoColor=white) ![uv](https://img.shields.io/badge/uv-0.13+-black)

Batch-compress **Xiaomi motion photos** (dynamic photos) while keeping them valid motion photos: the embedded video is re-encoded with ffmpeg, and the XMP video-length metadata is patched to match.

A Xiaomi motion photo is a single `.jpg` file: a JPEG image followed by an MP4 appended at the end, with the video's byte length recorded in the file's XMP metadata (`MicroVideoOffset` / `Item:Length`). For every input file this tool:

1. Splits the file into its JPEG and trailing MP4 parts using the XMP-recorded length (the split point is validated against an `ftyp` box).
2. Re-encodes the video with ffmpeg — scaled to the configured height; H.265 sources go to libx265 (tag `hvc1`), everything else to libx264; audio is copied. If the result is not smaller than the original, the original video is kept.
3. Optionally re-compresses the JPEG at the configured quality (the original XMP segment is carried over untouched).
4. Patches only the XMP video-length number, so the output stays a valid motion photo.
5. Verifies every output (ffprobe on the video part + JPEG decode check) and reports the before/after sizes.

## Requirements

- Python 3.13+, with the project managed by [uv](https://docs.astral.sh/uv/) (install: https://docs.astral.sh/uv/getting-started/installation/)
- `ffmpeg` and `ffprobe` on your `PATH` (5.0+; tested with 9.0)
- Python packages: `pillow` and `pyyaml` — installed automatically by uv

## Usage

All parameters live in [`config.yml`](config.yml); the program takes **no command-line arguments**:

```powershell
uv run python src/main.py
# or, on Windows PowerShell:
uv run .\src\main.py
```

Point `input_dir` at the folder containing your motion photos. Each processed file is written next to its source as `<name><suffix>.jpg` (e.g. `IMG_1234_compressed.jpg`). Sources are never overwritten, and files that already carry the suffix are skipped — re-running is safe.

## Configuration

The `config.yml` shipped with this repo scans the `images/` folder. Available keys:

```yaml
# folder to scan (relative to the directory you run the command from)
input_dir: images

# JPEG re-compression quality, 1-100; empty = don't touch the JPEG (video only, most conservative)
jpeg_quality:

# target video height in pixels (never scales above the original height)
video_height: 720

# video encoder CRF (18-32 typical; lower = sharper, larger file)
video_crf: 26

# suffix appended to output file names
output_suffix: _compressed

# glob of files to process inside input_dir
input_pattern: "*.jpg"
```

Config discovery order: `./config.yml` → project-root `config.yml` → built-in defaults. Unknown keys or invalid values are reported with a clear error message.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | all files processed successfully |
| 1 | at least one file failed, or no matching files found |
| 2 | input directory does not exist |

## Project structure

```
config.yml                            # all runtime parameters
src/
  main.py                             # zero-argument entry point
  xiaomi_motion_photo_compress/
    cli.py          # config loading, directory batch loop, summary report
    config.py       # AppConfig dataclass, YAML loading, validation
    core.py         # split / verify / single-file compression flow
    jpeg.py         # JPEG segment parsing, XMP length patching
    video.py        # ffprobe / ffmpeg video re-encoding
```
