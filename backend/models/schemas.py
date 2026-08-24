"""
Pydantic schemas for the Multimodal Multi-Agent News Fact-Checking System.

Contains all data models used across agents, orchestrator, API, and evaluation.
Every inter-agent communication uses these typed models.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ═══════════════════════════════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════════════════════════════


class InputType(str, enum.Enum):
    """Type of user input."""
    TEXT = "text"
    IMAGE = "image"
    MIXED = "mixed"
    URL = "url"


class ClaimType(str, enum.Enum):
    """Classification of an extracted claim."""
    FACTUAL = "factual"
    OPINION = "opinion"
    PREDICTION = "prediction"


class ClaimImportance(str, enum.Enum):
    """Importance level of a claim."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class EvidenceRelation(str, enum.Enum):
    """How a piece of evidence relates to a claim."""
    SUPPORTS = "SUPPORTS"
    PARTIALLY_SUPPORTS = "PARTIALLY_SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    IRRELEVANT = "IRRELEVANT"
    INSUFFICIENT = "INSUFFICIENT"


class SourceType(str, enum.Enum):
    """Type of information source."""
    OFFICIAL = "official"
    NEWS = "news"
    BLOG = "blog"
    SOCIAL = "social"
    ACADEMIC = "academic"
    UNKNOWN = "unknown"


class SourceTier(int, enum.Enum):
    """Source credibility tier (1 = highest, 5 = lowest)."""
    TIER_1 = 1  # Government, regulatory, official
    TIER_2 = 2  # Reuters, AP, BBC, AFP
    TIER_3 = 3  # Established secondary publications
    TIER_4 = 4  # Unknown blogs / aggregators
    TIER_5 = 5  # Social media / unverified


class Verdict(str, enum.Enum):
    """Fact-check verdict for a claim or article."""
    TRUE = "TRUE"
    MOSTLY_TRUE = "MOSTLY_TRUE"
    PARTIALLY_TRUE = "PARTIALLY_TRUE"
    MISLEADING = "MISLEADING"
    MOSTLY_FALSE = "MOSTLY_FALSE"
    FALSE = "FALSE"
    UNVERIFIABLE = "UNVERIFIABLE"
    NOT_FACT_CHECKABLE = "NOT_FACT_CHECKABLE"


class TemporalStatus(str, enum.Enum):
    """Temporal classification of a claim."""
    CURRENT = "CURRENT"
    HISTORICAL = "HISTORICAL"
    OUTDATED = "OUTDATED"
    FUTURE = "FUTURE"
    UNCONFIRMED = "UNCONFIRMED"
    TIME_INCONSISTENT = "TIME_INCONSISTENT"


class ImageContextVerdict(str, enum.Enum):
    """Verdict on image context/authenticity."""
    AUTHENTIC_CONTEXT = "AUTHENTIC_CONTEXT"
    MISLEADING_CONTEXT = "MISLEADING_CONTEXT"
    MANIPULATED = "MANIPULATED"
    OUT_OF_CONTEXT = "OUT_OF_CONTEXT"
    UNKNOWN = "UNKNOWN"


# ═══════════════════════════════════════════════════════════════════════
# AGENT 1: INPUT UNDERSTANDING
# ═══════════════════════════════════════════════════════════════════════


class InputAnalysis(BaseModel):
    """Output of the Input Understanding Agent."""
    input_type: InputType
    language: str = Field(default="en", description="Detected language code")
    contains_text: bool = True
    contains_visual_information: bool = False
    requires_ocr: bool = False
    requires_web_search: bool = True
    requires_image_analysis: bool = False
    original_text: Optional[str] = None
    extracted_text_from_image: Optional[str] = None
    url: Optional[str] = None
    reason: str = ""


# ═══════════════════════════════════════════════════════════════════════
# AGENT 2: CLAIM EXTRACTION
# ═══════════════════════════════════════════════════════════════════════


class Claim(BaseModel):
    """A single atomic claim extracted from the input."""
    claim_id: str = Field(description="Unique claim ID, e.g. C001")
    claim: str = Field(description="The atomic factual claim")
    claim_type: ClaimType = ClaimType.FACTUAL
    importance: ClaimImportance = ClaimImportance.MEDIUM
    entities: list[str] = Field(default_factory=list)
    location: Optional[str] = None
    date: Optional[str] = None
    numeric_facts: list[str] = Field(default_factory=list)


class ClaimExtractionResult(BaseModel):
    """Output of the Claim Extraction Agent."""
    claims: list[Claim] = Field(default_factory=list)
    total_claims: int = 0
    factual_claims: int = 0
    opinion_claims: int = 0
    prediction_claims: int = 0


