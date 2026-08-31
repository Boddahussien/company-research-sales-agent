from dotenv import load_dotenv

from infrastructure.serp_search import SerpSearchAdapter

load_dotenv()

adapter = SerpAPISearchAdapter()

results = adapter.search("Microsoft")

print("\n========== SERPAPI ADAPTER ==========")
print(results)
print("\n========== TYPE ==========")
print(type(results))