"""Evaluate the bundled fictional corpus without touching application storage."""

import argparse
import csv
import hashlib
import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

from backend.app import config
from backend.app.services import analysis_service as analysis

from . import baseline
from .metrics import OUTCOMES, summarize

DATASET = Path(__file__).with_name("dataset-v2.json")
RISK_MAPPING = {"HIGH": "scam", "MEDIUM": "scam", "LOW": "legitimate", "INCONCLUSIVE": "abstain"}
PURPOSE = {
    "rules": "Detection baseline on the bundled synthetic dataset.",
    "mock": "Pipeline verification only. Mock results do not assess evidence or measure detection.",
    "openai": "Synthetic-dataset advisory detection evaluation.",
    "openrouter": "Synthetic-dataset advisory detection evaluation via OpenRouter.",
}


def evaluate(samples: list[dict], provider: str, *, live_openai: bool = False, live_openrouter: bool = False) -> dict:
    if provider == "openai" and not live_openai:
        raise ValueError("OpenAI evaluation requires explicit authorization.")
    if provider == "openrouter" and not live_openrouter:
        raise ValueError("OpenRouter evaluation requires explicit authorization.")
    execution = None if provider == "rules" else analysis.prepare_execution(provider=provider)
    rows = []
    for sample in samples:
        row = dict(sample, prediction="error", risk=None, score=None, matched_rules=[],
                   error=None, reported_model=None, response_id=None)
        started = perf_counter_ns()
        try:
            if execution is None:
                row["prediction"], row["score"], row["matched_rules"] = baseline.predict(sample["content"])
            else:
                execution.reported_model = execution.provider_response_id = None
                _, result = analysis.analyze_content(
                    sample["evidence_type"], sample["content"], execution=execution
                )
                row["risk"] = result.risk_level.value
                row["prediction"] = RISK_MAPPING[row["risk"]]
        except analysis.AnalysisError as error:
            row["error"] = type(error).__name__
        except Exception:
            row["error"] = "UnexpectedPredictionError"
        row["latency_ms"] = (perf_counter_ns() - started) / 1_000_000
        if execution is not None:
            row["reported_model"] = execution.reported_model
            row["response_id"] = execution.provider_response_id
        rows.append(row)

    summary = summarize(rows)
    completed = summary["failed"] == 0
    return {
        "provider": provider,
        "purpose": PURPOSE[provider],
        "completed": completed,
        "model": analysis.persisted_model(execution) if execution else None,
        "implementation_version": baseline.VERSION if provider == "rules" else (
            analysis.MOCK_IMPLEMENTATION_VERSION if provider == "mock" else None
        ),
        "prompt_version": execution.prompt_version if execution else None,
        "prompt_sha256": execution.prompt_sha256 if execution else None,
        "settings": {"threshold": baseline.THRESHOLD, "rules": baseline.RULES} if execution is None else {
            "risk_mapping": RISK_MAPPING,
            "temperature": None, "seed": None,
            "timeout_seconds": analysis.REQUEST_TIMEOUT_SECONDS if provider in {"openai", "openrouter"} else None,
            "max_output_tokens": execution.instructions.get("max_output_tokens"),
            "sdk_retries": 0 if provider in {"openai", "openrouter"} else None,
        },
        "metrics": summary if completed or provider not in {"openai", "openrouter"} else None,
        "predictions": rows,
    }


def markdown(report: dict) -> str:
    lines = [
        "# ScamShield-AI evaluation", "",
        f"Dataset {report['dataset_version']} · UTC run {report['run_timestamp']}", "",
        f"Split {report['split']} · Samples {report['sample_count']}", "",
        f"Dataset SHA-256 `{report['dataset_sha256']}`", "",
    ]
    for run in report["runs"]:
        lines.extend([
            f"## {run['provider']}", "", run["purpose"], "",
            f"Model `{run['model'] or 'n/a'}` · Prompt `{run['prompt_version'] or 'n/a'}`"
            f" · Implementation `{run['implementation_version'] or 'n/a'}`", "",
        ])
        metrics = run["metrics"]
        if metrics is None:
            lines.extend(["Incomplete live run. Aggregate performance is withheld.", ""])
        else:
            def value(number):
                return "n/a" if number is None else f"{number:.3f}"

            lines.extend([
                "| Accuracy | Scam precision | Scam recall | Scam F1 | Classified | Abstained | Failed |",
                "|---:|---:|---:|---:|---:|---:|---:|",
                "| " + " | ".join(value(metrics[key]) for key in ("accuracy", "precision", "recall", "f1"))
                + " | " + " | ".join(str(metrics[key]) for key in ("classified", "abstained", "failed")) + " |",
                "", "| Actual / predicted | Scam | Legitimate | Abstain | Error |",
                "|---|---:|---:|---:|---:|",
            ])
            for label, counts in metrics["confusion_matrix"].items():
                lines.append(f"| {label} | " + " | ".join(str(counts[key]) for key in OUTCOMES) + " |")
            lines.extend(["", "| Class | Support | Precision | Recall | F1 |", "|---|---:|---:|---:|---:|"])
            for label, scores in metrics["per_class"].items():
                lines.append(f"| {label} | {scores['support']} | " +
                             " | ".join(value(scores[key]) for key in ("precision", "recall", "f1")) + " |")
            lines.extend(["", "95% Wilson intervals", ""])
            for name in ("accuracy", "precision", "recall"):
                interval = metrics["intervals_95"][name]
                lines.append(f"- {name} " + (f"{interval[0]:.3f} to {interval[1]:.3f}" if interval else "undefined"))
            lines.extend(["", "Synthetic authored samples limit population-level interpretation.", "",
                          "| Group | Samples | Accuracy | False positives | False negatives |",
                          "|---|---:|---:|---:|---:|"])
            for field, groups in run.get("slices", {}).items():
                for group, scores in groups.items():
                    lines.append(f"| {field} / {group} | {scores['total']} | {value(scores['accuracy'])} | {len(scores['false_positives'])} | {len(scores['false_negatives'])} |")
            timing = metrics["latency_ms"]
            lines.extend([
                "", f"Latency in ms · mean {value(timing['mean'])} · "
                f"median {value(timing['median'])} · max {value(timing['max'])}", "",
                "False positives · " + (", ".join(metrics["false_positives"]) or "none"),
                "", "False negatives · " + (", ".join(metrics["false_negatives"]) or "none"), "",
            ])
        failures = [f"{row['id']} ({row['error']})" for row in run["predictions"] if row["error"]]
        lines.extend(["Prediction failures · " + (", ".join(failures) or "none"), ""])
    lines.append("See the CSV or JSON for sample text, predictions, matched rules, and per-message latency.")
    return "\n".join(lines) + "\n"


