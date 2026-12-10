import os
import argparse
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout, Input

from ml.training.dataset import get_dataset_generators, IMG_WIDTH, IMG_HEIGHT, BATCH_SIZE


def build_baseline_cnn(input_shape=(IMG_WIDTH, IMG_HEIGHT, 3)) -> Sequential:
    """
    Constructs the exact custom CNN baseline architecture from original notebook.
    """
    model = Sequential([
        Input(shape=input_shape),
        Conv2D(32, (3, 3), activation='relu', name='conv2d_0'),
        MaxPooling2D(pool_size=(2, 2)),

        Conv2D(64, (3, 3), activation='relu', name='conv2d_1'),
        MaxPooling2D(pool_size=(2, 2)),

        Conv2D(128, (3, 3), activation='relu', name='conv2d_2'),
        MaxPooling2D(pool_size=(2, 2)),

        Flatten(),
        Dense(512, activation='relu'),
        Dropout(0.5),
        Dense(1, activation='sigmoid', name='output_layer')
    ], name="Baseline_Forest_Fire_CNN")

    model.compile(
        optimizer='adam',
        loss='binary_crossentropy',
        metrics=['accuracy']
    )
    return model


def train(epochs: int = 12, save_path: str = "ml/models/baseline_cnn.keras", data_dir: str = None):
    """
    Explicit training routine for baseline CNN model.
    """
    print("Initializing dataset generators...")
    train_gen, val_gen, _ = get_dataset_generators(base_data_dir=data_dir, batch_size=BATCH_SIZE)

    print("Building baseline CNN model...")
    model = build_baseline_cnn()
    model.summary()

    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    print(f"Starting training for {epochs} epochs...")
    steps_per_epoch = train_gen.samples // BATCH_SIZE
    val_steps = val_gen.samples // BATCH_SIZE

    history = model.fit(
        train_gen,
        steps_per_epoch=steps_per_epoch,
        epochs=epochs,
        validation_data=val_gen,
        validation_steps=val_steps
    )

    model.save(save_path)
    print(f"Baseline CNN model successfully saved to: {save_path}")
    return model, history


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train baseline forest-fire detection CNN")
    parser.add_argument("--epochs", type=int, default=12, help="Number of training epochs")
    parser.add_argument("--save-path", type=str, default="ml/models/baseline_cnn.keras", help="Target model save path")
    parser.add_argument("--data-dir", type=str, default=None, help="Optional dataset directory override")
    args = parser.parse_args()

    train(epochs=args.epochs, save_path=args.save_path, data_dir=args.data_dir)
