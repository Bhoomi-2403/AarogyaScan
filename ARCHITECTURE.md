# Aarogya Scan — System Architecture & Implementation Blueprint

> **Project:** Aarogya Scan — AI-Based Medical Prescription & OCR Reader  
> **Scope:** 48-Hour College Minor Project (100% Free, Open-Source & Free-Tier Local-First Architecture)  
> **UI Palette:** Deep Navy (`#0A1931`), Cyan (`#00B4D8`), Emerald (`#00E676`), Clean White (`#FFFFFF` / `#F8FAFC`)  
> **Medical Safety Notice:** Aarogya Scan is strictly an **information digitization and structuring aid**. It never diagnoses conditions, recommends treatments, or replaces a licensed doctor or pharmacist.

---

## 1. Final Tech Stack Summary

### Core Stack
| Layer | Technology | Cost / Tier | Purpose |
| :--- | :--- | :--- | :--- |
| **Backend Web Framework** | Python 3.10+ & Flask | Free / Open Source | Serves UI templates, static assets, and JSON REST APIs on `localhost` |
| **Computer Vision** | OpenCV (`opencv-python`), NumPy, Pillow | Free / Open Source | Grayscale conversion, denoising, adaptive thresholding, deskewing |
| **Local Baseline OCR** | Tesseract OCR (`pytesseract` + system binary) | Free / Open Source | Extracts baseline raw text & word-level confidence scores |
| **AI / NLP Structuring** | Google Gemini API (`google-genai` SDK) | Free Tier (Google AI Studio) | Handwriting interpretation, medical abbreviation expansion (`OD`/`BD`/`TDS`/`SOS`), JSON extraction (`gemini-3.8-flash` primary, `gemini-3.5-flash-lite` fallback) |
| **Offline Fallback Parser** | Python `re` (Regex) + Abbreviation Map | Free / Built-in | Automatic structured extraction from Tesseract output when offline or API quota/key is unavailable |
| **Fuzzy Medicine Matching** | `rapidfuzz` | Free / MIT | Matches OCR medicine names against local Indian medicine table despite spelling typos |
| **Database** | SQLite 3 (`sqlite3` stdlib) | Free / Built-in | Zero-config local relational DB (`aarogya_scan.db`) |
| **Frontend** | HTML5, Tailwind CSS (CDN), Vanilla JS | Free | Zero-build responsive UI, WebRTC camera capture, before/after preview, inline editable table |

### `requirements.txt`
```text
Flask==3.1.0
python-dotenv==1.0.1
opencv-python==4.10.0.84
numpy==2.1.3
Pillow==11.0.0
pytesseract==0.3.13
google-genai==1.5.0
rapidfuzz==3.10.1
```

> **System Prerequisite:** Install the **Tesseract OCR** binary (`tesseract-ocr`) on the host OS (on Windows, add its install folder to `PATH` or point `TESSERACT_CMD` in `.env`).

### Environment Variables (`.env`)
```env
FLASK_APP=app.py
FLASK_DEBUG=1
SECRET_KEY=replace-with-local-random-string

# Google AI Studio (Free Tier)
GEMINI_API_KEY=your_google_ai_studio_api_key
GEMINI_MODEL=gemini-3.8-flash
GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite
GEMINI_TIMEOUT_SECONDS=20

# Local Tesseract binary path (required on Windows if not in PATH)
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe

# Storage Paths
DATABASE_PATH=database/aarogya_scan.db
UPLOAD_FOLDER=static/uploads
MAX_CONTENT_LENGTH_MB=10
```

---

## 2. Complete Project Folder & File Structure