def load_dataset(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    dataset = json.loads(raw)
    samples = dataset["samples"]
    if not samples:
        raise ValueError("Dataset must contain samples.")
    ids, contents = set(), set()
    for sample in samples:
        if sample["id"] in ids or sample["content"].strip().casefold() in contents:
            raise ValueError("Dataset contains duplicate IDs or content.")
        if sample["label"] not in {"scam", "legitimate"} or sample["evidence_type"] not in {"EMAIL", "SMS", "ADVERTISEMENT"}:
            raise ValueError("Invalid dataset label or evidence type.")
        if sample.get("split", "development") not in {"development", "test"} or not sample["content"].strip():
            raise ValueError("Invalid split or empty content.")
        ids.add(sample["id"])
        contents.add(sample["content"].strip().casefold())
    return dataset, raw


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--split", choices=("development", "test", "all"), default="test")
    parser.add_argument(
        "--live-openai", action="store_true",
        help="Authorize sending the bundled fictional evidence text and type to OpenAI. May incur charges.",
    )
    parser.add_argument("--live-openrouter", action="store_true", help="Authorize sending fictional samples to OpenRouter and downstream providers. May incur charges.")
    args = parser.parse_args(argv)
    if args.live_openai:
        issue = config.provider_configuration_issue("openai", config.OPENAI_MODEL)
        if issue:
            parser.error(issue)
        if analysis.persisted_model(analysis.prepare_execution(provider="openai")) is None:
            parser.error("Configure OPENAI_MODEL with a valid model identifier.")
    if args.live_openrouter:
        issue = config.provider_configuration_issue("openrouter", config.OPENROUTER_MODEL)
        if issue:
            parser.error(issue)
    try:
        dataset, dataset_bytes = load_dataset(args.dataset)
    except (ValueError, KeyError, TypeError) as error:
        parser.error(f"Invalid dataset: {error}")
    samples = [sample for sample in dataset["samples"]
               if args.split == "all" or sample.get("split", "development") == args.split]
    if not samples:
        parser.error("Selected split has no samples.")
    providers = ["rules", "mock"] + (["openai"] if args.live_openai else []) + (["openrouter"] if args.live_openrouter else [])
    report = {
        "dataset_version": dataset["version"],
        "split": args.split,
        "sample_count": len(samples),
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "live_openai_authorized": args.live_openai,
        "live_openrouter_authorized": args.live_openrouter,
        "python_version": platform.python_version(),
        "openai_sdk_version": version("openai"),
        "runs": [evaluate(samples, provider, live_openai=args.live_openai, live_openrouter=args.live_openrouter)
                 for provider in providers],
    }
    for run in report["runs"]:
        run["slices"] = {
            field: {value: summarize([row for row in run["predictions"] if row.get(field, "unspecified") == value])
                    for value in sorted({row.get(field, "unspecified") for row in run["predictions"]})}
            for field in ("evidence_type", "scenario")
        } if run["metrics"] is not None else None
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "results.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (args.output_dir / "predictions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        fields = list(report["runs"][0]["predictions"][0])
        writer.writerow(["provider", *fields])
        for run in report["runs"]:
            for row in run["predictions"]:
                writer.writerow([run["provider"], *(json.dumps(row[key]) if key == "matched_rules"
                                                     else row[key] for key in fields)])
    (args.output_dir / "report.md").write_text(markdown(report), encoding="utf-8")
    print(f"Evaluation results saved to {args.output_dir.resolve()}")
    return int(any(not run["completed"] for run in report["runs"]))


if __name__ == "__main__":
    raise SystemExit(main())
