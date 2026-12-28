# DEVELOPMENT_GUIDE.md — Driver Details FastAPI Project

> ⚠️ **All driver information in this project is entirely fictional sample data. It was created only for FastAPI and database learning practice. It does not represent any real person, real driving licence, or any real government record.**

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Project Goal](#2-project-goal)
3. [Technologies Used](#3-technologies-used)
4. [Project Folder Structure](#4-project-folder-structure)
5. [How the Project Starts](#5-how-the-project-starts)
6. [Explanation of main.py Section by Section](#6-explanation-of-mainpy-section-by-section)
7. [How the Fictional Driver Data is Stored](#7-how-the-fictional-driver-data-is-stored)
8. [How SEED_DATA Works](#8-how-seed_data-works)
9. [How SQLite Database and drivers Table Work](#9-how-sqlite-database-and-drivers-table-work)
10. [How Pydantic DriverResponse Works](#10-how-pydantic-driverresponse-works)
11. [How FastAPI Works in This Project](#11-how-fastapi-works-in-this-project)
12. [Explanation of GET /drivers](#12-explanation-of-get-drivers)
13. [Explanation of GET /drivers/{driver_id}](#13-explanation-of-get-driversdriver_id)
14. [Complete D004 Request Flow](#14-complete-d004-request-flow)
15. [Swagger UI and How to Test the APIs](#15-swagger-ui-and-how-to-test-the-apis)
16. [Error Handling and HTTP Status Codes](#16-error-handling-and-http-status-codes)
17. [Testing and pytest](#17-testing-and-pytest)
18. [Important Limitations of the Current Project](#18-important-limitations-of-the-current-project)
19. [Security and Privacy Considerations](#19-security-and-privacy-considerations)
20. [Common Beginner Mistakes](#20-common-beginner-mistakes)
21. [How to Run the Project from Start to Finish](#21-how-to-run-the-project-from-start-to-finish)
22. [Interview Questions and Simple Answers](#22-interview-questions-and-simple-answers)

---

## 1. Project Overview

This is a **REST API** — a web service that lets you request data over the internet using a URL.

This specific API serves fictional driver licence records. You can ask it "give me all drivers" or "give me the details for driver D004" and it will reply with the answer in **JSON format** (a structured text format that machines and humans can both read easily).

The entire project runs from a **single Python file** called `main.py`. There is no frontend (no HTML, no buttons). The API is consumed by sending HTTP GET requests — either from a browser, from the built-in Swagger UI, or from tools like Postman or curl.

---

## 2. Project Goal

The goal is to learn how to:

- Build a REST API using **FastAPI** (a modern Python web framework)
- Store and retrieve data using **SQLite** (a lightweight file-based database)
- Validate and shape API responses using **Pydantic** models
- Write automated tests using **pytest** and **Hypothesis**
- Understand the full lifecycle of an HTTP request — from browser to database and back

This project is intentionally simple so you can focus on understanding each concept clearly.

---

## 3. Technologies Used

| Technology | Version | What it does in this project |
|---|---|---|
| **Python** | 3.14 | The programming language the project is written in |
| **FastAPI** | 0.115.6 | The web framework — handles URL routing, input validation, and auto-generates docs |
| **uvicorn** | 0.34.0 | The web server — runs the FastAPI app and listens for HTTP requests |
| **Pydantic** | 2.10.4 | Validates and shapes the data before it is sent as JSON |
| **sqlite3** | built-in | Python's built-in database library — no installation needed |
| **httpx** | 0.28.1 | HTTP client used by `TestClient` during tests |
| **pytest** | 8.3.4 | The test runner — finds and runs all test functions |
| **Hypothesis** | 6.123.1 | Property-based testing — generates random inputs to find edge cases |
| **pytest-cov** | 6.0.0 | Measures how much of `main.py` is covered by tests |

**Why FastAPI and not Flask or Django?**

FastAPI is modern, fast, and beginner-friendly. It automatically generates interactive API documentation (Swagger UI) from your code, which makes testing very easy without writing any extra code.

---

## 4. Project Folder Structure

```
driver_details/
│
├── main.py                               ← The entire application (one file)
├── drivers.db                            ← SQLite database (auto-created on first run)
├── requirements.txt                      ← List of Python packages needed
├── fictional_driver_licence_details.pdf  ← The original source PDF (reference only)
├── ARCHITECTURE.md                       ← Architecture diagram and technical overview
├── DEVELOPMENT_GUIDE.md                  ← This file
│
├── tests/
│   ├── __init__.py                       ← Empty file that marks tests/ as a package
│   └── test_main.py                      ← All tests (25 total)
│
└── .kiro/
    └── specs/
        └── driver-licence-api/
            ├── requirements.md           ← What the app must do (spec)
            ├── design.md                 ← How it is designed (spec)
            └── tasks.md                  ← Implementation task list (spec)
```

**Key point:** The PDF file is **not read at runtime**. It is only there as a reference. The driver data was manually copied from the PDF into `SEED_DATA` inside `main.py`. More on this in section 8.

---

## 5. How the Project Starts

When you run `uvicorn main:app --reload`, here is exactly what happens in order:

```
Step 1 — uvicorn starts
         └── imports main.py
         └── finds the FastAPI instance: app = FastAPI(...)

Step 2 — FastAPI calls lifespan() (the startup function)
         └── init_db()    → creates the drivers table in drivers.db if it does not exist
         └── seed_data()  → inserts 15 fictional driver records (skips existing ones)

Step 3 — yield (the API is now live)
         └── FastAPI listens for HTTP requests on http://localhost:8000

Step 4 — Every incoming request is routed to the correct function
         └── GET /drivers          → get_all_drivers()
         └── GET /drivers/{id}     → get_driver_by_id()

Step 5 — When you stop the server (Ctrl+C)
         └── lifespan() finishes (nothing to clean up in this project)
```

**What is `--reload`?**

It means uvicorn watches your files and automatically restarts when you save a change. Useful during development. Do not use it in production.

---

## 6. Explanation of main.py Section by Section

`main.py` is divided into 8 clearly labelled sections. Here is what each one does:

### Section 1 — Module Docstring (top of file)
A multi-line comment that explains what the file is, how to start the server, and how to run it directly. Not executable code — just documentation for the human reader.

### Section 2 — Imports (line 22)
Brings in all the libraries the app needs:
- `sqlite3` — Python's built-in database library
- `sys` — used in the `__main__` guard to call `sys.exit(0)`
- `asynccontextmanager` — used to write the `lifespan` startup function
- `List`, `Optional` — type hints for the response model
- `FastAPI`, `HTTPException`, `Path` — the core FastAPI tools
- `JSONResponse` — used in the global error handler to return clean JSON
- `BaseModel` — the Pydantic base class that `DriverResponse` inherits from

### Section 3 — Constants (line 34)
```python
DATABASE_FILE = "drivers.db"
```
A single variable that holds the filename of the SQLite database. Using a constant means you only need to change it in one place if you ever rename the file.

### Section 4 — SEED_DATA (line 42)
A Python list of 15 dictionaries. Each dictionary is one driver's complete record with all 13 fields. This data was manually copied from the PDF. (See section 8 for full details.)

### Section 5 — DriverResponse Pydantic Model (line ~160)
Defines the shape of the JSON that the API returns. FastAPI uses this to validate the data before sending it. (See section 10 for full details.)

### Section 6 — Database Functions (line ~195)
Three functions: `get_db_connection()`, `init_db()`, `seed_data()`. All database operations go through these. (See section 9 for full details.)

### Section 7 — Lifespan, App, and Error Handler (line ~285)
- `lifespan()` — runs `init_db()` and `seed_data()` on startup
- `app = FastAPI(...)` — creates the application instance
- `generic_exception_handler` — catches any unexpected crash and returns JSON instead of HTML

### Section 8 — Endpoints (line ~330)
The two URL routes:
- `GET /drivers` → `get_all_drivers()`
- `GET /drivers/{driver_id}` → `get_driver_by_id()`

### Section 9 — `__main__` Guard (last ~15 lines)
```python
if __name__ == "__main__":
    print("Run with: uvicorn main:app --reload")
    sys.exit(0)
```
When you accidentally run `python main.py` instead of `uvicorn main:app`, this block prints the correct command and exits cleanly instead of crashing.

---

## 7. How the Fictional Driver Data is Stored

> ⚠️ **Important:** The project does NOT automatically read the PDF file at runtime. There is no PDF parsing library in the code. The data was manually read from the PDF once and written directly into `SEED_DATA` in `main.py`.

The journey of the data is:

```
PDF file (fictional_driver_licence_details.pdf)
    │
    │  ← A developer manually reads this table
    │
SEED_DATA (a Python list in main.py)
    │
    │  ← seed_data() function inserts these on startup
    │
drivers table (in drivers.db)
    │
    │  ← SQL SELECT queries fetch rows
    │
JSON response (sent to the API client)
```

**Why not read the PDF automatically?**

For a beginner learning project, the simplest approach was chosen. PDF parsing requires an extra library (like `pdfplumber` or `PyMuPDF`) and adds complexity. Since the data never changes, hardcoding it is perfectly fine for this learning project.

---

## 8. How SEED_DATA Works

**What is SEED_DATA?**

`SEED_DATA` is a Python `list` of 15 `dict` objects. Each dictionary represents one driver. The dictionary keys are exactly the same as the column names in the `drivers` table in the database.

**Example — Driver D004:**

```python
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
    "Vehicle_Class": "MCWG",
}
```

**Why is Mobile_Number stored as a string `"9000000004"` and not a number `9000000004`?**

If you store a phone number as an integer, Python might remove leading zeros (e.g. `0912345678` becomes `912345678`). Storing it as a string preserves it exactly as written.

**How does SEED_DATA get into the database?**

The `seed_data()` function loops through `SEED_DATA` and runs this SQL for each record:

```sql
INSERT OR IGNORE INTO drivers
    (Driver_ID, Name, Father_Name, ...)
VALUES
    (:Driver_ID, :Name, :Father_Name, ...)
```

The `:Driver_ID` syntax is called a **named placeholder**. Python substitutes the actual value from the dictionary safely, without any risk of SQL injection.

**What does `INSERT OR IGNORE` mean?**

If a row with the same `Driver_ID` already exists, SQLite silently skips that insert. This makes the seeder safe to run every time the app starts — it never creates duplicates.

**What is a transaction?**

All 15 inserts happen inside one transaction (one group). Either all 15 succeed together, or none of them are saved. If something goes wrong halfway, `conn.rollback()` is called to undo everything, so you never end up with a half-loaded database.

---

## 9. How SQLite Database and drivers Table Work

**What is SQLite?**

SQLite is a database that stores everything in a single file (`drivers.db`) on your computer. It does not need a separate server to run. Python includes the `sqlite3` module in its standard library — no installation needed.

**What is a table?**

A table is like a spreadsheet. Each row is one record (one driver). Each column is one field (e.g. Name, Blood_Group).

**The `drivers` table — all 13 columns:**

| Column | Constraint | Description |
|---|---|---|
| `Driver_ID` | PRIMARY KEY | Unique identifier, e.g. `D004`. No two rows can have the same value. |
| `Name` | NOT NULL | Cannot be empty. |
| `Father_Name` | NOT NULL | Cannot be empty. |
| `Date_of_Birth` | NOT NULL | Format: DD-MM-YYYY |
| `Blood_Group` | NOT NULL | e.g. O+, A+, AB+ |
| `Licence_Number` | NOT NULL, UNIQUE | Cannot be empty, and no two rows can share it. |
| `Date_of_Issue` | NOT NULL | Format: DD-MM-YYYY |
| `Validity_Date` | NOT NULL | Format: DD-MM-YYYY |
| `Mobile_Number` | NOT NULL | Stored as TEXT to preserve leading zeros. |
| `Endorsement_Date` | (nullable) | Can be empty/null — not all drivers have one. |
| `Endorsement_Number` | (nullable) | Can be empty/null — not all drivers have one. |
| `Present_Address` | NOT NULL | Cannot be empty. |
| `Vehicle_Class` | NOT NULL | Either `LMV` (car/light vehicle) or `MCWG` (motorcycle) |

**What is PRIMARY KEY?**

It is a column that uniquely identifies each row. You cannot insert two rows with the same `Driver_ID`. SQLite enforces this automatically.

**What is NOT NULL?**

It means the column must always have a value. You cannot insert a row with that column left blank.

**What is UNIQUE?**

It means no two rows can have the same value in that column. `Licence_Number` has this constraint, so two drivers cannot share a licence number.

**The three database functions in main.py:**

```python
# 1. Opens and returns a database connection
def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_FILE)       # open drivers.db
    conn.row_factory = sqlite3.Row              # rows behave like dicts
    return conn

# 2. Creates the table on first run (safe to call every time)
def init_db() -> None:
    conn = get_db_connection()
    conn.execute("CREATE TABLE IF NOT EXISTS drivers (...)")
    conn.commit()
    conn.close()

# 3. Inserts the 15 records (skips existing ones)
def seed_data() -> None:
    conn = get_db_connection()
    try:
        for record in SEED_DATA:
            conn.execute("INSERT OR IGNORE INTO drivers ... VALUES ...", record)
        conn.commit()
    except Exception:
        conn.rollback()     # undo everything if anything fails
        raise
    finally:
        conn.close()        # always close the connection
```

**Why `conn.row_factory = sqlite3.Row`?**

Without this, database rows come back as tuples and you access fields by position: `row[0]`, `row[1]`. With `sqlite3.Row`, you can access fields by name: `row["Name"]`, `row["Driver_ID"]`. This makes the code much easier to read.

---

## 10. How Pydantic DriverResponse Works

**What is Pydantic?**

Pydantic is a Python library that validates data using type annotations. You define a class with field names and types, and Pydantic checks that every value matches the expected type before it is used.

**What is DriverResponse?**

`DriverResponse` is a Pydantic model (a class that inherits from `BaseModel`). It defines the exact shape of the JSON object that the API returns for one driver.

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
    Endorsement_Date:   Optional[str] = None    # can be null in JSON
    Endorsement_Number: Optional[str] = None    # can be null in JSON
    Present_Address:    str
    Vehicle_Class:      str

    model_config = {"from_attributes": True}
```

**Why `Optional[str] = None`?**

`Optional[str]` means the field can be either a string or `None`. The `= None` sets the default value to `None` if the field is missing. These two fields are optional because in a real driving licence system, not all drivers have endorsements.

**What does `model_config = {"from_attributes": True}` do?**

By default, Pydantic expects you to pass a plain dictionary. When you pass a `sqlite3.Row` object (which behaves like a dictionary but is not one), this setting tells Pydantic: "it is okay to read attributes from this object the same way you would from a dict."

**How does FastAPI use DriverResponse?**

When you write `response_model=DriverResponse` or `response_model=List[DriverResponse]` on an endpoint, FastAPI automatically:
1. Takes the dict your function returns
2. Passes it through `DriverResponse` to validate it
3. Converts it to JSON
4. Sends it back with the correct HTTP status code

If validation fails (e.g. a required field is `None`), FastAPI returns a 422 error automatically.

---

## 11. How FastAPI Works in This Project

**What is FastAPI?**

FastAPI is a Python web framework. A web framework handles the boring plumbing of a web server — parsing URLs, reading request data, sending responses — so you can focus on your business logic.

**The app object:**

```python
app = FastAPI(
    title="Driver Licence API",
    description="A beginner-friendly REST API...",
    version="1.0.0",
    lifespan=lifespan,
)
```

This is the central object of the entire application. Every endpoint, every middleware, and every error handler is registered on `app`.

**What is `lifespan`?**

`lifespan` is a special function decorated with `@asynccontextmanager`. FastAPI calls it when the server starts up. Code before `yield` runs at startup; code after `yield` would run at shutdown (there is nothing to do at shutdown in this project).

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()    # Step 1: create table
    seed_data()  # Step 2: insert records
    yield        # Step 3: server is now live
```

**What is the global exception handler?**

```python
@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) or "An unexpected internal error occurred."},
    )
```

If any Python code anywhere in the app raises an unexpected exception, this function catches it and returns a clean JSON response with HTTP status code 500. Without this, FastAPI would return an ugly HTML traceback.

**What is `@app.get(...)`?**

`@app.get("/drivers")` is a **decorator**. It tells FastAPI: "when someone sends a GET request to the URL `/drivers`, call the function below this decorator." The decorator also sets metadata like `summary`, `description`, and `response_model`.

---

## 12. Explanation of GET /drivers

**What it does:** Returns all 15 driver records as a JSON array.

**URL:** `http://localhost:8000/drivers`

**Function in main.py:** `get_all_drivers()` (line 338)

**The code:**

```python
@app.get(
    "/drivers",
    response_model=List[DriverResponse],
    summary="Get all drivers",
)
def get_all_drivers():
    try:
        conn = get_db_connection()
        rows = conn.execute("SELECT * FROM drivers").fetchall()
        conn.close()
        return [dict(row) for row in rows]
    except sqlite3.OperationalError as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable. ({exc})")
```

**Step by step:**

1. `get_db_connection()` opens `drivers.db`
2. `SELECT * FROM drivers` fetches all 15 rows
3. `.fetchall()` returns them as a list of `sqlite3.Row` objects
4. `conn.close()` closes the connection immediately (no need to keep it open)
5. `[dict(row) for row in rows]` converts each row to a plain Python dictionary
6. FastAPI passes each dict through `DriverResponse` for validation
7. FastAPI serialises the list to JSON and sends HTTP 200

**What is `List[DriverResponse]`?**

It means the response is a JSON array (`[...]`) where each item matches the `DriverResponse` model.

**What happens if the database file is missing?**

`sqlite3.OperationalError` is raised. The `except` block catches it and raises `HTTPException(status_code=503)`. The client receives `{"detail": "Database unavailable..."}` with HTTP 503.

**Example response:**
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
  { "Driver_ID": "D002", ... },
  ...
]
```

---

## 13. Explanation of GET /drivers/{driver_id}

**What it does:** Returns one specific driver's record by their Driver ID.

**URL:** `http://localhost:8000/drivers/D004`

**Function in main.py:** `get_driver_by_id()` (line 364)

**The code:**

```python
@app.get(
    "/drivers/{driver_id}",
    response_model=DriverResponse,
)
def get_driver_by_id(
    driver_id: str = Path(..., max_length=50)
):
    if not driver_id.strip():
        raise HTTPException(status_code=422, detail="Driver ID must not be empty...")

    try:
        conn = get_db_connection()
        row = conn.execute(
            "SELECT * FROM drivers WHERE Driver_ID = ?", (driver_id,)
        ).fetchone()
        conn.close()
    except sqlite3.OperationalError as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable. ({exc})")

    if row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Driver with ID '{driver_id}' not found",
        )

    return dict(row)
```

**Step by step:**

1. FastAPI extracts `driver_id` from the URL path (e.g. `"D004"` from `/drivers/D004`)
2. `Path(..., max_length=50)` validates that the ID is at most 50 characters
3. `.strip()` check — if the ID is blank or spaces only, return 422
4. `get_db_connection()` opens `drivers.db`
5. `SELECT * FROM drivers WHERE Driver_ID = ?` searches for the exact ID
6. The `?` is a parameterised placeholder — SQLite replaces it safely with the actual value
7. `.fetchone()` returns one row or `None`
8. `conn.close()` closes the connection
9. If `row is None` — return 404 with the exact message `"Driver with ID 'D004' not found"`
10. Otherwise `dict(row)` — convert the row to a dict and return it

**What is `Path(..., max_length=50)`?**

`Path` is a FastAPI tool for validating path parameters. The `...` means the parameter is required. `max_length=50` means FastAPI automatically rejects any ID longer than 50 characters with a 422 error before your function even runs.

**Case sensitivity:**

`D004` and `d004` are different. SQLite's default text comparison is case-sensitive for the `=` operator. So `WHERE Driver_ID = 'd004'` will find nothing even though `D004` exists in the table.

**What is SQL injection and why is it prevented here?**

SQL injection is an attack where a hacker puts SQL code into your input to manipulate the database. For example, if you built your query like this:

```python
# DANGEROUS — never do this
query = "SELECT * FROM drivers WHERE Driver_ID = '" + driver_id + "'"
```

A hacker could pass `driver_id = "' OR '1'='1"` and get all rows.

The safe way (used in this project) is parameterised queries:

```python
# SAFE — what this project uses
conn.execute("SELECT * FROM drivers WHERE Driver_ID = ?", (driver_id,))
```

SQLite treats the value as pure data and never interprets it as SQL code.

---

## 14. Complete D004 Request Flow

Here is everything that happens when you open `http://localhost:8000/drivers/D004` in your browser:

```
1. Browser sends:
   GET /drivers/D004 HTTP/1.1
   Host: localhost:8000

2. uvicorn receives the request and passes it to FastAPI

3. FastAPI matches the URL pattern /drivers/{driver_id}
   → driver_id = "D004"

4. Path validation:
   → max_length=50: "D004" is 4 chars ✓
   → "D004".strip() = "D004" which is not empty ✓

5. get_db_connection() runs:
   → opens drivers.db
   → sets row_factory = sqlite3.Row

6. SQL query runs:
   SELECT * FROM drivers WHERE Driver_ID = ?
   with value ("D004",)
   → SQLite finds the row for Sneha Rao

7. .fetchone() returns one sqlite3.Row object

8. conn.close() — connection closed immediately

9. dict(row) converts the row to a Python dictionary:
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

10. FastAPI passes the dict through DriverResponse (Pydantic validation)
    → All 13 fields present ✓
    → All required fields are non-None ✓

11. FastAPI serialises the dict to JSON

12. Browser receives:
    HTTP/1.1 200 OK
    Content-Type: application/json
    {"Driver_ID": "D004", "Name": "Sneha Rao", ...}
```

**What happens if you type `D999` (which does not exist)?**

```
Step 6 → SQL finds no matching row
Step 7 → .fetchone() returns None
Step 9 → code checks: if row is None → raise HTTPException(404)
Step 12 → Browser receives:
          HTTP/1.1 404 Not Found
          {"detail": "Driver with ID 'D999' not found"}
```

**What happens if you type `d004` (lowercase)?**

```
Step 6 → SQL: WHERE Driver_ID = 'd004' — SQLite finds nothing (case-sensitive)
Step 7 → .fetchone() returns None
→ 404 Not Found
```

---

## 15. Swagger UI and How to Test the APIs

**What is Swagger UI?**

Swagger UI is an automatically generated interactive web page that FastAPI creates from your code. It shows all your endpoints, lets you fill in parameters, send real requests, and see the responses — all from your browser, with no extra tools needed.

**How to open it:**

Start the server first:
```bash
uvicorn main:app --reload
```

Then open in your browser:
```
http://localhost:8000/docs
```

**How to test GET /drivers:**

1. Click on `GET /drivers`
2. Click the **"Try it out"** button
3. Click the blue **"Execute"** button
4. Scroll down — you will see the full JSON response with all 15 drivers and HTTP 200

**How to test GET /drivers/{driver_id}:**

1. Click on `GET /drivers/{driver_id}`
2. Click **"Try it out"**
3. In the `driver_id` field, type: `D004`
4. Click **"Execute"**
5. You will see Sneha Rao's full record with HTTP 200

**What happens if you type a wrong ID?**

Try `D999` in the same field. You will see:
```json
{ "detail": "Driver with ID 'D999' not found" }
```
with HTTP 404.

**Other documentation URLs:**

| URL | What you get |
|---|---|
| `http://localhost:8000/docs` | Swagger UI (interactive) |
| `http://localhost:8000/redoc` | ReDoc UI (read-only, cleaner layout) |
| `http://localhost:8000/openapi.json` | Raw OpenAPI schema (JSON) |

---

## 16. Error Handling and HTTP Status Codes

**What is an HTTP status code?**

Every HTTP response comes with a three-digit number that tells the client whether the request succeeded or failed.

| Code | Meaning | When it happens in this project |
|---|---|---|
| **200** | OK — success | Driver found, or all drivers returned |
| **404** | Not Found | Driver ID does not exist, or URL path is wrong |
| **422** | Unprocessable Entity | Blank/whitespace driver ID, or invalid parameter |
| **500** | Internal Server Error | Unexpected Python exception (bug in the code) |
| **503** | Service Unavailable | `drivers.db` file is missing or locked |

**How errors are handled in main.py:**

```python
# 404 — driver not found
if row is None:
    raise HTTPException(
        status_code=404,
        detail=f"Driver with ID '{driver_id}' not found",
    )

# 422 — blank ID
if not driver_id.strip():
    raise HTTPException(
        status_code=422,
        detail="Driver ID must not be empty or contain only whitespace.",
    )

# 503 — database unavailable
except sqlite3.OperationalError as exc:
    raise HTTPException(
        status_code=503,
        detail=f"Database service is unavailable. ({exc})",
    )

# 500 — any other unexpected crash
@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) or "An unexpected internal error occurred."},
    )
```

**Why 503 and not 500 for database failures?**

- **503** means: "The server is fine, but a dependency (the database) is temporarily unavailable."
- **500** means: "The server code itself has a bug."

Separating these helps you debug faster — a 503 tells you to check the database file, not the code.

**What does `raise HTTPException(...)` do?**

It stops the current function immediately and tells FastAPI to return an error response. The `detail` field becomes the message in the JSON body: `{"detail": "..."}`.

---

## 17. Testing and pytest

**What is pytest?**

pytest is a tool that finds and runs all your test functions automatically. A test function checks that a specific part of your code works correctly. If the function raises no errors, the test passes. If it raises an `AssertionError`, the test fails.

**How to run the tests:**

```bash
# Run all tests with verbose output
pytest tests/ -v

# Run with test coverage report
pytest tests/ -v --cov=main --cov-report=term-missing
```

**Where are the tests?**

`tests/test_main.py` — 25 tests total.

**Two types of tests:**

### Unit Tests (16 tests — example-based)

These use fixed, known inputs to test specific scenarios:

| Test name | What it checks |
|---|---|
| `test_table_schema` | The `drivers` table has exactly 13 columns in the right order |
| `test_unique_driver_id` | Inserting the same `Driver_ID` twice raises `IntegrityError` |
| `test_unique_licence_number` | Inserting the same `Licence_Number` twice raises `IntegrityError` |
| `test_seed_order` | After seeding, D001–D015 appear in insertion order |
| `test_seed_all_required_fields_populated` | Every record in `SEED_DATA` has all required fields filled |
| `test_get_drivers_returns_200_and_15_records` | `GET /drivers` returns 200 and exactly 15 records |
| `test_get_drivers_empty_db` | Empty database returns 200 and `[]` |
| `test_get_drivers_503` | Mocked database failure returns 503 |
| `test_get_driver_by_id_returns_200` | `GET /drivers/D001` returns 200 with Rahul Kumar's data |
| `test_get_driver_404` | `GET /drivers/D999` returns 404 with the exact message |
| `test_get_driver_503` | Mocked database failure on single driver returns 503 |
| `test_get_driver_whitespace_id` | `GET /drivers/%20` (space) returns 422 |
| `test_unmatched_path_404` | Unknown URL returns 404 |
| `test_docs_endpoint` | `GET /docs` returns 200 |
| `test_redoc_endpoint` | `GET /redoc` returns 200 |
| `test_openapi_json` | `GET /openapi.json` returns 200 with both paths |
| `test_main_guard` | `python main.py` prints "uvicorn" and exits 0 |

### Property-Based Tests (8 tests — Hypothesis)

These use the **Hypothesis** library to generate many random inputs automatically and verify that key behaviours always hold, no matter the input:

| Test name | Property being verified |
|---|---|
| `test_init_db_is_idempotent` | Calling `init_db()` 2–5 times always gives the same schema |
| `test_required_field_rejection` | Setting a required field to `None` always raises `ValidationError` |
| `test_seeder_completes_partial_db` | Whatever records exist before seeding, all 15 exist after |
| `test_get_drivers_returns_all` | `GET /drivers` always returns exactly as many records as are in the DB |
| `test_driver_response_has_all_fields` | Every response record always has exactly 13 fields |
| `test_get_driver_by_id_round_trip` | Fetching any seeded driver always returns the exact stored values |
| `test_missing_id_404_contains_id` | A 404 response always includes the queried ID in the message |
| `test_case_sensitive_driver_id` | Lowercase IDs like `d001` always return 404 |

**What is a pytest fixture?**

A fixture is a setup function that provides something a test needs. In `test_main.py`:

- `tmp_db` — creates a fresh, isolated `drivers_test.db` for each test, patches `DATABASE_FILE`, runs `init_db()`, and cleans up automatically after the test
- `seeded_client` — uses `tmp_db`, then seeds the 15 records, and returns a `TestClient` (a fake browser for testing)

**Why use a temporary database in tests?**

So tests do not affect each other or the real `drivers.db`. Each test starts with a clean slate.

---

## 18. Important Limitations of the Current Project

This is a learning project. It is intentionally simple and does not have features that a real production system would need:

| Limitation | Explanation |
|---|---|
| **No PDF parsing at runtime** | The PDF data was manually hardcoded into `SEED_DATA`. The PDF is not read when the app starts. |
| **Read-only API** | There are no POST, PUT, or DELETE endpoints. You cannot add, update, or delete drivers through the API. |
| **No authentication** | Anyone who can reach the URL can call the API. There is no login, no API key, no token. |
| **No pagination** | `GET /drivers` returns all 15 records at once. With thousands of records, this would be slow. |
| **No filtering or search** | You can only look up by exact `Driver_ID`. You cannot search by name or city. |
| **No HTTPS** | Traffic is plain HTTP. A real system would use HTTPS to encrypt data in transit. |
| **No rate limiting** | A single client can send unlimited requests per second. |
| **No logging** | Requests and errors are not logged to a file. |
| **Dates stored as text** | All dates are strings like `"15-06-1998"`. They are not stored as proper date types, so you cannot sort or filter by date. |
| **No input length validation beyond max_length** | `driver_id` is checked for max length (50) and blankness, but no character pattern validation. |

---

## 19. Security and Privacy Considerations

### ⚠️ All data is fictional

> Every name, phone number, address, licence number, and date in this project is **made up**. The data was created specifically for this FastAPI learning exercise. It does not represent any real person. There is no real personal data in this project.

### What is safe in this project

**SQL injection is prevented.**
All database queries use parameterised statements:
```python
conn.execute("SELECT * FROM drivers WHERE Driver_ID = ?", (driver_id,))
```
User input is never joined directly into a SQL string. SQLite treats the value as data, not as code.

**No file uploads.** The API only reads data. It cannot be used to upload or execute files.

**No write operations.** There are no POST, PUT, or DELETE endpoints. The database can only be read through the API.

### What is NOT safe for production

| Missing protection | Why it matters |
|---|---|
| No authentication | Anyone with the URL can read all driver data |
| No HTTPS | Data travels as plain text over the network |
| No rate limiting | Can be abused with automated requests |
| `drivers.db` file is local | In production, a database should be on a secured server, not in the project folder |

---

## 20. Common Beginner Mistakes

### Mistake 1 — Running `python main.py` instead of `uvicorn main:app --reload`

```bash
# WRONG — this prints usage instructions and exits
python main.py

# CORRECT — this starts the web server
uvicorn main:app --reload
```

The `__main__` guard in `main.py` catches this and prints the correct command.

### Mistake 2 — Searching with a lowercase Driver ID

```
# WRONG — returns 404
http://localhost:8000/drivers/d004

# CORRECT — returns Sneha Rao's record
http://localhost:8000/drivers/D004
```

The match is case-sensitive. Only uppercase IDs like `D001`–`D015` exist.

### Mistake 3 — Forgetting to install dependencies

```bash
# If you get "ModuleNotFoundError: No module named 'fastapi'"
# run this first:
pip install -r requirements.txt
```

### Mistake 4 — Deleting drivers.db and wondering why data is gone

`drivers.db` is recreated automatically on the next startup. `init_db()` re-creates the table and `seed_data()` re-inserts all 15 records. You will never permanently lose data from this project because it is all in `SEED_DATA`.

### Mistake 5 — Expecting the PDF to be read automatically

The PDF is not read at runtime. It is a reference document only. The data is already inside `SEED_DATA` in `main.py`. If you want to change the data, edit `SEED_DATA` directly — not the PDF.

### Mistake 6 — Running tests without activating the virtual environment

If your test command fails with import errors, check that you are in the correct environment and that `pip install -r requirements.txt` has been run.

### Mistake 7 — Not closing the database connection

In `main.py`, every function that opens a connection also closes it:
```python
conn = get_db_connection()
rows = conn.execute("SELECT * FROM drivers").fetchall()
conn.close()   # ← do not forget this
```
Leaving connections open wastes resources and can cause errors with SQLite file locking.

### Mistake 8 — Assuming `INSERT OR IGNORE` gives an error on duplicates

`INSERT OR IGNORE` silently skips duplicate rows. If you expect an error when a duplicate is inserted and get none, this is why. Use a plain `INSERT INTO` if you want SQLite to raise `IntegrityError` on duplicates.

---

## 21. How to Run the Project from Start to Finish

Follow these steps exactly, in order:

### Step 1 — Check Python is installed

```bash
python --version
# Expected: Python 3.8 or higher
```

### Step 2 — Navigate to the project folder

```bash
cd C:\Users\sahit\Documents\driver_details
```

### Step 3 — (Optional but recommended) Create a virtual environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# or
source venv/bin/activate     # Mac/Linux
```

A virtual environment keeps your project's dependencies separate from other Python projects.

### Step 4 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs: `fastapi==0.115.6`, `uvicorn[standard]==0.34.0`, `pydantic==2.10.4`, `httpx==0.28.1`, `pytest==8.3.4`, `hypothesis==6.123.1`, `pytest-cov==6.0.0`.

### Step 5 — Start the API server

```bash
uvicorn main:app --reload
```

You should see output like:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process...
INFO:     Application startup complete.
```

`drivers.db` is created automatically at this point (if it does not already exist).

### Step 6 — Open the API in your browser

| URL | What you see |
|---|---|
| `http://localhost:8000/docs` | Swagger UI — test all endpoints |
| `http://localhost:8000/drivers` | All 15 drivers as JSON |
| `http://localhost:8000/drivers/D004` | Sneha Rao's record |
| `http://localhost:8000/drivers/D001` | Rahul Kumar's record |

### Step 7 — Run the tests

Open a **second terminal** (keep the server running in the first one), then:

```bash
pytest tests/ -v
```

To also see which lines of `main.py` are covered:

```bash
pytest tests/ -v --cov=main --cov-report=term-missing
```

### Step 8 — Stop the server

Press `Ctrl + C` in the terminal where uvicorn is running.

---

## 22. Interview Questions and Simple Answers

These questions are based directly on this project and the concepts it uses.

---

**Q1. What is FastAPI and why did you use it in this project?**

FastAPI is a modern Python web framework for building REST APIs. It is fast, supports type hints natively, and automatically generates interactive documentation (Swagger UI) from your code without any extra setup. In this project, it handles URL routing, input validation, and JSON serialisation.

---

**Q2. What is a REST API?**

REST (Representational State Transfer) is a style for designing web services. A REST API exposes URLs (endpoints) that clients can call using standard HTTP methods (GET, POST, PUT, DELETE). In this project, there are two GET endpoints: one to retrieve all drivers and one to retrieve a specific driver by ID.

---

**Q3. What is SQLite and how is it used in this project?**

SQLite is a lightweight, file-based database. The entire database lives in a single file called `drivers.db`. Python includes the `sqlite3` module in its standard library, so no separate database server or installation is needed. In this project, SQLite stores the 15 driver records in a table called `drivers`.

---

**Q4. What is a Pydantic model and what does DriverResponse do?**

A Pydantic model is a Python class that defines the shape and types of data. `DriverResponse` defines exactly which 13 fields a driver record must have, and what type each field must be. FastAPI uses it as the `response_model` on both endpoints, which means it automatically validates the database output before serialising it to JSON and rejects any data that does not match the expected shape.

---

**Q5. What is the difference between `GET /drivers` and `GET /drivers/{driver_id}`?**

`GET /drivers` returns all 15 driver records as a JSON array. `GET /drivers/{driver_id}` accepts a path parameter (e.g. `D004`) and returns exactly one matching record as a JSON object, or a 404 error if the ID does not exist.

---

**Q6. What does `INSERT OR IGNORE` mean in the `seed_data()` function?**

`INSERT OR IGNORE` tells SQLite to silently skip an insert if it would violate a UNIQUE or PRIMARY KEY constraint. In `seed_data()`, if a driver with the same `Driver_ID` already exists in the table, the insert for that driver is skipped without raising an error. This makes the seeder safe to call every time the server starts without creating duplicate records.

---

**Q7. How does the project prevent SQL injection?**

All database queries use parameterised statements with `?` or `:name` placeholders. For example:
```python
conn.execute("SELECT * FROM drivers WHERE Driver_ID = ?", (driver_id,))
```
The user-supplied `driver_id` value is passed separately and never concatenated into the SQL string. SQLite treats it as pure data and cannot interpret it as SQL code.

---

**Q8. What happens when the server receives `GET /drivers/D004`?**

FastAPI routes the request to `get_driver_by_id()` with `driver_id="D004"`. The function validates the ID, opens a database connection, runs `SELECT * FROM drivers WHERE Driver_ID = ?` with `D004`, gets back one row, converts it to a dictionary, and returns it. FastAPI validates it through `DriverResponse` and sends HTTP 200 with the JSON.

---

**Q9. What is the `lifespan` function and when does it run?**

`lifespan` is an `asynccontextmanager` function registered on the FastAPI app. It runs once at server startup, before any HTTP requests are accepted. It calls `init_db()` to create the `drivers` table and `seed_data()` to populate it with 15 records. Code after `yield` would run at shutdown, but in this project there is nothing to clean up.

---

**Q10. Why are all fields in the `drivers` table stored as TEXT instead of proper types like INTEGER or DATE?**

For simplicity. SQLite is flexible about types — it will accept any value in any column. Storing dates as `TEXT` in `DD-MM-YYYY` format and mobile numbers as `TEXT` makes the code simpler and avoids type conversion logic. The downside is that you cannot sort by date or do arithmetic on mobile numbers, but for a read-only learning project that is acceptable.

---

**Q11. What is the difference between HTTP 404 and HTTP 503 in this project?**

HTTP 404 ("Not Found") is returned when a valid request is made for a driver ID that does not exist in the database. HTTP 503 ("Service Unavailable") is returned when the `drivers.db` file itself cannot be opened — for example if the file is missing or locked. 503 signals a database infrastructure problem, while 404 signals a normal "record not found" scenario.

---

**Q12. Does this project read the PDF file at runtime?**

No. The PDF (`fictional_driver_licence_details.pdf`) is a reference document only. The data was manually read from the PDF once and hardcoded into the `SEED_DATA` list in `main.py`. The PDF is not opened, parsed, or accessed when the server starts or when requests are made. Removing the PDF file would have no effect on the application.

---

**Q13. What is `row_factory = sqlite3.Row` and why is it set?**

By default, `sqlite3` returns rows as tuples, so you must access fields by position: `row[0]`, `row[1]`. Setting `conn.row_factory = sqlite3.Row` makes each row behave like a dictionary, so you can access fields by name: `row["Name"]`, `row["Driver_ID"]`. This makes the code much more readable and less error-prone.

---

**Q14. What is pytest and how is it used in this project?**

pytest is a Python testing framework. Running `pytest tests/ -v` automatically discovers and runs all functions in `test_main.py` that start with `test_`. The test file has 25 tests: 16 example-based unit tests (fixed inputs) and 8 property-based tests using Hypothesis (random inputs). Tests use the `TestClient` from FastAPI to send fake HTTP requests without actually starting a server.

---

**Q15. What is the `__main__` guard at the bottom of main.py?**

```python
if __name__ == "__main__":
    print("Run with: uvicorn main:app --reload")
    sys.exit(0)
```
When Python executes a file directly (`python main.py`), it sets `__name__` to `"__main__"`. When uvicorn imports the file to run it as a module, `__name__` is `"main"`. The guard detects the direct-execution case and prints the correct startup command instead of crashing, then exits cleanly with code 0.

---

*This guide is based on the actual source code in `main.py`, `requirements.txt`, and `tests/test_main.py` as they exist in the project at the time of writing.*
