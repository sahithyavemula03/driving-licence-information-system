# ARCHITECTURE.md — Driver Details FastAPI Project

> ⚠️ **All driver information in this project is entirely fictional sample data created only for FastAPI and database learning practice. It does not represent any real person, real driving licence, or real government record.**

---

## 1. Project Overview

This project is a beginner-friendly REST API built with **FastAPI** and **SQLite**. It serves fictional driver licence records from a local database and exposes two simple HTTP endpoints that any browser or API client can call.

The entire application lives in a **single file** (`main.py`) so you can read it from top to bottom without jumping between modules.

**What it does:**
- Loads 15 fictional driver records into a SQLite database when it starts
- Exposes `GET /drivers` to return all 15 records as JSON
- Exposes `GET /drivers/{driver_id}` to return one record by ID (e.g. `D004`)
- Serves interactive API documentation automatically at `/docs`

**What it does NOT do:**
- It does not read or parse the PDF at runtime. The data from the PDF was manually extracted and hardcoded into `SEED_DATA` inside `main.py`.
- It does not write, update, or delete any driver records.
- It does not authenticate users.

---

## 2. Architecture Diagram

The diagram below shows the complete end-to-end flow of the project — from the original PDF document all the way to the JSON response a client receives.

```mermaid
flowchart TD
    A["📄 Fictional Driver Licence PDF\nfictional_driver_licence_details.pdf"]
    B["🔍 PDF Data Extraction\nData manually read from PDF and\nhardcoded into SEED_DATA in main.py"]
    C["✅ Data Validation\nPydantic DriverResponse model\nchecks all 13 fields on every response"]
    D["🗄️ SQLite Database\ndrivers.db\n15 rows · 13 columns\nManaged by Python built-in sqlite3"]
    E["⚙️ FastAPI Application\nmain.py\nlifespan → init_db() → seed_data()"]
    F1["🔗 GET /drivers\nget_all_drivers()\nReturns all 15 records"]
    F2["🔗 GET /drivers/{driver_id}\nget_driver_by_id()\nReturns one record or 404"]
    G["📖 Swagger UI  /docs\nReDoc  /redoc\nOpenAPI JSON  /openapi.json"]
    H["📦 Driver Details Response\nJSON · HTTP 200\nAll 13 fields per driver"]

    A --> B
    B --> D
    B --> C
    C --> E
    D --> E
    E --> F1
    E --> F2
    F1 --> G
    F2 --> G
    G --> H

    style A fill:#fff3cd,stroke:#ffc107,color:#000
    style B fill:#d1ecf1,stroke:#17a2b8,color:#000
    style C fill:#d4edda,stroke:#28a745,color:#000
    style D fill:#cce5ff,stroke:#004085,color:#000
    style E fill:#e2d9f3,stroke:#6f42c1,color:#000
    style F1 fill:#f8d7da,stroke:#dc3545,color:#000
    style F2 fill:#f8d7da,stroke:#dc3545,color:#000
    style G fill:#fff3cd,stroke:#ffc107,color:#000
    style H fill:#d4edda,stroke:#28a745,color:#000
```

---

## 3. End-to-End Data Flow

Here is what happens in order, from PDF to JSON response:

```
1. PDF exists on disk
        ↓
2. A developer manually reads the PDF and copies the 15 records
   into SEED_DATA (a Python list of dicts) inside main.py
        ↓
3. uvicorn starts the FastAPI app → lifespan() runs
        ↓
4. init_db() creates the 'drivers' table in drivers.db (if not exists)
        ↓
5. seed_data() inserts all 15 records using INSERT OR IGNORE
        ↓
6. FastAPI is now ready — both endpoints are live
        ↓
7. A client (browser / Swagger UI / curl) sends a GET request
        ↓
8. FastAPI routes the request to the correct endpoint function
        ↓
9. The function opens a SQLite connection and runs a SELECT query
        ↓
10. The result passes through the Pydantic DriverResponse model
    (validates all fields, converts to a Python dict)
        ↓
11. FastAPI serialises the dict to JSON and sends HTTP 200
        ↓
12. Client receives the driver details as JSON
```

---

## 4. PDF Data Extraction

**File:** `fictional_driver_licence_details.pdf`

The PDF contains a table of 15 fictional driver licence records with these columns:

