"""Compare two completed independent annotation packets without changing labels."""

import argparse
import json
from pathlib import Path

LABELS = ("scam", "legitimate", "uncertain")


def annotations(packet: dict, expected_ids: set[str]) -> dict[str, str]:
    rows = packet["annotations"]
    labels = {row["id"]: row["label"] for row in rows}
    if len(labels) != len(rows) or set(labels) != expected_ids:
        raise ValueError("Annotation IDs must exactly match the candidate corpus without duplicates.")
    if any(row["label"] not in LABELS or not row.get("rationale", "").strip() for row in rows):
        raise ValueError("Each annotation needs a valid label and a written rationale.")
    return labels


def compare(candidate: dict, first: dict, second: dict) -> dict:
    expected = {row["id"] for row in candidate["samples"]}
    if not expected:
        raise ValueError("Candidate corpus is empty.")
    reviewers = [packet.get("reviewer_id", "").strip() for packet in (first, second)]
    if not all(reviewers) or reviewers[0] == reviewers[1]:
        raise ValueError("Two distinct nonempty reviewer IDs are required.")
    if any(packet.get("dataset_version") != candidate["version"] for packet in (first, second)):
        raise ValueError("Reviewer dataset versions must match the candidate corpus.")
    left, right = (annotations(packet, expected) for packet in (first, second))
    count = len(expected)
    matrix = {label: dict.fromkeys(LABELS, 0) for label in LABELS}
    for identifier in expected:
        matrix[left[identifier]][right[identifier]] += 1
    observed = sum(matrix[label][label] for label in LABELS) / count
    chance = sum(sum(matrix[label].values()) * sum(row[label] for row in matrix.values())
                 for label in LABELS) / (count * count)
    return {
        "dataset_version": candidate["version"], "reviewers": reviewers,
        "total": count, "agreement": observed,
        "cohen_kappa": (observed - chance) / (1 - chance) if chance < 1 else None,
        "confusion_matrix": matrix,
        "disagreements": [{"id": identifier, "first": left[identifier], "second": right[identifier]}
                          for identifier in sorted(expected) if left[identifier] != right[identifier]],
        "uncertain_ids": sorted(identifier for identifier in expected
                                if "uncertain" in (left[identifier], right[identifier])),
        "status": "awaiting_adjudication",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--candidate", type=Path, default=Path(__file__).with_name("review") / "candidate-v3.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = compare(*(json.loads(path.read_text(encoding="utf-8"))
                           for path in (args.candidate, args.first, args.second)))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
