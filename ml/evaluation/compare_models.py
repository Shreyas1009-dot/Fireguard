import os
import json
from typing import Tuple, Dict, Any
import numpy as np
import tensorflow as tf

from ml.training.dataset import get_dataset_generators, INV_CLASS_MAPPING


def compare_and_analyze(
    baseline_metrics_path: str = "ml/evaluation/baseline_metrics.json",
    transfer_metrics_path: str = "ml/evaluation/transfer_metrics.json",
    baseline_model_path: str = "ml/models/baseline_cnn.keras",
    transfer_model_path: str = "ml/models/transfer_model.keras",
    comparison_output_json: str = "ml/evaluation/model_comparison.json",
    error_analysis_output_json: str = "ml/evaluation/error_analysis.json",
    data_dir: str = None
) -> Tuple[dict, dict]:
    """
    Compares baseline CNN and MobileNetV2 transfer model metrics.
    Performs image-level error analysis on test split.
    Generates evidence-based model selection decision.
    """
    if not os.path.exists(baseline_metrics_path):
        raise FileNotFoundError(f"Baseline metrics not found at '{baseline_metrics_path}'. Run evaluate_baseline.py first.")
    if not os.path.exists(transfer_metrics_path):
        raise FileNotFoundError(f"Transfer metrics not found at '{transfer_metrics_path}'. Run evaluate_transfer.py first.")

    with open(baseline_metrics_path, "r", encoding="utf-8") as f:
        base = json.load(f)
    with open(transfer_metrics_path, "r", encoding="utf-8") as f:
        trans = json.load(f)

    # Extract metrics
    b_acc = base["accuracy"]
    t_acc = trans["accuracy"]

    b_fire = base["by_class"]["fire"]
    t_fire = trans["by_class"]["fire"]

    b_nofire = base["by_class"]["nofire"]
    t_nofire = trans["by_class"]["nofire"]

    b_macro = base["macro_avg"]
    t_macro = trans["macro_avg"]

    b_cm = base["confusion_matrix"]["tn_fp_fn_tp"]
    t_cm = trans["confusion_matrix"]["tn_fp_fn_tp"]

    # Calculate Deltas
    deltas = {
        "accuracy_diff": t_acc - b_acc,
        "fire_precision_diff": t_fire["precision"] - b_fire["precision"],
        "fire_recall_diff": t_fire["recall"] - b_fire["recall"],
        "fire_f1_diff": t_fire["f1_score"] - b_fire["f1_score"],
        "nofire_precision_diff": t_nofire["precision"] - b_nofire["precision"],
        "nofire_recall_diff": t_nofire["recall"] - b_nofire["recall"],
        "nofire_f1_diff": t_nofire["f1_score"] - b_nofire["f1_score"],
        "macro_f1_diff": t_macro["f1_score"] - b_macro["f1_score"],
        "false_negatives_diff": t_cm["false_nofire (0,1)"] - b_cm["false_nofire (0,1)"],
        "false_positives_diff": t_cm["false_fire (1,0)"] - b_cm["false_fire (1,0)"]
    }

    # Evaluate decision criteria (A to F)
    improved_acc = t_acc > b_acc
    improved_fire_recall = t_fire["recall"] > b_fire["recall"]
    improved_fire_f1 = t_fire["f1_score"] > b_fire["f1_score"]
    reduced_fn = t_cm["false_nofire (0,1)"] < b_cm["false_nofire (0,1)"]

    if improved_fire_f1 and (improved_fire_recall or improved_acc):
        decision = "TRANSFER MODEL SELECTED"
        rationale = (
            f"Transfer learning model achieved superior Fire F1-score ({t_fire['f1_score']:.4f} vs {b_fire['f1_score']:.4f}) "
            f"and Accuracy ({t_acc*100:.2f}% vs {b_acc*100:.2f}%)."
        )
    else:
        decision = "BASELINE RETAINED"
        rationale = (
            f"Transfer learning did not produce a meaningful improvement in Fire F1-score ({t_fire['f1_score']:.4f} vs {b_fire['f1_score']:.4f}) "
            f"or Fire Recall ({t_fire['recall']:.4f} vs {b_fire['recall']:.4f}). Baseline retained."
        )

    comparison = {
        "evaluation_dataset": "Wildfire Dataset (official test split, 410 images)",
        "decision": decision,
        "decision_rationale": rationale,
        "baseline_cnn": {
            "accuracy": b_acc,
            "fire_precision": b_fire["precision"],
            "fire_recall": b_fire["recall"],
            "fire_f1": b_fire["f1_score"],
            "nofire_precision": b_nofire["precision"],
            "nofire_recall": b_nofire["recall"],
            "nofire_f1": b_nofire["f1_score"],
            "macro_f1": b_macro["f1_score"],
            "false_negatives": b_cm["false_nofire (0,1)"],
            "false_positives": b_cm["false_fire (1,0)"]
        },
        "transfer_mobilenetv2": {
            "accuracy": t_acc,
            "fire_precision": t_fire["precision"],
            "fire_recall": t_fire["recall"],
            "fire_f1": t_fire["f1_score"],
            "nofire_precision": t_nofire["precision"],
            "nofire_recall": t_nofire["recall"],
            "nofire_f1": t_nofire["f1_score"],
            "macro_f1": t_macro["f1_score"],
            "false_negatives": t_cm["false_nofire (0,1)"],
            "false_positives": t_cm["false_fire (1,0)"]
        },
        "metric_differences": deltas,
        "criteria_evaluation": {
            "A_overall_accuracy_improved": bool(improved_acc),
            "B_fire_recall_improved": bool(improved_fire_recall),
            "C_fire_f1_improved": bool(improved_fire_f1),
            "D_false_negatives_decreased": bool(reduced_fn),
            "E_false_positives_acceptable": bool(t_cm["false_fire (1,0)"] <= b_cm["false_fire (1,0)"] + 10)
        }
    }

    # Perform Image-level Error Analysis if both models exist
    error_analysis = {}
    if os.path.exists(baseline_model_path) and os.path.exists(transfer_model_path):
        print("Running image-level error analysis across 410 test images...")
        b_model = tf.keras.models.load_model(baseline_model_path)
        t_model = tf.keras.models.load_model(transfer_model_path)
        _, _, test_gen = get_dataset_generators(base_data_dir=data_dir)

        b_probs = b_model.predict(test_gen, steps=len(test_gen)).flatten()
        t_probs = t_model.predict(test_gen, steps=len(test_gen)).flatten()

        y_true = test_gen.classes
        filenames = test_gen.filenames

        b_preds = (b_probs > 0.5).astype(int)
        t_preds = (t_probs > 0.5).astype(int)

        resolved_fn = []
        new_fn = []
        common_fn = []

        b_false_neg = []
        t_false_neg = []
        b_false_pos = []
        t_false_pos = []

        for i, fname in enumerate(filenames):
            actual = int(y_true[i])
            actual_label = INV_CLASS_MAPPING[actual]
            bp = int(b_preds[i])
            tp = int(t_preds[i])

            # False Negative: Actual fire (0), predicted nofire (1)
            if actual == 0 and bp == 1:
                b_false_neg.append({"filename": fname, "baseline_sigmoid": float(b_probs[i])})
            if actual == 0 and tp == 1:
                t_false_neg.append({"filename": fname, "transfer_sigmoid": float(t_probs[i])})

            # False Positive: Actual nofire (1), predicted fire (0)
            if actual == 1 and bp == 0:
                b_false_pos.append({"filename": fname, "baseline_sigmoid": float(b_probs[i])})
            if actual == 1 and tp == 0:
                t_false_pos.append({"filename": fname, "transfer_sigmoid": float(t_probs[i])})

            # Resolved vs New False Negatives
            if actual == 0:
                if bp == 1 and tp == 0:
                    resolved_fn.append({"filename": fname, "baseline_prob_fire": float(1.0 - b_probs[i]), "transfer_prob_fire": float(1.0 - t_probs[i])})
                elif bp == 0 and tp == 1:
                    new_fn.append({"filename": fname, "baseline_prob_fire": float(1.0 - b_probs[i]), "transfer_prob_fire": float(1.0 - t_probs[i])})
                elif bp == 1 and tp == 1:
                    common_fn.append({"filename": fname, "baseline_prob_fire": float(1.0 - b_probs[i]), "transfer_prob_fire": float(1.0 - t_probs[i])})

        error_analysis = {
            "total_test_images": len(filenames),
            "baseline": {
                "false_negatives_count": len(b_false_neg),
                "false_positives_count": len(b_false_pos),
                "false_negatives": b_false_neg,
                "false_positives": b_false_pos
            },
            "transfer": {
                "false_negatives_count": len(t_false_neg),
                "false_positives_count": len(t_false_pos),
                "false_negatives": t_false_neg,
                "false_positives": t_false_pos
            },
            "comparative_analysis": {
                "resolved_false_negatives_count": len(resolved_fn),
                "new_false_negatives_count": len(new_fn),
                "common_false_negatives_count": len(common_fn),
                "resolved_false_negatives_samples": resolved_fn[:10],
                "new_false_negatives_samples": new_fn[:10]
            }
        }

    os.makedirs(os.path.dirname(comparison_output_json), exist_ok=True)
    with open(comparison_output_json, "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2)

    if error_analysis:
        os.makedirs(os.path.dirname(error_analysis_output_json), exist_ok=True)
        with open(error_analysis_output_json, "w", encoding="utf-8") as f:
            json.dump(error_analysis, f, indent=2)

    print("\n================ MODEL COMPARISON SUMMARY ================")
    print(f"DECISION: {decision}")
    print(f"Rationale: {rationale}\n")
    print(f"Metric                    Baseline CNN      Transfer MobileNetV2      Delta")
    print(f"-----------------------------------------------------------------------------")
    print(f"Accuracy                  {b_acc*100:6.2f}%          {t_acc*100:6.2f}%               {deltas['accuracy_diff']*100:+6.2f}%")
    print(f"Fire Precision            {b_fire['precision']:6.4f}           {t_fire['precision']:6.4f}                {deltas['fire_precision_diff']:+6.4f}")
    print(f"Fire Recall               {b_fire['recall']:6.4f}           {t_fire['recall']:6.4f}                {deltas['fire_recall_diff']:+6.4f}")
    print(f"Fire F1-Score             {b_fire['f1_score']:6.4f}           {t_fire['f1_score']:6.4f}                {deltas['fire_f1_diff']:+6.4f}")
    print(f"False Negatives (Missed)  {b_cm['false_nofire (0,1)']:6d}           {t_cm['false_nofire (0,1)']:6d}                {deltas['false_negatives_diff']:+6d}")
    print(f"False Positives (Alarms)  {b_cm['false_fire (1,0)']:6d}           {t_cm['false_fire (1,0)']:6d}                {deltas['false_positives_diff']:+6d}")
    print("================================-----------------------------\n")

    return comparison, error_analysis


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Compare baseline CNN and transfer learning models")
    parser.add_argument("--baseline-metrics", type=str, default="ml/evaluation/baseline_metrics.json")
    parser.add_argument("--transfer-metrics", type=str, default="ml/evaluation/transfer_metrics.json")
    parser.add_argument("--baseline-model", type=str, default="ml/models/baseline_cnn.keras")
    parser.add_argument("--transfer-model", type=str, default="ml/models/transfer_model.keras")
    parser.add_argument("--comparison-json", type=str, default="ml/evaluation/model_comparison.json")
    parser.add_argument("--error-json", type=str, default="ml/evaluation/error_analysis.json")
    args = parser.parse_args()

    compare_and_analyze(
        baseline_metrics_path=args.baseline_metrics,
        transfer_metrics_path=args.transfer_metrics,
        baseline_model_path=args.baseline_model,
        transfer_model_path=args.transfer_model,
        comparison_output_json=args.comparison_json,
        error_analysis_output_json=args.error_json
    )
