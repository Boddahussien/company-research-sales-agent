from dotenv import load_dotenv
from exa_search import search_company_exa

load_dotenv()

result = search_company_exa("Microsoft")

print("\n========== EXA RESULTS ==========")
print(result)

print("\n========== RESULT TYPE ==========")
print(type(result))