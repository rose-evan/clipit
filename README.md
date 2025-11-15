# ClipIt

ClipIt captures a continuous 30-second rolling video buffer from a GoPro (or any webcam) and saves the recent footage whenever you say “clip it” or “clip that”.

## Requirements

- Python 3.10+
- GoPro connected to the computer in webcam mode (appears as a standard webcam)
- Working microphone for voice commands
- PortAudio headers (required by `pyaudio`). On macOS: `brew install portaudio`

Install Python dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the app

```bash
python main.py
```

Say “clip it” or “clip that” near the microphone. ClipIt will save the buffered video to the `clips/` directory with a timestamped filename.

Press `Ctrl+C` to exit.

## Configuration

Update `config.py` to change:

- `CAMERA_SOURCE` – optional string (e.g., `"GoPro Webcam"` or `"1:none"`) that forces AVFoundation to open that exact device
- `CAMERA_INDEX` – numeric fallback if the source string isn’t available
- `CAMERA_BACKEND` – OpenCV backend hint (`"AVFOUNDATION"` on macOS, `"DSHOW"` on Windows, etc.)
- `BUFFER_DURATION_SECONDS` – how many seconds to keep in memory
- `TARGET_FPS` – fallback FPS if the camera doesn’t report one
- `TRIGGER_PHRASES` – voice commands that trigger a save
- `SPEECH_RECOGNITION_SERVICE` – `"google"` (default) or `"sphinx"` for offline recognition

## Troubleshooting

- **No audio detected**: make sure the correct default microphone is selected in the OS audio settings.
- **Camera not opening**: confirm the GoPro is in webcam mode and note which device index it appears as (try `1`, `2`, etc.).
- **SpeechRecognition errors**: the Google backend requires an internet connection. Switch to `"sphinx"` in `config.py` for offline recognition (install `pocketsphinx` first).

