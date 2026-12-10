"""FIREGUARD AI - Visual Source Ingestion

Frame acquisition abstraction for camera/video sources.
Supports image files, video files, and uploaded content.
Does NOT assume any camera hardware is present.
"""

import logging
import os
import time
from typing import Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class FrameAcquisition:
    """Abstraction for acquiring frames from various visual sources.
    
    Supports:
    - Static image files
    - Video files (frame-by-frame)
    - Uploaded content
    
    Does NOT:
    - Scrape arbitrary websites
    - Assume camera hardware is available
    - Display demo images as real sources
    """

    def __init__(self):
        self._video_captures = {}  # source_id -> cv2.VideoCapture

    def acquire_frame_from_file(self, filepath: str) -> Tuple[Optional[np.ndarray], Optional[str]]:
        """Load a single frame from an image file.
        
        Returns:
            Tuple of (frame_array_rgb, error_message)
        """
        if not os.path.exists(filepath):
            return None, f"File not found: {filepath}"

        try:
            from PIL import Image
            img = Image.open(filepath).convert("RGB")
            return np.array(img), None
        except Exception as e:
            return None, f"Failed to load image: {str(e)}"

    def acquire_frame_from_video(self, source_id: str, video_path: str) -> Tuple[Optional[np.ndarray], Optional[str]]:
        """Read next frame from a video file.
        
        Returns:
            Tuple of (frame_array_rgb, error_message)
        """
        if not os.path.exists(video_path):
            return None, f"Video file not found: {video_path}"

        try:
            import cv2

            if source_id not in self._video_captures:
                cap = cv2.VideoCapture(video_path)
                if not cap.isOpened():
                    return None, "Failed to open video file"
                self._video_captures[source_id] = cap

            cap = self._video_captures[source_id]
            ret, frame = cap.read()

            if not ret:
                # Video ended, restart
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                if not ret:
                    return None, "Failed to read video frame"

            # Convert BGR to RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            return frame_rgb, None

        except ImportError:
            return None, "opencv-python required for video processing"
        except Exception as e:
            return None, f"Video frame acquisition error: {str(e)}"

    def validate_frame(self, frame: np.ndarray) -> bool:
        """Basic frame validation."""
        if frame is None:
            return False
        if len(frame.shape) != 3:
            return False
        if frame.shape[2] != 3:
            return False
        if frame.shape[0] < 10 or frame.shape[1] < 10:
            return False
        return True

    def release(self, source_id: Optional[str] = None):
        """Release video capture resources."""
        if source_id and source_id in self._video_captures:
            self._video_captures[source_id].release()
            del self._video_captures[source_id]
        elif source_id is None:
            for cap in self._video_captures.values():
                cap.release()
            self._video_captures.clear()
