import os
from typing import Tuple, Dict, Any
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator, DirectoryIterator
import kagglehub

IMG_WIDTH = 150
IMG_HEIGHT = 150
BATCH_SIZE = 32

CLASS_MAPPING = {'fire': 0, 'nofire': 1}
INV_CLASS_MAPPING = {0: 'fire', 1: 'nofire'}

def resolve_dataset_dir(base_data_dir: str = None) -> Tuple[str, str, str]:
    """
    Locates the dataset directories (train, val, test).
    Downloads via kagglehub if not present locally.
    """
    if base_data_dir and os.path.exists(base_data_dir):
        root_dir = base_data_dir
    else:
        # Check local data folder first
        local_data = os.path.abspath("data/the_wildfire_dataset_2n_version")
        if os.path.exists(local_data):
            root_dir = local_data
        else:
            print("Downloading wildfire dataset via kagglehub...")
            max_retries = 5
            downloaded_path = None
            for attempt in range(1, max_retries + 1):
                try:
                    downloaded_path = kagglehub.dataset_download("elmadafri/the-wildfire-dataset")
                    break
                except Exception as e:
                    print(f"Download attempt {attempt}/{max_retries} encountered error: {e}. Retrying...")
                    if attempt == max_retries:
                        raise e
            root_dir = os.path.join(downloaded_path, "the_wildfire_dataset_2n_version")

    train_dir = os.path.join(root_dir, "train")
    val_dir = os.path.join(root_dir, "val")
    test_dir = os.path.join(root_dir, "test")

    if not (os.path.exists(train_dir) and os.path.exists(val_dir) and os.path.exists(test_dir)):
        raise FileNotFoundError(f"Dataset split directories missing in {root_dir}")

    return train_dir, val_dir, test_dir


def get_dataset_generators(
    base_data_dir: str = None,
    target_size: Tuple[int, int] = (IMG_WIDTH, IMG_HEIGHT),
    batch_size: int = BATCH_SIZE
) -> Tuple[DirectoryIterator, DirectoryIterator, DirectoryIterator]:
    """
    Creates ImageDataGenerators for train, validation, and test sets.
    Test generator uses shuffle=False to preserve label alignment for evaluation.
    """
    train_dir, val_dir, test_dir = resolve_dataset_dir(base_data_dir)

    # Standard rescaling (1./255) as in baseline notebook
    train_datagen = ImageDataGenerator(rescale=1.0 / 255.0)
    val_datagen = ImageDataGenerator(rescale=1.0 / 255.0)
    test_datagen = ImageDataGenerator(rescale=1.0 / 255.0)

    train_generator = train_datagen.flow_from_directory(
        train_dir,
        target_size=target_size,
        batch_size=batch_size,
        class_mode='binary',
        shuffle=True
    )

    val_generator = val_datagen.flow_from_directory(
        val_dir,
        target_size=target_size,
        batch_size=batch_size,
        class_mode='binary',
        shuffle=True
    )

    # Note Correction 3: shuffle=False for test evaluation
    test_generator = test_datagen.flow_from_directory(
        test_dir,
        target_size=target_size,
        batch_size=batch_size,
        class_mode='binary',
        shuffle=False
    )

    return train_generator, val_generator, test_generator


if __name__ == "__main__":
    train_gen, val_gen, test_gen = get_dataset_generators()
    print(f"Train samples: {train_gen.samples}, Classes: {train_gen.class_indices}")
    print(f"Val samples: {val_gen.samples}")
    print(f"Test samples: {test_gen.samples}, Shuffle: {test_gen.shuffle}")
