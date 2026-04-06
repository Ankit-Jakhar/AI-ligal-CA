# document_processor/form_filler.py

# Form Filler — extracted data ko form fields mein map karta hai
# Multiple documents se data merge karta hai
# Conflicts detect karta hai — jaise name mismatch Aadhar vs PAN mein
# client_form.json template use karta hai — koi hardcoding nahi

import json
import logging
from pathlib import Path

from document_processor.doc_classifier import DocumentClassifier

logger = logging.getLogger(__name__)


class FormFiller:
    def __init__(self):
        # DocumentClassifier — document identify aur extract karta hai
        self.classifier = DocumentClassifier()

    def process_documents(
        self,
        file_paths: list[str],
        form_template: str = "client_form"
    ) -> dict:
        """
        Main method — multiple documents lo, form fill karo.

        file_paths    → uploaded documents ki list
                        ["uploads/aadhar.jpg", "uploads/pan.jpg"]
        form_template → kaunsa form fill karna hai
                        "client_form" → client_form.json load hogi

        Returns:
        {
            "form_name": "Add New Client",
            "filled_form": { "client_name": "Rajesh Kumar", ... },
            "confidence": { "client_name": 0.95, ... },
            "conflicts": [...],
            "missing": [...],
            "documents_processed": 2,
            "overall_confidence": 0.87
        }
        """
        logger.info(
            f"[FormFiller] Processing {len(file_paths)} documents "
            f"for template: {form_template}"
        )

        # Step 1 — Har document classify aur extract karo
        extracted_docs = []
        for path in file_paths:
            logger.info(f"[FormFiller] Classifying: {path}")
            result = self.classifier.classify_and_extract(path)

            if result.get("document_type") == "unknown":
                # Unknown document — skip karo lekin log karo
                logger.warning(f"[FormFiller] Unknown document skipped: {path}")
                continue

            if result.get("error"):
                # Error aaya — skip karo
                logger.error(f"[FormFiller] Error in {path}: {result['error']}")
                continue

            extracted_docs.append(result)
            logger.info(
                f"[FormFiller] Extracted from {result['document_type']} "
                f"— confidence: {result['confidence']}"
            )

        if not extracted_docs:
            return {
                "error": "Koi bhi document successfully process nahi hua",
                "filled_form": {},
                "confidence": {},
                "conflicts": [],
                "missing": [],
                "documents_processed": 0,
                "overall_confidence": 0.0
            }

        # Step 2 — Form template load karo
        template = self._load_template(form_template)
        if not template:
            return {"error": f"Template '{form_template}' nahi mila"}

        # Step 3 — Fields fill karo
        return self._fill_form(template, extracted_docs)

    def _load_template(self, template_name: str) -> dict | None:
        """
        Form template JSON load karo.
        templates/ folder se — jaise client_form.json
        """
        template_path = Path(
            f"document_processor/templates/{template_name}.json"
        )

        if not template_path.exists():
            logger.error(f"[FormFiller] Template nahi mila: {template_path}")
            return None

        try:
            return json.loads(template_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            logger.error(f"[FormFiller] Template JSON invalid: {e}")
            return None

    def _fill_form(self, template: dict, extracted_docs: list) -> dict:
        """
        Template ke har field ke liye extracted data se value dhundo.

        3 cases hote hain per field:
        1. Sirf ek document se mili    → seedha use karo
        2. Multiple documents se mili  → same hai ya conflict check karo
        3. Kisi se nahi mili           → missing mein daalo
        """
        filled_form = {}
        confidence = {}
        conflicts = []
        missing = []

        for field in template.get("fields", []):
            field_id = field["field_id"]

            # Auto fill nahi karna — skip karo
            # Email, Phone jaise fields manually bhare jayenge
            if not field.get("auto_fill", False):
                filled_form[field_id] = None
                confidence[field_id] = 0.0
                continue

            extraction_key = field.get("extraction_key")
            source_docs = field.get("source_documents", [])

            # Is field ke liye sare relevant documents mein value dhundo
            found_values = []
            for doc in extracted_docs:
                # Kya yeh document is field ke liye relevant hai?
                if doc["document_type"] in source_docs:
                    value = doc["extracted_data"].get(extraction_key)
                    if value and value != "null":
                        found_values.append({
                            "value": value,
                            "source": doc["document_type"],
                            "confidence": doc["confidence"]
                        })

            # ── Case 1: Koi value nahi mili ────────────────────────────
            if not found_values:
                missing.append({
                    "field_id": field_id,
                    "label": field["label"],
                    "reason": f"Not found in any of: {source_docs}"
                })
                filled_form[field_id] = None
                confidence[field_id] = 0.0

            # ── Case 2: Sirf ek document se mili ───────────────────────
            elif len(found_values) == 1:
                filled_form[field_id] = found_values[0]["value"]
                confidence[field_id] = found_values[0]["confidence"]

            # ── Case 3: Multiple documents se mili ─────────────────────
            else:
                # Same hai ya different?
                # Name comparison case-insensitive karo
                unique_values = list(set(
                    str(fv["value"]).lower().strip()
                    for fv in found_values
                ))

                if len(unique_values) == 1:
                    # Same value — best confidence wala use karo
                    best = max(found_values, key=lambda x: x["confidence"])
                    filled_form[field_id] = best["value"]
                    confidence[field_id] = best["confidence"]

                else:
                    # Conflict! — Aadhar aur PAN pe naam alag hai
                    # Advocate ko manually review karna padega
                    conflicts.append({
                        "field_id": field_id,
                        "label": field["label"],
                        "values": [
                            {
                                "value": fv["value"],
                                "source": fv["source"],
                                "confidence": fv["confidence"]
                            }
                            for fv in found_values
                        ],
                        "message": (
                            f"'{field['label']}' mismatch detected. "
                            f"Please verify manually."
                        )
                    })

                    # Highest confidence wala default use karo
                    # Lekin confidence penalty lagao — review zaroori hai
                    best = max(found_values, key=lambda x: x["confidence"])
                    filled_form[field_id] = best["value"]
                    confidence[field_id] = round(best["confidence"] * 0.6, 2)

        # Overall confidence calculate karo
        # Sirf auto_fill fields consider karo
        auto_fill_confidences = [
            v for k, v in confidence.items()
            if v > 0.0
        ]
        overall = (
            round(sum(auto_fill_confidences) / len(auto_fill_confidences), 2)
            if auto_fill_confidences else 0.0
        )

        result = {
            "form_name": template.get("form_name"),
            "form_id": template.get("form_id"),
            "filled_form": filled_form,
            "confidence": confidence,
            "conflicts": conflicts,       # Advocate ko review karna padega
            "missing": missing,           # Kaunse fields abhi bhi empty hain
            "documents_processed": len(extracted_docs),
            "overall_confidence": overall,

            # Summary — PHP frontend ke liye useful
            "summary": {
                "total_fields": len(template.get("fields", [])),
                "auto_filled": len([
                    f for f in template.get("fields", [])
                    if f.get("auto_fill") and filled_form.get(f["field_id"])
                ]),
                "conflicts_found": len(conflicts),
                "fields_missing": len(missing),
                "needs_review": len(conflicts) > 0
            }
        }

        logger.info(
            f"[FormFiller] Done — "
            f"filled: {result['summary']['auto_filled']} fields | "
            f"conflicts: {len(conflicts)} | "
            f"missing: {len(missing)} | "
            f"confidence: {overall}"
        )

        return result
# ```

# ---

# Flow yaad rakho —
# ```
# process_documents() call hota hai
#         ↓
# Har document → DocumentClassifier → identify + extract
#         ↓
# FormFiller → template load karta hai
#         ↓
# Har field ke liye value dhundta hai
#         ↓
# 3 cases: single value / same value / conflict
#         ↓
# Final result PHP ko jaata hai