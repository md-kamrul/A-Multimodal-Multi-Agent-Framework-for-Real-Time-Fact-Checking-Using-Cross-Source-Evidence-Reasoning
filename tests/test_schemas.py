"""Tests for Pydantic schemas and data models."""

import pytest
from datetime import datetime

from backend.models.schemas import (
    Claim,
    ClaimExtractionResult,
    ClaimImportance,
    ClaimType,
    ContradictionResult,
    Contradiction,
    EvidenceAssessment,
    EvidenceGraph,
    EvidenceNode,
    EvidenceRelation,
    EvidenceVerificationResult,
    FactCheckReport,
    FactCheckScore,
    FactCheckState,
    ImageAnalysisResult,
    ImageContextVerdict,
    InputAnalysis,
    InputType,
    JudgmentResult,
    SearchSource,
    SourceTier,
    SourceType,
    TemporalAnalysis,
    TemporalStatus,
    ClaimVerdict,
    Verdict,
    WebResearchResult,
    ExperimentConfig,
    ExperimentResult,
    EvaluationSample,
    TextFactCheckRequest,
)


class TestEnums:
    """Test enum values and membership."""

    def test_verdict_values(self):
        assert Verdict.TRUE.value == "TRUE"
        assert Verdict.FALSE.value == "FALSE"
        assert Verdict.MISLEADING.value == "MISLEADING"
        assert Verdict.UNVERIFIABLE.value == "UNVERIFIABLE"
        assert Verdict.NOT_FACT_CHECKABLE.value == "NOT_FACT_CHECKABLE"

    def test_evidence_relation_values(self):
        assert EvidenceRelation.SUPPORTS.value == "SUPPORTS"
        assert EvidenceRelation.CONTRADICTS.value == "CONTRADICTS"
        assert EvidenceRelation.INSUFFICIENT.value == "INSUFFICIENT"

    def test_temporal_status_values(self):
        assert TemporalStatus.CURRENT.value == "CURRENT"
        assert TemporalStatus.OUTDATED.value == "OUTDATED"
        assert TemporalStatus.TIME_INCONSISTENT.value == "TIME_INCONSISTENT"

    def test_source_tier_values(self):
        assert SourceTier.TIER_1.value == 1
        assert SourceTier.TIER_5.value == 5

    def test_input_type_values(self):
        assert InputType.TEXT.value == "text"
        assert InputType.IMAGE.value == "image"
        assert InputType.MIXED.value == "mixed"


class TestInputAnalysis:
    """Test InputAnalysis schema."""

    def test_default_values(self):
        ia = InputAnalysis(input_type=InputType.TEXT)
        assert ia.language == "en"
        assert ia.contains_text is True
        assert ia.contains_visual_information is False
        assert ia.requires_web_search is True

    def test_image_input(self):
        ia = InputAnalysis(
            input_type=InputType.IMAGE,
            contains_visual_information=True,
            requires_ocr=True,
            requires_image_analysis=True,
        )
        assert ia.requires_ocr is True
        assert ia.requires_image_analysis is True


class TestClaim:
    """Test Claim schema."""

    def test_create_factual_claim(self):
        claim = Claim(
            claim_id="C001",
            claim="Bangladesh raised fuel prices by 20%.",
            claim_type=ClaimType.FACTUAL,
            importance=ClaimImportance.HIGH,
            entities=["Bangladesh"],
            location="Bangladesh",
            numeric_facts=["20%"],
        )
        assert claim.claim_id == "C001"
        assert claim.claim_type == ClaimType.FACTUAL
        assert "Bangladesh" in claim.entities

    def test_create_opinion_claim(self):
        claim = Claim(
            claim_id="C002",
            claim="The government's decision was bad.",
            claim_type=ClaimType.OPINION,
        )
        assert claim.claim_type == ClaimType.OPINION


