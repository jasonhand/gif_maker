import subprocess
import os
import sys
import glob
import time

def check_ffmpeg_installed():
    """Return True if FFmpeg is installed and accessible in the system PATH."""
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
        return False

def get_file_size_mb(file_path):
    """Return the size of a file in megabytes, rounded to 1 decimal place."""
    try:
        size_bytes = os.path.getsize(file_path)
        size_mb = size_bytes / (1024 * 1024)
        return round(size_mb, 1)
    except OSError:
        return 0.0

def convert_mp4_to_gif(input_mp4_path, output_gif_path=None, palette_path="palette.png", fps=30, max_width=None, loop_count=0):
    """
    Convert a single MP4 to a high-quality GIF using FFmpeg's two-pass palette process:
    GIFs are capped at 256 colors, so generating a custom palette from the source video
    first (rather than using a fixed palette) gives noticeably better color reproduction.

    :param input_mp4_path: Path to the source MP4
    :param output_gif_path: Output path; auto-derived from the input name if None
    :param palette_path: Temp palette file path (deleted after use)
    :param fps: Output frame rate
    :param max_width: Max output width in pixels; None keeps original resolution
    :param loop_count: FFmpeg -loop value (-1=play once, 0=infinite, N=N+1 total plays)
    :return: True on success, False on failure
    """
    if not os.path.exists(input_mp4_path):
        print(f"Error: Input file '{input_mp4_path}' does not exist.")
        return False

    if not input_mp4_path.lower().endswith('.mp4'):
        print(f"Error: Input file must be an MP4 video file.")
        return False

    if output_gif_path is None:
        base_name = os.path.splitext(os.path.basename(input_mp4_path))[0]
        output_dir = os.path.dirname(input_mp4_path)
        if loop_count == -1:
            suffix = "_no_loop.gif"
        elif loop_count == 0:
            suffix = "_infinite_loop.gif"
        else:
            suffix = f"_{loop_count+1}x_loop.gif"
        output_gif_path = os.path.join(output_dir, f"{base_name}{suffix}")

    try:
        loop_desc = "non-looping" if loop_count == -1 else ("infinitely looping" if loop_count == 0 else f"{loop_count+1}x looping")
        print(f"Converting '{input_mp4_path}' to {loop_desc} GIF...")

        if max_width:
            scale_filter = f'fps={fps},scale={max_width}:-1:flags=lanczos'
        else:
            scale_filter = f'fps={fps},scale=-1:-1:flags=lanczos'

        print("Step 1: Generating high-quality color palette...")
        palette_cmd = [
            'ffmpeg',
            '-i', input_mp4_path,
            '-vf', f'{scale_filter},palettegen=stats_mode=full',
            '-y',
            palette_path
        ]
        subprocess.run(palette_cmd, check=True, capture_output=True)

        print("Step 2: Creating high-quality GIF...")
        gif_cmd = [
            'ffmpeg',
            '-i', input_mp4_path,
            '-i', palette_path,
            # sierra2_4a gives smoother color blending than default dithering when
            # dropping from millions of colors down to the 256-color palette above
            '-filter_complex', f'{scale_filter}[x];[x][1:v]paletteuse=dither=sierra2_4a',
            '-y',
            '-loop', str(loop_count),
            output_gif_path
        ]
        subprocess.run(gif_cmd, check=True, capture_output=True)

        print(f"✅ Success! {loop_desc.title()} GIF created: {output_gif_path}")
        return True

    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode(errors='replace').strip() if e.stderr else "(no output captured)"
        print(f"❌ Error during conversion: {e}")
        print(f"FFmpeg output:\n{stderr}")
        return False

    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

    finally:
        try:
            if os.path.exists(palette_path):
                os.remove(palette_path)
                print(f"Cleaned up temporary palette file: {palette_path}")
        except Exception as e:
            print(f"Warning: Could not remove palette file {palette_path}: {e}")

