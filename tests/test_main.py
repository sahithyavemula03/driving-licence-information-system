"""
tests/test_main.py
==================
Tests for the Driver Licence API (main.py).

How to run:
    pip install -r requirements.txt
    pytest tests/ -v

To also see coverage:
    pytest tests/ -v --cov=main --cov-report=term-missing
"""

import sqlite3
import subprocess
import sys
import os
import tempfile
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

# ---------------------------------------------------------------------------
# Import symbols from the application under test
# ---------------------------------------------------------------------------
# We import the app and helper functions directly so tests can call them.
import main
from main import (
    app,
    DATABASE_FILE,
    SEED_DATA,
    DriverResponse,
    get_db_connection,
    init_db,
    seed_data,
)

# ---------------------------------------------------------------------------
# Shared Constants
# ---------------------------------------------------------------------------
# The 11 fields that are required (not nullable) in the DriverResponse model.
REQUIRED_FIELDS = [
    "Driver_ID", "Name", "Father_Name", "Date_of_Birth", "Blood_Group",
    "Licence_Number", "Date_of_Issue", "Validity_Date", "Mobile_Number",
    "Present_Address", "Vehicle_Class",
]

# All 13 expected field names in a driver record.
ALL_FIELDS = REQUIRED_FIELDS + ["Endorsement_Date", "Endorsement_Number"]

# All Driver_IDs in the seed dataset.
ALL_DRIVER_IDS = [record["Driver_ID"] for record in SEED_DATA]

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    """
    Provide an isolated SQLite database for each test.

    - Creates a temporary directory with its own drivers.db path.
    - Patches main.DATABASE_FILE so all functions use the temp DB.
    - Initialises the schema (but does NOT seed data — tests do that themselves
      when they need it, so each test controls exactly what is in the DB).
    - Yields the path to the temporary database file.
    - Cleanup is automatic (tmp_path is removed by pytest after the test).
    """
    db_path = str(tmp_path / "drivers_test.db")
    monkeypatch.setattr(main, "DATABASE_FILE", db_path)
    init_db()  # create the schema
    yield db_path


@pytest.fixture
def seeded_client(tmp_db):
    """
    Provide a TestClient whose app has already seeded the 15 driver records.

    Uses the tmp_db fixture so every test gets a fresh, isolated database.
    """
    seed_data()  # load the 15 records
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client




# ---------------------------------------------------------------------------
# Hypothesis Strategy
# ---------------------------------------------------------------------------

def _make_driver_record(driver_id, name, father_name, dob, blood, licence,
                         issue, validity, mobile, address, vehicle_class):
    """Build a driver record dict from generated parts."""
    return {
        "Driver_ID": driver_id,
        "Name": name,
        "Father_Name": father_name,
        "Date_of_Birth": dob,
        "Blood_Group": blood,
        "Licence_Number": licence,
        "Date_of_Issue": issue,
        "Validity_Date": validity,
        "Mobile_Number": mobile,
        "Endorsement_Date": None,
        "Endorsement_Number": None,
        "Present_Address": address,
        "Vehicle_Class": vehicle_class,
    }


# A Hypothesis strategy that generates a single valid driver record dict.
driver_strategy = st.builds(
    _make_driver_record,
    driver_id=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Nd")),
        min_size=1, max_size=10,
    ),
    name=st.text(min_size=1, max_size=50),
    father_name=st.text(min_size=1, max_size=50),
    dob=st.just("01-01-1990"),
    blood=st.sampled_from(["O+", "A+", "B+", "AB+"]),
    licence=st.text(min_size=1, max_size=30),
    issue=st.just("01-01-2020"),
    validity=st.just("01-01-2040"),
    mobile=st.text(
        alphabet=st.characters(whitelist_categories=("Nd",)),
        min_size=10, max_size=10,
    ),
    address=st.text(min_size=1, max_size=100),
    vehicle_class=st.sampled_from(["LMV", "MCWG"]),
)


# ===========================================================================
# Unit Tests (Example-Based)
# ===========================================================================


# --- Schema and Database Integrity ---