```text
minor/
├── app.py                          # Flask app factory, page routes (/, /history), error handlers
├── config.py                       # Loads .env, paths, allowed extensions, confidence thresholds
├── requirements.txt                # Exact Python dependencies
├── .env.example                    # Template environment variables (safe to commit)
├── .env                            # Local secrets & paths (gitignored)
├── .gitignore                      # Ignores .env, __pycache__, *.db, static/uploads/*
├── ARCHITECTURE.md                 # This architecture specification
│
├── database/
│   ├── __init__.py
│   ├── schema.sql                  # DDL for prescriptions, extracted_medicines, medicine_info
│   ├── db.py                       # SQLite connection helper, init_db(), query helpers
│   ├── medicines_seed.json         # Verified dataset of 40 common Indian medicines
│   ├── seed_medicines.py           # Idempotent loader for medicine_info table
│   └── aarogya_scan.db             # Runtime SQLite database (auto-created, gitignored)
│
├── modules/
│   ├── __init__.py
│   ├── preprocessing.py            # OpenCV pipeline: resize, grayscale, denoise, threshold, deskew
│   ├── ocr_engine.py               # Tesseract wrapper returning raw text + word confidences
│   ├── ai_parser.py                # Google GenAI structured JSON extractor + abbreviation rules
│   ├── offline_parser.py           # Regex + abbreviation dictionary fallback when Gemini is unavailable
│   ├── medicine_lookup.py          # RapidFuzz matching against SQLite medicine_info
│   └── verification.py             # Confidence scoring, needs_review flagging, payload normalization
│
├── routes/
│   ├── __init__.py
│   └── api.py                      # Blueprint for /api/health, /api/scan, /api/prescriptions/*, /api/medicines/*
│
├── static/
│   ├── css/
│   │   └── custom.css              # Brand color helpers, print styles, highlight animations
│   ├── js/
│   │   ├── app.js                  # Upload/scan flow, before/after toggle, editable table, save & history
│   │   └── camera.js               # WebRTC getUserMedia capture -> Blob -> upload input
│   └── uploads/
│       ├── raw/                    # Original uploaded images (UUID filenames, .gitkeep)
│       └── processed/              # OpenCV preprocessed images for OCR & UI comparison (.gitkeep)
│
└── templates/
    ├── base.html                   # Shared navbar (#0A1931), Tailwind CDN config, persistent disclaimer banner
    ├── index.html                  # Scanner workspace: upload/camera, before/after preview, verification table
    └── history.html                # Saved prescriptions list, detail modal, CSV/JSON/Print export
```

---

## 3. End-to-End System Flow

```text
[User Browser (HTML5 / Tailwind / Vanilla JS)]
   │  1. Upload image (PNG/JPG/WEBP) or capture via Webcam
   │  2. Attach browser-stored anonymous session_id (UUID)
   ▼
[POST /api/scan  (routes/api.py)]
   │  3. Validate MIME type, extension & <= 10 MB size
   │  4. Save original image -> static/uploads/raw/<uuid>.<ext>
   ▼
[Image Preprocessing (modules/preprocessing.py)]
   │  5. Normalize resolution (max width 1800px, preserve aspect ratio)
   │  6. Convert BGR -> Grayscale
   │  7. Denoise (fastNlMeansDenoising / Bilateral filter to keep stroke edges)
   │  8. Adaptive Gaussian Thresholding (handles uneven lighting/shadows)
   │  9. Deskew (estimate text orientation angle & affine rotate)
   │ 10. Save processed image -> static/uploads/processed/<uuid>_proc.png
   ▼
[Hybrid OCR & AI/NLP Pipeline]
   ├─► [Step A: Baseline OCR (modules/ocr_engine.py)]
   │     Run pytesseract on processed image -> raw_ocr_text + mean word confidence
   │
   └─► [Step B: Structured Extraction]
         ├─► Online Path (modules/ai_parser.py):
         │     Send preprocessed/original image + raw_ocr_text hint to Gemini
         │     (`gemini-3.8-flash`, fallback `gemini-3.5-flash-lite`) with JSON schema.
         │     Expands OD/BD/TDS/QID/SOS/HS/AC/PC & extracts structured fields.
         │
         └─► Offline Fallback Path (modules/offline_parser.py):
               Triggered automatically if GEMINI_API_KEY is missing, network fails,
               timeout occurs, or quota returns 429/5xx.
               Parses raw_ocr_text via line segmentation, regex dosage patterns,
               and Indian medical abbreviation lookup.
   ▼
[Medicine Lookup & Verification (modules/medicine_lookup.py & verification.py)]
   │ 11. Fuzzy-match each medicine_name against SQLite `medicine_info` (threshold >= 75%)
   │ 12. Attach verified uses & general warnings (non-diagnostic reference only)
   │ 13. Combine OCR/AI confidence + missing-field checks -> confidence_score (0.0–1.0)
   │ 14. Set `needs_review = true` if confidence_score < 0.75 or medicine_name/dosage unclear
   ▼
[Scan Response -> Interactive Verification UI]
   │ 15. UI displays Before/After image toggle + raw OCR drawer
   │ 16. UI highlights cells: Emerald (>=0.80), Yellow (0.55–0.79), Red (<0.55)
   │ 17. User edits cells inline, adds/removes rows, searches verified medicine list
   ▼
[POST /api/prescriptions/save]
   │ 18. Validate disclaimer_accepted == true and non-empty medicines array
   │ 19. Insert into `prescriptions` + `extracted_medicines` inside SQLite transaction
   ▼
[History & Export (/history)]
     View saved prescriptions, inspect original vs. processed scans, print or export CSV/JSON
```