def process_directory(input_directory, fps=30, max_width=None, loop_count=0):
    """
    Batch-convert every MP4 in input_directory to a GIF, saving outputs to gif/.

    :param input_directory: Folder containing MP4 files
    :param fps: Frame rate for all GIFs
    :param max_width: Max output width in pixels for all GIFs
    :param loop_count: FFmpeg -loop value (-1=play once, 0=infinite, N=N+1 total plays)
    :return: Tuple of (successful_count, total_count)
    """
    mp4_pattern = os.path.join(input_directory, "*.mp4")
    mp4_files = glob.glob(mp4_pattern, recursive=False)

    if not mp4_files:
        print(f"❌ No MP4 files found in directory: {input_directory}")
        return 0, 0

    print(f"\n📋 Found {len(mp4_files)} MP4 file(s) to process:")
    total_size_mb = 0
    for i, mp4_file in enumerate(mp4_files, 1):
        filename = os.path.basename(mp4_file)
        size_mb = get_file_size_mb(mp4_file)
        total_size_mb += size_mb
        print(f"   {i}. {filename} ({size_mb} MB)")

    print(f"\n📊 Total input size: {round(total_size_mb, 1)} MB")
    print(f"💾 Output will be saved to: gif/")
    print("=" * 50)

    gif_directory = "gif"
    os.makedirs(gif_directory, exist_ok=True)
    print(f"📁 Created GIF output directory: {gif_directory}")

    successful_count = 0
    total_count = len(mp4_files)
    start_time = time.time()

    for i, mp4_file in enumerate(mp4_files, 1):
        filename = os.path.basename(mp4_file)
        base_name = os.path.splitext(filename)[0]

        if loop_count == -1:
            suffix = "_no_loop.gif"
        elif loop_count == 0:
            suffix = "_infinite_loop.gif"
        else:
            suffix = f"_{loop_count+1}x_loop.gif"
        output_gif = os.path.join(gif_directory, f"{base_name}{suffix}")

        if i > 1:
            elapsed_time = time.time() - start_time
            avg_time_per_file = elapsed_time / (i - 1)
            remaining_files = total_count - i + 1
            estimated_remaining = avg_time_per_file * remaining_files
            eta_minutes = int(estimated_remaining // 60)
            eta_seconds = int(estimated_remaining % 60)
            eta_text = f" (Est. {eta_minutes}m {eta_seconds}s remaining)"
        else:
            eta_text = ""

        print(f"\n🔄 [{i}/{total_count}] Processing: {filename}{eta_text}")
        file_size_mb = get_file_size_mb(mp4_file)
        print(f"   📏 Size: {file_size_mb} MB")

        # Per-file palette name avoids collisions if a previous file's cleanup failed
        palette_path = f"palette_{i}.png"

        file_start_time = time.time()
        success = convert_mp4_to_gif(
            mp4_file,
            output_gif,
            palette_path=palette_path,
            fps=fps,
            max_width=max_width,
            loop_count=loop_count
        )

        file_duration = time.time() - file_start_time
        duration_minutes = int(file_duration // 60)
        duration_seconds = int(file_duration % 60)

        if success:
            successful_count += 1
            output_size_mb = get_file_size_mb(output_gif)
            output_filename = os.path.basename(output_gif)
            print(f"✅ Completed: {output_filename} ({output_size_mb} MB)")
            print(f"   ⏱️  Processing time: {duration_minutes}m {duration_seconds}s")
        else:
            print(f"❌ Failed: {filename}")
            print(f"   ⏱️  Time spent: {duration_minutes}m {duration_seconds}s")

    return successful_count, total_count

def main():
    """Interactive entry point: prompts for quality/loop settings, then batch-converts mp4/ to gif/."""
    print("🎬 MP4 to GIF Batch Converter with Loop Control")
    print("=" * 50)
    print()
    print("Built w/ <3 by:")
    print(" _____       __                           __     ")
    print("/\\___ \\     /\\ \\                         /\\ \\    ")
    print("\\/__/\\ \\  __\\ \\ \\___      __      ___    \\_\\ \\   ")
    print("   _\\ \\ \\/\\_\\\\ \\  _ `\\  /'__`\\  /' _ `\\  /'_` \\  ")
    print("  /\\ \\_\\ \\/_/_\\ \\ \\ \\ \\/\\ \\L\\.\\_/\\ \\/\\ \\/\\ \\L\\ \\ ")
    print("  \\ \\____/ /\\_\\\\ \\_\\ \\_\\ \\__/.\\_\\ \\_\\ \\_\\ \\___,_\\")
    print("   \\/___/  \\/_/ \\/_/\\/_/\\/__/\\/_/\\/_/\\/_/\\/__,_ /")
    print("                                                 ")
    print("                                                 ")
    print()

    print("🔍 Checking if FFmpeg is installed...")
    if not check_ffmpeg_installed():
        print("❌ Error: FFmpeg is not installed or not found in your system PATH.")
        print("\n📋 To install FFmpeg:")
        print("   • macOS: brew install ffmpeg")
        print("   • Windows: Download from https://ffmpeg.org/download.html")
        print("   • Linux: sudo apt install ffmpeg")
        print("\nPlease install FFmpeg and try again.")
        sys.exit(1)
    else:
        print("✅ FFmpeg found! Ready to convert videos.")
        print()

    input_path = "mp4"

    print(f"🔍 Looking for MP4 files in the 'mp4' directory...")

    if not os.path.exists(input_path):
        print(f"❌ Error: The 'mp4' directory does not exist.")
        print("📋 Instructions:")
        print("1. Create a folder named 'mp4' in the same location as this script")
        print("2. Put your MP4 video files inside that folder")
        print("3. Run this script again")
        sys.exit(1)

    if not os.path.isdir(input_path):
        print(f"❌ Error: 'mp4' exists but is not a directory.")
        print("💡 Please make sure 'mp4' is a folder, not a file.")
        sys.exit(1)

    print(f"\n📂 Processing directory: {input_path}")
    print("\n🎨 Quality Settings:")
    print("1. Max Quality (30 fps, original resolution) - Largest files")
    print("2. High Quality (30 fps, max 1080p width) - Large files")
    print("3. Balanced (15 fps, max 720p width) - Medium files")
    print("4. Compact (10 fps, max 480p width) - Smaller files")
    print("5. Cancel/Exit - Stop the program")

    quality_choice = input("Choose quality preset (1-5) or press Enter for Max Quality: ").strip()

    if quality_choice == "2":
        fps, max_width = 30, 1080
        print("Using High Quality settings")
    elif quality_choice == "3":
        fps, max_width = 15, 720
        print("Using Balanced quality settings")
    elif quality_choice == "4":
        fps, max_width = 10, 480
        print("Using Compact quality settings")
    elif quality_choice == "5":
        print("👋 Goodbye! Thanks for using the converter.")
        sys.exit(0)
    else:
        fps, max_width = 30, None
        print("Using Max Quality settings")

    print("\n🔄 Loop Settings:")
    print("1. Play once (no loop) - GIF plays once and stops")
    print("2. Loop 2 times - GIF plays 2 times then stops")
    print("3. Loop 5 times - GIF plays 5 times then stops")
    print("4. Loop 10 times - GIF plays 10 times then stops")
    print("5. Loop infinitely - GIF loops continuously")

    loop_choice = input("Choose loop setting (1-5) or press Enter for play once: ").strip()

    # FFmpeg's -loop flag: -1 plays once, 0 loops infinitely, N plays N+1 times total
    if loop_choice == "2":
        loop_count = 1
        print("Using 2x loop setting")
    elif loop_choice == "3":
        loop_count = 4
        print("Using 5x loop setting")
    elif loop_choice == "4":
        loop_count = 9
        print("Using 10x loop setting")
    elif loop_choice == "5":
        loop_count = 0
        print("Using infinite loop setting")
    else:
        loop_count = -1
        print("Using play once (no loop) setting")

    print("\n" + "=" * 50)
    print("📋 PREVIEW: Scanning files before conversion...")

    mp4_pattern = os.path.join(input_path, "*.mp4")
    mp4_files = glob.glob(mp4_pattern, recursive=False)

    if not mp4_files:
        print(f"❌ No MP4 files found in the '{input_path}' directory.")
        print("💡 Add some MP4 files and try again!")
        sys.exit(1)

    print(f"\n📋 Found {len(mp4_files)} MP4 file(s) to process:")
    total_size_mb = 0
    for i, mp4_file in enumerate(mp4_files, 1):
        filename = os.path.basename(mp4_file)
        size_mb = get_file_size_mb(mp4_file)
        total_size_mb += size_mb
        print(f"   {i}. {filename} ({size_mb} MB)")

    print(f"\n📊 Total input size: {round(total_size_mb, 1)} MB")

    width_text = f"max {max_width}px width" if max_width else "original resolution"
    loop_text = "play once" if loop_count == -1 else ("infinite loop" if loop_count == 0 else f"{loop_count+1}x loop")
    print(f"⚙️  Selected settings: {fps} fps, {width_text}, {loop_text}")
    print(f"💾 Output directory: gif/")

    print("\n" + "=" * 50)
    confirm = input("🚀 Ready to start conversion? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        print("👋 Conversion cancelled. Goodbye!")
        sys.exit(0)

    print("🎬 Starting batch conversion...")
    print("=" * 50)

    successful, total = process_directory(input_path, fps=fps, max_width=max_width, loop_count=loop_count)

    print("\n" + "=" * 50)
    print(f"🎉 Batch conversion complete!")
    print(f"✅ Successfully converted: {successful}/{total} files")

    if successful < total:
        print(f"❌ Failed conversions: {total - successful}")

    if successful > 0:
        print(f"📁 GIF files saved to: gif/")

    if successful == 0:
        sys.exit(1)

if __name__ == "__main__":
    main()
