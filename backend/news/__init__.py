"""Real news ingestion layer — fetches from RSS / API / Reddit / Nitter and routes to channels."""
from .fetcher import NewsFetcher, NewsItem, SourceHealth  # noqa: F401
from .sources import SOURCES, NewsSource  # noqa: F401
