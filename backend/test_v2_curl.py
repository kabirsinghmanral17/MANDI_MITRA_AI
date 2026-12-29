from pathlib import Path
import os
import subprocess
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"), override=True)

key = os.getenv("DATA_GOV_API_KEY", "").strip()
resource = os.getenv(
    "DATA_GOV_RESOURCE_ID",
    "9ef84268-d588-465a-a308-a864a43d0070"
).strip()

if not key:
    raise SystemExit("API KEY NOT FOUND")

url = f"https://api.data.gov.in/resource/{resource}"

result = subprocess.run(
    [
        "curl.exe", "-sS",
        "-w", "\nHTTP_STATUS:%{http_code}\n",
        "--max-time", "45",
        "-G", url,
        "--data-urlencode", f"api-key={key}",
        "--data-urlencode", "format=json",
        "--data-urlencode", "limit=5",
        "--data-urlencode", "offset=0"
    ],
    capture_output=True,
    text=True,
    timeout=50
)

print(result.stdout[:3000])

if result.stderr:
    print("ERROR:", result.stderr)