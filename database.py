"""SQLite database initialization and CRUD helpers for Aarogya Scan."""

import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Optional

from config import Config
from seed_medicines import seed_medicine_catalog

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    patient_name TEXT DEFAULT '',
    doctor_name TEXT DEFAULT '',
    original_image_path TEXT NOT NULL,
    processed_image_path TEXT NOT NULL,
    raw_ocr_text TEXT DEFAULT '',
    extraction_method TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS extracted_medicines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL,
    medicine_name TEXT NOT NULL,
    strength TEXT DEFAULT '',
    dosage TEXT DEFAULT '',
    frequency TEXT DEFAULT '',
    duration TEXT DEFAULT '',
    instructions TEXT DEFAULT '',
    confidence INTEGER NOT NULL DEFAULT 0,
    needs_review INTEGER NOT NULL DEFAULT 1,
    is_verified INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (prescription_id) REFERENCES prescriptions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS medicine_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    generic_name TEXT NOT NULL,
    common_brands TEXT NOT NULL,
    category TEXT NOT NULL,
    uses TEXT NOT NULL,
    general_warnings TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_users_email
    ON users (email);

CREATE INDEX IF NOT EXISTS idx_extracted_medicines_rx
    ON extracted_medicines (prescription_id);

CREATE INDEX IF NOT EXISTS idx_medicine_info_generic
    ON medicine_info (generic_name);
"""


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with row dict access and foreign keys."""
    conn = sqlite3.connect(db_path or Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Optional[str] = None) -> Generator[sqlite3.Connection, None, None]:
    """Context manager that commits on success and rolls back on exception."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_migrations(conn: sqlite3.Connection) -> None:
    """Apply lightweight additive migrations for existing local SQLite databases."""
    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(prescriptions)").fetchall()
    }
    if "user_id" not in columns:
        conn.execute(
            "ALTER TABLE prescriptions ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE"
        )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_prescriptions_user_created ON prescriptions (user_id, created_at DESC)"
    )


def init_db(db_path: Optional[str] = None) -> int:
    """Create database tables if missing, migrate columns, and seed the 40-medicine reference table."""
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        _ensure_migrations(conn)
        seeded_count = seed_medicine_catalog(conn)
    return seeded_count


# ---------------- User Account Helpers ----------------

def create_user(
    full_name: str,
    email: str,
    password_hash: str,
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Insert a new user and return public user fields."""
    normalized_email = email.strip().lower()
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
            (full_name.strip(), normalized_email, password_hash),
        )
        row = conn.execute(
            "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def get_user_by_email(email: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Return user record including password_hash for authentication."""
    normalized_email = email.strip().lower()
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_hash, created_at FROM users WHERE email = ?",
            (normalized_email,),
        ).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Return public user profile fields by ID."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def get_user_auth_by_id(user_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Return user record including password_hash for password-reset token verification."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_hash, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def update_user_password(user_id: int, password_hash: str, db_path: Optional[str] = None) -> bool:
    """Update a user's hashed password and return True if a row was updated."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (password_hash, user_id),
        )
        return cursor.rowcount > 0


# ---------------- Medicine Catalog & Prescription Helpers ----------------

def fetch_all_medicine_info(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return all rows from medicine_info as dictionaries."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT id, generic_name, common_brands, category, uses, general_warnings FROM medicine_info ORDER BY id ASC"
        ).fetchall()
        return [dict(row) for row in rows]


def create_prescription_draft(
    user_id: int,
    patient_name: str,
    doctor_name: str,
    original_image_path: str,
    processed_image_path: str,
    raw_ocr_text: str,
    extraction_method: str,
    medicines: List[Dict[str, Any]],
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist a scanned prescription and its initial extracted medicines for a user."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO prescriptions (
                user_id, patient_name, doctor_name, original_image_path,
                processed_image_path, raw_ocr_text, extraction_method
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                patient_name or "",
                doctor_name or "",
                original_image_path,
                processed_image_path,
                raw_ocr_text or "",
                extraction_method,
            ),
        )
        prescription_id = cursor.lastrowid

        inserted_medicines = _insert_medicines(conn, prescription_id, medicines, is_verified=0)
        prescription_row = conn.execute(
            "SELECT * FROM prescriptions WHERE id = ?",
            (prescription_id,),
        ).fetchone()

        return {
            "prescription": dict(prescription_row),
            "medicines": inserted_medicines,
        }


def verify_prescription_medicines(
    prescription_id: int,
    user_id: int,
    medicines: List[Dict[str, Any]],
    patient_name: Optional[str] = None,
    doctor_name: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Replace extracted_medicines with user-verified rows and mark is_verified=1."""
    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT * FROM prescriptions WHERE id = ? AND user_id = ?",
            (prescription_id, user_id),
        ).fetchone()
        if not existing:
            return None

        if patient_name is not None or doctor_name is not None:
            conn.execute(
                """
                UPDATE prescriptions
                SET patient_name = COALESCE(?, patient_name),
                    doctor_name = COALESCE(?, doctor_name)
                WHERE id = ? AND user_id = ?
                """,
                (patient_name, doctor_name, prescription_id, user_id),
            )

        conn.execute(
            "DELETE FROM extracted_medicines WHERE prescription_id = ?",
            (prescription_id,),
        )
        verified_rows = _insert_medicines(conn, prescription_id, medicines, is_verified=1)

        updated_rx = conn.execute(
            "SELECT * FROM prescriptions WHERE id = ? AND user_id = ?",
            (prescription_id, user_id),
        ).fetchone()
        return {
            "prescription": dict(updated_rx),
            "medicines": verified_rows,
        }


