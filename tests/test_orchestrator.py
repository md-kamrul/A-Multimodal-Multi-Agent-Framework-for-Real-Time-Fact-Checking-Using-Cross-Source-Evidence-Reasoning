"""Tests for the FactCheckOrchestrator pipeline flow."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.models.schemas import (
    FactCheckState,
    InputAnalysis,
    InputType,
    ClaimExtractionResult,
    Claim,
    ClaimType,
    JudgmentResult,
    Verdict,
    FactCheckReport,
)
from backend.orchestrator import FactCheckOrchestrator


class TestOrchestratorInit:
    """Test orchestrator initialization."""

    def test_creates_with_defaults(self, settings):
        orch = FactCheckOrchestrator(settings=settings)
        assert orch.settings is not None
        assert orch._agents_initialized is False

    def test_accepts_progress_callback(self, settings):
        callback = AsyncMock()
        orch = FactCheckOrchestrator(
            settings=settings, progress_callback=callback
        )
        assert orch.progress_callback is callback


class TestPipelineRouting:
    """Test that the orchestrator routes to correct pipeline."""

    @pytest.mark.asyncio
    async def test_text_only_pipeline_skips_image_agent(self, settings):
        """Text-only input should not run image analysis."""
        orch = FactCheckOrchestrator(settings=settings)

        # Mock all agents
        mock_agents = {}
        for name in [
            "_input_agent", "_claim_agent", "_image_agent",
            "_research_agent", "_evidence_agent", "_contradiction_agent",
            "_temporal_agent", "_judge_agent", "_report_agent",
        ]:
            mock_agent = MagicMock()
            mock_agent.execute = AsyncMock(side_effect=lambda s: s)
            mock_agent._llm_call_count = 0
            mock_agent._search_count = 0
            mock_agents[name] = mock_agent

        # Set up input agent to return text-only analysis
        async def mock_input_execute(state):
            state.input_analysis = InputAnalysis(
                input_type=InputType.TEXT,
                requires_image_analysis=False,
                requires_web_search=True,
            )
            return state

        # Set up claim agent to return claims
        async def mock_claim_execute(state):
            state.claim_extraction = ClaimExtractionResult(
                claims=[
                    Claim(claim_id="C001", claim="Test", claim_type=ClaimType.FACTUAL)
                ],
                total_claims=1,
                factual_claims=1,
            )
            return state

        # Set up judge to return verdict
        async def mock_judge_execute(state):
            state.judgment = JudgmentResult(
                overall_verdict=Verdict.UNVERIFIABLE,
                overall_confidence=0.5,
            )
            return state

        # Set up report agent
        async def mock_report_execute(state):
            state.report = FactCheckReport(
                fact_check_id=state.fact_check_id,
                overall_verdict=Verdict.UNVERIFIABLE,
            )
            return state

        mock_agents["_input_agent"].execute = AsyncMock(side_effect=mock_input_execute)
        mock_agents["_claim_agent"].execute = AsyncMock(side_effect=mock_claim_execute)
        mock_agents["_judge_agent"].execute = AsyncMock(side_effect=mock_judge_execute)
        mock_agents["_report_agent"].execute = AsyncMock(side_effect=mock_report_execute)

        # Patch agents
        orch._agents_initialized = True
        for name, mock in mock_agents.items():
            setattr(orch, name, mock)

        # Patch DB save
        with patch.object(orch, "_save_to_db", new_callable=AsyncMock):
            state = await orch.run(text="Test news text")

        # Image agent should NOT have been called
        mock_agents["_image_agent"].execute.assert_not_called()

        # Core agents should have been called
        mock_agents["_input_agent"].execute.assert_called_once()
        mock_agents["_claim_agent"].execute.assert_called_once()
        assert state.status == "completed"
