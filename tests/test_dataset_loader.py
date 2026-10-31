"""Tests for loading and validating the evaluation dataset."""

import json
import os
import pytest
from backend.models.schemas import (
    Verdict,
    InputType,
    ClaimType,
    EvidenceRelation,
    TemporalStatus,
    ImageContextVerdict,
    SourceTier,
)

EVAL_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "evaluation", "evaluation_set.jsonl")


def test_evaluation_dataset_exists():
    assert os.path.exists(EVAL_PATH), f"Dataset file not found at {EVAL_PATH}"


def test_evaluation_dataset_schema_and_distribution():
    with open(EVAL_PATH, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]

    assert len(records) == 50, f"Expected 50 cases, got {len(records)}"

    # Unique IDs
    case_ids = [r["case_id"] for r in records]
    assert len(case_ids) == len(set(case_ids)), "Duplicate case_id found"

    # Bangladesh cases
    bd_cases = [r for r in records if r.get("country_or_region") == "bangladesh"]
    assert len(bd_cases) >= 20, f"Expected at least 20 BD cases, got {len(bd_cases)}"

    # Multi-claim cases
    multi_claims = [r for r in records if len(r.get("gold_claims", [])) >= 3]
    assert len(multi_claims) >= 10, f"Expected at least 10 multi-claim cases, got {len(multi_claims)}"

    # Contradiction cases
    contradictions = [r for r in records if r.get("expected_contradiction")]
    assert len(contradictions) >= 5, f"Expected at least 5 contradiction cases, got {len(contradictions)}"

    # Outdated cases
    outdated = [r for r in records if r.get("gold_temporal_status") == "OUTDATED"]
    assert len(outdated) >= 5, f"Expected at least 5 outdated cases, got {len(outdated)}"

    # Image cases
    images = [r for r in records if r.get("input_type") == "image"]
    assert len(images) == 5, f"Expected 5 image cases, got {len(images)}"

    # Schema integrity
    for r in records:
        assert Verdict(r["gold_verdict"])
        assert InputType(r["input_type"])
        assert TemporalStatus(r["gold_temporal_status"])
        if r.get("gold_image_context_verdict"):
            assert ImageContextVerdict(r["gold_image_context_verdict"])

        for c in r.get("gold_claims", []):
            assert ClaimType(c["claim_type"])
            assert Verdict(c["gold_verdict"])
            assert EvidenceRelation(c["gold_evidence_relation"])
            assert TemporalStatus(c["gold_temporal_status"])

        for e in r.get("gold_evidence", []):
            assert EvidenceRelation(e["relation"])
            assert SourceTier(e["source_tier"])
            assert 0.0 <= e["credibility_score"] <= 1.0
