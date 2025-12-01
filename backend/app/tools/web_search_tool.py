"""Web search tool using DuckDuckGo."""
import asyncio
import time
from typing import List

from app.utils.logger import get_logger

logger = get_logger(__name__)


class WebSearchTool:
    """Tool for searching the web using DuckDuckGo."""
    
    def __init__(self):
        self._ddg = None
        self._last_search_time = 0
        self._min_search_interval = 2  # Minimum seconds between searches to avoid rate limit
    
    def _get_ddg(self):
        """Lazy load DuckDuckGo."""
        if self._ddg is None:
            try:
                from duckduckgo_search import DDGS
                self._ddg = DDGS()
            except ImportError:
                logger.error("duckduckgo_search not installed. Install with: pip install duckduckgo-search")
                raise
        return self._ddg
    
    async def search(self, query: str, max_results: int = 5, retry_count: int = 2) -> List[dict]:
        """
        Search the web for information with retry logic.
        
        Args:
            query: Search query
            max_results: Maximum number of results
            retry_count: Number of retries on rate limit
        
        Returns:
            List of search results with title, snippet, url
        """
        # Rate limiting: wait if needed
        current_time = time.time()
        time_since_last_search = current_time - self._last_search_time
        if time_since_last_search < self._min_search_interval:
            wait_time = self._min_search_interval - time_since_last_search
            logger.debug(f"Rate limiting: waiting {wait_time:.2f}s before search")
            await asyncio.sleep(wait_time)
        
        for attempt in range(retry_count + 1):
            try:
                logger.info(f"Web search (attempt {attempt + 1}/{retry_count + 1}): {query}")
                
                # DuckDuckGo search is synchronous, run in thread
                def _sync_search():
                    ddg = self._get_ddg()
                    results = []
                    for result in ddg.text(query, max_results=max_results):
                        results.append({
                            "title": result.get("title", ""),
                            "snippet": result.get("body", ""),
                            "url": result.get("href", ""),
                        })
                    return results
                
                results = await asyncio.to_thread(_sync_search)
                self._last_search_time = time.time()
                
                if results:
                    logger.info(f"Web search found {len(results)} results")
                    return results
                else:
                    logger.warning(f"Web search returned no results for: {query}")
                    return []
                    
            except Exception as e:
                error_str = str(e).lower()
                
                # Check if it's a rate limit error
                if "ratelimit" in error_str or "rate limit" in error_str or "429" in error_str:
                    if attempt < retry_count:
                        wait_time = (attempt + 1) * 5  # Exponential backoff: 5s, 10s, 15s...
                        logger.warning(f"Rate limit hit. Waiting {wait_time}s before retry {attempt + 1}/{retry_count}")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"Web search rate limited after {retry_count + 1} attempts: {e}")
                        raise Exception(
                            f"DuckDuckGo rate limit reached. Please wait a few minutes before searching again. "
                            f"Error: {str(e)}"
                        )
                else:
                    # Other errors (like DuckDuckGoSearchException) - log and retry or raise
                    logger.error(f"Web search error: {e}", exc_info=True)
                    if attempt < retry_count:
                        wait_time = (attempt + 1) * 3  # Wait 3s, 6s, 9s...
                        logger.warning(f"Search error occurred. Waiting {wait_time}s before retry {attempt + 1}/{retry_count}")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        # After all retries failed, raise exception so agent can handle it properly
                        logger.error(f"Web search failed after {retry_count + 1} attempts: {e}")
                        raise Exception(f"Web search failed: {str(e)}")
        
        # Should not reach here, but return empty as fallback
        return []