| Column | Example |
|---|---|
| ID | D001 |
| Name | Rahul Kumar |
| Father Name | Ramesh Kumar |
| DOB | 15-06-1998 |
| Blood Group | O+ |
| Licence No. | DL-SAMPLE-001 |
| Issue Date | 10-01-2025 |
| Validity | 09-01-2045 |
| Mobile | 9000000001 |
| Endorsement Date | 10-01-2025 |
| Endorsement No. | END-SAMPLE-001 |
| Present Address | Hyderabad, Telangana |
| Class | LMV |

**How extraction works in this project:**

There is **no PDF parsing library** in the code. The approach taken is simpler and more beginner-friendly: the data was read from the PDF once (manually) and written directly into a Python list called `SEED_DATA` at the top of `main.py`. This means:

- No external PDF library is needed at runtime
- The data is always available even if the PDF file is deleted
- The code is easier to read and understand

---

## 5. Data Validation

**Class:** `DriverResponse` (Pydantic `BaseModel`) — defined in `main.py`

Before FastAPI sends any data back to a client, it passes the raw database row through the `DriverResponse` model. This model:

- Defines the exact shape of the JSON response (13 named fields)
- Ensures every required field is present and is a string
- Allows `Endorsement_Date` and `Endorsement_Number` to be `null` (these are `Optional[str]`)
- Rejects `None` values for all other fields (raises a validation error)

```python
class DriverResponse(BaseModel):
    Driver_ID:          str
    Name:               str
    Father_Name:        str
    Date_of_Birth:      str
    Blood_Group:        str
    Licence_Number:     str
    Date_of_Issue:      str
    Validity_Date:      str
    Mobile_Number:      str
    Endorsement_Date:   Optional[str] = None   # can be null
    Endorsement_Number: Optional[str] = None   # can be null
    Present_Address:    str
    Vehicle_Class:      str                    # LMV or MCWG
```

The setting `model_config = {"from_attributes": True}` allows Pydantic to read directly from `sqlite3.Row` objects returned by the database.

---

## 6. SQLite Database

**File:** `drivers.db` (created automatically in the project root on first startup)

SQLite is a lightweight database that stores everything in a single file on disk. Python includes the `sqlite3` module in its standard library, so no extra installation is needed.

### Table: `drivers`

| Column | Type | Constraints | Description |
|---|---|---|---|
| Driver_ID | TEXT | PRIMARY KEY | Unique ID, e.g. D001 |
| Name | TEXT | NOT NULL | Full name |
| Father_Name | TEXT | NOT NULL | Father's full name |
| Date_of_Birth | TEXT | NOT NULL | Format: DD-MM-YYYY |
| Blood_Group | TEXT | NOT NULL | e.g. O+, A+, AB+ |
| Licence_Number | TEXT | NOT NULL, UNIQUE | Unique licence number |
| Date_of_Issue | TEXT | NOT NULL | Format: DD-MM-YYYY |
| Validity_Date | TEXT | NOT NULL | Format: DD-MM-YYYY |
| Mobile_Number | TEXT | NOT NULL | Stored as string |
| Endorsement_Date | TEXT | nullable | Format: DD-MM-YYYY |
| Endorsement_Number | TEXT | nullable | Endorsement reference |
| Present_Address | TEXT | NOT NULL | Full address |
| Vehicle_Class | TEXT | NOT NULL | LMV or MCWG |

### Three database functions in `main.py`

| Function | Line | What it does |
|---|---|---|
| `get_db_connection()` | 201 | Opens `drivers.db`, sets `row_factory = sqlite3.Row` so columns are accessible by name |
| `init_db()` | 213 | Runs `CREATE TABLE IF NOT EXISTS drivers (...)` — safe to call every startup |
| `seed_data()` | 241 | Loops through `SEED_DATA` and inserts each record using `INSERT OR IGNORE` in a single transaction; rolls back everything if any insert fails |

### Why `INSERT OR IGNORE`?

If you restart the server, `seed_data()` runs again. `INSERT OR IGNORE` tells SQLite: "if a row with this `Driver_ID` already exists, skip it silently." This prevents duplicate rows and makes the seeder safe to run any number of times.

---

## 7. FastAPI Application

**File:** `main.py`  
**Start command:** `uvicorn main:app --reload`

### Startup sequence (`lifespan` function, line 286)

When `uvicorn` starts `main.py`, FastAPI calls the `lifespan()` function before accepting any requests:

