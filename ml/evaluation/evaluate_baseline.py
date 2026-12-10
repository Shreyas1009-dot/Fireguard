import os
import json
import numpy as np
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from ml.training.dataset import get_dataset_generators, CLASS_MAPPING, INV_CLASS_MAPPING


def evaluate_model(
    model_path: str = "ml/models/baseline_cnn.keras",
    data_dir: str = None,
    output_json: str = "ml/evaluation/baseline_metrics.json"
) -> dict:
    """
    Evaluates saved baseline model against test set with shuffle=False.
    Computes accuracy, precision, recall, f1-score, and confusion matrix.
    """
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found at '{model_path}'. Run training first.")

    print(f"Loading trained baseline CNN model from '{model_path}'...")
    model = tf.keras.models.load_model(model_path)

    print("Loading test dataset (shuffle=False)...")
    _, _, test_gen = get_dataset_generators(base_data_dir=data_dir)

    # Predict raw sigmoid probabilities
    print("Executing inference on test dataset...")
    y_prob = model.predict(test_gen, steps=len(test_gen))
    y_prob = y_prob.flatten()

    # Ground truth labels from non-shuffled test generator
    y_true = test_gen.classes

    # Thresholding: class 1 is 'nofire', class 0 is 'fire'
    y_pred = (y_prob > 0.5).astype(int)

    # Calculate metrics
    acc = float(accuracy_score(y_true, y_pred))
    prec_nofire = float(precision_score(y_true, y_pred, pos_label=1, zero_division=0))
    rec_nofire = float(recall_score(y_true, y_pred, pos_label=1, zero_division=0))
    f1_nofire = float(f1_score(y_true, y_pred, pos_label=1, zero_division=0))

    prec_fire = float(precision_score(y_true, y_pred, pos_label=0, zero_division=0))
    rec_fire = float(recall_score(y_true, y_pred, pos_label=0, zero_division=0))
    f1_fire = float(f1_score(y_true, y_pred, pos_label=0, zero_division=0))

    cm = confusion_matrix(y_true, y_pred).tolist()

    metrics = {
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

    print("\n================ EVALUATION RESULTS ================")
    print(f"Test Accuracy: {acc * 100:.2f}%")
    print(f"Fire Class -> Precision: {prec_fire:.4f}, Recall: {rec_fire:.4f}, F1: {f1_fire:.4f}")
    print(f"No-Fire Class -> Precision: {prec_nofire:.4f}, Recall: {rec_nofire:.4f}, F1: {f1_nofire:.4f}")
    print("\nConfusion Matrix:")
    print(f"                Predicted Fire (0)    Predicted No-Fire (1)")
    print(f"Actual Fire (0)        {cm[0][0]:<20} {cm[0][1]}")
    print(f"Actual No-Fire (1)     {cm[1][0]:<20} {cm[1][1]}")
    print("===================================================\n")

    os.makedirs(os.path.dirname(output_json), exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Detailed metrics report exported to: {output_json}")
    return metrics


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Evaluate baseline CNN model on test split")
    parser.add_argument("--model-path", type=str, default="ml/models/baseline_cnn.keras")
    parser.add_argument("--data-dir", type=str, default=None)
    parser.add_argument("--output-json", type=str, default="ml/evaluation/baseline_metrics.json")
    args = parser.parse_args()

    evaluate_model(model_path=args.model_path, data_dir=args.data_dir, output_json=args.output_json)