### Key Thresholds & Abbreviation Rules
- **Confidence Bands:**
  - `high` (`>= 0.80`): Emerald indicator (`#00E676`), `needs_review = false`
  - `medium` (`0.55 – 0.79`): Amber/Yellow warning highlight, `needs_review = true`
  - `low` (`< 0.55` or blank critical field): Red alert highlight, `needs_review = true`
- **Standard Abbreviation Expansion:**
  - `OD` → Once daily | `BD` / `BID` → Twice daily | `TDS` / `TID` → Three times daily | `QID` → Four times daily
  - `SOS` / `PRN` → As needed | `HS` → At bedtime | `AC` → Before meals | `PC` → After meals | `STAT` → Immediately

---

## 4. Database Schema (SQLite)

> Uses SQLite foreign keys (`PRAGMA foreign_keys = ON;`). Browser `session_id` (a client-generated UUID stored in `localStorage`) is recorded on `prescriptions` to isolate user history cleanly without requiring user accounts or passwords.

```sql
PRAGMA foreign_keys = ON;

-- 1. Stores each scanned & saved prescription session
CREATE TABLE IF NOT EXISTS prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    patient_label TEXT DEFAULT 'Self',
    original_image_path TEXT NOT NULL,
    processed_image_path TEXT NOT NULL,
    raw_ocr_text TEXT,
    extraction_engine TEXT NOT NULL CHECK (extraction_engine IN ('gemini', 'offline_tesseract')),
    avg_confidence REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'verified' CHECK (status IN ('draft', 'verified')),
    disclaimer_accepted INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_prescriptions_session_created
    ON prescriptions (session_id, created_at DESC);

-- 2. Reference table of 30–50 verified common Indian medicines (seeded from JSON)
CREATE TABLE IF NOT EXISTS medicine_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_or_common_name TEXT NOT NULL,
    generic_name TEXT NOT NULL,
    aliases TEXT NOT NULL DEFAULT '[]',       -- JSON array of brand names / common OCR variants
    category TEXT NOT NULL,                   -- e.g., 'Analgesic / Antipyretic', 'Antibiotic'
    common_uses TEXT NOT NULL,                -- Plain-language educational summary
    general_warnings TEXT NOT NULL,           -- General safety cautions (never diagnostic)
    common_strengths TEXT NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_medicine_info_name
    ON medicine_info (brand_or_common_name, generic_name);

-- 3. Structured & user-verified medicine rows belonging to a prescription
CREATE TABLE IF NOT EXISTS extracted_medicines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL,
    medicine_info_id INTEGER,                 -- Nullable FK if no catalog match found
    medicine_name TEXT NOT NULL,
    matched_generic_name TEXT,
    strength TEXT DEFAULT '',
    dosage TEXT DEFAULT '',
    frequency TEXT DEFAULT '',
    duration TEXT DEFAULT '',
    instructions TEXT DEFAULT '',
    confidence_score REAL NOT NULL DEFAULT 0.0,
    needs_review INTEGER NOT NULL DEFAULT 0,  -- 1 = flagged for review, 0 = confident/verified
    is_user_edited INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (prescription_id) REFERENCES prescriptions(id) ON DELETE CASCADE,
    FOREIGN KEY (medicine_info_id) REFERENCES medicine_info(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_extracted_medicines_rx
    ON extracted_medicines (prescription_id, sort_order);
```

