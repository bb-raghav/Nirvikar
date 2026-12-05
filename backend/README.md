# NIRVIKAR (निर्विकार) — Backend API

FastAPI backend for **NIRVIKAR**, a food safety, nutrition literacy, multilingual voice AI, and FSSAI complaint preparation platform designed for Indian consumers.

---

## Key Capabilities

1. **Food Product Search & Verification (Open Food Facts)**
   - Search products by name, brand, or barcode (`GET /api/products/search?q=`).
   - Retrieve normalized product details, images, ingredients, allergens, and per-100g nutrition (`GET /api/products/{barcode}`).
   - Gracefully marks missing/unavailable nutrition fields as `unavailable` (never treated as zero).

2. **Trustified Product Test Reports (optional local catalogue)**
   - Search cached Trustified product testing reports (`GET /api/trustified/search?q=`).
   - Populate the local cache with `python scripts/extract_trustified_products.py` from the `backend/` directory. When `SUPABASE_DB_URL` is configured, the same script also upserts the catalogue into the `trustified_products` Supabase table; the API continues to read the local cache for now.
   - The downloaded catalogue is ignored by Git; report results are historical and include a source link.

3. **Deterministic Nutritional Assessment + Gemini Explanations**
   - Rule-based, transparent per-100g threshold analysis (`GET /api/products/{id}/nutrition`, `POST /api/products/analyze`).
   - Evaluates calories, protein, carbohydrates, total sugar, added sugar, total fat, saturated fat, trans fat, dietary fibre, sodium, ingredients, and allergens.
   - Clearly separates:
     - `verified_product_info` (from Open Food Facts or user-supplied label)
     - `calculated_nutritional_indicators` (deterministic rules)
     - `ai_explanation` (consumer-friendly Gemini summary & healthier alternatives)

4. **AI Consumer Assistant (Google Gemini)**
   - Context-aware Q&A on products, labels, ingredients, food safety, and reporting (`POST /api/assistant/chat`).

5. **Multilingual Voice Assistant (Sarvam AI + Gemini)**
   - Priority support for **English (`en-IN`)**, **Hindi (`hi-IN`)**, and **Kannada (`kn-IN`)**, plus modular support for 8 additional Indian languages.
   - Speech-to-text via Sarvam `saaras:v4` (`POST /api/voice/transcribe`).
   - Text-to-speech via Sarvam `bulbul:v3` (`POST /api/voice/speak`).
   - Translation via Sarvam `mayura:v1` (`POST /api/voice/translate`).
   - End-to-end voice pipeline (`POST /api/assistant/voice`): Audio -> Sarvam STT -> Gemini -> Sarvam Translate (if needed) -> Sarvam TTS.

6. **FSSAI Complaint Preparation Assistance**
   - Conversational complaint sessions, one-at-a-time follow-up questions, and persisted messages (`POST /api/complaints/sessions`, `/sessions/{id}/messages`).
   - Gemini classification, structured extraction, vision suggestions for uploaded evidence, and a reviewable draft (`/sessions/{id}/evidence`, `/sessions/{id}/draft`).
   - User confirmation for image-extracted details and explicit draft approval (`/sessions/{id}/evidence/{evidence_id}/confirm`, `/sessions/{id}/approve`).
   - Legacy stateless analysis/draft endpoints remain available. Sarvam speech-to-text is reused at `POST /api/voice/transcribe`.
   - **Important:** NIRVIKAR prepares complaint drafts for user review and provides official FSSAI Food Safety Connect submission guidance (`https://foscos.fssai.gov.in`). It does **not** pretend to submit complaints directly to FSSAI.
   - Apply the additive messages column to an existing Supabase database with `python scripts/migrate_complaint_sessions.py` from `backend/`.
   - Evidence binaries are stored in the private backend `UPLOAD_DIR`; complaint messages, extracted details, and evidence metadata are stored in PostgreSQL. Use durable private storage for deployments with ephemeral local disks.
