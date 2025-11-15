"""
Configuration values for the ClipIt application.
"""
from pathlib import Path

# Camera / video capture settings
CAMERA_SOURCE = None  # AVFoundation device name for the GoPro feed.
CAMERA_INDEX =  1 # Fallback webcam index if source string fails.
CAMERA_BACKEND = "AVFOUNDATION"  # Set to None to let OpenCV pick automatically.

# Environment tweaks
EXTRA_PATH_DIRS = ("/opt/homebrew/bin", "/usr/local/bin")  # Ensures system FLAC is discoverable.
TARGET_FPS = 30  # Fallback FPS if the camera does not report one.
BUFFER_DURATION_SECONDS = 30  # How long of a rolling buffer to maintain.
FAILED_READ_SLEEP_SECONDS = 0.05  # Wait time before retrying when a frame read fails.
MAX_CONSECUTIVE_FAILED_READS = 150  # After this many failures, reinitialize the camera.

# Output configuration
OUTPUT_DIR = Path("clips")
CLIP_FILENAME_TEMPLATE = "clip_{timestamp}.mp4"
VIDEO_FOURCC = "mp4v"  # 'mp4v' is widely supported; fallback to 'XVID' if needed.

# Voice recognition settings
TRIGGER_PHRASES = ("clip it", "clip that")
RECOGNIZER_LANGUAGE = "en-US"
RECOGNIZER_ENERGY_THRESHOLD = None  # Set to a float to override automatic threshold.
RECOGNIZER_DYNAMIC_ENERGY = True
AMBIENT_NOISE_ADJUST_DURATION = 1  # Seconds to sample ambient noise during setup.

# Speech recognition backend. Options: "google" (default) or "sphinx" for offline.
SPEECH_RECOGNITION_SERVICE = "google"


def ensure_output_dir() -> Path:
    """
    Ensure the output directory exists and return the resolved path.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR.resolve()

