# document_processor/doc_classifier.py

# Document Classifier — document dekh ke identify karta hai aur data extract karta hai
# Supports Gemini Vision (primary) + Anthropic Vision (fallback)
# Uses LiteLLM for multi-provider vision calls

import base64
import json
import logging
import re
from pathlib import Path
from typing import Any

import litellm
import os

from config.settings import settings

logger = logging.getLogger(__name__)


# Supported document types aur unse kya extract hoga
DOCUMENT_TYPES = {
    "aadhar_card": {
        "description": "Indian Aadhar Card issued by UIDAI — contains 12 digit UID number",
        "extracts": [
            "name", "aadhar_number", "dob", "gender", "address", "phone_number"
        ]
    },
    "pan_card": {
        "description": "Indian PAN Card issued by Income Tax Department — 10 char alphanumeric",
        "extracts": [
            "name", "pan_number", "dob", "father_name"
        ]
    },
    "passport": {
        "description": "Indian Passport — dark blue cover with Ashoka emblem, MRZ lines at bottom",
        "extracts": [
            "name", "passport_number", "dob", "nationality",
            "expiry_date", "place_of_birth", "address"
        ]
    },
    "gst_certificate": {
        "description": "GST Registration Certificate — contains 15 digit GSTIN",
        "extracts": [
            "business_name", "gstin", "registration_date",
            "address", "business_type"
        ]
    },
    "itr_acknowledgment": {
        "description": "Income Tax Return Acknowledgment — ITR-V form from IT department",
        "extracts": [
            "name", "pan_number", "assessment_year",
            "acknowledgment_number", "filing_date", "tax_payable"
        ]
    },
    "court_order": {
        "description": "Court Order or Judgment — official court letterhead with case number",
        "extracts": [
            "case_number", "court_name", "date",
            "petitioner", "respondent", "order_summary"
        ]
    },
    "vakalatnama": {
        "description": "Vakalatnama — legal authorization document signed by client for advocate",
        "extracts": [
            "client_name", "advocate_name", "case_number", "court_name", "date"
        ]
    },
    "legal_notice": {
        "description": "Legal Notice — formal legal communication sent before filing case",
        "extracts": [
            "sender_name", "recipient_name", "date", "subject", "demands"
        ]
    }
}