7. **Food Rescue & Waste Recovery**
   - Supabase-backed donor listings, separate edible and waste streams, safety-review holds, atomic claims, hashed one-time pickup tokens, QR pass rendering, and pickup verification.
   - Apply the additive schema with `python scripts/migrate_food_rescue.py` from `backend/`.
   - Local testing only: set `FOOD_RESCUE_DEMO_MODE=true` with `APP_ENV=development`. This creates role-scoped local demo personas from frontend headers. It is not account authentication and must remain disabled in production.

7. **Persistent Storage (Supabase PostgreSQL)**
   - Minimal SQLAlchemy async models (`users`, `product_searches`, `complaints`) with UUID primary keys.
   - Works even if `SUPABASE_DB_URL` is not configured yet (stateless mode), and auto-creates tables when connected.

---

## Project Structure

```text
backend/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── products.py
│   │   ├── trustified.py
│   │   ├── assistant.py
│   │   ├── voice.py
│   │   └── complaints.py
│   ├── services/
│   │   ├── openfoodfacts.py
│   │   ├── trustified_service.py
│   │   ├── nutrition_analyzer.py
│   │   ├── gemini_service.py
│   │   ├── sarvam_service.py
│   │   └── complaint_service.py
│   ├── models/
│   │   ├── user.py
│   │   ├── product.py
│   │   └── complaint.py
│   ├── schemas/
│   │   ├── common.py
│   │   ├── product.py
│   │   ├── assistant.py
│   │   ├── voice.py
│   │   └── complaint.py
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   └── utils/
│       └── languages.py
├── tests/
├── scripts/
│   └── extract_trustified_products.py
├── schema.sql
├── requirements.txt
├── .env.example
└── README.md
```

---

## Local Setup & Running

### 1. Activate Virtual Environment & Install Dependencies

If using the repository's existing `venv` at the root (`GAT/venv`):

```bash
source venv/bin/activate
pip install -r backend/requirements.txt
cd backend
```

Or if setting up a fresh virtual environment inside `backend/`:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Environment variables:

| Variable | Description |
| :--- | :--- |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_KEY` | Supabase anon/service key |
| `SUPABASE_DB_URL` | PostgreSQL connection string (`postgresql://...` or `postgresql+asyncpg://...`) |
| `DATABASE_ENABLED` | Set to `false` to run without database persistence while keeping the connection URL configured |
| `GEMINI_API_KEY` | Google Gemini API key |
| `SARVAM_API_KEY` | Sarvam AI API subscription key |
| `TRUSTIFIED_DATA_PATH` | Path to the optional locally downloaded Trustified catalogue JSON |
| `CORS_ORIGINS` | Comma-separated frontend origins (defaults to `http://localhost:5173,http://127.0.0.1:5173`) |
| `ENABLE_MOCK_FALLBACK` | Set `true` only for local demos without API keys (returns clearly marked `mock_mode: true` responses) |

> **Database Setup:** When `SUPABASE_DB_URL` is configured and `DATABASE_ENABLED=true`, tables are created automatically on startup. Set `DATABASE_ENABLED=false` for stateless local testing. You can also run `schema.sql` directly in the Supabase SQL Editor.

### 3. Run the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **Health Check:** `http://localhost:8000/health`

### 4. Run Tests

```bash
pytest -v
```

---

## API Reference & Sample Payloads

### 1. Health Check
`GET /health`

```json
{
  "status": "ok",
  "environment": "development",
  "integrations": {
    "open_food_facts": "configured",
    "database": "configured",
    "gemini": "configured",
    "sarvam": "configured"
  },
  "mock_fallback_enabled": false
}
```

---

### 2. Search Products
`GET /api/products/search?q=parle&page=1&page_size=5`

