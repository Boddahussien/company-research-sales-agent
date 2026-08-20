import logging
import os

from dotenv import load_dotenv
from firecrawl import FirecrawlApp

from domain.ports import ScraperPort


load_dotenv()

logger = logging.getLogger(__name__)


# Maximum amount of content kept from each URL.
# This prevents a single huge webpage from consuming
# the entire LLM context.
MAX_CONTENT_PER_URL = 8000


class FirecrawlScraperAdapter(ScraperPort):
    """
    Scraper adapter using Firecrawl.

    Each URL is scraped independently and the returned
    content is limited to MAX_CONTENT_PER_URL characters.
    """

    def __init__(self):

        api_key = os.getenv(
            "FIRECRAWL_API_KEY"
        )

        if not api_key:
            raise ValueError(
                "FIRECRAWL_API_KEY is not configured."
            )

        self.client = FirecrawlApp(
            api_key=api_key
        )

    def scrape(
        self,
        urls: list[str],
    ) -> str:

        if not urls:
            return ""

        collected = []

        for url in urls:

            logger.info(
                "Scraping URL: %s",
                url,
            )

            try:

                # -------------------------------------------------
                # Firecrawl v4.x
                #
                # Do NOT use:
                #
                # scrape_url(url, params={...})
                #
                # The installed SDK does not accept "params".
                # -------------------------------------------------

                result = self.client.scrape_url(
                    url,
                    formats=["markdown"],
                )

                content = ""

                # -------------------------------------------------
                # Handle dictionary response
                # -------------------------------------------------

                if isinstance(
                    result,
                    dict,
                ):

                    content = (
                        result.get(
                            "markdown"
                        )
                        or result.get(
                            "content"
                        )
                        or ""
                    )

                # -------------------------------------------------
                # Handle object response
                # -------------------------------------------------

                else:

                    content = (
                        getattr(
                            result,
                            "markdown",
                            "",
                        )
                        or getattr(
                            result,
                            "content",
                            "",
                        )
                        or ""
                    )

                # -------------------------------------------------
                # No content
                # -------------------------------------------------

                if not content:

                    logger.warning(
                        "No content returned from %s",
                        url,
                    )

                    continue

                logger.info(
                    "Raw content from %s: %d characters",
                    url,
                    len(content),
                )

                # -------------------------------------------------
                # Limit content from each URL
                # -------------------------------------------------

                content = content[
                    :MAX_CONTENT_PER_URL
                ]

                collected.append(
                    f"""
==================================================
SOURCE URL:
{url}
==================================================

{content}
"""
                )

                logger.info(
                    "Stored %d characters from %s",
                    len(content),
                    url,
                )

            except Exception:

                logger.exception(
                    "Failed to scrape URL: %s",
                    url,
                )

        # ---------------------------------------------------------
        # Combine all successfully scraped pages
        # ---------------------------------------------------------

        final_content = "\n\n".join(
            collected
        )

        logger.info(
            "Final scraped content: %d characters",
            len(final_content),
        )

        return final_content