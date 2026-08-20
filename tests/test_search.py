import pytest

from infrastructure.search_aggregator import SearchAggregator
from infrastructure.serp_search import SerpSearchAdapter
from infrastructure.exa_search import ExaSearchAdapter


# =========================================================
# FAKE SEARCH ADAPTER
# =========================================================

class FakeSearchAdapter:

    def __init__(
        self,
        results=None,
        should_fail=False,
    ):
        self.results = results or []
        self.should_fail = should_fail

    def search(
        self,
        company_name,
        company_domain=None,
        query=None,
    ):

        if self.should_fail:
            raise RuntimeError(
                "Fake adapter failure"
            )

        return self.results


# =========================================================
# TEST 1
# SearchAggregator collects results
# =========================================================

def test_search_aggregator_collects_results():

    adapter = FakeSearchAdapter(
        results=[
            {
                "title": "Microsoft",
                "url": "https://microsoft.com",
                "snippet": "Microsoft company",
                "source": "fake",
            },
            {
                "title": "Microsoft Careers",
                "url": "https://careers.microsoft.com",
                "snippet": "Microsoft jobs",
                "source": "fake",
            },
        ]
    )

    aggregator = SearchAggregator(
        search_adapters=[
            adapter
        ]
    )

    results = aggregator.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
        query="Microsoft careers",
    )

    assert len(results) == 2

    urls = [
        result["url"]
        for result in results
    ]

    assert (
        "https://microsoft.com"
        in urls
    )

    assert (
        "https://careers.microsoft.com"
        in urls
    )


# =========================================================
# TEST 2
# SearchAggregator removes duplicate URLs
# =========================================================

def test_search_aggregator_deduplicates_urls():

    adapter_one = FakeSearchAdapter(
        results=[
            {
                "title": "Microsoft",
                "url": "https://microsoft.com",
                "snippet": "Official website",
                "source": "fake1",
            }
        ]
    )

    adapter_two = FakeSearchAdapter(
        results=[
            {
                "title": "Microsoft Official",
                "url": "https://microsoft.com",
                "snippet": "Duplicate",
                "source": "fake2",
            },
            {
                "title": "Microsoft News",
                "url": "https://microsoft.com/news",
                "snippet": "News",
                "source": "fake2",
            },
        ]
    )

    aggregator = SearchAggregator(
        search_adapters=[
            adapter_one,
            adapter_two,
        ]
    )

    results = aggregator.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
    )

    urls = [
        result["url"]
        for result in results
    ]

    assert urls.count(
        "https://microsoft.com"
    ) == 1

    assert (
        "https://microsoft.com/news"
        in urls
    )


# =========================================================
# TEST 3
# SearchAggregator survives adapter failure
# =========================================================

def test_search_aggregator_survives_adapter_failure():

    failing_adapter = FakeSearchAdapter(
        should_fail=True
    )

    working_adapter = FakeSearchAdapter(
        results=[
            {
                "title": "Microsoft",
                "url": "https://microsoft.com",
                "snippet": "Official website",
                "source": "fake",
            }
        ]
    )

    aggregator = SearchAggregator(
        search_adapters=[
            failing_adapter,
            working_adapter,
        ]
    )

    results = aggregator.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
    )

    assert len(results) == 1

    assert (
        results[0]["url"]
        == "https://microsoft.com"
    )


# =========================================================
# TEST 4
# Official domain receives high score
# =========================================================

def test_official_domain_gets_high_score():

    aggregator = SearchAggregator(
        search_adapters=[]
    )

    official = {
        "title": "Microsoft",
        "url": "https://microsoft.com/about",
        "snippet": "Technology company",
    }

    external = {
        "title": "Microsoft Company",
        "url": "https://example.com/microsoft",
        "snippet": "Technology company",
    }

    official_score = aggregator._calculate_score(
        result=official,
        company_name="Microsoft",
        company_domain="microsoft.com",
        query=None,
    )

    external_score = aggregator._calculate_score(
        result=external,
        company_name="Microsoft",
        company_domain="microsoft.com",
        query=None,
    )

    assert official_score > external_score


# =========================================================
# TEST 5
# Company name relevance affects ranking
# =========================================================

def test_company_name_relevance_affects_score():

    aggregator = SearchAggregator(
        search_adapters=[]
    )

    relevant = {
        "title": "Microsoft AI",
        "url": "https://example.com/ai",
        "snippet": "Microsoft artificial intelligence",
    }

    irrelevant = {
        "title": "Technology News",
        "url": "https://example.com/news",
        "snippet": "General technology news",
    }

    relevant_score = aggregator._calculate_score(
        result=relevant,
        company_name="Microsoft",
        company_domain=None,
        query=None,
    )

    irrelevant_score = aggregator._calculate_score(
        result=irrelevant,
        company_name="Microsoft",
        company_domain=None,
        query=None,
    )

    assert relevant_score > irrelevant_score