# ═══════════════════════════════════════════════════════════════════════
# AGENT 3: IMAGE ANALYSIS
# ═══════════════════════════════════════════════════════════════════════


class ImageAnalysisResult(BaseModel):
    """Output of the Image Analysis Agent."""
    ocr_text: Optional[str] = None
    visual_description: str = ""
    detected_entities: list[str] = Field(default_factory=list)
    detected_location: Optional[str] = None
    detected_date: Optional[str] = None
    detected_source_brand: Optional[str] = None
    implied_claims: list[str] = Field(default_factory=list)
    context_findings: list[str] = Field(default_factory=list)
    potential_manipulation_indicators: list[str] = Field(default_factory=list)
    image_context_verdict: ImageContextVerdict = ImageContextVerdict.UNKNOWN
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


# ═══════════════════════════════════════════════════════════════════════
# AGENT 4: WEB RESEARCH
# ═══════════════════════════════════════════════════════════════════════


class SearchSource(BaseModel):
    """A single source retrieved from web research."""
    title: str = ""
    url: str = ""
    publisher: str = ""
    publication_date: Optional[str] = None
    retrieved_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )
    source_type: SourceType = SourceType.UNKNOWN
    source_tier: int = Field(default=5, ge=1, le=5)
    credibility_score: float = Field(default=0.2, ge=0.0, le=1.0)
    relevant_evidence: str = ""
    snippet: str = ""


class WebResearchResult(BaseModel):
    """Output of the Web Research Agent for a single claim."""
    claim_id: str
    queries_used: list[str] = Field(default_factory=list)
    sources: list[SearchSource] = Field(default_factory=list)
    search_successful: bool = True
    error_message: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# AGENT 5: EVIDENCE VERIFICATION
# ═══════════════════════════════════════════════════════════════════════


class EvidenceAssessment(BaseModel):
    """Assessment of a single source against a claim."""
    source_url: str = ""
    source_title: str = ""
    relation: EvidenceRelation = EvidenceRelation.INSUFFICIENT
    strength: float = Field(default=0.0, ge=0.0, le=1.0)
    reason: str = ""
    is_independent_source: bool = True
    possible_common_origin: Optional[str] = None


class EvidenceVerificationResult(BaseModel):
    """Output of the Evidence Verification Agent for a single claim."""
    claim_id: str
    evidence_assessments: list[EvidenceAssessment] = Field(default_factory=list)
    overall_evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    independent_source_count: int = 0


# ═══════════════════════════════════════════════════════════════════════
# AGENT 6: CONTRADICTION DETECTION
# ═══════════════════════════════════════════════════════════════════════


class Contradiction(BaseModel):
    """A detected contradiction between two sources."""
    source_a_url: str = ""
    source_a_title: str = ""
    source_b_url: str = ""
    source_b_title: str = ""
    conflict: str = ""
    resolution: str = ""
    conflict_type: str = ""  # e.g. direct, partial, temporal, definitional


class ContradictionResult(BaseModel):
    """Output of the Contradiction Detection Agent for a single claim."""
    claim_id: str
    contradiction_detected: bool = False
    conflicts: list[Contradiction] = Field(default_factory=list)
    cross_source_consistency_score: float = Field(default=1.0, ge=0.0, le=1.0)


# ═══════════════════════════════════════════════════════════════════════
# AGENT 7: TEMPORAL REASONING
# ═══════════════════════════════════════════════════════════════════════


class TemporalAnalysis(BaseModel):
    """Output of the Temporal Reasoning Agent for a single claim."""
    claim_id: str
    temporal_status: TemporalStatus = TemporalStatus.UNCONFIRMED
    event_time: Optional[str] = None
    publication_time: Optional[str] = None
    verification_time: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )
    temporal_consistency_score: float = Field(default=1.0, ge=0.0, le=1.0)
    is_potentially_outdated: bool = False
    reason: str = ""


# ═══════════════════════════════════════════════════════════════════════
# AGENT 8: JUDGE
# ═══════════════════════════════════════════════════════════════════════


class FactCheckScore(BaseModel):
    """Composite fact-check score (research-oriented, NOT scientifically validated)."""
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    source_credibility: float = Field(default=0.0, ge=0.0, le=1.0)
    cross_source_consistency: float = Field(default=0.0, ge=0.0, le=1.0)
    temporal_consistency: float = Field(default=0.0, ge=0.0, le=1.0)
    image_context_consistency: float = Field(default=1.0, ge=0.0, le=1.0)
    final_score: float = Field(default=0.0, ge=0.0, le=1.0)
    weights_used: dict[str, float] = Field(default_factory=dict)


