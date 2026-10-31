"""Run the fact-checking pipeline against the evaluation dataset.

Usage:
    python -m evaluation.evaluate --dataset data/evaluation/eval_dataset_40claims.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import time
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Awaitable, Callable, Sequence

from backend.models.schemas import FactCheckState, Verdict


DEFAULT_DATASET = Path("data/evaluation/eval_dataset_40claims.json")
LOGGER = logging.getLogger(__name__)
Runner = Callable[[str], Awaitable[FactCheckState]]


@dataclass
class EvaluationResult:
    claim_id: str
    expected_verdict: str
    predicted_verdict: str | None
    correct: bool
    duration_seconds: float
    error: str | None = None


def load_dataset(path: Path) -> tuple[dict, list[dict]]:
    """Load and validate the JSON evaluation dataset."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Dataset file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Dataset is not valid JSON: {exc}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        raise ValueError("Dataset must contain a top-level 'claims' array")

    claims = payload["claims"]
    required = {"claim_id", "claim_text", "claim_verdict"}
    for index, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict) or not required.issubset(claim):
            raise ValueError(
                f"Claim {index} must contain: {', '.join(sorted(required))}"
            )
        try:
            Verdict(claim["claim_verdict"])
        except ValueError as exc:
            raise ValueError(
                f"Claim {claim['claim_id']} has an invalid verdict: "
                f"{claim['claim_verdict']}"
            ) from exc

    ids = [claim["claim_id"] for claim in claims]
    if len(ids) != len(set(ids)):
        raise ValueError("Dataset contains duplicate claim_id values")

    return payload.get("dataset_metadata", {}), claims


def _predicted_verdict(state: FactCheckState) -> str | None:
    """Extract the pipeline's overall verdict from a completed state."""
    if state.judgment is None:
        return None
    verdict = state.judgment.overall_verdict
    return verdict.value if isinstance(verdict, Verdict) else str(verdict)


async def evaluate_claims(
    claims: Sequence[dict],
    runner: Runner,
) -> list[EvaluationResult]:
    """Run each claim through the supplied pipeline runner."""
    results: list[EvaluationResult] = []
    for claim in claims:
        started = time.perf_counter()
        try:
            state = await runner(claim["claim_text"])
            predicted = _predicted_verdict(state)
            error = state.error_message if state.status == "error" else None
            results.append(
                EvaluationResult(
                    claim_id=claim["claim_id"],
                    expected_verdict=claim["claim_verdict"],
                    predicted_verdict=predicted,
                    correct=predicted == claim["claim_verdict"],
                    duration_seconds=time.perf_counter() - started,
                    error=error,
                )
            )
        except Exception as exc:
            LOGGER.exception("Evaluation failed for %s", claim["claim_id"])
            results.append(
                EvaluationResult(
                    claim_id=claim["claim_id"],
                    expected_verdict=claim["claim_verdict"],
                    predicted_verdict=None,
                    correct=False,
                    duration_seconds=time.perf_counter() - started,
                    error=str(exc),
                )
            )
    return results


def build_summary(results: Sequence[EvaluationResult]) -> dict:
    """Build aggregate accuracy and confusion metrics."""
    total = len(results)
    correct = sum(result.correct for result in results)
    expected_counts = Counter(result.expected_verdict for result in results)
    per_verdict: dict[str, dict[str, int | float]] = {}
    for verdict, expected in sorted(expected_counts.items()):
        matching = [
            result for result in results if result.expected_verdict == verdict
        ]
        hits = sum(result.correct for result in matching)
        per_verdict[verdict] = {
            "total": expected,
            "correct": hits,
            "accuracy": hits / expected if expected else 0.0,
        }

    confusion: dict[str, dict[str, int]] = {}
    for result in results:
        predicted = result.predicted_verdict or "ERROR"
        confusion.setdefault(result.expected_verdict, {})
        confusion[result.expected_verdict][predicted] = (
            confusion[result.expected_verdict].get(predicted, 0) + 1
        )

    return {
        "total": total,
        "correct": correct,
        "incorrect": total - correct,
        "accuracy": correct / total if total else 0.0,
        "macro_accuracy": (
            sum(float(item["accuracy"]) for item in per_verdict.values())
            / len(per_verdict)
            if per_verdict
            else 0.0
        ),
        "per_verdict": per_verdict,
        "confusion_matrix": confusion,
        "errors": sum(result.error is not None for result in results),
        "average_duration_seconds": (
            sum(result.duration_seconds for result in results) / total
            if total
            else 0.0
        ),
    }


async def run_evaluation(dataset_path: Path, limit: int | None = None) -> dict:
    """Run the real project pipeline against the dataset."""
    from backend.orchestrator import FactCheckOrchestrator

    _, claims = load_dataset(dataset_path)
    selected_claims = claims[:limit] if limit is not None else claims

    async def runner(text: str) -> FactCheckState:
        return await FactCheckOrchestrator().run(text=text)

    results = await evaluate_claims(selected_claims, runner)
    return {
        "dataset": str(dataset_path),
        "results": [asdict(result) for result in results],
        "summary": build_summary(results),
    }


def _print_report(report: dict) -> None:
    summary = report["summary"]
    print(f"Evaluated: {summary['total']}")
    print(f"Correct:   {summary['correct']}")
    print(f"Accuracy:  {summary['accuracy']:.2%}")
    print(f"Macro avg: {summary['macro_accuracy']:.2%}")
    if summary["errors"]:
        print(f"Errors:    {summary['errors']}")
    print("\nPer-verdict accuracy:")
    for verdict, metrics in summary["per_verdict"].items():
        print(
            f"  {verdict:<18} {metrics['correct']}/{metrics['total']} "
            f"({metrics['accuracy']:.2%})"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate the fact-checking pipeline against a JSON dataset."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help=f"Dataset path (default: {DEFAULT_DATASET})",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Evaluate only the first N claims (useful for a smoke test).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Write the complete results and metrics to a JSON file.",
    )
    args = parser.parse_args(argv)

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be greater than zero")

    try:
        report = asyncio.run(run_evaluation(args.dataset, args.limit))
    except ValueError as exc:
        print(f"Evaluation setup error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nEvaluation cancelled.", file=sys.stderr)
        return 130

    _print_report(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nDetailed report: {args.output}")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    raise SystemExit(main())