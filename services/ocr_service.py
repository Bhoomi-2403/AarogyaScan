"""Hybrid OCR, Gemini AI extraction, offline regex fallback, and medicine fuzzy matching."""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytesseract
from PIL import Image
from rapidfuzz import fuzz

from config import Config
from database import fetch_all_medicine_info

logger = logging.getLogger(__name__)

# Indian prescription shorthand mappings
FREQUENCY_EXPANSIONS = {
    "OD": "Once daily (OD)",
    "QD": "Once daily (QD)",
    "BD": "Twice daily (BD)",
    "BID": "Twice daily (BID)",
    "TDS": "Three times daily (TDS)",
    "TID": "Three times daily (TID)",
    "QID": "Four times daily (QID)",
    "HS": "At bedtime (HS)",
    "SOS": "As needed (SOS)",
    "PRN": "As needed (PRN)",
    "STAT": "Immediately (STAT)",
    "1-0-1": "Twice daily — Morning & Night (1-0-1)",
    "1-1-1": "Three times daily — Morning, Afternoon & Night (1-1-1)",
    "1-0-0": "Once daily — Morning (1-0-0)",
    "0-1-0": "Once daily — Afternoon (0-1-0)",
    "0-0-1": "Once daily — Night (0-0-1)",
    "1-1-0": "Twice daily — Morning & Afternoon (1-1-0)",
    "0-1-1": "Twice daily — Afternoon & Night (0-1-1)",
}

INSTRUCTION_EXPANSIONS = {
    "AC": "Before meals (AC)",
    "PC": "After meals (PC)",
    "HS": "At bedtime (HS)",
    "BBF": "Before breakfast",
    "ABF": "After breakfast",
}

STRENGTH_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:mg|ml|mcg|gm|g|iu|%)\b", re.IGNORECASE)
DURATION_RE = re.compile(
    r"(?:\b(?:for|x)\s*)?(\d+)\s*(days?|d|weeks?|wks?|months?|mos?)\b",
    re.IGNORECASE,
)
FREQ_PATTERN_RE = re.compile(
    r"\b(1-0-1|1-1-1|1-0-0|0-1-0|0-0-1|1-1-0|0-1-1|OD|QD|BD|BID|TDS|TID|QID|HS|SOS|PRN|STAT)\b",
    re.IGNORECASE,
)
DOSAGE_PREFIX_RE = re.compile(
    r"^\s*(?:tab(?:let)?s?\.?|cap(?:sule)?s?\.?|syp\.?|syrup|inj(?:ection)?\.?|drop(?:s)?|oint(?:ment)?|gel|cream|susp(?:ension)?)\b",
    re.IGNORECASE,
)
DOSAGE_FORM_WORDS = {
    "tab": "1 tablet",
    "tablet": "1 tablet",
    "tablets": "1 tablet",
    "cap": "1 capsule",
    "capsule": "1 capsule",
    "capsules": "1 capsule",
    "syp": "5 ml syrup",
    "syrup": "5 ml syrup",
    "inj": "As directed (Injection)",
    "injection": "As directed (Injection)",
    "drop": "Drops as directed",
    "drops": "Drops as directed",
}


def run_tesseract_ocr(image_path: Path) -> Dict[str, Any]:
    """Run local Tesseract OCR on the preprocessed image without crashing if unavailable."""
    if Config.TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = Config.TESSERACT_CMD

    try:
        with Image.open(image_path) as img:
            raw_text = pytesseract.image_to_string(img, config="--psm 6")
        return {
            "available": True,
            "raw_ocr_text": raw_text.strip(),
            "error": None,
        }
    except pytesseract.TesseractNotFoundError:
        logger.warning("Tesseract binary not found. Proceeding without local OCR text.")
        return {
            "available": False,
            "raw_ocr_text": "",
            "error": "Tesseract OCR executable was not found on this machine.",
        }
    except Exception as exc:
        logger.exception("Unexpected Tesseract OCR error: %s", exc)
        return {
            "available": False,
            "raw_ocr_text": "",
            "error": str(exc),
        }


def _has_valid_gemini_key() -> bool:
    """Return True if a non-placeholder Gemini API key is configured."""
    key = Config.GEMINI_API_KEY
    return bool(key) and key != "your_free_ai_studio_key_here"


