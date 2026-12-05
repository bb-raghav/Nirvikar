
import requests
import json
import time
from pathlib import Path

BASE_URL = "https://api.trustified.in/api/v1/products"

session = requests.Session()
output = Path(__file__).parent / "all_products.json"

all_products = []
seen = set()

# Resume previous extraction
if output.exists():
    all_products = json.loads(
        output.read_text(encoding="utf-8")
    )
    seen = {p["data"]["slug"] for p in all_products}

page = 1

while True:
    response = session.get(
        BASE_URL,
        params={"page": page, "per_page": 12},
        timeout=30
    )
    response.raise_for_status()
    catalogue = response.json()

    meta = catalogue["meta"]

    print(f"Page {page}/{meta['last_page']}")

    for product in catalogue["data"]:
        slug = product["slug"]

        if slug in seen:
            continue

        time.sleep(2)

        response = session.get(
            f"{BASE_URL}/{slug}",
            timeout=30
        )
        response.raise_for_status()

        all_products.append(response.json())
        seen.add(slug)

        output.write_text(
            json.dumps(all_products, indent=2),
            encoding="utf-8"
        )

        print(
            f"Collected {len(all_products)}"
            f"/{meta['total']}: {product['name']}"
        )

    if page >= meta["last_page"]:
        break

    page += 1
    time.sleep(2)

print("Extraction completed!")
print("Total products:", len(all_products))
