"""Document forensics.

Repo B's metadata checker (SHA-256 fingerprint, producer-tool detection,
creation/modification date comparison) — Repo A's "forensics" was two
string-contains checks, dropped. Repo A's completeness checks kept and
folded in. New in v2: cross-file duplicate detection via SHA-256.
"""

import hashlib
import os

import fitz

_SUSPICIOUS_PRODUCERS = ["word", "canva", "photoshop", "editor",
                         "gimp", "ilovepdf", "smallpdf", "sejda"]


def sha256_of(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def check_pdf_metadata(file_path: str) -> dict:
    result = {"sha256": sha256_of(file_path), "metadata": {}, "warnings": []}

    if os.path.splitext(file_path)[1].lower() != ".pdf":
        result["warnings"].append(
            "Metadata forensics currently supports PDF files only.")
        return result

    try:
        doc = fitz.open(file_path)
        metadata = doc.metadata or {}
        doc.close()
        result["metadata"] = metadata

        for key, value in metadata.items():
            if not value:
                continue
            low = str(value).lower()
            for kw in _SUSPICIOUS_PRODUCERS:
                if kw in low:
                    result["warnings"].append(
                        f"Suspicious metadata: {key} contains '{value}'")
                    break

        creation = metadata.get("creationDate")
        modified = metadata.get("modDate")
        if not creation:
            result["warnings"].append("Missing PDF creation date.")
        if creation and modified and creation != modified:
            result["warnings"].append("PDF was modified after creation.")

    except Exception as e:
        result["warnings"].append(f"Could not read metadata: {e}")

    return result


def completeness_checks(text: str, document_type: str) -> list:
    """Doc-level sanity checks (from Repo A, expanded)."""
    findings = []
    if len(text.strip()) < 50:
        findings.append("Very little readable text detected.")

    low = text.lower()
    if document_type == "PAN Card" and "income tax department" not in low:
        findings.append("PAN Card template appears incomplete.")
    if document_type == "Bank Statement":
        if "account number" not in low:
            findings.append("Account number missing from bank statement.")
        if "statement date" not in low and "statement period" not in low:
            findings.append("Statement date missing from bank statement.")
    if document_type == "GST Registration" and "gstin" not in low:
        findings.append("GSTIN missing from GST registration.")
    return findings


def find_duplicates(metadata_results: dict) -> list:
    """NEW in v2: two 'different' documents with identical SHA-256 —
    a classic lazy-fraud pattern (same file renamed and re-uploaded)."""
    seen = {}
    duplicates = []
    for doc_name, result in metadata_results.items():
        digest = result["sha256"]
        if digest in seen:
            duplicates.append((seen[digest], doc_name))
        else:
            seen[digest] = doc_name
    return duplicates
