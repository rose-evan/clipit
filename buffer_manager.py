"""
Rolling video buffer utilities.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Deque, Iterable, Optional

import cv2
import numpy as np


@dataclass
class FrameRecord:
    timestamp: float
    frame: np.ndarray


class FrameBuffer:
    """
    Maintains a rolling buffer of the most recent frames.
    """

    def __init__(self, max_seconds: int, fps: float) -> None:
        if fps <= 0:
            raise ValueError("FPS must be positive")
        self.fps = fps
        self.max_frames = max(1, int(max_seconds * fps))
        self._frames: Deque[FrameRecord] = deque(maxlen=self.max_frames)

    def append(self, frame: np.ndarray, timestamp: Optional[float] = None) -> None:
        """
        Copy frame data into the rolling buffer.
        """
        if timestamp is None:
            timestamp = time.time()
        self._frames.append(FrameRecord(timestamp=timestamp, frame=frame.copy()))

    def __len__(self) -> int:
        return len(self._frames)

    def frames(self) -> Iterable[FrameRecord]:
        return list(self._frames)

    def export_to_video(
        self, output_path: Path, fps: Optional[float] = None, fourcc: str = "mp4v"
    ) -> Path:
        """
        Persist the buffered frames to disk as a single video.
        """
        if not self._frames:
            raise RuntimeError("No frames available to export.")

        resolved_path = output_path.resolve()
        resolved_path.parent.mkdir(parents=True, exist_ok=True)

        effective_fps = fps or self.fps
        if effective_fps <= 0:
            raise ValueError("Effective FPS must be positive")

        height, width = self._frames[0].frame.shape[:2]
        writer = cv2.VideoWriter(
            str(resolved_path),
            cv2.VideoWriter_fourcc(*fourcc),
            effective_fps,
            (width, height),
        )

        try:
            for record in self._frames:
                writer.write(record.frame)
        finally:
            writer.release()

        return resolved_path

