"""
driver-licence-api
==================
A beginner-friendly REST API built with FastAPI and SQLite.

This application loads 15 fictional driver licence records into a local
SQLite database when it starts up, then exposes two simple GET endpoints
so that a ride-booking system (or any HTTP client) can query those records.

The entire application lives in this single file so you can read it
top-to-bottom and understand how everything fits together without jumping
between modules.

To start the server:
    uvicorn main:app --reload

To run directly (prints usage instructions):
    python main.py
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import sqlite3                               # built-in database library
import sys                                   # used in the __main__ guard
from contextlib import asynccontextmanager   # lets us run code at app startup/shutdown
from typing import List, Optional            # type hints for Python 3.8 compatibility

from fastapi import FastAPI, HTTPException, Path   # web framework core pieces
from fastapi.responses import JSONResponse         # used in the global error handler
from pydantic import BaseModel                     # data validation library

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DATABASE_FILE = "drivers.db"   # name of the SQLite database file on disk

# ---------------------------------------------------------------------------
# SEED_DATA
# This is the list of 15 fictional driver records that get loaded into the
# database when the app starts up for the first time.  Each item in the list
# is a plain Python dictionary whose keys match the column names in the
# `drivers` table.  Mobile numbers are stored as strings so that leading
# zeros and non-numeric characters are preserved exactly as written.
# ---------------------------------------------------------------------------
SEED_DATA = [
    {
        "Driver_ID": "D001", "Name": "Rahul Kumar", "Father_Name": "Ramesh Kumar",
        "Date_of_Birth": "15-06-1998", "Blood_Group": "O+",
        "Licence_Number": "DL-SAMPLE-001", "Date_of_Issue": "10-01-2025",
        "Validity_Date": "09-01-2045", "Mobile_Number": "9000000001",
        "Endorsement_Date": "10-01-2025", "Endorsement_Number": "END-SAMPLE-001",
        "Present_Address": "Hyderabad, Telangana", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D002", "Name": "Ananya Sharma", "Father_Name": "Rajesh Sharma",
        "Date_of_Birth": "22-11-1999", "Blood_Group": "A+",
        "Licence_Number": "DL-SAMPLE-002", "Date_of_Issue": "18-02-2025",
        "Validity_Date": "17-02-2045", "Mobile_Number": "9000000002",
        "Endorsement_Date": "18-02-2025", "Endorsement_Number": "END-SAMPLE-002",
        "Present_Address": "Warangal, Telangana", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D003", "Name": "Vikram Reddy", "Father_Name": "Suresh Reddy",
        "Date_of_Birth": "03-03-1997", "Blood_Group": "B+",
        "Licence_Number": "DL-SAMPLE-003", "Date_of_Issue": "25-02-2025",
        "Validity_Date": "24-02-2045", "Mobile_Number": "9000000003",
        "Endorsement_Date": "25-02-2025", "Endorsement_Number": "END-SAMPLE-003",
        "Present_Address": "Karimnagar, Telangana", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D004", "Name": "Sneha Rao", "Father_Name": "Mohan Rao",
        "Date_of_Birth": "09-08-2000", "Blood_Group": "AB+",
        "Licence_Number": "DL-SAMPLE-004", "Date_of_Issue": "05-03-2025",
        "Validity_Date": "04-03-2045", "Mobile_Number": "9000000004",
        "Endorsement_Date": "05-03-2025", "Endorsement_Number": "END-SAMPLE-004",
        "Present_Address": "Nizamabad, Telangana", "Vehicle_Class": "MCWG",
    },
    {
        "Driver_ID": "D005", "Name": "Arjun Patel", "Father_Name": "Mahesh Patel",
        "Date_of_Birth": "17-01-1996", "Blood_Group": "O+",
        "Licence_Number": "DL-SAMPLE-005", "Date_of_Issue": "12-03-2025",
        "Validity_Date": "11-03-2045", "Mobile_Number": "9000000005",
        "Endorsement_Date": "12-03-2025", "Endorsement_Number": "END-SAMPLE-005",
        "Present_Address": "Vijayawada, Andhra Pradesh", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D006", "Name": "Kavya Reddy", "Father_Name": "Prakash Reddy",
        "Date_of_Birth": "28-05-2001", "Blood_Group": "A+",
        "Licence_Number": "DL-SAMPLE-006", "Date_of_Issue": "20-03-2025",
        "Validity_Date": "19-03-2045", "Mobile_Number": "9000000006",
        "Endorsement_Date": "20-03-2025", "Endorsement_Number": "END-SAMPLE-006",
        "Present_Address": "Khammam, Telangana", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D007", "Name": "Sandeep Kumar", "Father_Name": "Anil Kumar",
        "Date_of_Birth": "11-12-1995", "Blood_Group": "B+",
        "Licence_Number": "DL-SAMPLE-007", "Date_of_Issue": "02-04-2025",
        "Validity_Date": "01-04-2045", "Mobile_Number": "9000000007",
        "Endorsement_Date": "02-04-2025", "Endorsement_Number": "END-SAMPLE-007",
        "Present_Address": "Secunderabad, Telangana", "Vehicle_Class": "MCWG",
    },
    {
        "Driver_ID": "D008", "Name": "Priya Nair", "Father_Name": "Vijay Nair",
        "Date_of_Birth": "30-07-1999", "Blood_Group": "O+",
        "Licence_Number": "DL-SAMPLE-008", "Date_of_Issue": "15-04-2025",
        "Validity_Date": "14-04-2045", "Mobile_Number": "9000000008",
        "Endorsement_Date": "15-04-2025", "Endorsement_Number": "END-SAMPLE-008",
        "Present_Address": "Kochi, Kerala", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D009", "Name": "Kiran Verma", "Father_Name": "Rakesh Verma",
        "Date_of_Birth": "06-02-1998", "Blood_Group": "A+",
        "Licence_Number": "DL-SAMPLE-009", "Date_of_Issue": "28-04-2025",
        "Validity_Date": "27-04-2045", "Mobile_Number": "9000000009",
        "Endorsement_Date": "28-04-2025", "Endorsement_Number": "END-SAMPLE-009",
        "Present_Address": "Pune, Maharashtra", "Vehicle_Class": "MCWG",
    },
    {
        "Driver_ID": "D010", "Name": "Meena Das", "Father_Name": "Bikash Das",
        "Date_of_Birth": "19-09-2000", "Blood_Group": "B+",
        "Licence_Number": "DL-SAMPLE-010", "Date_of_Issue": "08-05-2025",
        "Validity_Date": "07-05-2045", "Mobile_Number": "9000000010",
        "Endorsement_Date": "08-05-2025", "Endorsement_Number": "END-SAMPLE-010",
        "Present_Address": "Bhubaneswar, Odisha", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D011", "Name": "Rohit Singh", "Father_Name": "Manoj Singh",
        "Date_of_Birth": "24-04-1997", "Blood_Group": "O+",
        "Licence_Number": "DL-SAMPLE-011", "Date_of_Issue": "21-05-2025",
        "Validity_Date": "20-05-2045", "Mobile_Number": "9000000011",
        "Endorsement_Date": "21-05-2025", "Endorsement_Number": "END-SAMPLE-011",
        "Present_Address": "Jaipur, Rajasthan", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D012", "Name": "Divya Iyer", "Father_Name": "Srinivas Iyer",
        "Date_of_Birth": "13-10-2001", "Blood_Group": "AB+",
        "Licence_Number": "DL-SAMPLE-012", "Date_of_Issue": "03-06-2025",
        "Validity_Date": "02-06-2045", "Mobile_Number": "9000000012",
        "Endorsement_Date": "03-06-2025", "Endorsement_Number": "END-SAMPLE-012",
        "Present_Address": "Chennai, Tamil Nadu", "Vehicle_Class": "MCWG",
    },
    {
        "Driver_ID": "D013", "Name": "Nikhil Rao", "Father_Name": "Harish Rao",
        "Date_of_Birth": "07-07-1998", "Blood_Group": "A+",
        "Licence_Number": "DL-SAMPLE-013", "Date_of_Issue": "12-06-2025",
        "Validity_Date": "11-06-2045", "Mobile_Number": "9000000013",
        "Endorsement_Date": "12-06-2025", "Endorsement_Number": "END-SAMPLE-013",
        "Present_Address": "Hyderabad, Telangana", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D014", "Name": "Pooja Mehta", "Father_Name": "Sanjay Mehta",
        "Date_of_Birth": "16-02-1999", "Blood_Group": "O+",
        "Licence_Number": "DL-SAMPLE-014", "Date_of_Issue": "20-06-2025",
        "Validity_Date": "19-06-2045", "Mobile_Number": "9000000014",
        "Endorsement_Date": "20-06-2025", "Endorsement_Number": "END-SAMPLE-014",
        "Present_Address": "Mumbai, Maharashtra", "Vehicle_Class": "LMV",
    },
    {
        "Driver_ID": "D015", "Name": "Aman Khan", "Father_Name": "Salim Khan",
        "Date_of_Birth": "29-10-1997", "Blood_Group": "B+",
        "Licence_Number": "DL-SAMPLE-015", "Date_of_Issue": "30-06-2025",
        "Validity_Date": "29-06-2045", "Mobile_Number": "9000000015",
        "Endorsement_Date": "30-06-2025", "Endorsement_Number": "END-SAMPLE-015",
        "Present_Address": "Bengaluru, Karnataka", "Vehicle_Class": "MCWG",
    },
]

# ---------------------------------------------------------------------------
# Pydantic Model
# ---------------------------------------------------------------------------
# DriverResponse defines the shape of the JSON data returned by the API.
# FastAPI uses this model to validate and serialize database rows automatically.
# Optional fields (Endorsement_Date, Endorsement_Number) can be None.

class DriverResponse(BaseModel):
    """Represents a single driver licence record returned by the API."""
    Driver_ID: str
    Name: str
    Father_Name: str
    Date_of_Birth: str
    Blood_Group: str
    Licence_Number: str
    Date_of_Issue: str
    Validity_Date: str
    Mobile_Number: str
    Endorsement_Date: Optional[str] = None      # nullable — not all drivers have an endorsement date
    Endorsement_Number: Optional[str] = None    # nullable — not all drivers have an endorsement number
    Present_Address: str
    Vehicle_Class: str                          # either "LMV" (car) or "MCWG" (motorcycle)

    model_config = {"from_attributes": True}    # allows Pydantic to read from sqlite3.Row objects

# ---------------------------------------------------------------------------
# Database Functions
# ---------------------------------------------------------------------------
# These three functions handle all direct communication with the SQLite
# database. They are plain Python functions (not async) because sqlite3
# is a synchronous library.

def get_db_connection() -> sqlite3.Connection:
    """Open a connection to the SQLite database and return it.

    row_factory = sqlite3.Row makes each row behave like a dictionary,
    so we can access columns by name (e.g. row["Name"]) instead of
    by index (e.g. row[1]).
    """
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row  # access columns by name, not by index
    return conn


def init_db() -> None:
    """Create the 'drivers' table if it does not already exist.

    Using CREATE TABLE IF NOT EXISTS means this function is safe to call
    every time the app starts — it will never overwrite existing data.
    """
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS drivers (
            Driver_ID          TEXT PRIMARY KEY,    -- unique ID, e.g. D001
            Name               TEXT NOT NULL,       -- full name
            Father_Name        TEXT NOT NULL,       -- father's full name
            Date_of_Birth      TEXT NOT NULL,       -- format: DD-MM-YYYY
            Blood_Group        TEXT NOT NULL,       -- e.g. O+, A-, AB+
            Licence_Number     TEXT NOT NULL UNIQUE,-- unique licence number
            Date_of_Issue      TEXT NOT NULL,       -- format: DD-MM-YYYY
            Validity_Date      TEXT NOT NULL,       -- format: DD-MM-YYYY
            Mobile_Number      TEXT NOT NULL,       -- contact number (string to preserve leading zeros)
            Endorsement_Date   TEXT,                -- nullable: format DD-MM-YYYY
            Endorsement_Number TEXT,                -- nullable
            Present_Address    TEXT NOT NULL,       -- full address
            Vehicle_Class      TEXT NOT NULL        -- LMV (car) or MCWG (motorcycle)
        )
    """)
    conn.commit()
    conn.close()


