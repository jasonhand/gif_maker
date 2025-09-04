# Import required Python modules for file operations and system interaction
import subprocess  # Used to run external commands (FFmpeg) from Python
import os          # Used for file and directory operations
import sys         # Used for system-specific parameters and functions
import glob        # Used for finding files matching patterns (like *.mp4)
import time        # Used for timing operations and progress tracking

def check_ffmpeg_installed():
    """
    Check if FFmpeg is installed and accessible in the system PATH.
    This prevents confusing errors later if FFmpeg is missing.
    
    :return: True if FFmpeg is found, False otherwise
    """
    try:
        # Try to run 'ffmpeg -version' to see if it's installed
        # capture_output=True prevents any output from showing
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
        return result.returncode == 0  # Return True if command succeeded
    except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
        # If any error occurs (file not found, timeout, etc.), FFmpeg isn't available
        return False

def get_file_size_mb(file_path):
    """
    Get the size of a file in megabytes for user-friendly display.
    
    :param file_path: Path to the file
    :return: File size in MB as a float, rounded to 1 decimal place
    """
    try:
        size_bytes = os.path.getsize(file_path)
        size_mb = size_bytes / (1024 * 1024)  # Convert bytes to MB
        return round(size_mb, 1)
    except OSError:
        return 0.0  # Return 0 if file can't be accessed

def convert_mp4_to_gif(input_mp4_path, output_gif_path=None, palette_path="palette.png", fps=30, max_width=None, loop_count=0):
    """
    This is the core function that converts a single MP4 video file to a high-quality GIF.
    
    The conversion process uses FFmpeg (a powerful video processing tool) in two steps:
    1. First, we generate a custom color palette from the video for best quality
    2. Then, we create the GIF using that palette with advanced dithering
    
    Why two steps? GIFs can only display 256 colors max, but videos have millions.
    By creating a custom palette first, we get much better color representation.

    :param input_mp4_path: Full path to the MP4 video file we want to convert
    :param output_gif_path: Where to save the GIF. If None, we'll create the name automatically
    :param palette_path: Temporary file name for the color palette (gets deleted after use)
    :param fps: Frames per second - higher = smoother animation but bigger file size
    :param max_width: Maximum width in pixels. None = keep original size
    :param loop_count: Loop parameter for FFmpeg (-1=once, 0=infinite, N=N+1 total plays)
    :return: True if conversion succeeded, False if it failed
    """
    # STEP 1: Safety checks before we start processing
    # Check if the file actually exists on the computer
    if not os.path.exists(input_mp4_path):
        print(f"Error: Input file '{input_mp4_path}' does not exist.")
        return False  # Exit this function and report failure
    
    # Make sure the file is actually an MP4 by checking its extension
    # .lower() converts to lowercase so "VIDEO.MP4" becomes "video.mp4"
    if not input_mp4_path.lower().endswith('.mp4'):
        print(f"Error: Input file must be an MP4 video file.")
        return False  # Exit this function and report failure
    
    # STEP 2: Figure out where to save the GIF file
    if output_gif_path is None:
        # If no output path was specified, create one automatically
        # Example: "/home/user/video.mp4" becomes "video"
        base_name = os.path.splitext(os.path.basename(input_mp4_path))[0]
        # Get the directory where the original MP4 is located
        output_dir = os.path.dirname(input_mp4_path)
        # Combine directory + filename + suffix based on loop setting
        if loop_count == -1:
            suffix = "_no_loop.gif"
        elif loop_count == 0:
            suffix = "_infinite_loop.gif"
        else:
            suffix = f"_{loop_count+1}x_loop.gif"
        output_gif_path = os.path.join(output_dir, f"{base_name}{suffix}")
    
    try:
        # The 'try' block handles errors that might occur during conversion
        loop_desc = "non-looping" if loop_count == -1 else ("infinitely looping" if loop_count == 0 else f"{loop_count+1}x looping")
        print(f"Converting '{input_mp4_path}' to {loop_desc} GIF...")
        
        # STEP 3: Build the scaling and frame rate settings for FFmpeg
        if max_width:
            # If user specified a maximum width, scale video to that width
            # The "-1" means "keep aspect ratio" - FFmpeg calculates height automatically
            # "lanczos" is a high-quality scaling algorithm (better than simple resizing)
            scale_filter = f'fps={fps},scale={max_width}:-1:flags=lanczos'
        else:
            # No width limit - keep original resolution but still apply fps and lanczos
            scale_filter = f'fps={fps},scale=-1:-1:flags=lanczos'
        
        # STEP 4: Generate a custom color palette from the video
        # This is crucial for high-quality GIFs!
        print("Step 1: Generating high-quality color palette...")
        
        # Build the FFmpeg command as a list (safer than a single string)
        palette_cmd = [
            'ffmpeg',                    # The program we're calling
            '-i', input_mp4_path,        # Input file (-i flag means "input")
            '-vf', f'{scale_filter},palettegen=stats_mode=full',  # Video filters
            '-y',                        # Overwrite existing files without asking
            palette_path                 # Output file (our temporary palette)
        ]
        
        # Explanation of the video filter (-vf):
        # - scale_filter: Resize and set frame rate as determined above
        # - palettegen: Analyze the video and create an optimal 256-color palette
        # - stats_mode=full: Use comprehensive analysis for best color selection
        
        # Run the FFmpeg command and wait for it to complete
        # check=True means "stop if this command fails"
        # capture_output=True means "don't show FFmpeg's output messages"
        subprocess.run(palette_cmd, check=True, capture_output=True)
        
        # STEP 5: Create the actual GIF using our custom palette
        print("Step 2: Creating high-quality non-looping GIF...")
        
        gif_cmd = [
            'ffmpeg',
            '-i', input_mp4_path,        # First input: the original MP4 video
            '-i', palette_path,          # Second input: our custom color palette
            '-filter_complex', f'{scale_filter}[x];[x][1:v]paletteuse=dither=sierra2_4a',
            '-y',                        # Overwrite existing files without asking
            '-loop', str(loop_count),    # Loop count: -1=once, 0=infinite, N=N+1 total plays
            output_gif_path              # Final output file
        ]
        
        # Explanation of the complex filter:
        # 1. scale_filter[x] - Apply scaling/fps to video, call result "x"
        # 2. [x][1:v]paletteuse - Take video "x" and palette (input #1), combine them
        # 3. dither=sierra2_4a - Use high-quality dithering to blend colors smoothly
        #    (Dithering helps when converting from millions of colors to just 256)
        
        # Run the second FFmpeg command to create the final GIF
        subprocess.run(gif_cmd, check=True, capture_output=True)
        
        # If we get here, both FFmpeg commands succeeded!
        print(f"✅ Success! {loop_desc.title()} GIF created: {output_gif_path}")
        return True  # Report success to whoever called this function
        
    except subprocess.CalledProcessError as e:
        # This happens when FFmpeg fails (returns an error code)
        print(f"❌ Error during conversion: {e}")
        print("Make sure FFmpeg is installed and accessible in your PATH.")
        return False  # Report failure
        
    except Exception as e:
        # This catches any other unexpected errors
        print(f"❌ Unexpected error: {e}")
        return False  # Report failure
        
    finally:
        # The 'finally' block always runs, even if there was an error
        # We use it to clean up temporary files
        try:
            # Check if the palette file was created and delete it
            if os.path.exists(palette_path):
                os.remove(palette_path)  # Delete the temporary file
                print(f"Cleaned up temporary palette file: {palette_path}")
        except Exception as e:
            # If we can't delete the file, warn but don't crash
            print(f"Warning: Could not remove palette file {palette_path}: {e}")

