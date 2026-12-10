"""FIREGUARD AI - Temporal Verification Engine

Filters frame-by-frame detections over time to prevent single transient or false-positive
frames from prematurely triggering a confirmed wildfire emergency event.
"""

from dataclasses import dataclass
from typing import List, Union
from ml.inference.schemas import Detection, DetectionResult


@dataclass
class TemporalState:
    """Represents the temporal persistence state after processing a frame."""
    consecutive_fire_frames: int
    required_consecutive: int
    is_confirmed: bool
    fire_detected_in_frame: bool
    max_fire_confidence: float
    max_smoke_confidence: float
    status: str  # "UNCONFIRMED", "CONFIRMED", "RESET"


class TemporalVerifier:
    """Verifies fire detection persistence across consecutive frames."""

    def __init__(
        self,
        required_consecutive: int = 3,
        fire_confidence_threshold: float = 0.50
    ):
        self.required_consecutive = required_consecutive
        self.fire_confidence_threshold = fire_confidence_threshold
        self.consecutive_fire_frames = 0
        self.is_confirmed = False

    def reset(self):
        """Reset temporal persistence counters."""
        self.consecutive_fire_frames = 0
        self.is_confirmed = False

    def process_frame(
        self,
        frame_input: Union[DetectionResult, List[Detection]]
    ) -> TemporalState:
        """Process detections from a single frame and update temporal verification state.
        
        Args:
            frame_input: Either a DetectionResult object or a list of Detection objects.
            
        Returns:
            TemporalState object summarizing consecutive count and confirmation state.
        """
        if isinstance(frame_input, DetectionResult):
            detections = frame_input.detections
        else:
            detections = frame_input

        # Check for qualifying fire detection (class_id == 0 and conf >= threshold)
        qualifying_fire_confs = [
            d.confidence for d in detections
            if d.class_id == 0 and d.confidence >= self.fire_confidence_threshold
        ]
        
        all_smoke_confs = [
            d.confidence for d in detections
            if d.class_id == 1
        ]

        has_qualifying_fire = len(qualifying_fire_confs) > 0
        max_fire_conf = max(qualifying_fire_confs) if qualifying_fire_confs else 0.0
        max_smoke_conf = max(all_smoke_confs) if all_smoke_confs else 0.0

        if has_qualifying_fire:
            self.consecutive_fire_frames += 1
            if self.consecutive_fire_frames >= self.required_consecutive:
                self.is_confirmed = True
                status = "CONFIRMED"
            else:
                status = "UNCONFIRMED"
        else:
            self.reset()
            status = "RESET"

        return TemporalState(
            consecutive_fire_frames=self.consecutive_fire_frames,
            required_consecutive=self.required_consecutive,
            is_confirmed=self.is_confirmed,
            fire_detected_in_frame=has_qualifying_fire,
            max_fire_confidence=round(max_fire_conf, 4),
            max_smoke_confidence=round(max_smoke_conf, 4),
            status=status
        )