def _strip_json_fences(raw_text: str) -> str:
    """Remove markdown code fences around JSON output if returned by an LLM."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _normalize_medicine_item(item: Dict[str, Any], default_confidence: int = 75) -> Dict[str, Any]:
    """Clamp confidence, standardize strings, and enforce needs_review rules."""
    raw_conf = item.get("confidence", default_confidence)
    try:
        parsed_conf = float(raw_conf)
        if 0.0 < parsed_conf < 1.0:
            parsed_conf *= 100.0
        confidence = int(round(parsed_conf))
    except (TypeError, ValueError):
        confidence = default_confidence
    confidence = max(0, min(100, confidence))

    medicine_name = str(item.get("medicine_name", "")).strip()
    strength = str(item.get("strength", "")).strip()
    dosage = str(item.get("dosage", "")).strip()
    frequency = str(item.get("frequency", "")).strip()
    duration = str(item.get("duration", "")).strip()
    instructions = str(item.get("instructions", "")).strip()

    explicit_review = bool(item.get("needs_review", False))
    needs_review = explicit_review or confidence < Config.CONFIDENCE_REVIEW_THRESHOLD or not medicine_name

    return {
        "medicine_name": medicine_name or "Unreadable Medicine",
        "strength": strength,
        "dosage": dosage,
        "frequency": frequency,
        "duration": duration,
        "instructions": instructions,
        "confidence": confidence,
        "needs_review": needs_review,
    }


def _extract_with_gemini(image_path: Path, raw_ocr_text: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Call Google GenAI SDK with primary + fallback models to parse the prescription."""
    if not _has_valid_gemini_key():
        return None, "GEMINI_API_KEY not configured"

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        return None, f"google-genai package not installed: {exc}"

    client = genai.Client(api_key=Config.GEMINI_API_KEY)
    image_bytes = image_path.read_bytes()
    suffix = image_path.suffix.lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    mime_type = mime_map.get(suffix, "image/jpeg")

    prompt = (
        "You are an expert medical prescription digitization assistant for Indian clinical prescriptions.\n"
        "Analyze the attached prescription image and the baseline Tesseract OCR hint below.\n"
        "Return ONLY valid JSON matching this exact structure:\n"
        "{\n"
        '  "patient_name": "string or empty string",\n'
        '  "doctor_name": "string or empty string",\n'
        '  "medicines": [\n'
        "    {\n"
        '      "medicine_name": "string",\n'
        '      "strength": "string (e.g. 650 mg, 500 mg) or empty",\n'
        '      "dosage": "string (e.g. 1 tablet, 5 ml) or empty",\n'
        '      "frequency": "string expanding Indian shorthand like OD->Once daily (OD), BD->Twice daily (BD), TDS->Three times daily (TDS), QID->Four times daily (QID), HS->At bedtime (HS), SOS->As needed (SOS), 1-0-1->Twice daily (1-0-1), 1-1-1->Three times daily (1-1-1)",\n'
        '      "duration": "string (e.g. 5 days) or empty",\n'
        '      "instructions": "string (e.g. After food, Before breakfast) or empty",\n'
        '      "confidence": 0-100 integer,\n'
        '      "needs_review": true or false\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "Rules:\n"
        "- Never invent medicines not visible in the prescription.\n"
        "- Set needs_review to true whenever confidence < 80 or handwriting is ambiguous.\n"
        "- This is strictly for digitization; do not add diagnosis or commentary.\n\n"
        f"Baseline Tesseract OCR hint:\n{raw_ocr_text or '(empty)'}"
    )

    models_to_try = [Config.GEMINI_MODEL]
    if Config.GEMINI_FALLBACK_MODEL and Config.GEMINI_FALLBACK_MODEL != Config.GEMINI_MODEL:
        models_to_try.append(Config.GEMINI_FALLBACK_MODEL)

    last_error = None
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json",
                ),
            )
            payload_text = _strip_json_fences(response.text or "")
            parsed = json.loads(payload_text)
            medicines = [
                _normalize_medicine_item(med, default_confidence=85)
                for med in parsed.get("medicines", [])
                if isinstance(med, dict)
            ]
            return {
                "patient_name": str(parsed.get("patient_name", "")).strip(),
                "doctor_name": str(parsed.get("doctor_name", "")).strip(),
                "medicines": medicines,
                "extraction_method": f"gemini:{model_name}",
            }, None
        except Exception as exc:
            logger.warning("Gemini model %s failed: %s", model_name, exc)
            last_error = str(exc)

    return None, last_error or "Gemini extraction failed"


