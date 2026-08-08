from dotenv import load_dotenv

from adapters.serpapi_search import SerpAPISearchAdapter


load_dotenv()

adapter = SerpAPISearchAdapter()

results = adapter.search("Microsoft")

print("\n========== SERPAPI ADAPTER ==========")
print(results)
print("\n========== TYPE ==========")
print(type(results))