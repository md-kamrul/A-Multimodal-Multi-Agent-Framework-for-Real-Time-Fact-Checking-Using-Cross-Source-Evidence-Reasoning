import logging
from urllib.parse import urlparse
from typing import Tuple, List

from openai import AsyncOpenAI

from backend.config import get_settings
from backend.models.schemas import SearchSource

logger = logging.getLogger(__name__)


def _get_client() -> AsyncOpenAI:
    s = get_settings()
    api_key = s.openai_api_key or "missing-key"
    return AsyncOpenAI(api_key=api_key)

# Curated dictionary of known domains mapped to tiers
TIER_MAPPINGS = {
    # Tier 1: Primary/official (government, WHO, UN)
    "who.int": 1,
    "un.org": 1,
    "gov.bd": 1,
    "gov.uk": 1,
    "gov": 1,  # Catch-all for .gov handled in logic
    
    # Tier 2: Highly reputable journalism
    "reuters.com": 2,
    "apnews.com": 2,
    "bbc.com": 2,
    "bbc.co.uk": 2,
    "afp.com": 2,
    "nytimes.com": 2,
    "washingtonpost.com": 2,
    "theguardian.com": 2,
    "aljazeera.com": 2,
    
    # Tier 3: Established secondary publications
    "cnn.com": 3,
    "thedailystar.net": 3,
    "prothomalo.com": 3,
    "dhakatribune.com": 3,
    
    # Tier 5: Social media / unverified posts
    "twitter.com": 5,
    "x.com": 5,
    "facebook.com": 5,
    "reddit.com": 5,
    "tiktok.com": 5,
    "instagram.com": 5,
    "youtube.com": 5
}


def extract_domain(url: str) -> str:
    """Extract the base domain from a URL."""
    try:
        domain = urlparse(url).netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


def get_source_tier(url: str) -> int:
    """
    Determine the credibility tier of a source based on its URL.
    Tier 1 is highest, Tier 5 is lowest.
    """
    domain = extract_domain(url)
    
    if not domain:
        return 5 # Invalid / empty domain is Tier 5
        
    # Check exact match
    if domain in TIER_MAPPINGS:
        return TIER_MAPPINGS[domain]
        
    # Check suffixes for government
    if domain.endswith(".gov") or domain.endswith(".gov.bd") or domain.endswith(".mil"):
        return 1
        
    if domain.endswith(".edu") or domain.endswith(".edu.bd"):
        return 2
        
    # Default for unknown domains (Tier 4)
    return 4


def get_credibility_score(url: str, current_settings=None) -> float:
    """Get the numeric credibility score for a source."""
    if current_settings is None:
        current_settings = get_settings()
        
    tier = get_source_tier(url)
    return current_settings.get_tier_score(tier)


async def classify_unknown_source(url: str, title: str, snippet: str) -> Tuple[int, str]:
    """
    Use LLM to classify an unknown source's credibility tier.
    Returns (tier, reasoning).
    """
    domain = extract_domain(url)
    if not domain:
        return 4, "Invalid URL format."
        
    prompt = f"""
    Analyze the following information source and categorize it into one of these credibility tiers (1-5):
    Tier 1: Primary/official (government, regulatory, official orgs like WHO/UN)
    Tier 2: Highly reputable international journalism (e.g., Reuters, AP)
    Tier 3: Established secondary publications, major national newspapers
    Tier 4: Unknown blogs, aggregators, highly biased sites
    Tier 5: Social media, unverified user-generated content, forums
    
    Domain: {domain}
    Title: {title}
    Snippet: {snippet}
    
    Return ONLY a JSON object with two keys:
    "tier": integer between 1 and 5
    "reasoning": string explaining why
    """
    
    try:
        response = await _get_client().chat.completions.create(
            model=settings.openai_mini_model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        
        import json
        result = json.loads(response.choices[0].message.content)
        tier = result.get("tier", 4)
        if not isinstance(tier, int) or tier < 1 or tier > 5:
            tier = 4
        return tier, result.get("reasoning", "Classified by LLM.")
        
    except Exception as e:
        logger.error(f"Failed to classify unknown source {domain}: {e}")
        return 4, "Classification failed, defaulted to Tier 4."


def check_source_independence(sources: List[SearchSource]) -> List[SearchSource]:
    """
    Identify if multiple URLs share content from the same origin.
    Updates the sources in-place or returns a new list with modified metadata.
    """
    # Simple heuristic: Group by domain to detect same-publisher
    domain_map = {}
    
    for source in sources:
        domain = extract_domain(source.url)
        if domain not in domain_map:
            domain_map[domain] = []
        domain_map[domain].append(source)
        
    # Apply independence flags
    for domain, domain_sources in domain_map.items():
        if len(domain_sources) > 1:
            # First one is considered independent, others are not
            for i, source in enumerate(domain_sources):
                if i > 0:
                    # In our schema, we don't have is_independent directly on SearchSource,
                    # but we use it during evidence verification.
                    # We can add a custom attribute or just return them. 
                    # The prompt says "marks is_independent_source", which is a field on EvidenceAssessment.
                    # We will add it as an attribute to the source object dynamically so the caller can use it.
                    setattr(source, "is_independent_source", False)
                else:
                    setattr(source, "is_independent_source", True)
        else:
            setattr(domain_sources[0], "is_independent_source", True)
            
    return sources
