"""Evaluate the local model on a labeled CSV file."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .model import NewsClassifier, model_directory

ALIASES = {
    "culture": "arts, culture, entertainment and media",
    "sports": "sport",
}


def evaluate(model, path):
    actual, predicted = [], []
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"title", "text", "category"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires title, text and category columns.")
        for row in reader:
            label = row["category"].strip().lower()
            label = ALIASES.get(label, label)
            if label not in model.labels:
                raise ValueError(f"Unknown category: {label}")
            article = "\n\n".join(x.strip() for x in (row["title"], row["text"]) if x and x.strip())
            if not article:
                raise ValueError("Empty article in evaluation data.")
            scores = model.predict(article)
            actual.append(label)
            predicted.append(max(scores, key=scores.get))
    if not actual:
        raise ValueError("Evaluation data is empty.")
    labels = sorted(set(actual) | set(predicted))
    matrix = Counter(zip(actual, predicted))
    per_class = {}
    for label in labels:
        tp = matrix[label, label]
        fp = sum(matrix[other, label] for other in labels if other != label)
        fn = sum(matrix[label, other] for other in labels if other != label)
        per_class[label] = {"support": tp + fn, "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0}
    reference_labels = set(actual)
    return {
        "count": len(actual),
        "accuracy": sum(a == p for a, p in zip(actual, predicted)) / len(actual),
        "macro_f1_reference_classes": sum(per_class[label]["f1"] for label in reference_labels) / len(reference_labels),
        "per_class": per_class,
        "labels": labels,
        "confusion_matrix": [[matrix[a, p] for p in labels] for a in labels],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, default=model_directory())
    args = parser.parse_args()
    print(json.dumps(evaluate(NewsClassifier(args.model_dir), args.data), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