def process_directory(input_directory, fps=30, max_width=None, loop_count=0):
    """
    This function handles batch processing - converting ALL MP4 files in a directory.
    
    It will:
    1. Search for all .mp4 files in the given directory
    2. Create a 'gif' subdirectory to organize the output
    3. Convert each MP4 to GIF using the settings provided (quality and loop count)
    4. Keep track of successes and failures
    5. Report a summary at the end
    
    :param input_directory: Path to folder containing MP4 files
    :param fps: Frame rate for all GIFs (frames per second)
    :param max_width: Maximum width in pixels for all GIFs
    :param loop_count: Loop parameter for FFmpeg (-1=once, 0=infinite, N=N+1 total plays)
    :return: Tuple of (how_many_succeeded, how_many_total)
    """
    # STEP 1: Find all MP4 files in the directory
    # Create a search pattern: "/path/to/directory/*.mp4"
    mp4_pattern = os.path.join(input_directory, "*.mp4")
    # glob.glob finds all files matching the pattern (like "video1.mp4", "movie.mp4", etc.)
    # recursive=False means don't search in subdirectories
    mp4_files = glob.glob(mp4_pattern, recursive=False)
    
    # If no MP4 files were found, there's nothing to do
    if not mp4_files:
        print(f"❌ No MP4 files found in directory: {input_directory}")
        return 0, 0  # Return (0 successful, 0 total)
    
    # STEP 1.5: Show preview of files and their sizes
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
    
    # STEP 2: Create a 'gif' directory at the root level (same level as mp4 directory)
    # This keeps the output organized but separate from the input
    gif_directory = "gif"
    # makedirs creates the directory (and any parent directories needed)
    # exist_ok=True means "don't error if the directory already exists"
    os.makedirs(gif_directory, exist_ok=True)
    print(f"📁 Created GIF output directory: {gif_directory}")
    
    # STEP 3: Initialize counters to track our progress
    successful_count = 0           # How many conversions worked
    total_count = len(mp4_files)   # Total number of MP4 files found
    start_time = time.time()       # Record when we started for time estimates
    
    # STEP 4: Process each MP4 file one by one
    # enumerate gives us both the index (i) and the item (mp4_file)
    # Starting from 1 makes the progress counter more user-friendly
    for i, mp4_file in enumerate(mp4_files, 1):
        # Extract just the filename from the full path
        # Example: "/home/user/vacation.mp4" becomes "vacation.mp4"
        filename = os.path.basename(mp4_file)
        
        # Remove the .mp4 extension to get the base name
        # Example: "vacation.mp4" becomes "vacation"
        base_name = os.path.splitext(filename)[0]
        
        # Create the output path in our gif directory with appropriate suffix
        if loop_count == -1:
            suffix = "_no_loop.gif"
        elif loop_count == 0:
            suffix = "_infinite_loop.gif"
        else:
            suffix = f"_{loop_count+1}x_loop.gif"
        output_gif = os.path.join(gif_directory, f"{base_name}{suffix}")
        
        # Calculate estimated time remaining based on completed files
        if i > 1:  # Only show estimate after first file is done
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
        
        # Create a unique palette filename for each conversion
        # This prevents conflicts if multiple conversions run simultaneously
        palette_path = f"palette_{i}.png"
        
        # Record start time for this individual file
        file_start_time = time.time()
        
        # Call our main conversion function for this MP4 file
        success = convert_mp4_to_gif(
            mp4_file,                    # Input: path to the MP4 file
            output_gif,                  # Output: where to save the GIF
            palette_path=palette_path,   # Temporary palette file name
            fps=fps,                     # Frame rate setting
            max_width=max_width,         # Width limit setting
            loop_count=loop_count        # Loop count setting
        )
        
        # Calculate how long this file took to process
        file_duration = time.time() - file_start_time
        duration_minutes = int(file_duration // 60)
        duration_seconds = int(file_duration % 60)
        
        # Check if the conversion worked and update our counters
        if success:
            successful_count += 1  # Increment success counter
            output_size_mb = get_file_size_mb(output_gif)
            output_filename = os.path.basename(output_gif)
            print(f"✅ Completed: {output_filename} ({output_size_mb} MB)")
            print(f"   ⏱️  Processing time: {duration_minutes}m {duration_seconds}s")
        else:
            print(f"❌ Failed: {filename}")
            print(f"   ⏱️  Time spent: {duration_minutes}m {duration_seconds}s")
            # Note: We don't increment successful_count for failures
    
    # Return the results so the calling function knows what happened
    return successful_count, total_count

def main():
    """
    This is the main function that runs when the script starts.
    
    It handles:
    1. Getting the directory path (from command line or user input)
    2. Checking that the directory exists and contains MP4 files
    3. Asking the user about quality and loop settings
    4. Running the batch conversion process
    5. Showing a final summary of results
    """
    # Print a welcome message with ASCII art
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
    
    # STEP 1: Check if FFmpeg is installed before we do anything else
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
    
    # STEP 2: Set the input directory to the 'mp4' folder
    # The script now assumes MP4 files are always in the 'mp4' directory
    # This makes it simpler - users just put their videos there!
    input_path = "mp4"
    
    print(f"🔍 Looking for MP4 files in the 'mp4' directory...")
    
    # STEP 3: Check if the 'mp4' directory exists
    # If it doesn't exist, give the user clear instructions
    if not os.path.exists(input_path):
        print(f"❌ Error: The 'mp4' directory does not exist.")
        print("📋 Instructions:")
        print("1. Create a folder named 'mp4' in the same location as this script")
        print("2. Put your MP4 video files inside that folder")
        print("3. Run this script again")
        sys.exit(1)  # Exit the program with error code 1
    
    # Make sure it's actually a directory
    if not os.path.isdir(input_path):
        print(f"❌ Error: 'mp4' exists but is not a directory.")
        print("💡 Please make sure 'mp4' is a folder, not a file.")
        sys.exit(1)  # Exit the program with error code 1
    
    # STEP 4: Let the user choose quality settings
    print(f"\n📂 Processing directory: {input_path}")
    print("\n🎨 Quality Settings:")
    print("1. Max Quality (30 fps, original resolution) - Largest files")
    print("2. High Quality (30 fps, max 1080p width) - Large files")
    print("3. Balanced (15 fps, max 720p width) - Medium files")
    print("4. Compact (10 fps, max 480p width) - Smaller files")
    print("5. Cancel/Exit - Stop the program")
    
    # Get user's choice and remove any extra whitespace
    quality_choice = input("Choose quality preset (1-5) or press Enter for Max Quality: ").strip()
    
    # STEP 5: Convert the user's choice into technical settings
    # Each preset balances quality vs. file size differently
    if quality_choice == "2":
        fps, max_width = 30, 1080    # High Quality: smooth but limit width
        print("Using High Quality settings")
    elif quality_choice == "3":
        fps, max_width = 15, 720     # Balanced: medium fps and size
        print("Using Balanced quality settings")
    elif quality_choice == "4":
        fps, max_width = 10, 480     # Compact: lower fps and small size
        print("Using Compact quality settings")
    elif quality_choice == "5":
        # User chose to exit - show a friendly goodbye message
        print("👋 Goodbye! Thanks for using the converter.")
        sys.exit(0)  # Exit cleanly with success code
    else:
        fps, max_width = 30, None    # Max Quality: smooth and full resolution
        print("Using Max Quality settings")
    
    # STEP 5.5: Let the user choose loop settings
    print("\n🔄 Loop Settings:")
    print("1. Play once (no loop) - GIF plays once and stops")
    print("2. Loop 2 times - GIF plays 2 times then stops")
    print("3. Loop 5 times - GIF plays 5 times then stops")
    print("4. Loop 10 times - GIF plays 10 times then stops")
    print("5. Loop infinitely - GIF loops continuously")
    
    # Get user's loop choice and remove any extra whitespace
    loop_choice = input("Choose loop setting (1-5) or press Enter for play once: ").strip()
    
    # Convert the user's choice into loop count parameter
    # Note: FFmpeg's loop behavior: 0=play twice, -1=play once, N=play N+1 times
    if loop_choice == "2":
        loop_count = 1  # FFmpeg will play 1+1=2 times total
        print("Using 2x loop setting")
    elif loop_choice == "3":
        loop_count = 4  # FFmpeg will play 4+1=5 times total
        print("Using 5x loop setting")
    elif loop_choice == "4":
        loop_count = 9  # FFmpeg will play 9+1=10 times total
        print("Using 10x loop setting")
    elif loop_choice == "5":
        loop_count = 0  # 0 means infinite loop in FFmpeg
        print("Using infinite loop setting")
    else:
        loop_count = -1  # -1 means play once (no loop)
        print("Using play once (no loop) setting")
    
    # STEP 6: Get a preview of files and ask for confirmation
    # This calls process_directory which will show the file list and ask for confirmation
    print("\n" + "=" * 50)
    print("📋 PREVIEW: Scanning files before conversion...")
    
    # We'll modify process_directory to return early with just the preview
    # For now, let's get the file list here to show the user
    mp4_pattern = os.path.join(input_path, "*.mp4")
    mp4_files = glob.glob(mp4_pattern, recursive=False)
    
    if not mp4_files:
        print(f"❌ No MP4 files found in the '{input_path}' directory.")
        print("💡 Add some MP4 files and try again!")
        sys.exit(1)
    
    # Show preview
    print(f"\n📋 Found {len(mp4_files)} MP4 file(s) to process:")
    total_size_mb = 0
    for i, mp4_file in enumerate(mp4_files, 1):
        filename = os.path.basename(mp4_file)
        size_mb = get_file_size_mb(mp4_file)
        total_size_mb += size_mb
        print(f"   {i}. {filename} ({size_mb} MB)")
    
    print(f"\n📊 Total input size: {round(total_size_mb, 1)} MB")
    
    # Show selected settings
    width_text = f"max {max_width}px width" if max_width else "original resolution"
    loop_text = "play once" if loop_count == 0 else ("infinite loop" if loop_count == -1 else f"{loop_count}x loop")
    print(f"⚙️  Selected settings: {fps} fps, {width_text}, {loop_text}")
    print(f"💾 Output directory: gif/")
    
    # Ask for confirmation
    print("\n" + "=" * 50)
    confirm = input("🚀 Ready to start conversion? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        print("👋 Conversion cancelled. Goodbye!")
        sys.exit(0)
    
    print("🎬 Starting batch conversion...")
    print("=" * 50)
    
    # STEP 7: Run the batch conversion process
    # This will process all MP4 files found in the directory
    successful, total = process_directory(input_path, fps=fps, max_width=max_width, loop_count=loop_count)
    
    # STEP 8: Show a final summary of what happened
    print("\n" + "=" * 50)  # Decorative separator line
    print(f"🎉 Batch conversion complete!")
    print(f"✅ Successfully converted: {successful}/{total} files")
    
    # Show failure count if some conversions didn't work
    if successful < total:
        print(f"❌ Failed conversions: {total - successful}")
    
    # Tell user where to find the GIF files (if any were created)
    if successful > 0:
        print(f"📁 GIF files saved to: gif/")
    
    # Exit with error code if nothing was converted successfully
    if successful == 0:
        sys.exit(1)

# This is Python's way of saying "only run main() if this script is executed directly"
# (not if it's imported as a module by another script)
if __name__ == "__main__":
    main()  # Start the program!