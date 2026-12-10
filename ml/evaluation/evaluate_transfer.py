import os
import json
import numpy as np
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from ml.training.dataset import get_dataset_generators, CLASS_MAPPING


def evaluate_transfer_model(
    model_path: str = "ml/models/transfer_model.keras",
    data_dir: str = None,
    output_json: str = "ml/evaluation/transfer_metrics.json"
) -> dict:
    """
    Evaluates saved transfer learning model on the official test set (shuffle=False).
    Computes accuracy, precision, recall, f1-score, and confusion matrix.
    """
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Transfer model file not found at '{model_path}'. Run train_transfer.py first.")

    print(f"Loading trained transfer learning model from '{model_path}'...")
    model = tf.keras.models.load_model(model_path)

    print("Loading official test dataset (shuffle=False)...")
    _, _, test_gen = get_dataset_generators(base_data_dir=data_dir)

    print("Executing transfer model inference on test dataset...")
    y_prob = model.predict(test_gen, steps=len(test_gen))
    y_prob = y_prob.flatten()

    y_true = test_gen.classes
    y_pred = (y_prob > 0.5).astype(int)

    acc = float(accuracy_score(y_true, y_pred))
    prec_nofire = float(precision_score(y_true, y_pred, pos_label=1, zero_division=0))
    rec_nofire = float(recall_score(y_true, y_pred, pos_label=1, zero_division=0))
    f1_nofire = float(f1_score(y_true, y_pred, pos_label=1, zero_division=0))

    prec_fire = float(precision_score(y_true, y_pred, pos_label=0, zero_division=0))
    rec_fire = float(recall_score(y_true, y_pred, pos_label=0, zero_division=0))
    f1_fire = float(f1_score(y_true, y_pred, pos_label=0, zero_division=0))

    cm = confusion_matrix(y_true, y_pred).tolist()

    metrics = {
        "model_name": "MobileNetV2 Transfer Learning",
        "dataset": "Wildfire Dataset (test split)",
        "total_test_samples": int(len(y_true)),
        "accuracy": acc,
        "class_mapping": CLASS_MAPPING,
        "by_class": {
            "fire": {
                "precision": prec_fire,
                "recall": rec_fire,
                "f1_score": f1_fire,
                "support": int(np.sum(y_true == 0))
            },
            "nofire": {
                "precision": prec_nofire,
                "recall": rec_nofire,
                "f1_score": f1_nofire,
                "support": int(np.sum(y_true == 1))
            }
        },
        "macro_avg": {
            "precision": float((prec_fire + prec_nofire) / 2.0),
            "recall": float((rec_fire + rec_nofire) / 2.0),
            "f1_score": float((f1_fire + f1_nofire) / 2.0)
        },
        "confusion_matrix": {
            "matrix": cm,
            "labels": ["fire (0)", "nofire (1)"],
            "tn_fp_fn_tp": {
                "true_fire (0,0)": cm[0][0],
                "false_nofire (0,1)": cm[0][1],
                "false_fire (1,0)": cm[1][0],
                "true_nofire (1,1)": cm[1][1]
            }
        }
    }

    print("\n================ TRANSFER MODEL EVALUATION RESULTS ================")
    print(f"Test Accuracy: {acc * 100:.2f}%")
    print(f"Fire Class -> Precision: {prec_fire:.4f}, Recall: {rec_fire:.4f}, F1: {f1_fire:.4f}")
    print(f"No-Fire Class -> Precision: {prec_nofire:.4f}, Recall: {rec_nofire:.4f}, F1: {f1_nofire:.4f}")
    print("\nConfusion Matrix:")
    print(f"                Predicted Fire (0)    Predicted No-Fire (1)")
    print(f"Actual Fire (0)        {cm[0][0]:<20} {cm[0][1]}")
    print(f"Actual No-Fire (1)     {cm[1][0]:<20} {cm[1][1]}")
    print("===================================================================\n")

    os.makedirs(os.path.dirname(output_json), exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Detailed transfer model metrics report exported to: {output_json}")
    return metrics


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Evaluate transfer learning model on test split")
    parser.add_argument("--model-path", type=str, default="ml/models/transfer_model.keras")
    parser.add_argument("--data-dir", type=str, default=None)
    parser.add_argument("--output-json", type=str, default="ml/evaluation/transfer_metrics.json")
    args = parser.parse_args()

    evaluate_transfer_model(model_path=args.model_path, data_dir=args.data_dir, output_json=args.output_json)
