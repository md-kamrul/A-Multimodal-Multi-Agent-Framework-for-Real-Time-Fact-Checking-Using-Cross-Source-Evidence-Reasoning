"""
Experiment Runner module for research evaluation.

Runs evaluation experiments across baseline models, full proposed multi-agent system,
and ablation configurations on evaluation datasets, collecting accuracy, calibration,
and performance metrics.
"""

import json
import logging
import os
import time
from typing import List, Optional

from backend.config import Settings
from backend.models.schemas import (
    EvaluationSample,
    ExperimentConfig,
    ExperimentResult,
    Verdict,
)
from research.baselines.llm_web_search import LLMWebSearchBaseline
from research.baselines.single_llm import SingleLLMBaseline
from research.experiments.metrics import (
    compute_brier_score,
    compute_classification_metrics,
    compute_ece,
    compute_performance_metrics,
)

logger = logging.getLogger(__name__)


class OrchestratorWrapper:
    """Adapter to run FactCheckOrchestrator for experiment configs and ablations."""

    def __init__(self, config: ExperimentConfig):
        self.settings = Settings(
            enable_contradiction_agent=config.enable_contradiction_detection,
            enable_temporal_agent=config.enable_temporal_reasoning,
            enable_image_agent=config.enable_image_reasoning,
            enable_source_ranking=config.enable_source_ranking,
            enable_claim_decomposition=config.enable_claim_decomposition,
        )
        from backend.orchestrator import FactCheckOrchestrator

        self.orchestrator = FactCheckOrchestrator(settings=self.settings)

    async def fact_check(
        self,
        text: str,
        image_path: Optional[str] = None,
        url: Optional[str] = None,
    ) -> dict:
        state = await self.orchestrator.run(
            text=text, image_path=image_path, url=url
        )
        if state.report:
            return {
                "verdict": state.report.overall_verdict,
                "confidence": state.report.overall_confidence,
                "reasoning": state.report.summary,
                "sources": [s.url for s in state.report.sources],
            }
        return {
            "verdict": Verdict.UNVERIFIABLE,
            "confidence": 0.0,
            "reasoning": state.error_message or "Execution failed",
            "sources": [],
        }


class ExperimentRunner:
    """Run evaluation experiments across configurations."""

    def __init__(self, output_dir: str = "research/results/"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    async def run_experiment(
        self, config: ExperimentConfig, dataset: List[EvaluationSample]
    ) -> ExperimentResult:
        logger.info(f"Starting experiment: {config.experiment_id}")

        result = ExperimentResult(
            experiment_id=config.experiment_id,
            config=config,
            total_samples=len(dataset),
            completed_samples=0,
        )

        # Instantiate correct system
        system = None
        if config.is_baseline:
            if config.baseline_type == "single_llm":
                system = SingleLLMBaseline()
            elif config.baseline_type == "llm_web_search":
                system = LLMWebSearchBaseline()
            else:
                logger.error(f"Unknown baseline type: {config.baseline_type}")
                return result
        else:
            system = OrchestratorWrapper(config)

        if not system:
            logger.error("System not initialized or implemented.")
            return result

        latencies = []
        confidences = []
        correct_list = []
        y_true = []
        y_pred = []

        for sample in dataset:
            try:
                start_time = time.time()

                # Execute fact check
                if hasattr(system, "fact_check"):
                    res = await system.fact_check(
                        text=sample.input_text or "",
                        image_path=sample.image_path,
                        url=sample.url,
                    )
                else:
                    res = {
                        "verdict": Verdict.UNVERIFIABLE,
                        "confidence": 0.0,
                        "reasoning": "Not implemented",
                    }

                latency = time.time() - start_time
                latencies.append(latency)

                pred_verdict = res.get("verdict", Verdict.UNVERIFIABLE)
                confidence = res.get("confidence", 0.0)

                y_true.append(sample.ground_truth.value)
                y_pred.append(pred_verdict.value)

                is_correct = pred_verdict == sample.ground_truth
                confidences.append(confidence)
                correct_list.append(is_correct)

                result.sample_results.append(
                    {
                        "sample_id": sample.sample_id,
                        "ground_truth": sample.ground_truth.value,
                        "predicted": pred_verdict.value,
                        "confidence": confidence,
                        "latency": latency,
                        "is_correct": is_correct,
                        "reasoning": res.get("reasoning", ""),
                    }
                )

                result.completed_samples += 1
            except Exception as e:
                logger.error(f"Error processing sample {sample.sample_id}: {e}")

        # Calculate metrics
        try:
            clf_metrics = compute_classification_metrics(y_true, y_pred)
            result.accuracy = clf_metrics.get("accuracy")
            result.precision = clf_metrics.get("precision_macro")
            result.recall = clf_metrics.get("recall_macro")
            result.macro_f1 = clf_metrics.get("f1_macro")
            result.weighted_f1 = clf_metrics.get("f1_weighted")

            result.brier_score = compute_brier_score(confidences, correct_list)
            result.expected_calibration_error = compute_ece(
                confidences, correct_list
            )

            perf_metrics = compute_performance_metrics(latencies, [], [])
            result.avg_latency_seconds = perf_metrics.get("avg_latency")
            result.median_latency_seconds = perf_metrics.get("median_latency")
            result.p95_latency_seconds = perf_metrics.get("p95_latency")
        except Exception as e:
            logger.error(f"Error computing metrics: {e}")

        # Save result
        out_path = os.path.join(self.output_dir, f"{config.experiment_id}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(result.model_dump_json(indent=2))

        return result

    async def run_all_experiments(
        self, configs: List[ExperimentConfig], dataset: List[EvaluationSample]
    ) -> List[ExperimentResult]:
        results = []
        for config in configs:
            res = await self.run_experiment(config, dataset)
            results.append(res)
        return results