---

## 5. REST API Contract

All API responses follow a consistent JSON envelope (`success: true|false`). Errors return standard HTTP codes (`400`, `404`, `413`, `500`) with `{ "success": false, "error": { "code": "...", "message": "..." } }`.

### Endpoint Summary
| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Checks Flask, SQLite connectivity, Tesseract availability, and Gemini key presence |
| `POST` | `/api/scan` | Uploads image, runs OpenCV + Hybrid OCR/AI + fuzzy lookup; returns structured draft (not yet saved to DB) |
| `POST` | `/api/prescriptions/save` | Saves user-verified prescription & medicine rows to SQLite |
| `GET` | `/api/prescriptions` | Lists saved prescriptions (filterable by `session_id` and search `q`) |
| `GET` | `/api/prescriptions/<id>` | Fetches one prescription with all medicines and linked `medicine_info` |
| `PUT` | `/api/prescriptions/<id>` | Updates an already saved prescription's label or medicine rows |
| `DELETE` | `/api/prescriptions/<id>` | Deletes prescription record (cascade deletes medicines) and removes stored images |
| `GET` | `/api/medicines/search?q=...` | Fuzzy-searches local `medicine_info` catalog for UI autocomplete & info drawer |

---

### Detailed Contract: `POST /api/scan`
- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `image` *(file, required)*: `.jpg`, `.jpeg`, `.png`, `.webp` (max 10 MB)
  - `session_id` *(string, optional)*: Client UUID (auto-generated if omitted)
