"""Tests for individual agents with mocked OpenAI API."""

import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch

from backend.models.schemas import (
    FactCheckState,
    InputAnalysis,
    InputType,
    ClaimExtractionResult,
    Claim,
    ClaimType,
)


class TestBaseAgent:
    """Test BaseAgent functionality."""

    def test_agent_initialization(self, settings):
        from backend.agents.base_agent import BaseAgent

        agent = BaseAgent(settings)
        assert agent.settings is settings
        assert agent.client is not None


class TestInputAgent:
    """Test Input Understanding Agent."""

    @pytest.mark.asyncio
    async def test_text_input_analysis(self, settings, mock_openai_client):
        from backend.agents.input_agent import InputAgent

        agent = InputAgent(settings)
        agent.client = mock_openai_client

        # Mock LLM response for input analysis
        mock_response = MagicMock()
        mock_choice = MagicMock()
        mock_message = MagicMock()
        mock_message.content = json.dumps({
            "input_type": "text",
            "language": "en",
            "contains_text": True,
            "contains_visual_information": False,
            "requires_ocr": False,
            "requires_web_search": True,
            "requires_image_analysis": False,
            "reason": "Text input detected",
        })
        mock_choice.message = mock_message
        mock_response.choices = [mock_choice]
        mock_response.usage = MagicMock(total_tokens=50)
        mock_openai_client.chat.completions.create = AsyncMock(
            return_value=mock_response
        )

        state = FactCheckState(
            fact_check_id="fc-test",
            original_text="Bangladesh raised fuel prices by 20%.",
        )

        result = await agent.execute(state)
        assert result.input_analysis is not None
        assert result.input_analysis.input_type == InputType.TEXT


class TestClaimAgent:
    """Test Claim Extraction Agent."""

    @pytest.mark.asyncio
    async def test_claim_extraction(self, settings, mock_openai_client):
        from backend.agents.claim_agent import ClaimAgent

        agent = ClaimAgent(settings)
        agent.client = mock_openai_client

        # Mock LLM response
        mock_response = MagicMock()
        mock_choice = MagicMock()
        mock_message = MagicMock()
        mock_message.content = json.dumps({
            "claims": [
                {
                    "claim_id": "C001",
                    "claim": "Bangladesh raised fuel prices.",
                    "claim_type": "factual",
                    "importance": "high",
                    "entities": ["Bangladesh"],
                    "location": "Bangladesh",
                    "date": None,
                    "numeric_facts": [],
                },
                {
                    "claim_id": "C002",
                    "claim": "The increase is 20%.",
                    "claim_type": "factual",
                    "importance": "high",
                    "entities": [],
                    "location": None,
                    "date": None,
                    "numeric_facts": ["20%"],
                },
            ]
        })
        mock_choice.message = mock_message
        mock_response.choices = [mock_choice]
        mock_response.usage = MagicMock(total_tokens=100)
        mock_openai_client.chat.completions.create = AsyncMock(
            return_value=mock_response
        )

        state = FactCheckState(
            fact_check_id="fc-test",
            original_text="Bangladesh raised fuel prices by 20%.",
        )
        state.input_analysis = InputAnalysis(input_type=InputType.TEXT)

        result = await agent.execute(state)
        assert result.claim_extraction is not None
        assert len(result.claim_extraction.claims) >= 1
