# %%
import os
import shutil
import sys
import subprocess
import argparse
from datetime import datetime
from pathlib import Path
from tqdm import tqdm

# --- Default Configuration ---
DEFAULT_SRC_DIR = Path('/home/pongsak/azfs/pongsak/projects/aiml/flare/results/SaveResult_Clips_tf2dfx')
DEFAULT_OUTPUT_DIR = Path('./merged_output')

# --- Constants ---
FILE_PREFIX = 'TF2DFX'
FILE_SUFFIX = '.mp4'
TIMESTAMP_FORMAT = '%Y%m%d%H%M%S'
DATETIME_ARG_FORMAT = '%Y-%m-%d %H:%M:%S'
FFMPEG_INPUT_LIST = 'files.txt'
OUTPUT_FILENAME = 'output.mp4'

# %%
def check_ffmpeg():
    """Check if ffmpeg command exists in the system's PATH."""
    if shutil.which("ffmpeg") is None:
        print("Error: ffmpeg is not installed or not in the system's PATH.")
        print("Please install ffmpeg to continue.")
        sys.exit(1)


def find_and_filter_videos(src_path, start_dt, end_dt):
    """
    Finds and filters video files in the source directory based on a time range.
    """
    print(f"Scanning for video files in: {src_path}")
    if not src_path.is_dir():
        print(f"Error: Source directory not found at {src_path}")
        return []

    filtered_files = []
    # Use os.scandir for better performance on very large directories
    for entry in tqdm(os.scandir(src_path), desc="Filtering files"):
        if not entry.is_file() or not entry.name.startswith(FILE_PREFIX) or not entry.name.endswith(FILE_SUFFIX):
            continue

        # Extract timestamp string from filename
        timestamp_str = entry.name.removeprefix(FILE_PREFIX).removesuffix(FILE_SUFFIX)
        
        try:
            file_dt = datetime.strptime(timestamp_str, TIMESTAMP_FORMAT)
            if start_dt <= file_dt <= end_dt:
                filtered_files.append(Path(entry.path)) # Store full path
        except ValueError:
            # Ignore files with non-matching date format in the name
            print(f"Warning: Skipping file with invalid timestamp format: {entry.name}")
            continue
            
    return sorted(filtered_files)

def main(args):
    """
    Main function to find, copy, and merge video clips.
    """
    check_ffmpeg()

    # 1. Parse start and end times
    try:
        start_dt = datetime.strptime(args.start_time, DATETIME_ARG_FORMAT)
        end_dt = datetime.strptime(args.end_time, DATETIME_ARG_FORMAT)
    except ValueError:
        print(f"Error: Invalid date format. Please use 'YYYY-MM-DD HH:MM:SS'.")
        sys.exit(1)

    # 2. Find and filter video files
    video_files = find_and_filter_videos(args.src_dir, start_dt, end_dt)

    if not video_files:
        print("No video files found in the specified time range. Exiting.")
        return

    print(f'Found {len(video_files)} files to merge.')
    
    # 3. Ensure output directory exists
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # 4. Create a file list for ffmpeg using absolute paths
    # This avoids the need to copy files, saving time and disk space.
    ffmpeg_list_path = args.output_dir / FFMPEG_INPUT_LIST
    print(f"Creating ffmpeg input list: {ffmpeg_list_path}")
    with open(ffmpeg_list_path, 'w') as f:
        for file_path in video_files:
            # Use absolute path to avoid ambiguity
            f.write(f"file '{file_path.resolve()}'\n")

    # 5. Run ffmpeg to merge videos
    output_path = args.output_dir / OUTPUT_FILENAME
    print(f"Running ffmpeg to create {output_path}...")
    command = ['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(ffmpeg_list_path), '-c', 'copy', str(output_path)]
    
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
        print(f"Successfully merged videos into {output_path}")
    except subprocess.CalledProcessError as e:
        print("\n--- FFMPEG Error ---")
        print(f"ffmpeg command failed with exit code {e.returncode}")
        print("Command:", ' '.join(e.cmd))
        print("ffmpeg stderr:\n", e.stderr)
        print("--------------------")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find, filter, and merge video clips using ffmpeg.")
    parser.add_argument('--src-dir', type=Path, default=DEFAULT_SRC_DIR, help=f"Source directory containing video clips. Default: {DEFAULT_SRC_DIR}")
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT_DIR, help=f"Directory to save the merged video and temporary files. Default: {DEFAULT_OUTPUT_DIR}")
    parser.add_argument('--start-time', type=str, required=True, help="Start time in 'YYYY-MM-DD HH:MM:SS' format.")
    parser.add_argument('--end-time', type=str, required=True, help="End time in 'YYYY-MM-DD HH:MM:SS' format.")

    args = parser.parse_args()
    main(args)
