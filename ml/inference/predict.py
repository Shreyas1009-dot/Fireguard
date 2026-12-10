import os
from dataclasses import dataclass
from typing import Union, Optional, Tuple
import numpy as np
import tensorflow as tf
from PIL import Image

from ml.inference.gradcam import BinaryGradCAM
from ml.training.dataset import CLASS_MAPPING, INV_CLASS_MAPPING, IMG_WIDTH, IMG_HEIGHT


@dataclass
class PredictionResult:
    """
    Structured inference output object.
    
    Confidence definition:
    - Raw model sigmoid scalar y = P(nofire) in [0, 1].
    - For predicted class 'nofire' (class_index 1, y > 0.5): confidence = y
    - For predicted class 'fire' (class_index 0, y <= 0.5): confidence = 1 - y
    """
    class_name: str
    class_index: int
    confidence: float
    raw_sigmoid: float
    prob_fire: float
    prob_nofire: float
    heatmap_array: Optional[np.ndarray] = None


class FireDetector:
    """
    Decoupled inference class for FIREGUARD AI (supports baseline CNN and MobileNetV2 transfer models).
    Returns structured Python objects and numpy arrays without HTTP/base64 formatting.
    """

    def __init__(self, model_path: str = None):
        if model_path is None:
            # Default to transfer_model.keras if available, else baseline_cnn.keras
            if os.path.exists("ml/models/transfer_model.keras"):
                model_path = "ml/models/transfer_model.keras"
            elif os.path.exists("ml/models/baseline_cnn.keras"):
                model_path = "ml/models/baseline_cnn.keras"
            else:
                raise FileNotFoundError("No trained model found in ml/models/. Run training script first.")

        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Trained model not found at '{model_path}'.")

        self.model_path = model_path
        self.model = tf.keras.models.load_model(model_path)
        self.gradcam = BinaryGradCAM(self.model)

    def preprocess_image(self, image_input: Union[str, Image.Image, np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Loads and preprocesses image input.
        Returns:
            - img_tensor: (1, 150, 150, 3) float32 array scaled to [0, 1]
            - original_rgb: (150, 150, 3) uint8 numpy array in range [0, 255]
        """
        if isinstance(image_input, str):
            if not os.path.exists(image_input):
                raise FileNotFoundError(f"Input image not found: {image_input}")
            pil_img = Image.open(image_input).convert("RGB")
        elif isinstance(image_input, Image.Image):
            pil_img = image_input.convert("RGB")
        elif isinstance(image_input, np.ndarray):
            if image_input.dtype != np.uint8:
                image_input = (image_input * 255).astype(np.uint8)
            pil_img = Image.fromarray(image_input).convert("RGB")
        else:
            raise TypeError("Unsupported image input type. Provide file path, PIL Image, or numpy array.")

        pil_img_resized = pil_img.resize((IMG_WIDTH, IMG_HEIGHT))
        original_rgb = np.array(pil_img_resized, dtype=np.uint8)

        img_tensor = np.expand_dims(original_rgb.astype(np.float32) / 255.0, axis=0)
        return img_tensor, original_rgb

    def predict(
        self,
        image_input: Union[str, Image.Image, np.ndarray],
        generate_gradcam: bool = True
    ) -> PredictionResult:
        """
        Performs inference on a single image.
        """
        img_tensor, original_rgb = self.preprocess_image(image_input)

        # Model prediction (raw sigmoid output y in [0, 1])
        y_prob = float(self.model.predict(img_tensor, verbose=0)[0][0])

        prob_nofire = y_prob
        prob_fire = 1.0 - y_prob

        # Class determination: 0 = 'fire', 1 = 'nofire'
        if y_prob > 0.5:
            class_index = 1
            class_name = "nofire"
            confidence = prob_nofire
        else:
            class_index = 0
            class_name = "fire"
            confidence = prob_fire

        heatmap_overlay = None
        if generate_gradcam:
            try:
                raw_heatmap = self.gradcam.generate_heatmap(img_tensor, target_class_idx=class_index)
                heatmap_overlay = self.gradcam.overlay_heatmap(original_rgb, raw_heatmap)
            except Exception as e:
                print(f"Warning: Grad-CAM generation skipped: {e}")

        return PredictionResult(
            class_name=class_name,
            class_index=class_index,
            confidence=confidence,
            raw_sigmoid=y_prob,
            prob_fire=prob_fire,
            prob_nofire=prob_nofire,
            heatmap_array=heatmap_overlay
        )


if __name__ == "__main__":
    import sys
    model_path = sys.argv[2] if len(sys.argv) > 2 else None
    detector = FireDetector(model_path=model_path)
    if len(sys.argv) > 1:
        res = detector.predict(sys.argv[1])
        print(f"Model: {detector.model_path}")
        print(f"Prediction: {res.class_name} (Confidence: {res.confidence*100:.2f}%, Sigmoid: {res.raw_sigmoid:.4f})")
