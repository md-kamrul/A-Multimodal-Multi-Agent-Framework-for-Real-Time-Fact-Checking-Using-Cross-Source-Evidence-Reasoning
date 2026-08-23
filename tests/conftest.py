"""Shared test fixtures for the fact-checking system test suite."""

import os
import sys
import pytest
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Set test environment variables before importing anything
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-real")
os.environ.setdefault("OPENAI_MODEL", "gpt-4o")
os.environ.setdefault("OPENAI_MINI_MODEL", "gpt-4o-mini")
os.environ.setdefault("DATA_DIR", "data_test")
os.environ.setdefault("SQLITE_DB_PATH", "data_test/factcheck_test.db")


@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for all async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def settings():
    """Get test settings."""
    from backend.config import Settings

    return Settings(
        openai_api_key="test-key-not-real",
        openai_model="gpt-4o",
        openai_mini_model="gpt-4o-mini",
        data_dir="data_test",
        sqlite_db_path="data_test/factcheck_test.db",
    )


@pytest.fixture
def mock_openai_client():
    """Create a mocked OpenAI async client."""
    client = AsyncMock()

    # Mock chat completions
    mock_completion = MagicMock()
    mock_choice = MagicMock()
    mock_message = MagicMock()
    mock_message.content = '{"result": "test"}'
    mock_choice.message = mock_message
    mock_completion.choices = [mock_choice]
    mock_completion.usage = MagicMock(total_tokens=100)
    client.chat.completions.create = AsyncMock(return_value=mock_completion)

    return client


@pytest.fixture
def sample_fact_check_state():
    """Create a sample FactCheckState for testing."""
    from backend.models.schemas import (
        FactCheckState,
        InputAnalysis,
        InputType,
        ClaimExtractionResult,
        Claim,
        ClaimType,
        ClaimImportance,
    )

    state = FactCheckState(
        fact_check_id="fc-test123",
        original_text="Bangladesh announced a 20% increase in fuel prices starting September 1.",
    )

    state.input_analysis = InputAnalysis(
        input_type=InputType.TEXT,
        language="en",
        contains_text=True,
        requires_web_search=True,
    )

    state.claim_extraction = ClaimExtractionResult(
        claims=[
            Claim(
                claim_id="C001",
                claim="Bangladesh announced a fuel price increase.",
                claim_type=ClaimType.FACTUAL,
                importance=ClaimImportance.HIGH,
                entities=["Bangladesh"],
                location="Bangladesh",
            ),
            Claim(
                claim_id="C002",
                claim="The fuel price increase is 20%.",
                claim_type=ClaimType.FACTUAL,
                importance=ClaimImportance.HIGH,
                numeric_facts=["20%"],
            ),
            Claim(
                claim_id="C003",
                claim="The increase starts September 1.",
                claim_type=ClaimType.FACTUAL,
                importance=ClaimImportance.MEDIUM,
                date="September 1",
            ),
        ],
        total_claims=3,
        factual_claims=3,
    )

    return state


@pytest.fixture
def sample_search_source():
    """Create a sample SearchSource."""
    from backend.models.schemas import SearchSource, SourceType

    return SearchSource(
        title="Bangladesh Raises Fuel Prices by 20%",
        url="https://www.reuters.com/world/asia/bangladesh-fuel-price-2026",
        publisher="Reuters",
        publication_date="2026-08-15",
        source_type=SourceType.NEWS,
        source_tier=2,
        credibility_score=0.90,
        relevant_evidence="Bangladesh government officially announced a 20% increase in fuel prices.",
        snippet="The government of Bangladesh announced...",
    )


@pytest.fixture
def cleanup_test_data():
    """Clean up test data directory after tests."""
    yield
    import shutil

    test_dir = Path("data_test")
    if test_dir.exists():
        shutil.rmtree(test_dir)