Sample Response:
```json
{
  "query": "parle",
  "page": 1,
  "page_size": 5,
  "total_count": 42,
  "returned_count": 1,
  "results": [
    {
      "id": "8901719110016",
      "barcode": "8901719110016",
      "name": "Parle-G Original Gluco Biscuits",
      "brand_display": "Parle",
      "quantity": "100 g",
      "thumbnail_url": "https://images.openfoodfacts.org/...",
      "nutriscore_grade": "d",
      "nutrition_completeness": "complete",
      "allergens": ["gluten"]
    }
  ],
  "message": null
}
```

---

### 3. Search Trustified product reports
`GET /api/trustified/search?q=protein`

Searches the locally cached Trustified reports by product or brand. The catalogue is optional and excluded from Git. From `backend/`, run `python scripts/extract_trustified_products.py` to download it. If `SUPABASE_DB_URL` is set in `backend/.env`, the script also creates/updates the `trustified_products` table in Supabase. This is an additional stored copy; the app endpoint still reads the local JSON cache. Reports are historical product test results, not a guarantee about current batches.

---

### 4. Get Product by Barcode
`GET /api/products/8901719110016`

Returns normalized product details, images, ingredients, allergens, and nutrition (`available: false` and `value: null` for any missing nutrients). Returns `404` if not found in Open Food Facts.

---

### 5. Get Deterministic Nutritional Indicators
`GET /api/products/8901719110016/nutrition`

Returns normalized `nutrition` alongside `assessment` (`overall_assessment`, `concerning_values`, `positive_attributes`, `nutrient_breakdown`, `ingredient_flags`, `allergen_warnings`, `unavailable_nutrients`).

---

### 6. Analyze Product (Verified + Deterministic + Gemini AI)
`POST /api/products/analyze`

Sample Request (by barcode or manual nutrition label):
```json
{
  "barcode": "8901719110016",
  "preferred_language": "en-IN",
  "include_ai_explanation": true
}
```

Manual Label Sample Request:
```json
{
  "manual_product": {
    "name": "Masala Oats",
    "brand": "SampleBrand",
    "ingredients_text": "Rolled oats, spices, dehydrated vegetables, salt",
    "energy_kcal": 365,
    "protein_g": 11.2,
    "carbohydrates_g": 64.0,
    "total_sugar_g": 2.4,
    "total_fat_g": 6.5,
    "saturated_fat_g": 1.2,
    "dietary_fibre_g": 8.5,
    "sodium_mg": 720
  },
  "preferred_language": "en-IN"
}
```

Sample Response Structure:
```json
{
  "verified_product_info": {
    "barcode": "manual",
    "name": "Masala Oats",
    "nutrition": { "...": "..." }
  },
  "calculated_nutritional_indicators": {
    "overall_assessment": "moderate_concern",
    "concerning_values": [
      {
        "nutrient": "sodium_mg",
        "label": "Sodium",
        "value": 720.0,
        "unit": "mg",
        "status": "high",
        "reason": "High sodium (720.0 mg per 100g/ml; above 600mg/100g reference threshold)."
      }
    ],
    "positive_attributes": [
      {
        "nutrient": "protein_g",
        "label": "Protein",
        "value": 11.2,
        "unit": "g",
        "status": "beneficial",
        "reason": "Good source of protein (11.2 g per 100g/ml)."
      }
    ],
    "unavailable_nutrients": ["Added Sugar", "Trans Fat"]
  },
  "ai_explanation": {
    "summary": "...",
    "concerning_nutrients_explained": ["..."],
    "positive_aspects_explained": ["..."],
    "ingredients_explained": "...",
    "healthier_alternative_suggestions": ["..."],
    "disclaimer": "Informational guidance only — not a medical diagnosis or certification of food safety...",
    "language": "en-IN",
    "model_used": "gemini-2.5-flash",
    "mock_mode": false
  }
}
```

---

### 6. AI Assistant Chat
`POST /api/assistant/chat`

Sample Request:
```json
{
  "message": "Is maltodextrin safe in packaged foods?",
  "barcode": "8901719110016",
  "preferred_language": "hi-IN",
  "conversation_history": []
}
```

