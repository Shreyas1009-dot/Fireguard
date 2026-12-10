import numpy as np
import tensorflow as tf
import cv2
from typing import Tuple, Optional


class BinaryGradCAM:
    """
    Grad-CAM implementation specifically designed for binary sigmoid CNN and Transfer Learning models.
    
    Explanation of Scalar Sigmoid Output & Class Mapping:
    - In Keras ImageDataGenerator with binary mode, directory names yield class mapping:
      'fire': 0, 'nofire': 1.
    - The output layer Dense(1, sigmoid) returns a scalar probability y in [0, 1], representing P(nofire).
    - Consequently, P(fire) = 1 - y.
    - To visualize features influencing 'fire' detection (class 0), Grad-CAM calculates gradients of S = (1 - y)
      with respect to the target convolutional feature maps.
    - To visualize features influencing 'nofire' detection (class 1), Grad-CAM calculates gradients of S = y.
    """

    def __init__(self, model: tf.keras.Model, layer_name: Optional[str] = None):
        self.model = model
        
        # Auto-detect target conv layer if not provided
        if layer_name is None:
            # Check top-level layers first
            for layer in reversed(model.layers):
                if isinstance(layer, (tf.keras.layers.Conv2D, tf.keras.layers.DepthwiseConv2D)):
                    layer_name = layer.name
                    break
                elif hasattr(layer, 'layers'):  # Nested base model like MobileNetV2
                    for sub_layer in reversed(layer.layers):
                        if isinstance(sub_layer, (tf.keras.layers.Conv2D, tf.keras.layers.DepthwiseConv2D)):
                            layer_name = sub_layer.name
                            break
                    if layer_name:
                        break
        
        if layer_name is None:
            layer_name = "conv2d_2"

        self.layer_name = layer_name
        
        # Construct functional grad_model that passes input through layers
        inputs = tf.keras.Input(shape=(150, 150, 3))
        x = inputs
        conv_output = None
        
        # Flatten layers to handle nested base models (e.g. MobileNetV2)
        flat_layers = []
        for layer in model.layers:
            if hasattr(layer, 'layers') and not isinstance(layer, tf.keras.Model):
                flat_layers.extend(layer.layers)
            else:
                flat_layers.append(layer)

        for layer in flat_layers:
            try:
                x = layer(x)
                if layer.name == self.layer_name:
                    conv_output = x
            except Exception:
                continue
        
        if conv_output is None:
            conv_output = x

        self.grad_model = tf.keras.Model(inputs=inputs, outputs=[conv_output, x])

    def generate_heatmap(
        self,
        img_array: np.ndarray,
        target_class_idx: int = 0
    ) -> np.ndarray:
        """
        Generates raw Grad-CAM heatmap array normalized in range [0, 1].

        Args:
            img_array: Preprocessed image tensor of shape (1, H, W, 3) in range [0, 1].
            target_class_idx: 0 for 'fire', 1 for 'nofire'.
        """
        img_tensor = tf.cast(img_array, tf.float32)

        with tf.GradientTape() as tape:
            conv_outputs, predictions = self.grad_model(img_tensor)
            y_prob = predictions[0][0]

            # Binary target score selection
            if target_class_idx == 0:
                score = 1.0 - y_prob
            else:
                score = y_prob

        grads = tape.gradient(score, conv_outputs)
        if grads is None:
            raise RuntimeError(f"Could not compute gradients for layer {self.layer_name}")

        pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
        conv_outputs = conv_outputs[0]
        heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
        heatmap = tf.squeeze(heatmap)

        heatmap = tf.maximum(heatmap, 0.0)

        max_val = tf.reduce_max(heatmap)
        if max_val > 0:
            heatmap = heatmap / max_val

        return heatmap.numpy()

    def overlay_heatmap(
        self,
        original_img: np.ndarray,
        heatmap: np.ndarray,
        alpha: float = 0.4,
        colormap: int = cv2.COLORMAP_JET
    ) -> np.ndarray:
        """
        Overlays Grad-CAM heatmap on original image.
        """
        heatmap_resized = cv2.resize(heatmap, (original_img.shape[1], original_img.shape[0]))
        heatmap_uint8 = np.uint8(255 * heatmap_resized)
        colored_heatmap = cv2.applyColorMap(heatmap_uint8, colormap)
        colored_heatmap = cv2.cvtColor(colored_heatmap, cv2.COLOR_BGR2RGB)
        overlay = cv2.addWeighted(original_img, 1.0 - alpha, colored_heatmap, alpha, 0)
        return overlay
