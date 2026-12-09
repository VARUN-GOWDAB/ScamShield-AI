import copy
import json
from pathlib import Path

import pytest

from evaluation.review_agreement import compare, main


def packets():
    candidate = {"version": "test", "samples": [{"id": str(i)} for i in range(4)]}
    first = {"dataset_version": "test", "reviewer_id": "a", "annotations": [
        {"id": str(i), "label": label, "rationale": "Text supports this label."}
        for i, label in enumerate(["scam", "scam", "legitimate", "legitimate"])]}
    second = copy.deepcopy(first)
    second["reviewer_id"] = "b"
    second["annotations"][1]["label"] = "legitimate"
    return candidate, first, second


def test_agreement_and_kappa():
    result = compare(*packets())
    assert result["agreement"] == .75
    assert result["cohen_kappa"] == .5
    assert result["disagreements"] == [{"id": "1", "first": "scam", "second": "legitimate"}]


@pytest.mark.parametrize("problem", ["same_reviewer", "blank_label", "missing", "duplicate", "version"])
def test_incomplete_review_rejected(problem):
    candidate, first, second = packets()
    if problem == "same_reviewer": second["reviewer_id"] = "a"
    if problem == "blank_label": second["annotations"][0]["label"] = ""
    if problem == "missing": second["annotations"].pop()
    if problem == "duplicate": second["annotations"].append(second["annotations"][0])
    if problem == "version": second["dataset_version"] = "other"
    with pytest.raises(ValueError): compare(candidate, first, second)


def test_uncertain_and_degenerate_kappa():
    candidate, first, second = packets()
    for packet in (first, second):
        for row in packet["annotations"]: row["label"] = "uncertain"
    result = compare(candidate, first, second)
    assert result["cohen_kappa"] is None
    assert len(result["uncertain_ids"]) == 4


def test_candidate_packet_is_unlabeled_and_complete():
    root = Path(__file__).resolve().parents[1] / "evaluation/review"
    candidate = json.loads((root / "candidate-v3.json").read_text())
    template = json.loads((root / "reviewer-template.json").read_text())
    samples = candidate["samples"]
    assert len(samples) == 120
    assert len({row["id"] for row in samples}) == len({row["content"] for row in samples}) == 120
    assert all("label" not in row for row in samples)
    assert {row["id"] for row in samples} == {row["id"] for row in template["annotations"]}
    with pytest.raises(ValueError): compare(candidate, template, template)