class ClaimVerdict(BaseModel):
    """Final verdict for a single claim."""
    claim_id: str
    claim_text: str = ""
    verdict: Verdict = Verdict.UNVERIFIABLE
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    fact_check_score: Optional[FactCheckScore] = None
    reasoning_summary: str = ""
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class JudgmentResult(BaseModel):
    """Output of the Judge Agent."""
    claim_verdicts: list[ClaimVerdict] = Field(default_factory=list)
    overall_verdict: Verdict = Verdict.UNVERIFIABLE
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    overall_score: Optional[FactCheckScore] = None
    reasoning: str = ""


# ═══════════════════════════════════════════════════════════════════════
# AGENT 9: REPORT GENERATION
# ═══════════════════════════════════════════════════════════════════════


class FactCheckReport(BaseModel):
    """Final fact-check report for display and export."""
    fact_check_id: str
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )
    input_type: InputType = InputType.TEXT
    original_text: Optional[str] = None
    image_path: Optional[str] = None
    url: Optional[str] = None
    language: str = "en"

    # Verdicts
    overall_verdict: Verdict = Verdict.UNVERIFIABLE
    overall_confidence: float = 0.0
    overall_score: Optional[FactCheckScore] = None
    summary: str = ""

    # Detailed results
    claims: list[Claim] = Field(default_factory=list)
    claim_verdicts: list[ClaimVerdict] = Field(default_factory=list)

    # Evidence
    sources: list[SearchSource] = Field(default_factory=list)
    evidence_assessments: list[EvidenceAssessment] = Field(default_factory=list)

    # Analysis
    contradictions: list[Contradiction] = Field(default_factory=list)
    temporal_analyses: list[TemporalAnalysis] = Field(default_factory=list)
    image_analysis: Optional[ImageAnalysisResult] = None

    # Metadata
    limitations: list[str] = Field(default_factory=list)
    agent_trace: list[AgentTraceEntry] = Field(default_factory=list)


# ═══════════════════════════════════════════════════════════════════════
# EVIDENCE GRAPH
# ═══════════════════════════════════════════════════════════════════════


class EvidenceNode(BaseModel):
    """A node in the evidence graph linking claim → source → evidence."""
    claim_id: str
    source_url: str
    source_title: str = ""
    source_tier: int = 5
    credibility_score: float = 0.2
    relation: EvidenceRelation = EvidenceRelation.INSUFFICIENT
    strength: float = 0.0
    is_independent: bool = True
    snippet: str = ""


class EvidenceGraph(BaseModel):
    """Internal evidence graph: Claim → Source → Evidence → Relation."""
    nodes: list[EvidenceNode] = Field(default_factory=list)

    def get_nodes_for_claim(self, claim_id: str) -> list[EvidenceNode]:
        """Get all evidence nodes for a specific claim."""
        return [n for n in self.nodes if n.claim_id == claim_id]

    def get_supporting(self, claim_id: str) -> list[EvidenceNode]:
        return [
            n for n in self.nodes
            if n.claim_id == claim_id
            and n.relation in (EvidenceRelation.SUPPORTS, EvidenceRelation.PARTIALLY_SUPPORTS)
        ]

    def get_contradicting(self, claim_id: str) -> list[EvidenceNode]:
        return [
            n for n in self.nodes
            if n.claim_id == claim_id and n.relation == EvidenceRelation.CONTRADICTS
        ]

    def get_independent_count(self, claim_id: str) -> int:
        return sum(
            1 for n in self.nodes
            if n.claim_id == claim_id and n.is_independent
        )


# ═══════════════════════════════════════════════════════════════════════
# ORCHESTRATOR STATE
# ═══════════════════════════════════════════════════════════════════════


class AgentTraceEntry(BaseModel):
    """Execution trace entry for observability."""
    agent_name: str
    started_at: str = ""
    completed_at: str = ""
    duration_seconds: float = 0.0
    status: str = "pending"  # pending, running, completed, error
    error_message: Optional[str] = None
    llm_calls: int = 0
    web_searches: int = 0