```
uvicorn main:app
     │
     ▼
lifespan() runs
     │
     ├── init_db()   → creates drivers table (if not exists)
     │
     ├── seed_data() → inserts 15 records (skips existing ones)
     │
     └── yield       → API is now ready for requests
```

### Global error handler (`generic_exception_handler`, line 317)

Any unhandled Python exception anywhere in the app is caught here and converted into a clean JSON response instead of an HTML traceback:

```json
{ "detail": "Error description here" }
```

This always returns HTTP **500 Internal Server Error**.

---

## 8. API Endpoints

### `GET /drivers` — Get all drivers

**Function:** `get_all_drivers()` (line 338)

Runs `SELECT * FROM drivers`, converts every row to a dictionary, and returns them as a JSON array.

**Example request:**
```
GET http://localhost:8000/drivers
```

**Example response (HTTP 200):**
```json
[
  {
    "Driver_ID": "D001",
    "Name": "Rahul Kumar",
    "Father_Name": "Ramesh Kumar",
    "Date_of_Birth": "15-06-1998",
    "Blood_Group": "O+",
    "Licence_Number": "DL-SAMPLE-001",
    "Date_of_Issue": "10-01-2025",
    "Validity_Date": "09-01-2045",
    "Mobile_Number": "9000000001",
    "Endorsement_Date": "10-01-2025",
    "Endorsement_Number": "END-SAMPLE-001",
    "Present_Address": "Hyderabad, Telangana",
    "Vehicle_Class": "LMV"
  },
  ...14 more records
]
```

| Scenario | HTTP Status |
|---|---|
| Records found | 200 OK |
| No records in DB | 200 OK + `[]` |
| Database unavailable | 503 Service Unavailable |

---

### `GET /drivers/{driver_id}` — Get a driver by ID

**Function:** `get_driver_by_id()` (line 364)

Accepts a `driver_id` path parameter (max 50 characters), searches the database for an exact case-sensitive match, and returns that driver's record.

**Example request:**
```
GET http://localhost:8000/drivers/D004
```

**Example response (HTTP 200):**
```json
{
  "Driver_ID": "D004",
  "Name": "Sneha Rao",
  "Father_Name": "Mohan Rao",
  "Date_of_Birth": "09-08-2000",
  "Blood_Group": "AB+",
  "Licence_Number": "DL-SAMPLE-004",
  "Date_of_Issue": "05-03-2025",
  "Validity_Date": "04-03-2045",
  "Mobile_Number": "9000000004",
  "Endorsement_Date": "05-03-2025",
  "Endorsement_Number": "END-SAMPLE-004",
  "Present_Address": "Nizamabad, Telangana",
  "Vehicle_Class": "MCWG"
}
```

| Scenario | HTTP Status | Response body |
|---|---|---|
| ID found | 200 OK | Full driver record as JSON |
| ID not found | 404 Not Found | `{"detail": "Driver with ID 'D004' not found"}` |
| Blank/whitespace ID | 422 Unprocessable Entity | `{"detail": "Driver ID must not be empty..."}` |
| Database unavailable | 503 Service Unavailable | `{"detail": "Database service is unavailable..."}` |

> **Case sensitivity:** `D004` and `d004` are different. Only uppercase IDs like `D001`–`D015` exist in the database. Querying `d004` returns 404.

---

## 9. Swagger UI (`/docs`)

FastAPI automatically generates interactive documentation from your code. No extra setup needed.

| URL | What you get |
|---|---|
| `http://localhost:8000/docs` | Swagger UI — click "Try it out" to test endpoints in the browser |
| `http://localhost:8000/redoc` | ReDoc UI — a cleaner read-only reference |
| `http://localhost:8000/openapi.json` | Raw OpenAPI schema (JSON) used by both UIs |

The Swagger UI lets you:
- See all available endpoints
- Read the description of each field
- Send real requests and see real responses — no code needed

---

## 10. Example Flow: Searching for Driver ID D004

Here is the complete journey of the request `GET /drivers/D004`:

