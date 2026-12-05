
import pdfplumber
import json
from pathlib import Path

folder = Path(__file__).parent
tables = []

with pdfplumber.open(folder / "fssai_standards.pdf") as pdf:

    for page in pdf.pages:

        for table in page.extract_tables():

            tables.append({
                "page": page.page_number,
                "rows": table
            })

output = folder / "fssai_standards.json"

with open(output, "w", encoding="utf-8") as f:
    json.dump(tables, f, indent=2, ensure_ascii=False)

print("Tables extracted:", len(tables))
print("Data saved successfully!")
