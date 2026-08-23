from backend.models.schemas import ExperimentConfig

def get_all_configs() -> list[ExperimentConfig]:
    """Predefined experiment configurations."""
    return [
        ExperimentConfig(
            experiment_id="baseline-single-llm",
            experiment_name="Single LLM Baseline",
            description="Baseline: Single LLM without web search.",
            is_baseline=True,
            baseline_type="single_llm",
            enable_web_search=False
        ),
        ExperimentConfig(
            experiment_id="baseline-llm-web",
            experiment_name="LLM Web Search Baseline",
            description="Baseline: Single LLM with web search.",
            is_baseline=True,
            baseline_type="llm_web_search"
        ),
        ExperimentConfig(
            experiment_id="proposed-full",
            experiment_name="Proposed Multi-Agent System (Full)",
            description="Full multi-agent system",
            is_baseline=False
        ),
        ExperimentConfig(
            experiment_id="ablation-no-contradiction",
            experiment_name="Ablation: No Contradiction",
            description="Multi-agent system without contradiction detection",
            enable_contradiction_detection=False
        ),
        ExperimentConfig(
            experiment_id="ablation-no-source-ranking",
            experiment_name="Ablation: No Source Ranking",
            description="Multi-agent system without source credibility ranking",
            enable_source_ranking=False
        ),
        ExperimentConfig(
            experiment_id="ablation-no-temporal",
            experiment_name="Ablation: No Temporal",
            description="Multi-agent system without temporal reasoning",
            enable_temporal_reasoning=False
        ),
        ExperimentConfig(
            experiment_id="ablation-no-image",
            experiment_name="Ablation: No Image",
            description="Multi-agent system without image reasoning",
            enable_image_reasoning=False
        ),
        ExperimentConfig(
            experiment_id="ablation-no-claim-decomp",
            experiment_name="Ablation: No Claim Decomposition",
            description="Multi-agent system without claim decomposition",
            enable_claim_decomposition=False
        ),
    ]