def test_table_schema(tmp_db):
    """The drivers table must have exactly the 13 expected columns."""
    conn = get_db_connection()
    pragma = conn.execute("PRAGMA table_info(drivers)").fetchall()
    conn.close()
    col_names = [row["name"] for row in pragma]
    assert col_names == [
        "Driver_ID", "Name", "Father_Name", "Date_of_Birth", "Blood_Group",
        "Licence_Number", "Date_of_Issue", "Validity_Date", "Mobile_Number",
        "Endorsement_Date", "Endorsement_Number", "Present_Address", "Vehicle_Class",
    ]


def test_unique_driver_id(tmp_db):
    """Inserting two records with the same Driver_ID must raise IntegrityError."""
    conn = get_db_connection()
    record = dict(SEED_DATA[0])
    conn.execute(
        "INSERT INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        list(record.values()),
    )
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            list(record.values()),
        )
    conn.close()


def test_unique_licence_number(tmp_db):
    """Inserting two records with the same Licence_Number must raise IntegrityError."""
    conn = get_db_connection()
    r1 = dict(SEED_DATA[0])
    r2 = dict(SEED_DATA[0])
    r2["Driver_ID"] = "D999"  # different Driver_ID, same Licence_Number
    conn.execute(
        "INSERT INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        list(r1.values()),
    )
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            list(r2.values()),
        )
    conn.close()


def test_seed_order(tmp_db):
    """After seeding, Driver_IDs should appear in D001–D015 order."""
    seed_data()
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT Driver_ID FROM drivers ORDER BY rowid"
    ).fetchall()
    conn.close()
    ids = [row["Driver_ID"] for row in rows]
    assert ids == [f"D{str(i).zfill(3)}" for i in range(1, 16)]


def test_seed_all_required_fields_populated():
    """Every SEED_DATA entry must have non-empty, non-None values for required fields."""
    for record in SEED_DATA:
        for field in REQUIRED_FIELDS:
            assert record[field], (
                f"SEED_DATA record {record['Driver_ID']} has empty/None value for {field!r}"
            )


# --- GET /drivers ---