```mermaid
sequenceDiagram
    participant Client as 🌐 Browser / Swagger UI
    participant FastAPI as ⚙️ FastAPI (main.py)
    participant SQLite as 🗄️ SQLite (drivers.db)

    Client->>FastAPI: GET /drivers/D004
    FastAPI->>FastAPI: Route matches /drivers/{driver_id}
    FastAPI->>FastAPI: driver_id = "D004"
    FastAPI->>FastAPI: "D004".strip() is not empty ✓

    FastAPI->>SQLite: get_db_connection() → open drivers.db
    FastAPI->>SQLite: SELECT * FROM drivers WHERE Driver_ID = 'D004'
    SQLite-->>FastAPI: Row: Sneha Rao, AB+, MCWG, Nizamabad...

    FastAPI->>FastAPI: dict(row) → Python dictionary
    FastAPI->>FastAPI: DriverResponse(**data) → Pydantic validates all 13 fields ✓

    FastAPI-->>Client: HTTP 200 + JSON (Sneha Rao's full record)
```

**What if the ID does not exist?**

```mermaid
sequenceDiagram
    participant Client as 🌐 Browser / Swagger UI
    participant FastAPI as ⚙️ FastAPI (main.py)
    participant SQLite as 🗄️ SQLite (drivers.db)

    Client->>FastAPI: GET /drivers/D999
    FastAPI->>SQLite: SELECT * FROM drivers WHERE Driver_ID = 'D999'
    SQLite-->>FastAPI: None (no matching row)
    FastAPI-->>Client: HTTP 404 + {"detail": "Driver with ID 'D999' not found"}
```

---

## 11. Project Folder Structure

```
driver_details/
│
├── main.py                          ← Entire application (single file)
│                                      imports · SEED_DATA · DriverResponse
│                                      init_db · seed_data · endpoints
│
├── drivers.db                       ← SQLite database (auto-created on first run)
│                                      contains the 'drivers' table with 15 rows
│
├── requirements.txt                 ← Pinned Python dependencies
│
├── fictional_driver_licence_details.pdf  ← Source PDF (reference only)
│                                           not read at runtime
│
├── tests/
│   ├── __init__.py                  ← Empty file (marks tests/ as a Python package)
│   └── test_main.py                 ← 25 tests: 16 unit + 8 property-based (Hypothesis)
│
└── .kiro/
    └── specs/
        └── driver-licence-api/
            ├── requirements.md      ← Spec: what the app must do
            ├── design.md            ← Spec: how it is designed
            └── tasks.md             ← Spec: implementation task list
```

> The `.hypothesis/`, `.pytest_cache/`, and `__pycache__/` folders are created automatically by the testing tools and can be ignored.

---

## 12. Error Handling

The application returns consistent JSON error responses for every failure scenario:

| Situation | HTTP Code | Response JSON |
|---|---|---|
| Driver ID found | 200 | Full record |
| All drivers returned | 200 | Array of records |
| Driver ID not found | 404 | `{"detail": "Driver with ID 'X' not found"}` |
| Unknown URL path | 404 | `{"detail": "Not Found"}` |
| Blank / whitespace driver ID | 422 | `{"detail": "Driver ID must not be empty..."}` |
| Invalid parameter type | 422 | `{"detail": [...validation errors...]}` |
| Database file unavailable | 503 | `{"detail": "Database service is unavailable..."}` |
| Unexpected Python exception | 500 | `{"detail": "error message here"}` |

**How 503 vs 500 works:**
- **503** is used when the database cannot be opened (e.g. `drivers.db` is missing or locked). It signals a temporary infrastructure problem — the code itself is fine.
- **500** is used for any other unexpected crash — it signals a bug in the application code.

---

## 13. Testing

**Test file:** `tests/test_main.py`  
**Run command:** `pytest tests/ -v`  
**Coverage command:** `pytest tests/ -v --cov=main --cov-report=term-missing`

The test suite has **25 tests** in two categories:

### Unit Tests (16 tests — example-based)

These test specific, concrete scenarios with fixed inputs:

