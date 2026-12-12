"""Flask application and REST API endpoints for Aarogya Scan."""

import os
import re
import sqlite3
import uuid
from functools import wraps
from pathlib import Path
from typing import Any, Dict, List

from flask import Flask, g, jsonify, render_template, request, session
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import BASE_DIR, Config
from database import (
    create_prescription_draft,
    create_user,
    delete_prescription,
    fetch_all_medicine_info,
    get_prescription_detail,
    get_user_by_email,
    get_user_by_id,
    init_db,
    list_prescriptions,
    verify_prescription_medicines,
)
from services.image_service import preprocess_prescription_image
from services.ocr_service import (
    enrich_medicine_with_info,
    extract_and_enrich_prescription,
    search_medicines_catalog,
)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _allowed_file(filename: str) -> bool:
    """Validate uploaded image extension against Config.ALLOWED_EXTENSIONS."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def _to_public_url(relative_path: str) -> str:
    """Convert a workspace-relative static path to a clean forward-slash URL."""
    return "/" + relative_path.replace("\\", "/").lstrip("/")


def _error_response(code: str, message: str, status_code: int = 400):
    """Build a consistent JSON error envelope."""
    return jsonify({"success": False, "error": {"code": code, "message": message}}), status_code


def _attach_medicine_info(medicines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Attach matching medicine_info objects to stored medicine rows."""
    catalog = fetch_all_medicine_info()
    enriched = []
    for med in medicines:
        row = dict(med)
        row["needs_review"] = bool(row.get("needs_review"))
        row["is_verified"] = bool(row.get("is_verified"))
        row["medicine_info"] = enrich_medicine_with_info(row.get("medicine_name", ""), catalog=catalog)
        enriched.append(row)
    return enriched