def _insert_medicines(
    conn: sqlite3.Connection,
    prescription_id: int,
    medicines: List[Dict[str, Any]],
    is_verified: int,
) -> List[Dict[str, Any]]:
    """Insert medicine rows for a prescription and return the inserted records."""
    for med in medicines:
        confidence = int(max(0, min(100, int(med.get("confidence", 60) or 0))))
        needs_review = 0 if is_verified else (1 if med.get("needs_review", confidence < 80) else 0)
        conn.execute(
            """
            INSERT INTO extracted_medicines (
                prescription_id, medicine_name, strength, dosage, frequency,
                duration, instructions, confidence, needs_review, is_verified
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prescription_id,
                str(med.get("medicine_name", "")).strip(),
                str(med.get("strength", "")).strip(),
                str(med.get("dosage", "")).strip(),
                str(med.get("frequency", "")).strip(),
                str(med.get("duration", "")).strip(),
                str(med.get("instructions", "")).strip(),
                confidence,
                needs_review,
                is_verified,
            ),
        )

    rows = conn.execute(
        "SELECT * FROM extracted_medicines WHERE prescription_id = ? ORDER BY id ASC",
        (prescription_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def list_prescriptions(user_id: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """List saved prescriptions belonging to the given user from newest to oldest."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                p.*,
                COUNT(em.id) AS medicine_count,
                COALESCE(SUM(CASE WHEN em.is_verified = 1 THEN 1 ELSE 0 END), 0) AS verified_count,
                COALESCE(SUM(CASE WHEN em.needs_review = 1 THEN 1 ELSE 0 END), 0) AS needs_review_count
            FROM prescriptions p
            LEFT JOIN extracted_medicines em ON em.prescription_id = p.id
            WHERE p.user_id = ?
            GROUP BY p.id
            ORDER BY p.created_at DESC, p.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_prescription_detail(
    prescription_id: int,
    user_id: int,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Fetch a single prescription and its extracted medicines owned by the user."""
    with db_session(db_path) as conn:
        rx = conn.execute(
            "SELECT * FROM prescriptions WHERE id = ? AND user_id = ?",
            (prescription_id, user_id),
        ).fetchone()
        if not rx:
            return None

        meds = conn.execute(
            "SELECT * FROM extracted_medicines WHERE prescription_id = ? ORDER BY id ASC",
            (prescription_id,),
        ).fetchall()
        return {
            "prescription": dict(rx),
            "medicines": [dict(m) for m in meds],
        }


def delete_prescription(
    prescription_id: int,
    user_id: int,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Delete a user-owned prescription record and return its previous image paths for cleanup."""
    with db_session(db_path) as conn:
        rx = conn.execute(
            "SELECT id, original_image_path, processed_image_path FROM prescriptions WHERE id = ? AND user_id = ?",
            (prescription_id, user_id),
        ).fetchone()
        if not rx:
            return None
        conn.execute(
            "DELETE FROM prescriptions WHERE id = ? AND user_id = ?",
            (prescription_id, user_id),
        )
        return dict(rx)
