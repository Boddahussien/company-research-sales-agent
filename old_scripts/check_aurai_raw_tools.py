import os
import json
import requests
from dotenv import load_dotenv


load_dotenv()


url = os.getenv("OPENAI_BASE_URL") + "/chat/completions"
api_key = os.getenv("OPENAI_API_KEY")


payload = {
    "model": "Aurai-3.0",
    "messages": [
        {
            "role": "system",
            "content": "You are a helpful assistant."
        },
        {
            "role": "user",
            "content": "Search for Microsoft information."
        }
    ],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "search_company",
                "description": "Search the web for information about a company.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "company_name": {
                            "type": "string",
                            "description": "The company name."
                        },
                        "company_domain": {
                            "type": "string",
                            "description": "The company domain."
                        }
                    },
                    "required": ["company_name"]
                }
            }
        }
    ],
}


print("========== AURAI RAW TOOL CALLING TEST ==========")
print("URL:", url)
print("Model:", payload["model"])
print()


response = requests.post(
    url,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    json=payload,
    timeout=60,
)


print("HTTP STATUS:", response.status_code)
print()
print("========== RAW RESPONSE ==========")

try:
    print(json.dumps(response.json(), indent=2))
except Exception:
    print(response.text)