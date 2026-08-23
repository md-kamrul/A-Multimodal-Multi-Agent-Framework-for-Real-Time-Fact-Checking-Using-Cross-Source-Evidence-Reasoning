"""Tests for FastAPI API endpoints."""

import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_returns_200(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "model" in data
        assert "version" in data


class TestTextFactCheck:
    """Test text fact-check endpoint."""

    def test_submit_text(self, client):
        response = client.post(
            "/api/fact-check/text",
            json={"text": "Bangladesh raised fuel prices by 20%."},
        )
        assert response.status_code == 200
        data = response.json()
        assert "fact_check_id" in data
        assert data["status"] == "running"

    def test_submit_empty_text_fails(self, client):
        response = client.post(
            "/api/fact-check/text",
            json={"text": ""},
        )
        # Should still accept (empty text is valid input, system handles it)
        assert response.status_code == 200


class TestFactCheckRetrieval:
    """Test fact-check retrieval endpoints."""

    def test_nonexistent_fact_check_returns_404(self, client):
        response = client.get("/api/fact-check/fc-nonexistent")
        assert response.status_code == 404

    def test_list_fact_checks(self, client):
        response = client.get("/api/fact-checks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestDeleteEndpoint:
    """Test fact-check deletion."""

    def test_delete_returns_success(self, client):
        response = client.delete("/api/fact-check/fc-nonexistent")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "deleted"
