import os
import sys
import shutil
import argparse
from typing import Dict, Any

def train_detector(
    model_name: str = "yolo26n.pt",
    data_yaml: str = "data/d_fire/prepared/dfire_yolo.yaml",
    epochs: int = 50,
    imgsz: int = 640,
    batch: int = 16,
    seed: int = 42,
    patience: int = 10,
    output_dir: str = "ml/models",
    run_name: str = "yolo26n_dfire"
) -> str:
    """
    Trains YOLO26n object detector on prepared D-Fire dataset.
    Saves best model weights to ml/models/yolo26n_dfire_best.pt.
    """
    from ultralytics import YOLO

    abs_yaml = os.path.abspath(data_yaml)
    if not os.path.exists(abs_yaml):
        raise FileNotFoundError(f"Dataset configuration YAML not found at '{abs_yaml}'")

    print(f"Loading pretrained detector weights: {model_name}...")
    model = YOLO(model_name)

    print(f"Starting training on dataset '{abs_yaml}' for {epochs} epochs...")
    results = model.train(
        data=abs_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        seed=seed,
        patience=patience,
        project=os.path.abspath(output_dir),
        name=run_name,
        exist_ok=True,
        workers=2,
        save=True
    )

    # Locate best trained weights
    run_path = os.path.join(os.path.abspath(output_dir), run_name)
    best_weights_src = os.path.join(run_path, "weights", "best.pt")
    final_best_dest = os.path.join(os.path.abspath(output_dir), "yolo26n_dfire_best.pt")

    if os.path.exists(best_weights_src):
        shutil.copy2(best_weights_src, final_best_dest)
        print(f"Best detector weights successfully saved to: {final_best_dest}")
    else:
        print(f"Warning: Best weights not found at '{best_weights_src}'")

    return final_best_dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLO26n Object Detector for FIREGUARD AI")
    parser.add_argument("--model", type=str, default="yolo26n.pt", help="Pretrained model path or name")
    parser.add_argument("--data", type=str, default="data/d_fire/prepared/dfire_yolo.yaml", help="Dataset YAML path")
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=640, help="Input image size")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--patience", type=int, default=10, help="Early stopping patience")
    parser.add_argument("--output-dir", type=str, default="ml/models", help="Output directory")
    args = parser.parse_args()

    train_detector(
        model_name=args.model,
        data_yaml=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        seed=args.seed,
        patience=args.patience,
        output_dir=args.output_dir
    )
