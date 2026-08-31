import os
import json
import requests

from dotenv import load_dotenv


load_dotenv()


base_url = os.getenv("OPENAI_BASE_URL")
api_key = os.getenv("OPENAI_API_KEY")

url = f"{base_url}/models"


print("========== AURAI MODELS TEST ==========")
print("URL:", url)
print("API KEY EXISTS:", bool(api_key))
print()


response = requests.get(
    url,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    timeout=30,
)


print("HTTP STATUS:", response.status_code)
print()
print("========== RESPONSE ==========")

try:
    data = response.json()
    print(json.dumps(data, indent=2))
except Exception:
    print(response.text)