def seed_data() -> None:
    """Insert the 15 predefined driver records into the database.

    INSERT OR IGNORE means: if a row with the same Driver_ID already
    exists, skip it silently. This makes the function safe to run on
    every startup — it will never create duplicates.

    All inserts run inside a single transaction. If anything goes wrong,
    the entire batch is rolled back so we never end up with only some
    drivers in the database.
    """
    conn = get_db_connection()
    try:
        for record in SEED_DATA:
            conn.execute(
                """
                INSERT OR IGNORE INTO drivers
                    (Driver_ID, Name, Father_Name, Date_of_Birth, Blood_Group,
                     Licence_Number, Date_of_Issue, Validity_Date, Mobile_Number,
                     Endorsement_Date, Endorsement_Number, Present_Address, Vehicle_Class)
                VALUES
                    (:Driver_ID, :Name, :Father_Name, :Date_of_Birth, :Blood_Group,
                     :Licence_Number, :Date_of_Issue, :Validity_Date, :Mobile_Number,
                     :Endorsement_Date, :Endorsement_Number, :Present_Address, :Vehicle_Class)
                """,
                record,
            )
        conn.commit()  # save all 15 inserts at once
    except Exception:
        conn.rollback()  # undo all inserts if anything went wrong
        raise           # re-raise so the caller (lifespan) knows startup failed
    finally:
        conn.close()    # always close the connection, even if an error occurred

