import os
from dotenv import load_dotenv
from firecrawl.v2.client import FirecrawlClient

load_dotenv()

client = FirecrawlClient(
    api_key=os.getenv("FIRECRAWL_API_KEY")
)

print("Testing Firecrawl...")

result = client.scrape(
    "https://learn.microsoft.com",
    formats=["markdown"]
)

print("=" * 50)
print(type(result))
print("=" * 50)
print(result)