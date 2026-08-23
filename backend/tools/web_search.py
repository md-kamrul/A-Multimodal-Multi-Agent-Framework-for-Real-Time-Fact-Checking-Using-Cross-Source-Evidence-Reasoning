"""
Web Search Tool.

Performs real-time web searches using Google News RSS feed and DuckDuckGo fallback,
extracts real news article metadata (title, URL, publisher, date, snippet),
ranks source credibility, and caches results locally.
"""

import asyncio
import hashlib
import json
import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional
from urllib.parse import quote, unquote, urlparse

import httpx
from bs4 import BeautifulSoup
from openai import AsyncOpenAI

from backend.config import get_settings
from backend.models.schemas import SearchSource, SourceType

logger = logging.getLogger(__name__)


def _get_client() -> AsyncOpenAI:
    s = get_settings()
    api_key = s.openai_api_key or "missing-key"
    return AsyncOpenAI(api_key=api_key)


def get_cache_path(query: str) -> Path:
    """Get the cache file path for a given query."""
    settings = get_settings()
    settings.ensure_directories()
    query_hash = hashlib.md5(query.encode("utf-8")).hexdigest()
    return settings.cache_dir / f"search_{query_hash}.json"


async def search_web(query: str, max_results: int = 10) -> list[SearchSource]:
    """
    Search the web for real-time news articles using Google News RSS and DuckDuckGo.
    """
    settings = get_settings()
    cache_path = get_cache_path(query)

    if cache_path.exists():
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data:
                return [SearchSource.model_validate(item) for item in data]
        except Exception as e:
            logger.warning(f"Failed to load cache for query '{query}': {e}")

    logger.info(f"Performing live real-time web search for query: {query}")
    results: list[SearchSource] = []
    seen_urls = set()

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    # 1. Primary Real-Time Search: Google News RSS
    try:
        encoded_q = quote(query)
        rss_url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-US&gl=US&ceid=US:en"

        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as http_client:
            resp = await http_client.get(rss_url, headers=headers)
            if resp.status_code == 200:
                root = ET.fromstring(resp.text)
                channel = root.find("channel")
                if channel is not None:
                    items = channel.findall("item")
                    for item in items:
                        title_elem = item.find("title")
                        link_elem = item.find("link")
                        date_elem = item.find("pubDate")
                        source_elem = item.find("source")

                        title = title_elem.text.strip() if title_elem is not None else ""
                        url = link_elem.text.strip() if link_elem is not None else ""
                        pub_date = date_elem.text.strip() if date_elem is not None else ""
                        publisher = source_elem.text.strip() if source_elem is not None else ""

                        if not publisher and url:
                            publisher = urlparse(url).netloc.replace("www.", "").capitalize()

                        if url and title and url not in seen_urls:
                            seen_urls.add(url)
                            from backend.tools.source_ranker import (
                                get_credibility_score,
                                get_source_tier,
                            )

                            tier = get_source_tier(url)
                            cred = get_credibility_score(url)

                            # Clean title if publisher is attached (e.g. "Title - Publisher")
                            clean_title = title
                            if " - " in title:
                                clean_title = title.rsplit(" - ", 1)[0]

                            snippet = f"{clean_title}. Published by {publisher} on {pub_date}."

                            src = SearchSource(
                                title=clean_title,
                                url=url,
                                publisher=publisher or "News Outlet",
                                publication_date=pub_date,
                                snippet=snippet,
                                relevant_evidence=snippet,
                                source_tier=tier,
                                credibility_score=cred,
                            )
                            results.append(src)
                            if len(results) >= max_results:
                                break
    except Exception as e:
        logger.error(f"Google News RSS search error for query '{query}': {e}")

    # 2. Fallback Search: DuckDuckGo HTML if Google News returned fewer than 3 results
    if len(results) < 3:
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as http_client:
                resp = await http_client.get(
                    f"https://html.duckduckgo.com/html/?q={quote(query)}",
                    headers=headers,
                )
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for result in soup.find_all("div", class_="result"):
                        a_title = result.find("a", class_="result__a")
                        a_snippet = result.find("a", class_="result__snippet")
                        if not a_title:
                            continue
                        title = a_title.get_text(strip=True)
                        snippet = a_snippet.get_text(strip=True) if a_snippet else ""
                        href = a_title.get("href", "")

                        if "uddg=" in href:
                            url = unquote(href.split("uddg=")[1].split("&")[0])
                        else:
                            url = href

                        if url and title and url.startswith("http") and url not in seen_urls:
                            seen_urls.add(url)
                            from backend.tools.source_ranker import (
                                get_credibility_score,
                                get_source_tier,
                            )

                            tier = get_source_tier(url)
                            cred = get_credibility_score(url)
                            domain = urlparse(url).netloc.lower()
                            publisher = domain.replace("www.", "").capitalize()

                            src = SearchSource(
                                title=title,
                                url=url,
                                publisher=publisher,
                                snippet=snippet,
                                relevant_evidence=snippet,
                                source_tier=tier,
                                credibility_score=cred,
                            )
                            results.append(src)
                            if len(results) >= max_results:
                                break
        except Exception as e:
            logger.error(f"DuckDuckGo fallback search error for query '{query}': {e}")

    # Save to cache if results were found
    if results:
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump([item.model_dump() for item in results], f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save search cache: {e}")

    return results[:max_results]


async def generate_search_queries(
    claim: str, entities: list[str], max_queries: int = 5
) -> list[str]:
    """Generate multiple targeted search queries for a claim."""
    settings = get_settings()
    prompt = f"""
    Generate {max_queries} distinct web search queries to fact-check the following claim.
    Claim: {claim}
    Entities: {', '.join(entities)}

    Return ONLY a JSON object with a key "queries" containing an array of strings:
    {{
      "queries": ["query 1", "query 2"]
    }}
    """
    try:
        client = _get_client()
        response = await client.chat.completions.create(
            model=settings.openai_mini_model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        parsed = json.loads(content)
        queries = parsed.get("queries", [])
        if isinstance(queries, list) and queries:
            return [str(q) for q in queries][:max_queries]
    except Exception as e:
        logger.error(f"Failed to generate search queries for claim: {e}")

    return [claim, f"{claim} news", f"{claim} official statement"]
