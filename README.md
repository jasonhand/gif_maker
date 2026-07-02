# VidsToGif

A Python utility for batch converting MP4 video files to high-quality GIF files using FFmpeg.

## Features

- Batch processes entire directories of MP4 files
- Creates high-quality GIFs using optimized color palettes
- Configurable looping: play once, loop a set number of times, or loop infinitely
- Multiple quality presets for different file size needs
- Automatic output organization in `gif/` subdirectory
- Clean temporary file handling

## Prerequisites

**FFmpeg** must be installed and accessible in your system PATH.

### Install FFmpeg

**macOS (using Homebrew):**
```bash
brew install ffmpeg
```

**Windows:**
1. Download from https://ffmpeg.org/download.html
2. Add to your system PATH

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install ffmpeg
```

## Installation

1. Clone or download this repository
2. Ensure Python 3.6+ is installed
3. No additional Python packages required (uses only standard library)

## Setup

1. **Place your MP4 files**: If one doesn't exist, create a folder named `mp4` in the same directory as the script
2. **Add your videos**: Put all your MP4 video files inside the `mp4` folder
3. **Run the script**: Execute the Python script - it will automatically find and process all MP4s

## The Command to Run

Simply run the script - it will automatically look for MP4 files in the `mp4` directory:

```bash
python convert.py
```

### Directory Structure
```
VidsToGif/
├── convert.py                # The main script
├── mp4/                      # Put your MP4 files here
│   ├── video1.mp4
│   ├── video2.mp4
│   └── video3.mp4
└── gif/                      # Output GIFs appear here (auto-created)
    ├── video1_no_loop.gif
    ├── video2_infinite_loop.gif
    └── video3_5x_loop.gif
```

The script will:
1. Check for MP4 files in the `mp4` directory
2. Prompt you to choose a quality preset and a loop setting
3. Convert all MP4s to GIFs and save them in the `gif` directory

The output filename suffix reflects the loop setting chosen: `_no_loop`, `_infinite_loop`, or `_Nx_loop` (e.g. `_5x_loop`).

## Quality Presets

| Preset | FPS | Max Width | File Size | Best For |
|--------|-----|-----------|-----------|----------|
| **Max Quality** | 30 | Original | Largest | Highest quality, unlimited file size |
| **High Quality** | 30 | 1080p | Large | Good balance for HD content |
| **Balanced** | 15 | 720p | Medium | General purpose, reasonable file sizes |
| **Compact** | 10 | 480p | Small | Web sharing, limited bandwidth |

## Output

- Input: `mp4/video.mp4` → Output: `gif/video_no_loop.gif` (or `_infinite_loop.gif` / `_Nx_loop.gif`, depending on the loop setting chosen)
- All GIFs are automatically saved to a `gif/` directory (created automatically)
- Original MP4 files remain unchanged in the `mp4/` directory

## Example Workflow

1. **Before**: Put your MP4 files in the `mp4` folder
2. **Run**: `python convert.py`
3. **After**: Find your GIFs in the `gif` folder


## Technical Details

The conversion uses FFmpeg's two-pass process for optimal quality:
1. **Palette Generation**: Creates an optimized color palette from the source video
2. **GIF Creation**: Uses the custom palette with high-quality dithering

Key FFmpeg parameters:
- `palettegen=stats_mode=full` for comprehensive palette analysis
- `paletteuse=dither=sierra2_4a` for superior dithering
- `-loop` controls playback: `-1` plays once, `0` loops infinitely, and any other value `N` plays the GIF `N+1` times total

## Troubleshooting

**"The 'mp4' directory does not exist" error:**
- Create a folder named `mp4` in the same directory as the script
- Put your MP4 video files inside that folder

**"No MP4 files found" error:**
- Make sure your video files have the `.mp4` extension
- Check that files are directly in the `mp4` folder (not in subfolders)

**"FFmpeg not found" error:**
- Ensure FFmpeg is installed and in your system PATH
- Test with `ffmpeg -version` in your terminal

**Large file sizes:**
- Use lower quality presets (Balanced or Compact)
- Consider shorter video clips for GIF conversion

**Memory issues with large videos:**
- Process videos individually rather than large batches
- Use Compact preset for very large source files

## License

This project is open source and available under the MIT License.