def _extract_offline_regex(raw_ocr_text: str) -> Dict[str, Any]:
    """Zero-cost offline regex parser over Tesseract OCR lines."""
    lines = [line.strip() for line in (raw_ocr_text or "").splitlines() if line.strip()]
    patient_name = ""
    doctor_name = ""
    medicines: List[Dict[str, Any]] = []

    skip_prefixes = ("rx", "date", "age", "sex", "gender", "address", "diagnosis", "notes")

    for line in lines:
        lower = line.lower()
        if lower.startswith(("patient", "name:")):
            patient_name = re.sub(r"^(?:patient(?:\s*name)?|name)\s*[:\-]\s*", "", line, flags=re.IGNORECASE).strip()
            continue
        if lower.startswith(("dr.", "dr ", "doctor")):
            doctor_name = re.sub(r"^(?:doctor(?:\s*name)?)\s*[:\-]\s*", "", line, flags=re.IGNORECASE).strip()
            continue
        if any(lower == p or lower.startswith(p + ":") for p in skip_prefixes):
            continue

        has_dosage_prefix = bool(DOSAGE_PREFIX_RE.search(line))
        strength_match = STRENGTH_RE.search(line)
        freq_match = FREQ_PATTERN_RE.search(line)
        duration_match = DURATION_RE.search(line)

        if not (has_dosage_prefix or strength_match or freq_match or duration_match):
            continue

        # Extract dosage form hint
        dosage = ""
        prefix_hit = DOSAGE_PREFIX_RE.search(line)
        if prefix_hit:
            token = prefix_hit.group(0).strip().rstrip(".").lower()
            dosage = DOSAGE_FORM_WORDS.get(token, "")

        strength = strength_match.group(0).strip() if strength_match else ""

        frequency = ""
        if freq_match:
            freq_key = freq_match.group(1).upper()
            frequency = FREQUENCY_EXPANSIONS.get(freq_key, freq_key)

        duration = ""
        if duration_match:
            num, unit = duration_match.group(1), duration_match.group(2).lower()
            unit_norm = "days" if unit.startswith("d") else ("weeks" if unit.startswith("w") else "months")
            duration = f"{num} {unit_norm}"

        instructions = _extract_instructions_from_line(line)

        # Strip matched tokens to isolate the medicine name cleanly
        name_candidate = DOSAGE_PREFIX_RE.sub("", line)
        for pattern in (STRENGTH_RE, FREQ_PATTERN_RE, DURATION_RE):
            name_candidate = pattern.sub(" ", name_candidate)
        name_candidate = re.sub(
            r"\b(?:after\s+food|before\s+food|after\s+meals?|before\s+meals?|before\s+breakfast|empty\s+stomach|at\s+bedtime|AC|PC|BBF|ABF)\b",
            " ",
            name_candidate,
            flags=re.IGNORECASE,
        )
        name_candidate = re.sub(r"[\|\[\]\(\),;:]+", " ", name_candidate)
        name_candidate = re.sub(r"\s{2,}", " ", name_candidate).strip(" -.")

        if not name_candidate:
            continue

        # Offline heuristic confidence strictly kept in 55-75 range and flagged for review
        score = 55
        if strength:
            score += 7
        if frequency:
            score += 7
        if duration:
            score += 6
        score = min(75, score)

        medicines.append(
            _normalize_medicine_item(
                {
                    "medicine_name": name_candidate,
                    "strength": strength,
                    "dosage": dosage or "As directed",
                    "frequency": frequency,
                    "duration": duration,
                    "instructions": instructions,
                    "confidence": score,
                    "needs_review": True,
                },
                default_confidence=60,
            )
        )

    return {
        "patient_name": patient_name,
        "doctor_name": doctor_name,
        "medicines": medicines,
        "extraction_method": "offline_regex",
    }


