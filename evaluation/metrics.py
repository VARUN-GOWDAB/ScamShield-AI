"""Binary metrics with separate abstention and failure columns."""

from statistics import mean, median
from math import sqrt

LABELS = ("scam", "legitimate")
OUTCOMES = (*LABELS, "abstain", "error")


def ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def summarize(rows: list[dict]) -> dict:
    matrix = {label: dict.fromkeys(OUTCOMES, 0) for label in LABELS}
    for row in rows:
        matrix[row["label"]][row["prediction"]] += 1

    by_class = {}
    for label, counts in matrix.items():
        tp = counts[label]
        support = sum(counts.values())
        predicted = sum(actual[label] for actual in matrix.values())
        by_class[label] = {
            "support": support,
            "precision": ratio(tp, predicted),
            "recall": ratio(tp, support),
            "f1": ratio(2 * tp, support + predicted),
        }
    total = len(rows)
    timings = [row["latency_ms"] for row in rows]
    return {
        "total": total,
        "accuracy": ratio(sum(matrix[label][label] for label in LABELS), total),
        "intervals_95": {
            "method": "Wilson score; synthetic sample assumptions limit interpretation",
            "accuracy": wilson(sum(matrix[label][label] for label in LABELS), total),
            "precision": wilson(matrix["scam"]["scam"], sum(counts["scam"] for counts in matrix.values())),
            "recall": wilson(matrix["scam"]["scam"], sum(matrix["scam"].values())),
        },
        **{name: by_class["scam"][name] for name in ("precision", "recall", "f1")},
        "classified": sum(counts[label] for counts in matrix.values() for label in LABELS),
        "abstained": sum(counts["abstain"] for counts in matrix.values()),
        "failed": sum(counts["error"] for counts in matrix.values()),
        "confusion_matrix": matrix,
        "per_class": by_class,
        "latency_ms": {
            "mean": mean(timings) if timings else None,
            "median": median(timings) if timings else None,
            "max": max(timings) if timings else None,
        },
        "false_positives": [row["id"] for row in rows
                            if row["label"] == "legitimate" and row["prediction"] == "scam"],
        "false_negatives": [row["id"] for row in rows
                            if row["label"] == "scam" and row["prediction"] == "legitimate"],
    }


def wilson(successes: int, total: int) -> list[float] | None:
    """Two-sided 95% Wilson score interval for a binomial proportion."""
    if not total:
        return None
    z = 1.959963984540054
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    radius = z * sqrt(proportion * (1 - proportion) / total + z * z / (4 * total * total)) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]
