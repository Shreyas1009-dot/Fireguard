import os
import argparse
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Input, Dense, Dropout, GlobalAveragePooling2D, Rescaling
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

from ml.training.dataset import get_dataset_generators, IMG_WIDTH, IMG_HEIGHT, BATCH_SIZE


def build_transfer_model(input_shape=(IMG_WIDTH, IMG_HEIGHT, 3)) -> Sequential:
    """
    Constructs a transfer-learning model using a frozen MobileNetV2 backbone.
    
    Model Architecture:
    - Input shape: (150, 150, 3)
    - Rescaling layer: maps [0, 1] inputs to [-1, 1] for MobileNetV2
    - Backbone: Pretrained MobileNetV2 (ImageNet weights, include_top=False, frozen)
    - Head: GlobalAveragePooling2D -> Dense(128, relu) -> Dropout(0.3) -> Dense(1, sigmoid)
    
    Sigmoid Output Semantics:
    - 'fire': 0, 'nofire': 1
    - Raw sigmoid output y represents P(nofire).
    """
    base_model = MobileNetV2(
        weights='imagenet',
        include_top=False,
        input_shape=input_shape
    )
    base_model.trainable = False

    model = Sequential([
        Input(shape=input_shape),
        Rescaling(scale=2.0, offset=-1.0, name='mobilenet_rescaling'),
        base_model,
        GlobalAveragePooling2D(name='global_avg_pool'),
        Dense(128, activation='relu', name='dense_head'),
        Dropout(0.3, name='dropout_head'),
        Dense(1, activation='sigmoid', name='output_layer')
    ], name="Transfer_MobileNetV2_Wildfire")

    # Ensure backbone layer remains explicitly frozen in Keras 3 container
    base_model.trainable = False
    for layer in model.layers:
        if "mobilenet" in layer.name.lower():
            layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss='binary_crossentropy',
        metrics=['accuracy']
    )
    return model


def train_transfer(
    epochs: int = 12,
    batch_size: int = BATCH_SIZE,
    learning_rate: float = 1e-3,
    save_path: str = "ml/models/transfer_model.keras",
    data_dir: str = None
):
    """
    Trains the transfer learning model on the training split and validates on the validation split.
    Saves trained model to save_path.
    """
    print("Initializing dataset generators for Transfer Learning...")
    train_gen, val_gen, _ = get_dataset_generators(base_data_dir=data_dir, batch_size=batch_size)

    print("Building MobileNetV2 transfer learning model...")
    model = build_transfer_model()
    model.summary()

    # Re-compile with requested learning rate
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
        loss='binary_crossentropy',
        metrics=['accuracy']
    )

    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    callbacks = [
        EarlyStopping(monitor='val_loss', patience=4, restore_best_weights=True, verbose=1),
        ModelCheckpoint(save_path, monitor='val_loss', save_best_only=True, verbose=1)
    ]

    print(f"Starting transfer learning training for max {epochs} epochs...")
    steps_per_epoch = train_gen.samples // batch_size
    val_steps = val_gen.samples // batch_size

    history = model.fit(
        train_gen,
        steps_per_epoch=steps_per_epoch,
        epochs=epochs,
        validation_data=val_gen,
        validation_steps=val_steps,
        callbacks=callbacks
    )

    # Save final model if checkpoint didn't save on last epoch
    if not os.path.exists(save_path):
        model.save(save_path)

    print(f"Transfer learning model successfully saved to: {save_path}")
    return model, history


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MobileNetV2 transfer learning wildfire detector")
    parser.add_argument("--epochs", type=int, default=12, help="Number of training epochs")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="Batch size")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--save-path", type=str, default="ml/models/transfer_model.keras", help="Model save path")
    parser.add_argument("--data-dir", type=str, default=None, help="Optional dataset directory override")
    args = parser.parse_args()

    train_transfer(
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        save_path=args.save_path,
        data_dir=args.data_dir
    )