class TestClaimExtractionResult:
    """Test ClaimExtractionResult schema."""

    def test_empty_result(self):
        result = ClaimExtractionResult()
        assert len(result.claims) == 0
        assert result.total_claims == 0

    def test_with_claims(self):
        result = ClaimExtractionResult(
            claims=[
                Claim(claim_id="C001", claim="Test claim 1"),
                Claim(
                    claim_id="C002",
                    claim="Test opinion",
                    claim_type=ClaimType.OPINION,
                ),
            ],
            total_claims=2,
            factual_claims=1,
            opinion_claims=1,
        )
        assert result.total_claims == 2


class TestEvidenceGraph:
    """Test EvidenceGraph functionality."""

    def test_empty_graph(self):
        graph = EvidenceGraph()
        assert len(graph.nodes) == 0

    def test_add_nodes(self):
        graph = EvidenceGraph(
            nodes=[
                EvidenceNode(
                    claim_id="C001",
                    source_url="https://example.com",
                    relation=EvidenceRelation.SUPPORTS,
                    strength=0.9,
                ),
                EvidenceNode(
                    claim_id="C001",
                    source_url="https://other.com",
                    relation=EvidenceRelation.CONTRADICTS,
                    strength=0.7,
                ),
                EvidenceNode(
                    claim_id="C002",
                    source_url="https://example.com",
                    relation=EvidenceRelation.SUPPORTS,
                    strength=0.8,
                ),
            ]
        )
        assert len(graph.get_nodes_for_claim("C001")) == 2
        assert len(graph.get_supporting("C001")) == 1
        assert len(graph.get_contradicting("C001")) == 1
        assert len(graph.get_nodes_for_claim("C002")) == 1

    def test_independent_count(self):
        graph = EvidenceGraph(
            nodes=[
                EvidenceNode(
                    claim_id="C001",
                    source_url="https://a.com",
                    relation=EvidenceRelation.SUPPORTS,
                    is_independent=True,
                ),
                EvidenceNode(
                    claim_id="C001",
                    source_url="https://b.com",
                    relation=EvidenceRelation.SUPPORTS,
                    is_independent=False,
                ),
            ]
        )
        assert graph.get_independent_count("C001") == 1


class TestFactCheckScore:
    """Test FactCheckScore schema."""

    def test_default_score(self):
        score = FactCheckScore()
        assert score.final_score == 0.0

    def test_custom_score(self):
        score = FactCheckScore(
            evidence_strength=0.91,
            source_credibility=0.88,
            cross_source_consistency=0.79,
            temporal_consistency=0.95,
            image_context_consistency=0.82,
            final_score=0.87,
        )
        assert score.final_score == 0.87
        assert score.evidence_strength == 0.91


class TestFactCheckState:
    """Test FactCheckState schema."""

    def test_initial_state(self):
        state = FactCheckState(fact_check_id="fc-123")
        assert state.status == "pending"
        assert state.progress_percent == 0.0
        assert state.total_llm_calls == 0

    def test_state_serialization(self):
        state = FactCheckState(
            fact_check_id="fc-123",
            original_text="Test news",
            status="running",
        )
        json_str = state.model_dump_json()
        restored = FactCheckState.model_validate_json(json_str)
        assert restored.fact_check_id == "fc-123"
        assert restored.original_text == "Test news"


class TestExperimentConfig:
    """Test ExperimentConfig schema."""

    def test_baseline_config(self):
        config = ExperimentConfig(
            experiment_id="baseline-1",
            experiment_name="Single LLM Baseline",
            is_baseline=True,
            baseline_type="single_llm",
            enable_web_search=False,
        )
        assert config.is_baseline is True
        assert config.enable_web_search is False

    def test_ablation_config(self):
        config = ExperimentConfig(
            experiment_id="ablation-no-contradiction",
            experiment_name="Without Contradiction Detection",
            enable_contradiction_detection=False,
        )
        assert config.enable_contradiction_detection is False
        assert config.enable_temporal_reasoning is True  # default


class TestAPIModels:
    """Test API request/response models."""

    def test_text_request(self):
        req = TextFactCheckRequest(text="Test news claim")
        assert req.text == "Test news claim"
        assert req.language == "en"