def login_required(view_func):
    """Require an authenticated user in Flask session for protected API endpoints."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            return _error_response("UNAUTHORIZED", "Please sign in to access prescriptions.", 401)
        user = get_user_by_id(int(user_id))
        if not user:
            session.clear()
            return _error_response("UNAUTHORIZED", "Session expired. Please sign in again.", 401)
        g.current_user = user
        return view_func(*args, **kwargs)

    return wrapped


def _get_custom_logo_url(flask_app: Flask) -> str | None:
    """Return custom logo URL if a logo file exists in static/."""
    if not flask_app.static_folder:
        return None
    static_dir = Path(flask_app.static_folder)
    return next(
        (f"/static/{name}" for name in ("logo.png", "logo.svg", "logo.webp") if (static_dir / name).exists()),
        None,
    )


def create_app() -> Flask:
    """Application factory initializing directories, SQLite schema, and routes."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    CORS(app, supports_credentials=True)

    Config.ensure_directories()
    init_db()

    @app.errorhandler(413)
    def handle_file_too_large(_err):
        return _error_response(
            "FILE_TOO_LARGE",
            f"Uploaded image exceeds the {Config.MAX_CONTENT_LENGTH // (1024 * 1024)} MB limit.",
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(_err):
        if request.path.startswith("/api/"):
            return _error_response("NOT_FOUND", "Requested API resource was not found.", 404)
        return render_template("index.html", custom_logo_url=_get_custom_logo_url(app)), 404

    @app.errorhandler(500)
    def handle_internal_error(err):
        return _error_response("INTERNAL_ERROR", f"Unexpected server error: {err}", 500)

    @app.get("/")
    def index():
        return render_template("index.html", custom_logo_url=_get_custom_logo_url(app))

    @app.get("/api/health")
    def health():
        catalog_count = len(fetch_all_medicine_info())
        has_gemini_key = bool(Config.GEMINI_API_KEY) and Config.GEMINI_API_KEY != "your_free_ai_studio_key_here"
        return jsonify(
            {
                "success": True,
                "status": "ok",
                "database": "connected",
                "medicine_catalog_count": catalog_count,
                "tesseract_configured": bool(Config.TESSERACT_CMD),
                "gemini_configured": has_gemini_key,
            }
        )

    # ---------------- Authentication Endpoints ----------------

    @app.get("/api/auth/me")
    def auth_me():
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"success": True, "authenticated": False, "user": None})
        user = get_user_by_id(int(user_id))
        if not user:
            session.clear()
            return jsonify({"success": True, "authenticated": False, "user": None})
        return jsonify({"success": True, "authenticated": True, "user": user})

    @app.post("/api/auth/register")
    def auth_register():
        payload = request.get_json(silent=True) or {}
        full_name = str(payload.get("full_name", "")).strip()
        email = str(payload.get("email", "")).strip().lower()
        password = str(payload.get("password", ""))

        if len(full_name) < 2:
            return _error_response("INVALID_NAME", "Please enter your full name (at least 2 characters).", 400)
        if not EMAIL_REGEX.match(email):
            return _error_response("INVALID_EMAIL", "Please enter a valid email address.", 400)
        if len(password) < 6:
            return _error_response("WEAK_PASSWORD", "Password must be at least 6 characters long.", 400)

        password_hash = generate_password_hash(password)
        try:
            user = create_user(full_name=full_name, email=email, password_hash=password_hash)
        except sqlite3.IntegrityError:
            return _error_response("EMAIL_EXISTS", "An account with this email already exists.", 409)

        session.clear()
        session["user_id"] = user["id"]
        return jsonify({"success": True, "user": user}), 201

    @app.post("/api/auth/login")
    def auth_login():
        payload = request.get_json(silent=True) or {}
        email = str(payload.get("email", "")).strip().lower()
        password = str(payload.get("password", ""))

        if not email or not password:
            return _error_response("MISSING_CREDENTIALS", "Email and password are required.", 400)

        user_record = get_user_by_email(email)
        if not user_record or not check_password_hash(user_record["password_hash"], password):
            return _error_response("INVALID_CREDENTIALS", "Invalid email or password.", 401)

        session.clear()
        session["user_id"] = user_record["id"]
        public_user = {
            "id": user_record["id"],
            "full_name": user_record["full_name"],
            "email": user_record["email"],
            "created_at": user_record["created_at"],
        }
        return jsonify({"success": True, "user": public_user})

    @app.post("/api/auth/logout")
    def auth_logout():
        session.clear()
        return jsonify({"success": True})

    # ---------------- Prescription Scan & History Endpoints (User-Scoped) ----------------

    @app.post("/api/scan")
    @login_required
    def scan_prescription():
        uploaded = request.files.get("image") or request.files.get("file")
        if not uploaded or not uploaded.filename:
            return _error_response("MISSING_IMAGE", "Please upload a prescription image file.", 400)

        safe_name = secure_filename(uploaded.filename)
        if not _allowed_file(safe_name):
            return _error_response(
                "UNSUPPORTED_FILE_TYPE",
                "Supported formats: PNG, JPG, JPEG, WEBP, BMP.",
                400,
            )

        ext = safe_name.rsplit(".", 1)[1].lower()
        file_id = uuid.uuid4().hex
        orig_filename = f"{file_id}.{ext}"
        proc_filename = f"{file_id}_proc.png"

        orig_abs = Path(Config.ORIGINAL_UPLOAD_FOLDER) / orig_filename
        proc_abs = Path(Config.PROCESSED_UPLOAD_FOLDER) / proc_filename

        uploaded.save(str(orig_abs))

        try:
            preprocess_meta = preprocess_prescription_image(orig_abs, proc_abs)
        except Exception as exc:
            orig_abs.unlink(missing_ok=True)
            return _error_response("PREPROCESSING_FAILED", f"Could not process image: {exc}", 400)

        extraction = extract_and_enrich_prescription(orig_abs, proc_abs)

        orig_rel = f"static/uploads/original/{orig_filename}"
        proc_rel = f"static/uploads/processed/{proc_filename}"

        saved = create_prescription_draft(
            user_id=g.current_user["id"],
            patient_name=extraction["patient_name"],
            doctor_name=extraction["doctor_name"],
            original_image_path=orig_rel,
            processed_image_path=proc_rel,
            raw_ocr_text=extraction["raw_ocr_text"],
            extraction_method=extraction["extraction_method"],
            medicines=extraction["medicines"],
        )

        # Preserve enriched medicine_info alongside DB row IDs
        info_by_index = [m.get("medicine_info") for m in extraction["medicines"]]
        response_medicines = []
        for idx, db_med in enumerate(saved["medicines"]):
            med_dict = dict(db_med)
            med_dict["needs_review"] = bool(med_dict["needs_review"])
            med_dict["is_verified"] = bool(med_dict["is_verified"])
            med_dict["medicine_info"] = info_by_index[idx] if idx < len(info_by_index) else None
            response_medicines.append(med_dict)

        return jsonify(
            {
                "success": True,
                "prescription_id": saved["prescription"]["id"],
                "patient_name": saved["prescription"]["patient_name"],
                "doctor_name": saved["prescription"]["doctor_name"],
                "original_image_url": _to_public_url(orig_rel),
                "processed_image_url": _to_public_url(proc_rel),
                "raw_ocr_text": extraction["raw_ocr_text"],
                "extraction_method": extraction["extraction_method"],
                "fallback_reason": extraction["fallback_reason"],
                "tesseract_available": extraction["tesseract_available"],
                "tesseract_error": extraction["tesseract_error"],
                "preprocessing": preprocess_meta,
                "medicines": response_medicines,
                "disclaimer": Config.MEDICAL_DISCLAIMER,
            }
        )

    @app.post("/api/prescriptions/<int:prescription_id>/verify")
    @login_required
    def verify_prescription(prescription_id: int):
        payload = request.get_json(silent=True)
        if not payload or not isinstance(payload.get("medicines"), list):
            return _error_response(
                "INVALID_PAYLOAD",
                "JSON body must include a 'medicines' list.",
                400,
            )

        cleaned_medicines = []
        for item in payload["medicines"]:
            if not isinstance(item, dict):
                continue
            med_name = str(item.get("medicine_name", "")).strip()
            if not med_name:
                continue
            cleaned_medicines.append(
                {
                    "medicine_name": med_name,
                    "strength": str(item.get("strength", "")).strip(),
                    "dosage": str(item.get("dosage", "")).strip(),
                    "frequency": str(item.get("frequency", "")).strip(),
                    "duration": str(item.get("duration", "")).strip(),
                    "instructions": str(item.get("instructions", "")).strip(),
                    "confidence": int(item.get("confidence", 100) or 100),
                }
            )

        if not cleaned_medicines:
            return _error_response(
                "EMPTY_MEDICINES",
                "At least one valid medicine row is required before saving.",
                400,
            )

        updated = verify_prescription_medicines(
            prescription_id=prescription_id,
            user_id=g.current_user["id"],
            medicines=cleaned_medicines,
            patient_name=payload.get("patient_name"),
            doctor_name=payload.get("doctor_name"),
        )
        if not updated:
            return _error_response("NOT_FOUND", f"Prescription {prescription_id} not found.", 404)

        rx = updated["prescription"]
        return jsonify(
            {
                "success": True,
                "prescription": {
                    **rx,
                    "original_image_url": _to_public_url(rx["original_image_path"]),
                    "processed_image_url": _to_public_url(rx["processed_image_path"]),
                },
                "medicines": _attach_medicine_info(updated["medicines"]),
            }
        )

    @app.get("/api/prescriptions")
    @login_required
    def get_prescriptions():
        rows = list_prescriptions(user_id=g.current_user["id"])
        items = []
        for row in rows:
            item = dict(row)
            item["original_image_url"] = _to_public_url(item["original_image_path"])
            item["processed_image_url"] = _to_public_url(item["processed_image_path"])
            items.append(item)
        return jsonify({"success": True, "prescriptions": items})

    @app.get("/api/prescriptions/<int:prescription_id>")
    @login_required
    def get_prescription(prescription_id: int):
        detail = get_prescription_detail(prescription_id, user_id=g.current_user["id"])
        if not detail:
            return _error_response("NOT_FOUND", f"Prescription {prescription_id} not found.", 404)

        rx = detail["prescription"]
        return jsonify(
            {
                "success": True,
                "prescription": {
                    **rx,
                    "original_image_url": _to_public_url(rx["original_image_path"]),
                    "processed_image_url": _to_public_url(rx["processed_image_path"]),
                },
                "medicines": _attach_medicine_info(detail["medicines"]),
                "disclaimer": Config.MEDICAL_DISCLAIMER,
            }
        )

    @app.delete("/api/prescriptions/<int:prescription_id>")
    @login_required
    def remove_prescription(prescription_id: int):
        deleted = delete_prescription(prescription_id, user_id=g.current_user["id"])
        if not deleted:
            return _error_response("NOT_FOUND", f"Prescription {prescription_id} not found.", 404)

        for key in ("original_image_path", "processed_image_path"):
            rel_path = deleted.get(key)
            if rel_path:
                (BASE_DIR / rel_path).unlink(missing_ok=True)

        return jsonify({"success": True, "deleted_id": prescription_id})

    @app.get("/api/medicines/search")
    def search_medicines():
        query = request.args.get("q", "")
        results = search_medicines_catalog(query, limit=20)
        return jsonify({"success": True, "count": len(results), "medicines": results})

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
