import os
import glob
import json
import hashlib
from typing import Dict, List, Tuple, Any, Optional
from PIL import Image

DEFAULT_CLASS_MAPPING = {0: "fire", 1: "smoke"}


class DFireAuditor:
    """
    Comprehensive D-Fire (and YOLO-format) dataset auditor.
    Evaluates dataset layout, annotation integrity, coordinate normalization,
    class distribution, split leakage, and quality metrics.
    """

    def __init__(self, dataset_dir: str = "data/d_fire", class_mapping: Optional[Dict[int, str]] = None):
        self.dataset_dir = os.path.abspath(dataset_dir)
        self.class_mapping = class_mapping or DEFAULT_CLASS_MAPPING

    def locate_splits(self) -> Dict[str, Dict[str, List[str]]]:
        """
        Discovers train, val, test splits and locates image/annotation pairs.
        Supports standard YOLO directory structures:
        1. split/images/ and split/labels/
        2. images/split/ and labels/split/
        3. split/ with paired .jpg and .txt
        4. flat directory
        """
        splits = {"train": {"images": [], "labels": []},
                  "val": {"images": [], "labels": []},
                  "test": {"images": [], "labels": []}}

        if not os.path.exists(self.dataset_dir):
            return splits

        image_exts = (".jpg", ".jpeg", ".png")

        for split in ["train", "val", "test"]:
            # Pattern 1: dataset_dir/split/images & dataset_dir/split/labels
            p1_img = os.path.join(self.dataset_dir, split, "images")
            p1_lbl = os.path.join(self.dataset_dir, split, "labels")

            # Pattern 2: dataset_dir/images/split & dataset_dir/labels/split
            p2_img = os.path.join(self.dataset_dir, "images", split)
            p2_lbl = os.path.join(self.dataset_dir, "labels", split)

            # Pattern 3: dataset_dir/split/
            p3 = os.path.join(self.dataset_dir, split)

            if os.path.exists(p1_img):
                img_dir, lbl_dir = p1_img, p1_lbl
            elif os.path.exists(p2_img):
                img_dir, lbl_dir = p2_img, p2_lbl
            elif os.path.exists(p3):
                img_dir, lbl_dir = p3, p3
            else:
                continue

            for root, _, files in os.walk(img_dir):
                for f in files:
                    if f.lower().endswith(image_exts):
                        img_path = os.path.join(root, f)
                        base_name = os.path.splitext(f)[0]
                        lbl_path = os.path.join(lbl_dir, base_name + ".txt")
                        splits[split]["images"].append(img_path)
                        if os.path.exists(lbl_path):
                            splits[split]["labels"].append(lbl_path)

        # Fallback: check flat dataset directory if no splits found
        total_found = sum(len(v["images"]) for v in splits.values())
        if total_found == 0 and os.path.exists(self.dataset_dir):
            all_imgs = []
            for root, _, files in os.walk(self.dataset_dir):
                for f in files:
                    if f.lower().endswith(image_exts):
                        all_imgs.append(os.path.join(root, f))
            splits["train"]["images"] = all_imgs
            for img in all_imgs:
                lbl = os.path.splitext(img)[0] + ".txt"
                if os.path.exists(lbl):
                    splits["train"]["labels"].append(lbl)

        return splits

    def parse_yolo_annotation(self, filepath: str) -> Dict[str, Any]:
        """
        Parses and validates a single YOLO annotation text file.
        Format: class_id x_center y_center width height
        """
        results = {
            "valid_boxes": [],
            "malformed_lines": 0,
            "out_of_bounds_coords": 0,
            "invalid_dimensions": 0,
            "invalid_class_ids": 0,
            "raw_lines_count": 0
        }

        if not os.path.exists(filepath):
            return results

        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            lines = [l.strip() for l in f.readlines() if l.strip()]

        results["raw_lines_count"] = len(lines)

        for line in lines:
            tokens = line.split()
            if len(tokens) != 5:
                results["malformed_lines"] += 1
                continue

            try:
                class_id = int(tokens[0])
                x_center = float(tokens[1])
                y_center = float(tokens[2])
                width = float(tokens[3])
                height = float(tokens[4])
            except ValueError:
                results["malformed_lines"] += 1
                continue

            # Bounds validation
            if not (0.0 <= x_center <= 1.0 and 0.0 <= y_center <= 1.0):
                results["out_of_bounds_coords"] += 1
                continue

            if width <= 0.0 or width > 1.0 or height <= 0.0 or height > 1.0:
                results["invalid_dimensions"] += 1
                continue

            results["valid_boxes"].append({
                "class_id": class_id,
                "x_center": x_center,
                "y_center": y_center,
                "width": width,
                "height": height,
                "area": width * height
            })

        return results

    def compute_image_hash(self, filepath: str) -> str:
        """Computes MD5 hash of an image file to check for duplicates."""
        hasher = hashlib.md5()
        with open(filepath, "rb") as f:
            buf = f.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = f.read(65536)
        return hasher.hexdigest()

    def audit(self) -> Dict[str, Any]:
        """
        Executes complete audit routine and returns structured summary dictionary.
        """
        dataset_exists = os.path.exists(self.dataset_dir)
        splits = self.locate_splits()

        split_stats = {}
        all_hashes = {}
        duplicate_images = []
        total_images = 0
        total_labels = 0
        total_valid_boxes = 0

        class_counts = {cid: 0 for cid in self.class_mapping.keys()}
        unknown_class_counts = {}

        total_fire_images = 0
        total_smoke_images = 0
        total_both_images = 0
        total_negative_images = 0

        malformed_total = 0
        out_of_bounds_total = 0
        invalid_dim_total = 0
        missing_annotation_files = 0

        box_size_distribution = {"small (<5%)": 0, "medium (5-25%)": 0, "large (>25%)": 0}
        image_resolutions = []

        for split_name, data in splits.items():
            img_list = data["images"]
            lbl_list = data["labels"]

            num_imgs = len(img_list)
            num_lbls = len(lbl_list)

            total_images += num_imgs
            total_labels += num_lbls

            split_fire_imgs = 0
            split_smoke_imgs = 0
            split_both_imgs = 0
            split_neg_imgs = 0
            split_boxes = 0

            for img_path in img_list:
                # Hash check for leakage
                img_hash = self.compute_image_hash(img_path)
                if img_hash in all_hashes:
                    duplicate_images.append({
                        "file1": all_hashes[img_hash]["path"],
                        "split1": all_hashes[img_hash]["split"],
                        "file2": img_path,
                        "split2": split_name
                    })
                else:
                    all_hashes[img_hash] = {"path": img_path, "split": split_name}

                # Sample 20 images for resolution check
                if len(image_resolutions) < 20:
                    try:
                        with Image.open(img_path) as im:
                            image_resolutions.append(im.size)
                    except Exception:
                        pass

                base_name = os.path.splitext(os.path.basename(img_path))[0]
                lbl_path = os.path.join(os.path.dirname(img_path), base_name + ".txt")
                if not os.path.exists(lbl_path):
                    # Check parent labels dir if exists
                    alt_lbl = img_path.replace("\\images\\", "\\labels\\").replace("/images/", "/labels/")
                    alt_lbl = os.path.splitext(alt_lbl)[0] + ".txt"
                    if os.path.exists(alt_lbl):
                        lbl_path = alt_lbl
                    else:
                        lbl_path = None

                if lbl_path is None or not os.path.exists(lbl_path):
                    missing_annotation_files += 1
                    split_neg_imgs += 1
                    total_negative_images += 1
                    continue

                parsed = self.parse_yolo_annotation(lbl_path)
                malformed_total += parsed["malformed_lines"]
                out_of_bounds_total += parsed["out_of_bounds_coords"]
                invalid_dim_total += parsed["invalid_dimensions"]

                boxes = parsed["valid_boxes"]
                split_boxes += len(boxes)
                total_valid_boxes += len(boxes)

                classes_in_img = set()
                for b in boxes:
                    cid = b["class_id"]
                    classes_in_img.add(cid)
                    if cid in class_counts:
                        class_counts[cid] += 1
                    else:
                        unknown_class_counts[cid] = unknown_class_counts.get(cid, 0) + 1

                    # Size distribution
                    area = b["area"]
                    if area < 0.05:
                        box_size_distribution["small (<5%)"] += 1
                    elif area < 0.25:
                        box_size_distribution["medium (5-25%)"] += 1
                    else:
                        box_size_distribution["large (>25%)"] += 1

                has_fire = (0 in classes_in_img)
                has_smoke = (1 in classes_in_img)

                if has_fire and has_smoke:
                    split_both_imgs += 1
                    split_fire_imgs += 1
                    split_smoke_imgs += 1
                    total_both_images += 1
                    total_fire_images += 1
                    total_smoke_images += 1
                elif has_fire:
                    split_fire_imgs += 1
                    total_fire_images += 1
                elif has_smoke:
                    split_smoke_imgs += 1
                    total_smoke_images += 1
                else:
                    split_neg_imgs += 1
                    total_negative_images += 1

            split_stats[split_name] = {
                "images_count": num_imgs,
                "labels_count": num_lbls,
                "valid_boxes_count": split_boxes,
                "fire_images": split_fire_imgs,
                "smoke_images": split_smoke_imgs,
                "both_images": split_both_imgs,
                "negative_images": split_neg_imgs
            }

        # Determine Dataset Quality Decision
        if not dataset_exists or total_images == 0:
            decision = "NOT SUITABLE"
            rationale = f"Dataset directory '{self.dataset_dir}' does not exist or contains no images. Dataset must be supplied before training."
        elif malformed_total > 0 or out_of_bounds_total > 0:
            decision = "SUITABLE WITH CLEANUP"
            rationale = f"Dataset found with {total_images} images. Contains {malformed_total} malformed lines and {out_of_bounds_total} out-of-bounds annotations requiring cleanup."
        elif len(duplicate_images) > 0:
            decision = "SUITABLE WITH CLEANUP"
            rationale = f"Dataset found with {len(duplicate_images)} duplicate images across splits requiring deduplication."
        else:
            decision = "SUITABLE"
            rationale = f"Dataset structure valid with {total_images} images and {total_valid_boxes} valid annotations across splits."

        audit_report = {
            "dataset_directory": self.dataset_dir,
            "dataset_exists": dataset_exists,
            "quality_decision": decision,
            "decision_rationale": rationale,
            "totals": {
                "images": total_images,
                "labels": total_labels,
                "valid_bounding_boxes": total_valid_boxes,
                "fire_images": total_fire_images,
                "smoke_images": total_smoke_images,
                "both_fire_and_smoke_images": total_both_images,
                "negative_images": total_negative_images
            },
            "class_distribution": {
                self.class_mapping.get(cid, f"class_{cid}"): count for cid, count in class_counts.items()
            },
            "unknown_classes": unknown_class_counts,
            "splits": split_stats,
            "annotation_validation": {
                "valid_boxes": total_valid_boxes,
                "malformed_lines": malformed_total,
                "out_of_bounds_coords": out_of_bounds_total,
                "invalid_dimensions": invalid_dim_total,
                "missing_annotation_files": missing_annotation_files
            },
            "box_size_distribution": box_size_distribution,
            "cross_split_duplicates_count": len(duplicate_images),
            "duplicates_sample": duplicate_images[:5],
            "sample_resolutions": [f"{w}x{h}" for w, h in image_resolutions[:5]]
        }

        return audit_report

    def export_artifacts(
        self,
        output_json: str = "ml/evaluation/phase3_dataset_audit.json",
        output_md: str = "ml/evaluation/phase3_dataset_audit_report.md"
    ) -> Dict[str, Any]:
        """
        Executes audit and exports machine-readable JSON and human-readable Markdown.
        """
        report = self.audit()

        os.makedirs(os.path.dirname(output_json), exist_ok=True)
        with open(output_json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        # Generate Markdown Report
        md_content = f"""# FIREGUARD AI — Phase 3 Dataset Audit Report

## Audit Overview
- **Dataset Path**: `{report['dataset_directory']}`
- **Dataset Discovered**: `{report['dataset_exists']}`
- **Quality Decision**: **`{report['quality_decision']}`**
- **Rationale**: {report['decision_rationale']}

---

## Dataset Summary Statistics

| Category | Count |
| :--- | :---: |
| **Total Images** | {report['totals']['images']} |
| **Total Label Files** | {report['totals']['labels']} |
| **Total Valid Bounding Boxes** | {report['totals']['valid_bounding_boxes']} |
| **Fire Images** | {report['totals']['fire_images']} |
| **Smoke Images** | {report['totals']['smoke_images']} |
| **Images with Both Fire & Smoke** | {report['totals']['both_fire_and_smoke_images']} |
| **Negative Images** | {report['totals']['negative_images']} |

---

## Class Distribution
"""
        for cls_name, count in report['class_distribution'].items():
            md_content += f"- **{cls_name}**: {count} bounding boxes\n"

        md_content += f"""
---

## Annotation Validation Breakdown
- **Valid Bounding Boxes**: {report['annotation_validation']['valid_boxes']}
- **Malformed Lines**: {report['annotation_validation']['malformed_lines']}
- **Out of Bounds Coordinates**: {report['annotation_validation']['out_of_bounds_coords']}
- **Invalid Box Dimensions**: {report['annotation_validation']['invalid_dimensions']}
- **Missing Annotation Files**: {report['annotation_validation']['missing_annotation_files']}

---

## Split Distribution

| Split | Images | Labels | Valid Boxes | Fire Imgs | Smoke Imgs | Both | Negative |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
"""
        for s_name, s_data in report['splits'].items():
            md_content += f"| **{s_name}** | {s_data['images_count']} | {s_data['labels_count']} | {s_data['valid_boxes_count']} | {s_data['fire_images']} | {s_data['smoke_images']} | {s_data['both_images']} | {s_data['negative_images']} |\n"

        md_content += f"""
---

## Cross-Split Leakage & Duplicate Analysis
- **Duplicate Images Detected Across Splits**: {report['cross_split_duplicates_count']}
"""

        os.makedirs(os.path.dirname(output_md), exist_ok=True)
        with open(output_md, "w", encoding="utf-8") as f:
            f.write(md_content)

        print(f"Exported JSON audit report to: {output_json}")
        print(f"Exported Markdown audit report to: {output_md}")
        return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Audit D-Fire / YOLO fire & smoke dataset for FIREGUARD AI")
    parser.add_argument("--dataset-dir", type=str, default="data/d_fire", help="Target dataset directory path")
    parser.add_argument("--output-json", type=str, default="ml/evaluation/phase3_dataset_audit.json")
    parser.add_argument("--output-md", type=str, default="ml/evaluation/phase3_dataset_audit_report.md")
    args = parser.parse_args()

    auditor = DFireAuditor(dataset_dir=args.dataset_dir)
    report = auditor.export_artifacts(output_json=args.output_json, output_md=args.output_md)

    print("\n================ AUDIT SUMMARY ================")
    print(f"Dataset Path: {report['dataset_directory']}")
    print(f"Decision:     {report['quality_decision']}")
    print(f"Rationale:    {report['decision_rationale']}")
    print(f"Total Images: {report['totals']['images']}")
    print(f"Valid Boxes:  {report['totals']['valid_bounding_boxes']}")
    print("===============================================\n")