# =========================================================
# TEST 6
# Important pages receive additional score
# =========================================================

def test_important_pages_receive_score():

    aggregator = SearchAggregator(
        search_adapters=[]
    )

    careers = {
        "title": "Microsoft Careers",
        "url": "https://microsoft.com/careers",
        "snippet": "Jobs at Microsoft",
    }

    generic = {
        "title": "Microsoft",
        "url": "https://microsoft.com",
        "snippet": "Microsoft company",
    }

    careers_score = aggregator._calculate_score(
        result=careers,
        company_name="Microsoft",
        company_domain="microsoft.com",
        query=None,
    )

    generic_score = aggregator._calculate_score(
        result=generic,
        company_name="Microsoft",
        company_domain="microsoft.com",
        query=None,
    )

    assert careers_score > generic_score


# =========================================================
# TEST 7
# Weak domains are penalized
# =========================================================

def test_weak_domains_are_penalized():

    aggregator = SearchAggregator(
        search_adapters=[]
    )

    normal = {
        "title": "Microsoft",
        "url": "https://example.com/microsoft",
        "snippet": "Microsoft information",
    }

    reddit = {
        "title": "Microsoft discussion",
        "url": "https://reddit.com/microsoft",
        "snippet": "Microsoft discussion",
    }

    normal_score = aggregator._calculate_score(
        result=normal,
        company_name="Microsoft",
        company_domain=None,
        query=None,
    )

    reddit_score = aggregator._calculate_score(
        result=reddit,
        company_name="Microsoft",
        company_domain=None,
        query=None,
    )

    assert normal_score > reddit_score


# =========================================================
# TEST 8
# Query relevance affects ranking
# =========================================================

def test_query_relevance_affects_score():

    aggregator = SearchAggregator(
        search_adapters=[]
    )

    relevant = {
        "title": "Microsoft AI hiring",
        "url": "https://example.com/hiring",
        "snippet": "Microsoft AI hiring strategy",
    }

    irrelevant = {
        "title": "Microsoft company",
        "url": "https://example.com/company",
        "snippet": "Microsoft overview",
    }

    relevant_score = aggregator._calculate_score(
        result=relevant,
        company_name="Microsoft",
        company_domain=None,
        query="Microsoft AI hiring",
    )

    irrelevant_score = aggregator._calculate_score(
        result=irrelevant,
        company_name="Microsoft",
        company_domain=None,
        query="Microsoft AI hiring",
    )

    assert relevant_score > irrelevant_score


# =========================================================
# TEST 9
# Aggregator returns maximum 10 results
# =========================================================

def test_search_aggregator_limits_results_to_ten():

    results = []

    for index in range(20):

        results.append(
            {
                "title": f"Microsoft Page {index}",
                "url": (
                    f"https://example.com/"
                    f"{index}"
                ),
                "snippet": "Microsoft",
                "source": "fake",
            }
        )

    adapter = FakeSearchAdapter(
        results=results
    )

    aggregator = SearchAggregator(
        search_adapters=[
            adapter
        ]
    )

    output = aggregator.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
    )

    assert len(output) == 10


# =========================================================
# TEST 10
# SerpSearchAdapter uses provided query
# =========================================================

def test_serp_search_adapter_uses_query(
    monkeypatch,
):

    captured_queries = []

    class FakeGoogleSearch:

        def __init__(
            self,
            params,
        ):

            captured_queries.append(
                params["q"]
            )

        def get_dict(self):

            return {
                "organic_results": []
            }

    monkeypatch.setattr(
        "infrastructure.serp_search.GoogleSearch",
        FakeGoogleSearch,
    )

    adapter = SerpSearchAdapter()

    adapter.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
        query="AI hiring",
    )

    assert (
        "Microsoft AI hiring"
        in captured_queries
    )

    assert (
        "site:microsoft.com AI hiring"
        in captured_queries
    )


# =========================================================
# TEST 11
# SerpSearchAdapter fallback queries
# =========================================================

