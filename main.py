"""
Entry point for the ClipIt application.
"""
from __future__ import annotations

import os
import queue
import time
from datetime import datetime

import cv2

import config
from buffer_manager import FrameBuffer
from video_capture import (
    VideoCaptureError,
    VideoCaptureSession,
    resolve_backend_constant,
    resolve_effective_fps,
)
from voice_detection import VoiceCommandListener


def build_frame_buffer(fps: float) -> FrameBuffer:
    return FrameBuffer(config.BUFFER_DURATION_SECONDS, fps)


def save_clip(buffer: FrameBuffer, fps: float) -> None:
    if len(buffer) == 0:
        print("No frames to save yet.")
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = config.ensure_output_dir()
    filename = config.CLIP_FILENAME_TEMPLATE.format(timestamp=timestamp)
    output_path = output_dir / filename

    buffer.export_to_video(output_path, fps=fps, fourcc=config.VIDEO_FOURCC)
    print(f"Saved clip: {output_path}")


def ensure_extra_paths() -> None:
    extra_dirs = getattr(config, "EXTRA_PATH_DIRS", ())
    if not extra_dirs:
        return
    current = os.environ.get("PATH", "")
    parts = current.split(os.pathsep) if current else []
    updated = list(parts)
    for directory in reversed(extra_dirs):
        if directory and directory not in updated:
            updated.insert(0, directory)
    os.environ["PATH"] = os.pathsep.join(updated)


def run_clipit() -> None:
    trigger_queue: "queue.Queue[float]" = queue.Queue()

    def on_trigger(transcript: str) -> None:
        print(f"Trigger detected: '{transcript}'")
        trigger_queue.put(time.time())

    listener = VoiceCommandListener(
        trigger_phrases=config.TRIGGER_PHRASES,
        on_trigger=on_trigger,
        language=config.RECOGNIZER_LANGUAGE,
        energy_threshold=config.RECOGNIZER_ENERGY_THRESHOLD,
        dynamic_energy=config.RECOGNIZER_DYNAMIC_ENERGY,
        ambient_noise_duration=config.AMBIENT_NOISE_ADJUST_DURATION,
        recognition_service=config.SPEECH_RECOGNITION_SERVICE,
    )

    ensure_extra_paths()

    print("Starting voice command listener...")
    listener.start()

    session: VideoCaptureSession | None = None
    try:
        preferred_source = config.CAMERA_SOURCE
        backend = resolve_backend_constant(getattr(config, "CAMERA_BACKEND", None))
        video_source = preferred_source or config.CAMERA_INDEX
        session = VideoCaptureSession(video_source, backend=backend)
        try:
            session.open()
        except VideoCaptureError as exc:
            if preferred_source is not None:
                print(f"Primary camera source '{preferred_source}' unavailable: {exc}")
                video_source = config.CAMERA_INDEX
                session = VideoCaptureSession(video_source, backend=backend)
                session.open()
            else:
                raise
        print(f"Using camera source: {video_source}")

        fps = resolve_effective_fps(session, config.TARGET_FPS)
        if fps <= 0:
            fps = config.TARGET_FPS
        print(f"Using FPS: {fps:.2f}")

        buffer = build_frame_buffer(fps)

        print("Capturing video. Say 'clip it' or 'clip that' to save the buffer. Ctrl+C to exit.")
        consecutive_failures = 0

        while True:
            try:
                success, frame = session.read()
            except VideoCaptureError as exc:
                print(f"Camera error: {exc}")
                success, frame = False, None

            if not success or frame is None:
                consecutive_failures += 1
                if consecutive_failures >= config.MAX_CONSECUTIVE_FAILED_READS:
                    print("Camera read failures persist. Reinitializing capture...")
                    session.release()
                    time.sleep(0.5)
                    session.open()
                    fps = resolve_effective_fps(session, config.TARGET_FPS)
                    if fps <= 0:
                        fps = config.TARGET_FPS
                    consecutive_failures = 0
                else:
                    time.sleep(config.FAILED_READ_SLEEP_SECONDS)
                continue

            consecutive_failures = 0
            buffer.append(frame)

            # Consume any pending triggers
            while not trigger_queue.empty():
                try:
                    trigger_queue.get_nowait()
                    save_clip(buffer, fps)
                except queue.Empty:
                    break
    except KeyboardInterrupt:
        print("Stopping ClipIt...")
    except VideoCaptureError as exc:
        print(f"Failed to start video capture: {exc}")
    finally:
        listener.stop()
        if session:
            session.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    run_clipit()