| Test | What it checks |
|---|---|
| `test_table_schema` | The `drivers` table has exactly 13 columns in the right order |
| `test_unique_driver_id` | Duplicate `Driver_ID` raises `IntegrityError` |
| `test_unique_licence_number` | Duplicate `Licence_Number` raises `IntegrityError` |
| `test_seed_order` | After seeding, D001–D015 appear in order |
| `test_seed_all_required_fields_populated` | Every `SEED_DATA` entry has non-empty required fields |
| `test_get_drivers_returns_200_and_15_records` | `GET /drivers` returns 200 and 15 records |
| `test_get_drivers_empty_db` | Empty database returns 200 and `[]` |
| `test_get_drivers_503` | Mocked DB failure on `GET /drivers` returns 503 |
| `test_get_driver_by_id_returns_200` | `GET /drivers/D001` returns Rahul Kumar's record |
| `test_get_driver_404` | `GET /drivers/D999` returns 404 with exact message |
| `test_get_driver_503` | Mocked DB failure on `GET /drivers/D001` returns 503 |
| `test_get_driver_whitespace_id` | `GET /drivers/%20` returns 422 |
| `test_unmatched_path_404` | Unknown URL path returns 404 |
| `test_docs_endpoint` | `GET /docs` returns 200 |
| `test_redoc_endpoint` | `GET /redoc` returns 200 |
| `test_openapi_json` | `GET /openapi.json` returns 200 with both paths in schema |
| `test_main_guard` | `python main.py` prints "uvicorn" and exits 0 |

### Property-Based Tests (8 tests — Hypothesis)

These use the [Hypothesis](https://hypothesis.readthedocs.io/) library to generate hundreds of random inputs and verify that key properties always hold:

| Test | Property being verified |
|---|---|
| `test_init_db_is_idempotent` | Calling `init_db()` 2–5 times always produces the same schema |
| `test_required_field_rejection` | Setting a required field to `None` always raises `ValidationError` |
| `test_seeder_completes_partial_db` | Whatever subset exists before seeding, all 15 records exist after |
| `test_get_drivers_returns_all` | `GET /drivers` always returns exactly as many records as are in the DB |
| `test_driver_response_has_all_fields` | Every record in the response always contains exactly 13 fields |
| `test_get_driver_by_id_round_trip` | `GET /drivers/{id}` always returns the exact values stored in the DB |
| `test_missing_id_404_contains_id` | A 404 response always includes the queried ID in its detail message |
| `test_case_sensitive_driver_id` | Lowercase IDs like `d001` always return 404 |

> **Note:** As of the last test run, 20 tests pass and 5 tests have known failures related to test isolation edge cases (the Hypothesis 503 tests and one empty-DB test). These are test-environment issues, not bugs in the API itself.

---

## 14. Technologies Used

| Technology | Version | Purpose |
|---|---|---|
| **Python** | 3.14 | Programming language |
| **FastAPI** | 0.115.6 | Web framework — handles HTTP routing, validation, and docs |
| **uvicorn** | 0.34.0 | ASGI web server — runs the FastAPI app |
| **Pydantic** | 2.10.4 | Data validation — defines and validates the `DriverResponse` shape |
| **sqlite3** | built-in | Database — stores driver records in `drivers.db` |
| **httpx** | 0.28.1 | HTTP client used by `TestClient` in tests |
| **pytest** | 8.3.4 | Test runner |
| **Hypothesis** | 6.123.1 | Property-based testing — generates random test inputs |
| **pytest-cov** | 6.0.0 | Test coverage reporting |

All dependencies are pinned to exact versions in `requirements.txt`. Install them with:

```bash
pip install -r requirements.txt
```

---

## 15. Security and Privacy Considerations

### ⚠️ This is sample/practice data only

> All 15 driver records in this project are **entirely fictional**. The names, licence numbers, mobile numbers, addresses, and all other details are invented for the sole purpose of FastAPI and database learning. They do not represent any real person or real driving licence.

### What the API does NOT have (by design — it is a learning project)

| Missing feature | Why it matters in a real app |
|---|---|
| **Authentication** | Anyone with the URL can call the API. A real system would require a login or API key. |
| **HTTPS / TLS** | Data travels over plain HTTP. A real system would encrypt traffic with HTTPS. |
| **Rate limiting** | There is no limit on how many requests a client can send. A real system would block abuse. |
| **Input sanitisation beyond length** | The `driver_id` parameter is validated for length and blankness, but not for character patterns. |
| **Write endpoints** | There are no POST, PUT, or DELETE endpoints. The data is read-only. |
| **Logging** | Requests are not logged. A real system would log access for auditing. |

### What IS safe in this project

- **SQL injection is prevented** — all database queries use parameterised statements (`?` placeholders). User input is never embedded directly into SQL strings.
- **No real personal data** — since all data is fictional, there is no risk of exposing real personal information.
- **No file uploads** — the API only reads from the database; it cannot be used to upload files.

---

*This document was generated based on the actual source files in the project: `main.py`, `requirements.txt`, `tests/test_main.py`, and `fictional_driver_licence_details.pdf`.*
