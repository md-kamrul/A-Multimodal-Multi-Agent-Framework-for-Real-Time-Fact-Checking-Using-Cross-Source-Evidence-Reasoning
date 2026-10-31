"""Tests for the terminal evaluation runner."""

from pathlib import Path

import pytest

from backend.models.schemas import FactCheckState, JudgmentResult, Verdict
from evaluation.evaluate import build_summary, evaluate_claims, load_dataset


DATASET = Path("data/evaluation/eval_dataset_40claims.json")


def test_load_dataset_has_unique_claims():
    metadata, claims = load_dataset(DATASET)

    assert metadata["total_claims"] == 30
    assert len(claims) == 30
    assert claims[0]["claim_id"] == "EVAL_001"
    assert claims[-1]["claim_id"] == "EVAL_030"


@pytest.mark.asyncio
async def test_evaluate_claims_and_summary():
    async def fake_runner(text: str) -> FactCheckState:
        verdict = Verdict.TRUE if text == "true claim" else Verdict.FALSE
        return FactCheckState(
            fact_check_id="test",
            status="completed",
            judgment=JudgmentResult(overall_verdict=verdict),
        )

    claims = [
        {"claim_id": "A", "claim_text": "true claim", "claim_verdict": "TRUE"},
        {"claim_id": "B", "claim_text": "false claim", "claim_verdict": "TRUE"},
    ]
    results = await evaluate_claims(claims, fake_runner)
    summary = build_summary(results)

    assert summary["total"] == 2
    assert summary["correct"] == 1
    assert summary["accuracy"] == 0.5
    assert summary["confusion_matrix"]["TRUE"] == {"TRUE": 1, "FALSE": 1}
