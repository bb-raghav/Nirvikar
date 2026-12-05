
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import json

app = FastAPI(title="FOODGUARD 360")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173"
    ],
    allow_methods=["GET"],
    allow_headers=["*"]
)

file = Path(__file__).parent / "all_products.json"

@app.get("/")
def home():
    return {"message": "FOODGUARD 360 is running"}

@app.get("/api/search")
def search(q: str):
    products = json.loads(
        file.read_text(encoding="utf-8")
    )

    results = []

    for item in products:
        product = item["data"]
        name = product["name"]
        brand = (product.get("brand") or {}).get("name", "")

        if q.strip() and q.lower().strip() in (brand + " " + name).lower():
            results.append({
                "name": name,
                "brand": brand,
                "reports": product.get("test_reports", []),
                "image_url": product.get("image_url"),
                "source": "Trustified",
                "source_url": "https://trustified.in/products/" + product["slug"],
                "disclaimer": "Historical sample results only."
            })

    return {
        "total": len(results),
        "products": results
    }

from openfoodfacts_api import get_food_product
from fastapi import HTTPException
import requests

@app.get("/api/barcode/{barcode}")
def search_barcode(barcode: str):

    try:
        product = get_food_product(barcode)

        if product is None:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        return product

    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Open Food Facts API unavailable"
        )
from foscos_api import check_license_format

@app.get("/api/fssai/{license_no}")
def verify_fssai(license_no: str):
    return check_license_format(license_no)

@app.get("/api/standards")
def get_fssai_standards(q: str):

    path = Path(__file__).parent / "fssai_standards.json"

    with open(path, encoding="utf-8") as f:
        tables = json.load(f)

    results = []

    for table in tables:
        if q.strip() and q.lower() in json.dumps(table).lower():
            results.append(table)

    return {
        "query": q,
        "source": "FSSAI",
        "total": len(results),
        "standards": results,
        "verification_status": "Raw extracted reference data"
    }
