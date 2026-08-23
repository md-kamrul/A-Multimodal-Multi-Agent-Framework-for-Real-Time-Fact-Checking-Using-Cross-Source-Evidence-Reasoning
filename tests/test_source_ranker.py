"""Tests for the source ranker tool."""

import pytest
from backend.tools.source_ranker import get_source_tier


class TestSourceTierClassification:
    """Test domain-to-tier classification."""

    def test_tier1_government_domains(self):
        assert get_source_tier("https://www.gov.bd/policy") == 1
        assert get_source_tier("https://whitehouse.gov/statements") == 1
        assert get_source_tier("https://who.int/news") == 1

    def test_tier2_major_news(self):
        assert get_source_tier("https://www.reuters.com/article/123") == 2
        assert get_source_tier("https://apnews.com/article/123") == 2
        assert get_source_tier("https://www.bbc.com/news/world-123") == 2
        assert get_source_tier("https://www.bbc.co.uk/news/world-123") == 2

    def test_tier3_established_media(self):
        tier = get_source_tier("https://www.cnn.com/article/123")
        assert tier <= 3

    def test_tier5_social_media(self):
        assert get_source_tier("https://twitter.com/user/status/123") == 5
        assert get_source_tier("https://x.com/user/status/123") == 5
        assert get_source_tier("https://www.facebook.com/post/123") == 5
        assert get_source_tier("https://www.reddit.com/r/news/123") == 5

    def test_unknown_domain(self):
        tier = get_source_tier("https://unknownblog12345.com/article")
        assert tier == 4  # Default for unknown

    def test_empty_url(self):
        tier = get_source_tier("")
        assert tier == 5  # Worst tier for invalid
