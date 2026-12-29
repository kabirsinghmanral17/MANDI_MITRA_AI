from pathlib import Path
import os
import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"), override=True)

key = os.getenv("DATA_GOV_API_KEY", "").strip()
resource = os.getenv(
    "DATA_GOV_RESOURCE_ID",
    "9ef84268-d588-465a-a308-a864a43d0070"
).strip()

print("Key loaded:", bool(key))
print("Key length:", len(key))
print("Resource ID:", resource)

if not key:
    raise SystemExit("API key missing from backend/.env")

url = f"https://api.data.gov.in/resource/{resource}"

try:
    response = httpx.get(
        url,
        params={
            "api-key": key,
            "format": "json",
            "limit": 5,
            "offset": 0,
        },
        timeout=45,
        follow_redirects=True,
    )

    print("\nProvider HTTP status:", response.status_code)
    print("Provider response:")
    print(response.text[:2000])

except httpx.HTTPError as error:
    print("Connection error:", type(error).__name__)
    