"""FIREGUARD AI - YOLO26n Fire & Smoke Detector Engine

Wraps Ultralytics YOLO26n object detector to provide structured inference
results with strict class mapping enforcement (0=fire, 1=smoke).
"""

import os
import time
from typing import List, Optional, Union
import numpy as np
from PIL import Image

from ml.inference.schemas import Detection, DetectionResult


CLASS_MAP = {
    0: "fire",
    1: "smoke"
}


class FireSmokeDetector:
    """Fire and smoke object detector using YOLO26n checkpoint.
    
    Default model path points to ml/models/yolo26n_dfire_best.pt.
    Mock mode (use_mock=True) allows development/testing without best.pt.
    """

    def __init__(
        self,
        model_path: str = "ml/models/yolo26n_dfire_best.pt",
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        use_mock: bool = False
    ):
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.use_mock = use_mock
        self.model = None
        self._mock_detections: List[Detection] = []

        if not self.use_mock:
            self._load_model()

    def _load_model(self):
        """Loads the real Ultralytics YOLO model from model_path."""
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(
                f"Model checkpoint missing at '{self.model_path}'. "
                "Ensure trained weights are present or pass use_mock=True explicitly for mock mode."
            )
        from ultralytics import YOLO
        self.model = YOLO(self.model_path)

    def set_mock_detections(self, detections: List[Detection]):
        """Inject mock detections for testing/development in mock mode."""
        self._mock_detections = detections

    def predict(
        self,
        image: Union[str, np.ndarray, Image.Image],
        conf: Optional[float] = None,
        iou: Optional[float] = None
    ) -> DetectionResult:
        """Run object detection on input image.
        
        Args:
            image: Path to image file, numpy array (BGR/RGB), or PIL Image.
            conf: Optional confidence threshold override.
            iou: Optional IoU threshold override.
            
        Returns:
            DetectionResult containing structured Detection objects.
        """
        conf_val = conf if conf is not None else self.conf_threshold
        iou_val = iou if iou is not None else self.iou_threshold

        if self.use_mock:
            return DetectionResult(
                detections=list(self._mock_detections),
                image_height=640,
                image_width=640,
                inference_time_ms=1.5
            )

        if self.model is None:
            self._load_model()

        if isinstance(image, np.ndarray) and len(image.shape) == 3 and image.shape[2] == 3:
            import cv2
            image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        start_time = time.time()
        results = self.model.predict(
            source=image,
            conf=conf_val,
            iou=iou_val,
            verbose=False
        )
        elapsed_ms = (time.time() - start_time) * 1000.0

        detections: List[Detection] = []
        img_h, img_w = None, None

        if len(results) > 0:
            res = results[0]
            if res.orig_shape is not None:
                img_h, img_w = int(res.orig_shape[0]), int(res.orig_shape[1])

            if res.boxes is not None and len(res.boxes) > 0:
                for box in res.boxes:
                    raw_cls = box.cls[0]
                    cls_id = int(raw_cls.item() if hasattr(raw_cls, "item") else raw_cls)

                    raw_conf = box.conf[0]
                    confidence = float(raw_conf.item() if hasattr(raw_conf, "item") else raw_conf)

                    raw_xyxy = box.xyxy[0]
                    xyxy = raw_xyxy.tolist() if hasattr(raw_xyxy, "tolist") else list(raw_xyxy)

                    if cls_id not in CLASS_MAP:
                        raise ValueError(
                            f"Unexpected class ID {cls_id} detected. "
                            f"Expected class mapping: 0=fire, 1=smoke."
                        )

                    class_name = CLASS_MAP[cls_id]
                    detections.append(
                        Detection(
                            class_id=cls_id,
                            class_name=class_name,
                            confidence=confidence,
                            x1=float(xyxy[0]),
                            y1=float(xyxy[1]),
                            x2=float(xyxy[2]),
                            y2=float(xyxy[3])
                        )
                    )

        return DetectionResult(
            detections=detections,
            image_height=img_h,
            image_width=img_w,
            inference_time_ms=round(elapsed_ms, 2)
        )
