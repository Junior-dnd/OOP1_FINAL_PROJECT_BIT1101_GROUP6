
from pathlib import Path

# Uploaded application documents are copied here (one sub-folder per application reference)
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "DIGITAL_PERMIT_AND_LICENSE_MANAGEMENT_SYSTEM",   # exactly as shown in pgAdmin
    "user": "postgres",
    "password": "Junior2024",                              # <-- put your real password here
}