- **Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "session_id": "7f3c9c1a-4b2e-4f10-9a8d-112233445566",
    "images": {
      "original_path": "static/uploads/raw/a1b2c3d4.jpg",
      "processed_path": "static/uploads/processed/a1b2c3d4_proc.png",
      "original_url": "/static/uploads/raw/a1b2c3d4.jpg",
      "processed_url": "/static/uploads/processed/a1b2c3d4_proc.png"
    },
    "preprocessing": {
      "original_dimensions": [1600, 1200],
      "processed_dimensions": [1600, 1200],
      "skew_angle_deg": -2.4,
      "steps_applied": ["grayscale", "denoise", "adaptive_threshold", "deskew"]
    },
    "extraction_engine": "gemini",
    "model_used": "gemini-3.8-flash",
    "fallback_triggered": false,
    "raw_ocr_text": "Rx\nTab Dolo 650 1-0-1 x 3 days\nCap Pan-D 1 OD AC x 5 days",
    "avg_confidence": 0.84,
    "medicines": [
      {
        "temp_id": 1,
        "medicine_name": "Dolo 650",
        "strength": "650 mg",
        "dosage": "1 tablet",
        "frequency": "Twice daily (1-0-1)",
        "duration": "3 days",
        "instructions": "After food",
        "confidence_score": 0.93,
        "confidence_level": "high",
        "needs_review": false,
        "review_reasons": [],
        "medicine_info": {
          "id": 1,
          "brand_or_common_name": "Dolo 650",
          "generic_name": "Paracetamol (Acetaminophen)",
          "match_score": 100,
          "category": "Analgesic / Antipyretic",
          "common_uses": "Commonly used to relieve mild-to-moderate pain and reduce fever.",
          "general_warnings": "Avoid exceeding recommended daily limits; check other cold/flu medicines for duplicate paracetamol."
        }
      },
      {
        "temp_id": 2,
        "medicine_name": "Pan-D",
        "strength": "40 mg + 30 mg",
        "dosage": "1 capsule",
        "frequency": "Once daily (OD)",
        "duration": "5 days",
        "instructions": "Before breakfast (AC)",
        "confidence_score": 0.68,
        "confidence_level": "medium",
        "needs_review": true,
        "review_reasons": ["Handwriting ambiguity on duration"],
        "medicine_info": {
          "id": 8,
          "brand_or_common_name": "Pan-D",
          "generic_name": "Pantoprazole + Domperidone",
          "match_score": 96,
          "category": "Gastrointestinal / Antacid",
          "common_uses": "Used for acid reflux, heartburn, and gastritis.",
          "general_warnings": "Typically taken on an empty stomach; consult a doctor before prolonged use."
        }
      }
    ],
    "disclaimer": "Digitized output is for informational reference only and may contain OCR/AI errors. Always verify against the original prescription and consult a qualified doctor or pharmacist."
  }
}
```

---

### Detailed Contract: `POST /api/prescriptions/save`
- **Content-Type:** `application/json`
- **Request Body:**
```json
{
  "session_id": "7f3c9c1a-4b2e-4f10-9a8d-112233445566",
  "patient_label": "Self - Fever Followup",
  "original_image_path": "static/uploads/raw/a1b2c3d4.jpg",
  "processed_image_path": "static/uploads/processed/a1b2c3d4_proc.png",
  "raw_ocr_text": "Rx\nTab Dolo 650 1-0-1 x 3 days\nCap Pan-D 1 OD AC x 5 days",
  "extraction_engine": "gemini",
  "disclaimer_accepted": true,
  "medicines": [
    {
      "medicine_info_id": 1,
      "medicine_name": "Dolo 650",
      "matched_generic_name": "Paracetamol (Acetaminophen)",
      "strength": "650 mg",
      "dosage": "1 tablet",
      "frequency": "Twice daily (1-0-1)",
      "duration": "3 days",
      "instructions": "After food",
      "confidence_score": 0.93,
      "needs_review": false,
      "is_user_edited": false
    },
    {
      "medicine_info_id": 8,
      "medicine_name": "Pan-D",
      "matched_generic_name": "Pantoprazole + Domperidone",
      "strength": "40 mg + 30 mg",
      "dosage": "1 capsule",
      "frequency": "Once daily (OD)",
      "duration": "5 days",
      "instructions": "Before breakfast (AC)",
      "confidence_score": 0.68,
      "needs_review": false,
      "is_user_edited": true
    }
  ]
}
```
- **Response (`201 Created`):**
```json
{
  "success": true,
  "data": {
    "prescription_id": 12,
    "status": "verified",
    "medicines_saved": 2,
    "avg_confidence": 0.81,
    "created_at": "2026-12-12T06:00:00Z"
  }
}
```

### Other Endpoints (Brief Payloads)
- **`GET /api/health`** → `{ "success": true, "data": { "status": "ok", "database": "connected", "tesseract_available": true, "gemini_configured": true, "medicine_catalog_count": 40 } }`
- **`GET /api/prescriptions?session_id=...&q=...`** → `{ "success": true, "data": { "items": [ { "id": 12, "patient_label": "...", "extraction_engine": "gemini", "avg_confidence": 0.81, "medicine_count": 2, "needs_review_count": 0, "created_at": "..." } ] } }`
- **`GET /api/prescriptions/<id>`** → `{ "success": true, "data": { "prescription": { ... }, "medicines": [ ... ] } }`
- **`PUT /api/prescriptions/<id>`** → Accepts updated `patient_label` and `medicines` array; returns updated prescription object (`200 OK`).
- **`DELETE /api/prescriptions/<id>`** → `{ "success": true, "data": { "deleted_id": 12 } }`
- **`GET /api/medicines/search?q=dolo`** → `{ "success": true, "data": { "results": [ { "id": 1, "brand_or_common_name": "Dolo 650", "generic_name": "Paracetamol (Acetaminophen)", "match_score": 95, "category": "...", "common_uses": "...", "general_warnings": "..." } ] } }`

---

## 6. 5-Step Build Order (48-Hour Execution Checklist)

### Step 1: Project Skeleton, Config & SQLite Database *(Backend Foundation)*
- [ ] Create folder structure, `requirements.txt`, `.env.example`, `.gitignore`, and `config.py`.
- [ ] Write `database/schema.sql` and `database/db.py` (connection manager + schema initializer).
- [ ] Curate `database/medicines_seed.json` (40 common Indian medicines with generics, aliases, uses, and general warnings) and `database/seed_medicines.py`.
- [ ] Verify DB initialization and seed count locally.

### Step 2: OpenCV Preprocessing & Tesseract Baseline OCR *(CV + Local OCR)*
- [ ] Implement `modules/preprocessing.py` (resize, grayscale, denoise, adaptive threshold, skew angle detection & rotation, return metadata + save processed PNG).
- [ ] Implement `modules/ocr_engine.py` (`pytesseract.image_to_string` + `image_to_data` for average word confidence).
- [ ] Test both modules on sample printed and handwritten prescription images.

### Step 3: Hybrid AI/NLP Parser, Offline Fallback & Medicine Lookup *(Intelligence Layer)*
- [ ] Implement `modules/ai_parser.py` using `google-genai` (`gemini-3.8-flash` with `gemini-3.5-flash-lite` fallback) enforcing strict JSON output and medical abbreviation expansion.
- [ ] Implement `modules/offline_parser.py` (regex + abbreviation mapper for `OD`/`BD`/`TDS`/`QID`/`SOS`/`HS`/`AC`/`PC` when offline or API fails).
- [ ] Implement `modules/medicine_lookup.py` (`rapidfuzz` fuzzy matcher against `medicine_info`) and `modules/verification.py` (confidence banding + `needs_review` flagging).

### Step 4: Flask Application & REST API Routes *(Backend Integration)*
- [ ] Implement `routes/api.py` covering `/api/health`, `/api/scan`, `/api/prescriptions/save`, `/api/prescriptions` (`GET`, `PUT`, `DELETE`), and `/api/medicines/search`.
- [ ] Wire `app.py` with blueprints, upload size limits, static file serving, and clean JSON error handlers.
- [ ] Smoke-test all endpoints end-to-end (including simulated Gemini offline fallback).

### Step 5: Frontend UI (HTML5 + Tailwind CDN + Vanilla JS) *(User Experience)*
- [ ] Build `templates/base.html` with Deep Navy (`#0A1931`) header, Cyan (`#00B4D8`) accents, Emerald (`#00E676`) status badges, and persistent medical disclaimer banner.
- [ ] Build `templates/index.html` + `static/js/camera.js`: drag-and-drop upload, live webcam capture, loading state, Before/After image comparison toggle, raw OCR collapsible drawer.
- [ ] Build interactive Verification Table in `static/js/app.js`: yellow/red low-confidence highlights, inline editing, add/remove row, medicine info side-panel/tooltip, disclaimer checkbox, and Save button.
- [ ] Build `templates/history.html`: saved scans table, detail view modal, delete action, and CSV/JSON/Print export.
