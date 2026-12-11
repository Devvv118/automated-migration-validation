# Legacy-to-Cloud Data Migration & Validation Engine

A self-contained project that simulates moving customer configurations from a
legacy system into a cloud service, then proves the migration was correct.

```
legacy JSON configs --> migrate.py (extract + transform) --> POST /customers (FastAPI) --> SQLite
                                                                                              |
                              validation.py + pytest  <---------------------------------------+
                                       |
                              make_report.sh --> report.html
```

## Files

| File | Purpose |
|---|---|
| `generate_legacy_data.py` | Generates 50 fake legacy customer configs (messy on purpose) |
| `transform.py` | Legacy schema -> new schema (renames fields, converts types/dates) |
| `db.py` | SQLite schema and helpers |
| `api.py` | FastAPI app with a `POST /customers` endpoint |
| `migrate.py` | The CLI: reads configs, transforms them, POSTs them to the API, writes a log |
| `validation.py` | Compares source files against the database and reports every discrepancy |
| `test_*.py` | Pytest suites, including 10 seeded faults the validator must catch |
| `make_report.sh` | Bash script that parses the log and writes an HTML sign-off report |

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run it

```bash
# 1. Generate the legacy data
python generate_legacy_data.py

# 2. Terminal 1: start the mock cloud API
uvicorn api:app --port 8000

# 3. Terminal 2: run the migration
python migrate.py

# 4. Validate the result
python validation.py
pytest -q | tee validation.log

# 5. Generate the HTML sign-off report (needs Bash: Git Bash or WSL on Windows)
bash make_report.sh
```

Open `report.html` in a browser.

To re-run from scratch, stop the API, delete `cloud.db`, and start again.