def _extract_instructions_from_line(line: str) -> str:
    """Detect common meal/timing instructions in a prescription line."""
    lower = line.lower()
    if "before breakfast" in lower or re.search(r"\bbbf\b", lower):
        return "Before breakfast"
    if "empty stomach" in lower:
        return "On an empty stomach"
    if "before food" in lower or "before meal" in lower or re.search(r"\bac\b", lower):
        return "Before food"
    if "after food" in lower or "after meal" in lower or re.search(r"\bpc\b", lower):
        return "After food"
    if "bedtime" in lower or re.search(r"\bhs\b", lower):
        return "At bedtime"
    return ""


def _score_medicine_record(query: str, record: Dict[str, Any]) -> int:
    """Compute best RapidFuzz similarity score between a query and a medicine_info row."""
    q_norm = query.strip().lower()
    if not q_norm:
        return 0

    candidates = [record["generic_name"]]
    candidates.extend([b.strip() for b in record["common_brands"].split(",") if b.strip()])

    best = 0
    for candidate in candidates:
        c_norm = candidate.lower()
        # Strip trailing strength digits like "650" only as an extra comparison aid
        score = max(
            fuzz.WRatio(q_norm, c_norm),
            fuzz.partial_ratio(q_norm, c_norm) if len(q_norm) >= 4 else 0,
        )
        if score > best:
            best = int(round(score))
    return best


def enrich_medicine_with_info(medicine_name: str, catalog: Optional[List[Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    """Fuzzy-match a medicine name against the local 40-medicine SQLite table."""
    if not medicine_name or medicine_name == "Unreadable Medicine":
        return None

    rows = catalog if catalog is not None else fetch_all_medicine_info()
    best_row = None
    best_score = 0

    for row in rows:
        score = _score_medicine_record(medicine_name, row)
        if score > best_score:
            best_score = score
            best_row = row

    if best_row and best_score >= Config.FUZZY_MATCH_THRESHOLD:
        return {
            "id": best_row["id"],
            "generic_name": best_row["generic_name"],
            "common_brands": best_row["common_brands"],
            "category": best_row["category"],
            "uses": best_row["uses"],
            "general_warnings": best_row["general_warnings"],
            "match_score": best_score,
        }
    return None


def search_medicines_catalog(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Search the local medicine_info catalog using substring + fuzzy ranking."""
    rows = fetch_all_medicine_info()
    q_clean = (query or "").strip().lower()
    if not q_clean:
        return rows[:limit]

    scored: List[Tuple[int, Dict[str, Any]]] = []
    for row in rows:
        haystack = f"{row['generic_name']} {row['common_brands']} {row['category']}".lower()
        if q_clean in haystack:
            score = 100
        else:
            score = _score_medicine_record(q_clean, row)
        if score >= 55:
            item = dict(row)
            item["match_score"] = score
            scored.append((score, item))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["generic_name"]))
    return [item for _, item in scored[:limit]]


def extract_and_enrich_prescription(
    original_image_path: Path,
    processed_image_path: Path,
) -> Dict[str, Any]:
    """Run Tesseract baseline, Gemini AI (with offline regex fallback), and fuzzy enrichment."""
    ocr_result = run_tesseract_ocr(processed_image_path)
    raw_ocr_text = ocr_result["raw_ocr_text"]

    # Prefer original image for Gemini vision (preserves color/contrast cues), with OCR text hint
    ai_result, ai_error = _extract_with_gemini(original_image_path, raw_ocr_text)
    if ai_result is not None:
        parsed = ai_result
        fallback_reason = None
    else:
        parsed = _extract_offline_regex(raw_ocr_text)
        fallback_reason = ai_error

    catalog = fetch_all_medicine_info()
    enriched_medicines = []
    for med in parsed["medicines"]:
        med_copy = dict(med)
        med_copy["medicine_info"] = enrich_medicine_with_info(med_copy["medicine_name"], catalog=catalog)
        enriched_medicines.append(med_copy)

    return {
        "patient_name": parsed["patient_name"],
        "doctor_name": parsed["doctor_name"],
        "raw_ocr_text": raw_ocr_text,
        "tesseract_available": ocr_result["available"],
        "tesseract_error": ocr_result["error"],
        "extraction_method": parsed["extraction_method"],
        "fallback_reason": fallback_reason,
        "medicines": enriched_medicines,
    }