Sample Response:
```json
{
  "response": "...",
  "product_context": { "...": "..." },
  "language_used": "hi-IN",
  "language_name": "Hindi",
  "model_used": "gemini-2.5-flash",
  "mock_mode": false
}
```

---

### 7. Voice Endpoints (Sarvam AI)

- `GET /api/voice/languages?priority_only=true` — Lists supported languages (`en-IN`, `hi-IN`, `kn-IN`).
- `POST /api/voice/transcribe` (`multipart/form-data`: `file`, `language_code=unknown`, `mode=transcribe`) — Speech-to-text via Sarvam `saaras:v4`.
- `POST /api/voice/speak` (`application/json`) — Text-to-speech via Sarvam `bulbul:v3` returning base64 WAV audio.
- `POST /api/voice/translate` (`application/json`) — Text translation via Sarvam `mayura:v1`.
- `POST /api/assistant/voice` (`multipart/form-data`: `file`, `source_language`, `target_language`, `barcode`) — Full voice-to-voice AI assistant pipeline.

Sample Request (`POST /api/voice/speak`):
```json
{
  "text": "कृपया पैकेट पर समाप्ति तिथि और FSSAI लाइसेंस नंबर जांचें।",
  "language_code": "hi-IN",
  "speaker": "shubh",
  "pace": 1.0
}
```

---

### 8. FSSAI Complaint Assistance

#### Analyze Complaint
`POST /api/complaints/analyze`

```json
{
  "description": "Bought an expired juice carton yesterday from ABC Supermarket, Bengaluru.",
  "preferred_language": "en-IN"
}
```

#### Generate Complaint Draft
`POST /api/complaints/draft`

```json
{
  "complaint_id": "optional-uuid-from-analyze",
  "description": "Bought an expired juice carton yesterday from ABC Supermarket, Bengaluru.",
  "product_name": "Mixed Fruit Juice 1L",
  "brand_or_manufacturer": "SampleBrand",
  "purchase_date": "2026-12-04",
  "location": "ABC Supermarket, Koramangala, Bengaluru",
  "batch_or_fssai_number": "BATCH123 / 10012011000123",
  "preferred_language": "en-IN"
}
```

#### Upload Supporting Evidence (Photos / Bills)
`POST /api/complaints/upload` (`multipart/form-data`: `files`, optional `complaint_id`)

Accepted formats: `.jpg`, `.jpeg`, `.png`, `.webp`, `.pdf` (up to `MAX_UPLOAD_SIZE_MB`, default 10 MB).

### 9. Food Rescue & Recovery

The rescue API uses real PostgreSQL records. Tables are `food_listings`, `food_claims`, and `food_pickup_verifications`; additive organisation profile columns are added to `users`.

- `POST /api/food/listings` — donor creates an edible or waste-stream listing. Edible listings with incomplete or concerning safety details are saved as `REQUIRES_REVIEW` and withheld from NGOs.
- `GET /api/food/listings` — returns the role-appropriate available marketplace, with category and pickup-area filters.
- `GET /api/food/listings/{id}` — fetch an eligible listing.
- `POST /api/food/listings/{id}/claim` — lock and claim once; returns a random pickup token and SVG QR data URI. Only its SHA-256 hash is stored in PostgreSQL.
- `POST /api/food/pickup/verify` — donor validates the single-use token; edible listings become `PICKED_UP`, waste listings become `RECOVERED`.
- `POST /api/food/listings/{id}/cancel`, `GET /api/food/my-listings`, and `GET /api/food/my-claims` support dashboards.

The current app does not have account authentication. The development persona adapter is therefore enabled only when both `APP_ENV=development` and `FOOD_RESCUE_DEMO_MODE=true`; real authentication and user-role provisioning are required before production use.

Listings can include an optional image URL; file uploads are not implemented for this module.
