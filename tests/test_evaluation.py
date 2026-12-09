import csv
import json

import pytest

from backend.app import config
from backend.app.services import analysis_service
from evaluation import baseline
from evaluation.__main__ import DATASET, evaluate, main
from evaluation.metrics import summarize


def test_rule_threshold_and_no_double_counting():
    assert baseline.predict("Urgent urgent: https://notice.invalid")[0:2] == ("legitimate", 2)
    assert baseline.predict("Please SEND your OTP") == ("scam", 3, ["credential_request"])
    assert baseline.predict("Pay a materials fee at https://workshop.invalid")[0:2] == ("scam", 3)


def test_metrics_include_errors_and_abstentions_in_denominators():
    outcomes = [("scam", "scam"), ("scam", "legitimate"), ("scam", "abstain"),
                ("legitimate", "scam"), ("legitimate", "legitimate"), ("legitimate", "error")]
    rows = [dict(id=str(i), label=label, prediction=prediction, latency_ms=i)
            for i, (label, prediction) in enumerate(outcomes)]
    metrics = summarize(rows)
    assert metrics["accuracy"] == pytest.approx(1 / 3)
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == pytest.approx(1 / 3)
    assert metrics["f1"] == pytest.approx(0.4)
    assert metrics["failed"] == metrics["abstained"] == 1
    assert metrics["false_positives"] == ["3"]
    assert metrics["false_negatives"] == ["1"]
    assert metrics["confusion_matrix"]["legitimate"]["error"] == 1
    assert metrics["latency_ms"]["median"] == 2.5


def test_offline_reproduction_and_exports(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "AI_PROVIDER", "openai")

    def forbidden():
        pytest.fail("Offline CLI tried to construct a live client")

    monkeypatch.setattr(analysis_service, "_create_openai_client", forbidden)
    results = []
    for name in ("first", "second"):
        directory = tmp_path / name
        assert main(["--output-dir", str(directory)]) == 0
        report = json.loads((directory / "results.json").read_text(encoding="utf-8"))
        assert not report["live_openai_authorized"]
        rules, mock = report["runs"]
        assert rules["metrics"]["false_positives"] and rules["metrics"]["false_negatives"]
        assert mock["metrics"]["abstained"] == 48
        assert mock["metrics"]["precision"] is None
        assert "Pipeline verification only" in (directory / "report.md").read_text(encoding="utf-8")
        with (directory / "predictions.csv").open(encoding="utf-8", newline="") as file:
            assert len(list(csv.DictReader(file))) == 96
        del report["run_timestamp"]
        for run in report["runs"]:
            del run["metrics"]["latency_ms"]
            for groups in run["slices"].values():
                for scores in groups.values():
                    del scores["latency_ms"]
            for row in run["predictions"]:
                del row["latency_ms"]
        results.append(report)
    assert results[0] == results[1]


def test_failed_live_prediction_is_explicit_but_has_no_performance(monkeypatch):
    samples = json.loads(DATASET.read_bytes())["samples"][:1]
    with pytest.raises(ValueError, match="authorization"):
        evaluate(samples, "openai")

    def fail(*args, **kwargs):
        raise analysis_service.AnalysisProviderError("sensitive details")

    monkeypatch.setattr(analysis_service, "analyze_content", fail)
    run = evaluate(samples, "openai", live_openai=True)
    assert run["completed"] is False
    assert run["metrics"] is None
    assert run["predictions"][0]["prediction"] == "error"
    assert run["predictions"][0]["error"] == "AnalysisProviderError"
    assert "sensitive details" not in str(run)


def test_wilson_intervals_and_empty_denominators():
    from evaluation.metrics import wilson
    assert wilson(0, 0) is None
    assert wilson(5, 10) == pytest.approx([0.236593, 0.763407], abs=1e-6)
    assert wilson(0, 10)[0] == pytest.approx(0)
    assert wilson(10, 10)[1] == pytest.approx(1)


def test_dataset_splits_and_duplicate_rejection(tmp_path):
    from evaluation.__main__ import load_dataset
    dataset, _ = load_dataset(DATASET)
    development = [row for row in dataset["samples"] if row["split"] == "development"]
    test = [row for row in dataset["samples"] if row["split"] == "test"]
    assert len(development) == 24 and len(test) == 48
    assert {row["content"] for row in development}.isdisjoint(row["content"] for row in test)
    for evidence_type in ("EMAIL", "SMS", "ADVERTISEMENT"):
        for label in ("scam", "legitimate"):
            assert sum(row["evidence_type"] == evidence_type and row["label"] == label for row in test) == 8
    dataset["samples"].append(dataset["samples"][0])
    path = tmp_path / "duplicate.json"
    path.write_text(json.dumps(dataset))
    with pytest.raises(ValueError, match="duplicate"):
        load_dataset(path)


def test_development_selection_and_legacy_dataset(tmp_path):
    for dataset, extra in ((DATASET, []), (DATASET.with_name("dataset-v1.json"), ["--dataset", str(DATASET.with_name("dataset-v1.json"))])):
        assert main(["--output-dir", str(tmp_path), "--split", "development", *extra]) == 0
        report = json.loads((tmp_path / "results.json").read_text())
        assert report["sample_count"] == 24
        assert report["split"] == "development"