def test_serp_search_adapter_fallback_queries(
    monkeypatch,
):

    captured_queries = []

    class FakeGoogleSearch:

        def __init__(
            self,
            params,
        ):

            captured_queries.append(
                params["q"]
            )

        def get_dict(self):

            return {
                "organic_results": []
            }

    monkeypatch.setattr(
        "infrastructure.serp_search.GoogleSearch",
        FakeGoogleSearch,
    )

    adapter = SerpSearchAdapter()

    adapter.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
        query=None,
    )

    assert len(
        captured_queries
    ) >= 4

    assert any(
        "company overview"
        in query
        for query in captured_queries
    )

    assert any(
        "products services"
        in query
        for query in captured_queries
    )


# =========================================================
# TEST 12
# SerpSearchAdapter deduplicates URLs
# =========================================================

def test_serp_search_adapter_deduplicates_urls(
    monkeypatch,
):

    class FakeGoogleSearch:

        def __init__(
            self,
            params,
        ):
            pass

        def get_dict(self):

            return {
                "organic_results": [
                    {
                        "title": "Microsoft",
                        "link": "https://microsoft.com",
                        "snippet": "Microsoft",
                    },
                    {
                        "title": "Microsoft duplicate",
                        "link": "https://microsoft.com",
                        "snippet": "Duplicate",
                    },
                ]
            }

    monkeypatch.setattr(
        "infrastructure.serp_search.GoogleSearch",
        FakeGoogleSearch,
    )

    adapter = SerpSearchAdapter()

    results = adapter.search(
        company_name="Microsoft",
        company_domain=None,
        query="Microsoft",
    )

    urls = [
        result["url"]
        for result in results
    ]

    assert urls.count(
        "https://microsoft.com"
    ) == 1


# =========================================================
# TEST 13
# Exa adapter passes query correctly
# =========================================================

def test_exa_search_adapter_uses_query(
    monkeypatch,
):

    captured = {}

    class FakeExaResult:

        title = "Microsoft AI"
        url = "https://example.com"
        text = "Microsoft AI information"

    class FakeExaResponse:

        results = [
            FakeExaResult()
        ]

    class FakeExa:

        def __init__(
            self,
            api_key,
        ):
            pass

        def search(
            self,
            **kwargs,
        ):

            captured.update(
                kwargs
            )

            return FakeExaResponse()

    monkeypatch.setattr(
        "infrastructure.exa_search.Exa",
        FakeExa,
    )

    adapter = ExaSearchAdapter()

    results = adapter.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
        query="AI hiring",
    )

    assert (
        captured["query"]
        == "Microsoft AI hiring"
    )

    assert (
        captured["num_results"]
        == 5
    )

    assert (
        captured["type"]
        == "auto"
    )

    assert (
        captured["contents"]
        == {
            "text": True,
        }
    )

    assert len(results) == 1

    assert (
        results[0]["title"]
        == "Microsoft AI"
    )

    assert (
        results[0]["url"]
        == "https://example.com"
    )

    assert (
        results[0]["snippet"]
        == "Microsoft AI information"
    )

    assert (
        results[0]["source"]
        == "exa"
    )

# =========================================================
# TEST 14
# Exa fallback query uses company and domain
# =========================================================

def test_exa_search_adapter_fallback_query(
    monkeypatch,
):

    captured = {}

    class FakeExaResponse:

        results = []

    class FakeExa:

        def __init__(
            self,
            api_key,
        ):
            pass

        def search(
            self,
            **kwargs,
        ):

            captured.update(
                kwargs
            )

            return FakeExaResponse()

    monkeypatch.setattr(
        "infrastructure.exa_search.Exa",
        FakeExa,
    )

    adapter = ExaSearchAdapter()

    adapter.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
        query=None,
    )

    assert (
        captured["query"]
        == "Microsoft microsoft.com"
    )

    assert (
        captured["num_results"]
        == 5
    )

    assert (
        captured["type"]
        == "auto"
    )

    assert (
        captured["contents"]
        == {
            "text": True,
        }
    )


# =========================================================
# TEST 15
# Aggregator ranking order
# =========================================================

def test_search_aggregator_ranks_official_result_first():

    adapter = FakeSearchAdapter(
        results=[
            {
                "title": "Microsoft News",
                "url": "https://example.com/news",
                "snippet": "Microsoft news",
                "source": "fake",
            },
            {
                "title": "Microsoft Careers",
                "url": "https://microsoft.com/careers",
                "snippet": "Microsoft jobs careers",
                "source": "fake",
            },
        ]
    )

    aggregator = SearchAggregator(
        search_adapters=[
            adapter
        ]
    )

    results = aggregator.search(
        company_name="Microsoft",
        company_domain="microsoft.com",
        query="careers",
    )

    assert (
        results[0]["url"]
        == "https://microsoft.com/careers"
    )

    assert (
        results[0]["score"]
        >= results[1]["score"]
    )