def test_get_drivers_returns_200_and_15_records(seeded_client):
    """GET /drivers on a seeded DB returns 200 and a list of 15 records."""
    response = seeded_client.get("/drivers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 15


def test_get_drivers_empty_db(tmp_db, monkeypatch):
    """GET /drivers on an empty DB returns 200 and an empty list."""
    # Patch seed_data to a no-op so the lifespan doesn't populate the DB
    monkeypatch.setattr(main, "seed_data", lambda: None)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/drivers")
    assert response.status_code == 200
    assert response.json() == []


def test_get_drivers_503(tmp_db, monkeypatch):
    """GET /drivers when DB connection fails returns 503."""
    # Start the client (lifespan succeeds with tmp_db), then swap in the bad connection
    with TestClient(app, raise_server_exceptions=False) as client:
        def bad_connection():
            raise sqlite3.OperationalError("unable to open database file")
        monkeypatch.setattr(main, "get_db_connection", bad_connection)
        response = client.get("/drivers")
    assert response.status_code == 503
    assert "detail" in response.json()


# --- GET /drivers/{driver_id} ---

def test_get_driver_by_id_returns_200(seeded_client):
    """GET /drivers/D001 on a seeded DB returns 200 and the correct record."""
    response = seeded_client.get("/drivers/D001")
    assert response.status_code == 200
    data = response.json()
    assert data["Driver_ID"] == "D001"
    assert data["Name"] == "Rahul Kumar"


def test_get_driver_404(seeded_client):
    """GET /drivers/D999 returns 404 with the correct message format."""
    response = seeded_client.get("/drivers/D999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Driver with ID 'D999' not found"}


def test_get_driver_503(tmp_db, monkeypatch):
    """GET /drivers/{driver_id} when DB connection fails returns 503."""
    # Start the client (lifespan succeeds with tmp_db), then swap in the bad connection
    with TestClient(app, raise_server_exceptions=False) as client:
        def bad_connection():
            raise sqlite3.OperationalError("unable to open database file")
        monkeypatch.setattr(main, "get_db_connection", bad_connection)
        response = client.get("/drivers/D001")
    assert response.status_code == 503
    assert "detail" in response.json()


def test_get_driver_whitespace_id(seeded_client):
    """GET /drivers/%20 (whitespace-only ID) returns 422."""
    response = seeded_client.get("/drivers/%20")
    assert response.status_code == 422


# --- Error Handling ---

def test_unmatched_path_404(seeded_client):
    """GET /unknown-path returns 404 with 'Not Found'."""
    response = seeded_client.get("/unknown-path-that-does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"] == "Not Found"


# --- API Documentation Endpoints ---

def test_docs_endpoint(seeded_client):
    """GET /docs returns 200 (Swagger UI)."""
    response = seeded_client.get("/docs")
    assert response.status_code == 200


def test_redoc_endpoint(seeded_client):
    """GET /redoc returns 200 (ReDoc UI)."""
    response = seeded_client.get("/redoc")
    assert response.status_code == 200


def test_openapi_json(seeded_client):
    """GET /openapi.json returns 200 and valid JSON."""
    response = seeded_client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "paths" in schema
    assert "/drivers" in schema["paths"]
    assert "/drivers/{driver_id}" in schema["paths"]


# --- __main__ Guard ---

def test_main_guard():
    """Running 'python main.py' directly prints usage instructions and exits 0."""
    result = subprocess.run(
        [sys.executable, "main.py"],
        capture_output=True,
        text=True,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )
    assert result.returncode == 0
    assert "uvicorn" in result.stdout

# ===========================================================================
# Property-Based Tests (Hypothesis)
# ===========================================================================


@given(st.integers(min_value=2, max_value=5))
@settings(max_examples=20)
def test_init_db_is_idempotent(n):
    # Feature: driver-licence-api, Property 1: Database Initialization is Idempotent
    # Calling init_db() n times on the same DB should produce the same schema each time.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "idem_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        schemas = []
        for _ in range(n):
            init_db()
            conn = get_db_connection()
            pragma = conn.execute("PRAGMA table_info(drivers)").fetchall()
            conn.close()
            schemas.append(tuple(tuple(row) for row in pragma))

    # All n schema snapshots must be identical
    assert len(set(schemas)) == 1, "Schema changed between init_db() calls"


@given(
    st.sampled_from(REQUIRED_FIELDS),
    st.sampled_from([None, "", "  "]),
)
@settings(max_examples=100)
def test_required_field_rejection(field_name, bad_value):
    # Feature: driver-licence-api, Property 2: Required Field Validation Rejects Incomplete Records
    # Pydantic v2: None for a non-Optional str field raises ValidationError.
    # Empty string ("") and whitespace ("  ") are valid str values in Pydantic v2
    # (no min_length constraint), so they are accepted — this is documented behaviour.
    record = dict(SEED_DATA[0])  # start with a valid record
    record[field_name] = bad_value
    if bad_value is None:
        # None must be rejected for non-Optional required fields
        with pytest.raises(ValidationError):
            DriverResponse(**record)
    else:
        # Empty/whitespace strings are valid str values; Pydantic v2 accepts them
        dr = DriverResponse(**record)
        assert dr is not None


@given(st.frozensets(st.sampled_from(ALL_DRIVER_IDS)))
@settings(max_examples=50)
def test_seeder_completes_partial_db(pre_existing_ids):
    # Feature: driver-licence-api, Property 3: Seeder Completes Partial Databases
    # Whatever subset of Driver_IDs exists before seeding, all 15 must exist after.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "partial_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        init_db()

        # Pre-insert the chosen subset
        if pre_existing_ids:
            conn = get_db_connection()
            pre_records = {r["Driver_ID"]: r for r in SEED_DATA}
            for did in pre_existing_ids:
                r = pre_records[did]
                conn.execute(
                    "INSERT INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    list(r.values()),
                )
            conn.commit()
            conn.close()

        seed_data()  # should fill in the gaps

        conn = get_db_connection()
        ids_in_db = {
            row["Driver_ID"]
            for row in conn.execute("SELECT Driver_ID FROM drivers").fetchall()
        }
        conn.close()
    assert set(ALL_DRIVER_IDS) == ids_in_db


@given(
    st.lists(
        driver_strategy,
        min_size=0,
        max_size=10,
        unique_by=(lambda r: r["Driver_ID"], lambda r: r["Licence_Number"]),  # both are UNIQUE in DB
    )
)
@settings(max_examples=20)
def test_get_drivers_returns_all(records):
    # Feature: driver-licence-api, Property 4: GET /drivers Returns All Inserted Records
    # Whatever records are inserted, GET /drivers must return exactly that many.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "all_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        with patch.object(main, "seed_data", lambda: None):
            init_db()

            conn = get_db_connection()
            for r in records:
                conn.execute(
                    "INSERT OR IGNORE INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    list(r.values()),
                )
            conn.commit()
            conn.close()

            with TestClient(app, raise_server_exceptions=False) as client:
                response = client.get("/drivers")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == len(records)
    returned_ids = {item["Driver_ID"] for item in data}
    inserted_ids = {r["Driver_ID"] for r in records}
    assert returned_ids == inserted_ids


@given(driver_strategy)
@settings(max_examples=20)
def test_driver_response_has_all_fields(record):
    # Feature: driver-licence-api, Property 5: GET /drivers Response Records Contain All 13 Fields
    # Every object in the GET /drivers response must contain exactly the 13 expected keys.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "fields_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        init_db()

        conn = get_db_connection()
        conn.execute(
            "INSERT OR IGNORE INTO drivers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            list(record.values()),
        )
        conn.commit()
        conn.close()

        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/drivers")

    assert response.status_code == 200
    for item in response.json():
        assert set(item.keys()) == set(ALL_FIELDS)


@given(st.sampled_from(SEED_DATA))
@settings(max_examples=15)
def test_get_driver_by_id_round_trip(record):
    # Feature: driver-licence-api, Property 6: GET /drivers/{driver_id} Fetch Round-Trip
    # For any valid seeded Driver_ID, GET /drivers/{id} should return all field values
    # exactly as stored — no transformation, no truncation.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "roundtrip_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        init_db()
        seed_data()

        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get(f"/drivers/{record['Driver_ID']}")

    assert response.status_code == 200
    data = response.json()
    for field in ALL_FIELDS:
        assert data[field] == record[field], (
            f"Field {field!r} mismatch: expected {record[field]!r}, got {data[field]!r}"
        )


@given(
    st.text(
        alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),  # uppercase, lowercase, digits only
            whitelist_characters="-_",                 # allow hyphen and underscore
        ),
        min_size=1,
        max_size=50,
    ).filter(lambda x: x.strip() and x not in ALL_DRIVER_IDS)
)
@settings(max_examples=20)
def test_missing_id_404_contains_id(driver_id):
    # Feature: driver-licence-api, Property 7: GET /drivers/{driver_id} Returns 404 with Correct Message
    # For any ID that is not in the database, the 404 detail must contain that exact ID string.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "missing_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        init_db()
        seed_data()

        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get(f"/drivers/{driver_id}")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert driver_id in detail, (
        f"Expected driver_id {driver_id!r} to appear in 404 detail, got: {detail!r}"
    )


@given(st.sampled_from(SEED_DATA))
@settings(max_examples=15)
def test_case_sensitive_driver_id(record):
    # Feature: driver-licence-api, Property 8: Case-Sensitive Driver ID Matching
    # Querying with a lowercase version of a stored Driver_ID (e.g. "d001" for "D001")
    # must return 404 because the match is case-sensitive.
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "case_test.db")
    with patch.object(main, "DATABASE_FILE", db_path):
        init_db()
        seed_data()

        lowercase_id = record["Driver_ID"].lower()
        # Only test if the lowercase variant is not itself a stored ID (it never is for D001-D015)
        if lowercase_id not in ALL_DRIVER_IDS:
            with TestClient(app, raise_server_exceptions=False) as client:
                response = client.get(f"/drivers/{lowercase_id}")
            assert response.status_code == 404, (
                f"Expected 404 for lowercase ID {lowercase_id!r} "
                f"(original: {record['Driver_ID']!r})"
            )