class FactCheckState(BaseModel):
    """
    Central state object maintained by the orchestrator.
    Passed between agents and accumulated throughout the pipeline.
    """
    fact_check_id: str
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )

    # Input
    original_text: Optional[str] = None
    image_path: Optional[str] = None
    url: Optional[str] = None

    # Agent outputs
    input_analysis: Optional[InputAnalysis] = None
    claim_extraction: Optional[ClaimExtractionResult] = None
    image_analysis: Optional[ImageAnalysisResult] = None
    web_research_results: list[WebResearchResult] = Field(default_factory=list)
    evidence_results: list[EvidenceVerificationResult] = Field(default_factory=list)
    contradiction_results: list[ContradictionResult] = Field(default_factory=list)
    temporal_results: list[TemporalAnalysis] = Field(default_factory=list)
    judgment: Optional[JudgmentResult] = None
    report: Optional[FactCheckReport] = None

    # Evidence graph
    evidence_graph: EvidenceGraph = Field(default_factory=EvidenceGraph)

    # Observability
    agent_trace: list[AgentTraceEntry] = Field(default_factory=list)
    total_llm_calls: int = 0
    total_web_searches: int = 0
    total_duration_seconds: float = 0.0

    # Status
    status: str = "pending"  # pending, running, completed, error
    error_message: Optional[str] = None
    current_agent: Optional[str] = None
    progress_percent: float = 0.0


# ═══════════════════════════════════════════════════════════════════════
# CONFIDENCE CALIBRATION
# ═══════════════════════════════════════════════════════════════════════


class ConfidenceCalibration(BaseModel):
    """
    Separate model confidence from empirical confidence.
    model_confidence: what the LLM reports.
    empirical_confidence: measured from evaluation data (populated post-hoc).
    """
    claim_id: str
    model_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    empirical_confidence: Optional[float] = None
    is_correct: Optional[bool] = None


# ═══════════════════════════════════════════════════════════════════════
# EVALUATION / RESEARCH DATASET
# ═══════════════════════════════════════════════════════════════════════


class EvaluationSample(BaseModel):
    """A single evaluation dataset sample."""
    sample_id: str
    input_type: InputType = InputType.TEXT
    input_text: Optional[str] = None
    image_path: Optional[str] = None
    url: Optional[str] = None
    claims: list[str] = Field(default_factory=list)
    ground_truth: Verdict = Verdict.UNVERIFIABLE
    claim_level_ground_truth: list[dict[str, str]] = Field(default_factory=list)
    image_ground_truth: Optional[ImageContextVerdict] = None
    source_urls: list[str] = Field(default_factory=list)
    annotation: str = ""
    language: str = "en"
    date: Optional[str] = None


class ExperimentConfig(BaseModel):
    """Configuration for a single experiment run."""
    experiment_id: str
    experiment_name: str
    description: str = ""

    # Which components are enabled (for ablation)
    enable_claim_decomposition: bool = True
    enable_web_search: bool = True
    enable_source_ranking: bool = True
    enable_contradiction_detection: bool = True
    enable_temporal_reasoning: bool = True
    enable_image_reasoning: bool = True

    # Model settings
    model: str = "gpt-4o"
    mini_model: str = "gpt-4o-mini"

    # Baseline flags
    is_baseline: bool = False
    baseline_type: Optional[str] = None  # "single_llm", "llm_web_search"


class ExperimentResult(BaseModel):
    """Results from a single experiment run."""
    experiment_id: str
    config: ExperimentConfig
    total_samples: int = 0
    completed_samples: int = 0

    # Classification metrics
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    macro_f1: Optional[float] = None
    weighted_f1: Optional[float] = None

    # Confidence calibration
    brier_score: Optional[float] = None
    expected_calibration_error: Optional[float] = None

    # Evidence metrics
    evidence_precision: Optional[float] = None
    evidence_recall: Optional[float] = None
    evidence_f1: Optional[float] = None

    # Contradiction metrics
    contradiction_precision: Optional[float] = None
    contradiction_recall: Optional[float] = None
    contradiction_f1: Optional[float] = None

    # Performance metrics
    avg_latency_seconds: Optional[float] = None
    median_latency_seconds: Optional[float] = None
    p95_latency_seconds: Optional[float] = None
    avg_llm_calls: Optional[float] = None
    avg_web_searches: Optional[float] = None
    estimated_cost_per_check: Optional[float] = None

    # Per-sample results
    sample_results: list[dict[str, Any]] = Field(default_factory=list)


# ═══════════════════════════════════════════════════════════════════════
# API REQUEST / RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════════════


class TextFactCheckRequest(BaseModel):
    """Request body for text-based fact checking."""
    text: str
    language: str = "en"


class URLFactCheckRequest(BaseModel):
    """Request body for URL-based fact checking."""
    url: str
    language: str = "en"


class FactCheckStatusResponse(BaseModel):
    """Response for fact-check status polling."""
    fact_check_id: str
    status: str
    progress_percent: float = 0.0
    current_agent: Optional[str] = None
    error_message: Optional[str] = None


class FactCheckResultResponse(BaseModel):
    """Full fact-check result response."""
    fact_check_id: str
    status: str
    report: Optional[FactCheckReport] = None
    error_message: Optional[str] = None


# Fix forward reference for FactCheckReport.agent_trace
FactCheckReport.model_rebuild()
