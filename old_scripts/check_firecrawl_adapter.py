from infrastructure.firecrawl_scraper import FirecrawlScraperAdapter
print("========== FIRECRAWL ADAPTER TEST ==========")

adapter = FirecrawlScraperAdapter()

result = adapter.scrape(
    ["https://learn.microsoft.com/en-us/"]
)

print("\n========== RESULT TYPE ==========")
print(type(result))

print("\n========== RESULT LENGTH ==========")
print(len(result))

print("\n========== RESULT PREVIEW ==========")
print(result[:1000])

print("\n========== TEST FINISHED ==========")