class DocumentClassifier:
    def __init__(self):
        google_key = os.getenv("GOOGLE_API_KEY", "")
        anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")

        if google_key:
            self._vision_model = "gemini/gemini-2.5-flash"
            self._api_key = google_key
            self._base_url = None
            logger.info("[DocClassifier] Using Gemini Vision")
        elif anthropic_key:
            self._vision_model = "anthropic/claude-sonnet-4-6"
            self._api_key = anthropic_key
            self._base_url = None
            logger.info("[DocClassifier] Using Anthropic Vision")
        else:
            self._vision_model = None
            self._api_key = None
            self._base_url = None
            logger.warning("[DocClassifier] No vision API key set")

    def classify_and_extract(self, file_path: str) -> dict:
        """
        Main method — ek call mein document identify + data extract.
        """
        logger.info(f"[DocClassifier] Processing: {file_path}")

        file_content = self._prepare_file(file_path)
        if not file_content:
            return {
                "document_type": "unknown",
                "confidence": 0.0,
                "extracted_data": {},
                "error": "File read nahi ho saki"
            }

        return self._process_with_claude(file_content)

    def _prepare_file(self, file_path: str) -> dict | None:
        """File ko base64 encode karo — image ya PDF."""
        path = Path(file_path)

        if not path.exists():
            logger.error(f"[DocClassifier] File nahi mili: {file_path}")
            return None

        suffix = path.suffix.lower()

        image_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp"
        }

        if suffix in image_types:
            with open(file_path, "rb") as f:
                data = base64.standard_b64encode(f.read()).decode("utf-8")
            return {
                "type": "image",
                "media_type": image_types[suffix],
                "data": data
            }
        elif suffix == ".pdf":
            with open(file_path, "rb") as f:
                data = base64.standard_b64encode(f.read()).decode("utf-8")
            return {
                "type": "pdf",
                "media_type": "application/pdf",
                "data": data
            }
        else:
            logger.error(f"[DocClassifier] Unsupported format: {suffix}")
            return None

    def _process_with_claude(self, file_content: dict) -> dict:
        """Vision API — document identify + data extract."""
        if not self._vision_model or not self._api_key:
            return {
                "document_type": "unknown",
                "confidence": 0.0,
                "extracted_data": {},
                "validation_flags": [],
                "error": "No vision API key configured"
            }

        doc_types_description = "\n".join([
            f"- {dtype}: {info['description']}"
            for dtype, info in DOCUMENT_TYPES.items()
        ])

        image_content = {
            "type": "image_url",
            "image_url": {
                "url": f"data:{file_content['media_type']};base64,{file_content['data']}"
            }
        }

        prompt = f"""Analyze this document. Two tasks:

1. IDENTIFY: Which type?
{doc_types_description}
- unknown: if cannot determine

2. EXTRACT: All visible information.

Rules: null for missing fields, dates as YYYY-MM-DD, never guess values.

Return ONLY valid JSON, no markdown, no code blocks:
{{
    "document_type": "type",
    "confidence": 0.0,
    "extracted_data": {{"field": "value or null"}},
    "validation_flags": ["issues if any"]
}}"""

        try:
            params: dict[str, Any] = {
                "model": self._vision_model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            image_content,
                            {"type": "text", "text": prompt}
                        ]
                    }
                ],
                "max_tokens": 2000,
                "api_key": self._api_key,
            }
            if self._base_url:
                params["base_url"] = self._base_url

            response = litellm.completion(**params)
            raw = response.choices[0].message.content or ""
            logger.debug(f"[DocClassifier] Raw response: {raw[:200]}...")
            return self._parse_response(raw)

        except Exception as e:
            logger.error(f"[DocClassifier] Vision call failed: {e}")
            return {
                "document_type": "unknown",
                "confidence": 0.0,
                "extracted_data": {},
                "validation_flags": [],
                "error": str(e)
            }

    def _parse_response(self, raw: str) -> dict:
        """
        Robust JSON parser — handles multiple edge cases:
        1. ```json ... ``` wrapper
        2. Extra text before/after JSON
        3. Truncated JSON (tries to fix)
        4. Direct JSON without wrapper
        """
        if not raw or not raw.strip():
            logger.error("[DocClassifier] Empty response")
            return self._error_result("Empty response from vision model")

        cleaned = raw.strip()

        # ── Strategy 1: Direct JSON parse ───────────────
        if cleaned.startswith("{"):
            result = self._try_parse(cleaned)
            if result:
                return self._validate_result(result)

        # ── Strategy 2: Extract from ```json ``` block ──
        # Regex: find content between ```json and ```
        code_block = re.search(
            r"```(?:json)?\s*\n?(.*?)\n?\s*```",
            cleaned,
            re.DOTALL,
        )
        if code_block:
            block_content = code_block.group(1).strip()
            result = self._try_parse(block_content)
            if result:
                return self._validate_result(result)

        # ── Strategy 3: Find first { to last } ──────────
        # LLM ne extra text likh diya before/after JSON
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")

        if first_brace != -1 and last_brace > first_brace:
            json_str = cleaned[first_brace:last_brace + 1]
            result = self._try_parse(json_str)
            if result:
                return self._validate_result(result)

        # ── Strategy 4: Truncated JSON — try to fix ─────
        # Agar JSON cut ho gaya toh close karne ki koshish karo
        if first_brace != -1:
            partial = cleaned[first_brace:]
            fixed = self._fix_truncated_json(partial)
            if fixed:
                result = self._try_parse(fixed)
                if result:
                    logger.warning(
                        "[DocClassifier] Parsed truncated JSON — "
                        "some fields may be incomplete"
                    )
                    result.setdefault("validation_flags", []).append(
                        "Response was truncated — some fields may be missing"
                    )
                    return self._validate_result(result)

        # ── All strategies failed ───────────────────────
        logger.error(
            f"[DocClassifier] All parse strategies failed. "
            f"Raw (first 300 chars): {raw[:300]}"
        )
        return self._error_result("JSON parse error — all strategies failed")

    def _try_parse(self, text: str) -> dict | None:
        """Safe JSON parse — returns None on failure."""
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return None

    def _fix_truncated_json(self, partial: str) -> str | None:
        """
        Truncated JSON fix karne ki koshish karo.
        Open braces/brackets count karo aur close karo.
        """
        try:
            # Incomplete string close karo
            in_string = False
            escape_next = False

            for char in partial:
                if escape_next:
                    escape_next = False
                    continue
                if char == "\\":
                    escape_next = True
                    continue
                if char == '"':
                    in_string = not in_string

            # Agar string open hai toh close karo
            if in_string:
                partial += '"'

            # Open braces/brackets close karo
            open_braces = partial.count("{") - partial.count("}")
            open_brackets = partial.count("[") - partial.count("]")

            # Trailing comma remove karo
            partial = partial.rstrip().rstrip(",")

            # Close everything
            partial += "]" * max(0, open_brackets)
            partial += "}" * max(0, open_braces)

            return partial

        except Exception:
            return None

    def _validate_result(self, result: dict) -> dict:
        """Result validate karo — document_type aur confidence check."""
        if result.get("document_type") not in DOCUMENT_TYPES:
            if result.get("document_type") != "unknown":
                logger.warning(
                    f"[DocClassifier] Unrecognized type: "
                    f"{result.get('document_type')}"
                )
            result["document_type"] = "unknown"

        confidence = float(result.get("confidence", 0.0))
        result["confidence"] = max(0.0, min(1.0, confidence))

        result.setdefault("extracted_data", {})
        result.setdefault("validation_flags", [])

        logger.info(
            f"[DocClassifier] Identified: {result['document_type']} "
            f"| confidence: {result['confidence']}"
        )

        return result

    def _error_result(self, error: str) -> dict:
        """Standard error response."""
        return {
            "document_type": "unknown",
            "confidence": 0.0,
            "extracted_data": {},
            "validation_flags": ["Parse failed"],
            "error": error
        }
# ```

# ---

# File ka kaam clear hai —
# ```
# File aati hai (image/PDF)
#       ↓
# Base64 encode hoti hai
#       ↓
# Claude Vision ko bhejte hain
#       ↓
# Claude document type identify karta hai
#       ↓
# Relevant data extract karta hai
#       ↓
# Clean JSON return hota hai