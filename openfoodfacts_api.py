
import requests

def get_food_product(barcode):

    url = (
        "https://world.openfoodfacts.org/api/v2/product/"
        f"{barcode}.json"
    )

    response = requests.get(
        url,
        headers={
            "User-Agent": "FOODGUARD360/1.0 (Student Hackathon)"
        },
        timeout=20
    )

    if response.status_code == 404:
        return None

    response.raise_for_status()
    data = response.json()

    if data.get("status") != 1:
        return None

    product = data["product"]
    nutrients = product.get("nutriments", {})

    return {
        "barcode": barcode,
        "name": product.get("product_name"),
        "brand": product.get("brands"),
        "image": product.get("image_url"),
        "ingredients": product.get("ingredients_text"),
        "allergens": product.get("allergens_tags"),
        "additives": product.get("additives_tags"),
        "nutri_score": product.get("nutriscore_grade"),
        "nova_group": product.get("nova_group"),
        "packaging": product.get("packaging"),
        "nutrition_per_100g_or_100ml": {
            "calories": nutrients.get("energy-kcal_100g"),
            "protein_g": nutrients.get("proteins_100g"),
            "sugar_g": nutrients.get("sugars_100g"),
            "fat_g": nutrients.get("fat_100g"),
            "salt_g": nutrients.get("salt_100g"),
            "sodium_g": nutrients.get("sodium_100g")
        },
        "source": "Open Food Facts",
        "source_url": f"https://world.openfoodfacts.org/product/{barcode}"
    }
