import logging

from domain.ports import SearchPort

logger = logging.getLogger(__name__)


class SearchAggregator(SearchPort):
    """Combine results from multiple search providers."""

    def __init__(
        self,
        search_adapters: list[SearchPort],
    ):
        self.search_adapters = search_adapters

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
    ) -> list[dict]:

        results = []
        seen_urls = set()

        for adapter in self.search_adapters:
            adapter_name = adapter.__class__.__name__

            try:
                adapter_results = adapter.search(
                    company_name,
                    company_domain,
                )

                logger.info(
                    "%s returned %d results",
                    adapter_name,
                    len(adapter_results),
                )

                for result in adapter_results:
                    url = result.get("url")

                    if not url or url in seen_urls:
                        continue

                    seen_urls.add(url)
                    results.append(result)

            except Exception as e:
                logger.error(
                    "%s failed: %s",
                    adapter_name,
                    e,
                )

        logger.info(
            "SearchAggregator collected %d unique results",
            len(results),
        )

        return results[:10]