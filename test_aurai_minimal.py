import os
import requests
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("OPENAI_BASE_URL") + "/chat/completions"
api_key = os.getenv("OPENAI_API_KEY")

payload = {
    "model": "Aurai-3.0",
    "messages": [
        {
            "role": "user",
            "content": "Say only: Hello"
        }
    ]
}

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}

print("========== AURAI MINIMAL TEST ==========")
print("URL:", url)
print("Model:", payload["model"])
print("API KEY EXISTS:", bool(api_key))

response = requests.post(
    url,
    headers=headers,
    json=payload,
    timeout=60,
)

print("\nHTTP STATUS:", response.status_code)

print("\n========== RESPONSE ==========")
print(response.text)