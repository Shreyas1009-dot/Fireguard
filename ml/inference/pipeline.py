"""FIREGUARD AI - Unified Inference Pipeline

Orchestrates detector, temporal verification, and risk calculation engines
for frame-by-frame emergency intelligence processing.
"""

from dataclasses import dataclass
from typing import Optional, Union
import numpy as np
from PIL import Image

from ml.inference.detector import FireSmokeDetector
from ml.inference.temporal import TemporalVerifier, TemporalState
from ml.inference.risk_engine import RiskEngine
from ml.inference.schemas import DetectionResult, FireEvent


@dataclass
class PipelineOutput:
    """Encapsulates the complete tri-stage pipeline result for a single frame."""
    detection_result: DetectionResult
    temporal_state: TemporalState
    fire_event: FireEvent


class InferencePipeline:
    """Unified inference engine integrating Detector, Temporal Verifier, and Risk Engine.
    
    Supports explicit mock mode (use_mock=True) when best.pt is unavailable.
    """

    def __init__(
        self,
        model_path: str = "ml/models/yolo26n_dfire_best.pt",
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        required_consecutive: int = 3,
        fire_confidence_threshold: float = 0.50,
        use_mock: bool = True,
        detector: Optional[FireSmokeDetector] = None,
        temporal_verifier: Optional[TemporalVerifier] = None,
        risk_engine: Optional[RiskEngine] = None
    ):
        self.use_mock = use_mock

        self.detector = detector or FireSmokeDetector(
            model_path=model_path,
            conf_threshold=conf_threshold,
            iou_threshold=iou_threshold,
            use_mock=use_mock
        )

        self.temporal_verifier = temporal_verifier or TemporalVerifier(
            required_consecutive=required_consecutive,
            fire_confidence_threshold=fire_confidence_threshold
        )

        self.risk_engine = risk_engine or RiskEngine()

    def reset(self):
        """Reset temporal verifier persistence state."""
        self.temporal_verifier.reset()

    def process_frame(
        self,
        image: Union[str, np.ndarray, Image.Image],
        location: Optional[str] = None
    ) -> PipelineOutput:
        """Process a single frame through object detection, temporal verification, and risk engine.
        
        Args:
            image: Path to image file, numpy array, or PIL Image.
            location: Optional location tag (e.g. "Camera 01 - North Sector").
            
        Returns:
            PipelineOutput containing (detection_result, temporal_state, fire_event).
        """
        # Stage 1: Detection
        det_result = self.detector.predict(image)

        # Stage 2: Temporal Verification
        temporal_state = self.temporal_verifier.process_frame(det_result)

        # Stage 3: Risk Calculation & Event Generation
        affected_area_ratio = 0.0
        if det_result.image_height and det_result.image_width:
            frame_area = float(det_result.image_height * det_result.image_width)
            if frame_area > 0:
                fire_areas = [
                    (d.x2 - d.x1) * (d.y2 - d.y1)
                    for d in det_result.detections if d.class_id == 0
                ]
                if fire_areas:
                    affected_area_ratio = min(1.0, max(0.0, sum(fire_areas) / frame_area))

        fire_event = self.risk_engine.create_fire_event(
            fire_confidence=det_result.max_fire_confidence,
            smoke_confidence=det_result.max_smoke_confidence,
            persistence_count=temporal_state.consecutive_fire_frames,
            detection_count=len(det_result.detections),
            is_confirmed=temporal_state.is_confirmed,
            affected_area_ratio=affected_area_ratio,
            location=location
        )

        return PipelineOutput(
            detection_result=det_result,
            temporal_state=temporal_state,
            fire_event=fire_event
        )
