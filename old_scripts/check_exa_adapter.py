from infrastructure.exa_search import ExaSearchAdapter

adapter = ExaSearchAdapter()

results = adapter.search("Microsoft")

print("\n========== EXA ADAPTER ==========")
print(results)
print("\n========== TYPE ==========")
print(type(results))