# ---------------------------------------------------------------------------
# Lifespan Context Manager
# ---------------------------------------------------------------------------
# The lifespan function runs setup code when the API starts and cleanup code
# when it shuts down (nothing to clean up here).
#
# @asynccontextmanager turns this into a "context manager" that FastAPI
# understands. Code before "yield" runs at startup; code after "yield" runs
# at shutdown.

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run database setup once when the API starts up."""
    # Step 1: Create the 'drivers' table if it doesn't already exist
    init_db()
    # Step 2: Load the 15 seed records (skips any that already exist)
    seed_data()
    # Hand control over to FastAPI — the API is now ready for requests
    yield
    # (nothing to clean up on shutdown — SQLite connections are per-request)

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
# Create the FastAPI application instance.
# - title and description appear in the auto-generated /docs page
# - lifespan= tells FastAPI to call our lifespan() function on startup

app = FastAPI(
    title="Driver Licence API",
    description=(
        "A beginner-friendly REST API that serves fictional driver licence "
        "records from a SQLite database. Built with FastAPI and sqlite3."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# Global exception handler — catches any unhandled Python exception and
# returns a clean JSON error response instead of an HTML traceback.
@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    """Return HTTP 500 with a JSON body for any unhandled exception."""
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) or "An unexpected internal error occurred."},
    )

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
# These are the two URL routes that clients can call. FastAPI automatically
# validates the response data against the DriverResponse model before sending
# it back as JSON.


@app.get(
    "/drivers",
    response_model=List[DriverResponse],
    summary="Get all drivers",
    description="Returns a list of all 15 fictional driver licence records stored in the database.",
)
def get_all_drivers():
    """Return every driver record from the database as a JSON array."""
    try:
        conn = get_db_connection()
        # SELECT * fetches all columns for every row
        rows = conn.execute("SELECT * FROM drivers").fetchall()
        conn.close()
        # Convert each sqlite3.Row to a plain dict so Pydantic can validate it
        return [dict(row) for row in rows]
    except sqlite3.OperationalError as exc:
        # The database file is missing or locked — return 503 Service Unavailable
        raise HTTPException(
            status_code=503,
            detail=f"Database service is unavailable. Please try again later. ({exc})",
        )


@app.get(
    "/drivers/{driver_id}",
    response_model=DriverResponse,
    summary="Get a driver by ID",
    description=(
        "Returns a single driver licence record identified by the Driver_ID path parameter "
        "(e.g. D001, D002, … D015). The match is case-sensitive."
    ),
)
def get_driver_by_id(
    driver_id: str = Path(
        ...,
        max_length=50,
        description="The unique driver ID (e.g. D001). Case-sensitive.",
    )
):
    """Return a single driver record by Driver_ID, or 404 if not found."""
    # Reject IDs that are blank or consist only of whitespace
    if not driver_id.strip():
        raise HTTPException(
            status_code=422,
            detail="Driver ID must not be empty or contain only whitespace.",
        )
    try:
        conn = get_db_connection()
        # The ? placeholder prevents SQL injection; SQLite uses BINARY collation
        # for TEXT columns by default, so this match is automatically case-sensitive.
        row = conn.execute(
            "SELECT * FROM drivers WHERE Driver_ID = ?", (driver_id,)
        ).fetchone()
        conn.close()
    except sqlite3.OperationalError as exc:
        # The database file is missing or locked
        raise HTTPException(
            status_code=503,
            detail=f"Database service is unavailable. Please try again later. ({exc})",
        )

    if row is None:
        # No matching record — return 404 with a descriptive message
        raise HTTPException(
            status_code=404,
            detail=f"Driver with ID '{driver_id}' not found",
        )

    return dict(row)

# ---------------------------------------------------------------------------
# Main Guard
# ---------------------------------------------------------------------------
# When you run "python main.py" directly, Python sets __name__ to "__main__".
# This block detects that and prints helpful usage instructions instead of
# trying to start the server (which requires uvicorn).
#
# When uvicorn imports main.py to start the server, __name__ is "main" (not
# "__main__"), so this block is skipped automatically.

if __name__ == "__main__":
    print("This file is the FastAPI application. Run it with uvicorn:")
    print()
    print("    uvicorn main:app --reload")
    print()
    print("Then open your browser at:")
    print("    http://localhost:8000/docs   <- interactive API documentation")
    print("    http://localhost:8000/redoc  <- alternative documentation")
    print("    http://localhost:8000/drivers <- list all drivers")
    sys.exit(0)
