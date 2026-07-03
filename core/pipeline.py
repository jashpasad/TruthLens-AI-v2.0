"""Analysis pipeline — one call runs the entire investigation.

Repo A buried orchestration inside a FastAPI route; Repo B scattered it
across the Streamlit script (recomputed on every rerun). v2 isolates it
here so the UI layer stays thin and results are cacheable.
"""

from .classifier import detect_document
from .entities import extract_entities
from .extraction import extract_text
from .forensics import check_pdf_metadata, completeness_checks
from .fraud import run_fraud_engine
from .shadow import generate_shadow_credit_score
from .synthetic import calculate_synthetic_borrower_probability


def analyze_documents(file_paths: list) -> dict:
    documents = []
    metadata_results = {}

    for path in file_paths:
        filename = path.split("/")[-1]
        extraction = extract_text(path)
        text = extraction["text"]

        doc_type = detect_document(filename, text)
        entities = extract_entities(text)
        metadata = check_pdf_metadata(path)
        completeness = completeness_checks(text, doc_type)

        metadata_results[filename] = metadata
        documents.append({
            "filename": filename,
            "documentType": doc_type,
            "text": text,
            "extraction": extraction,
            "entities": entities,
            "completeness": completeness,
        })

    # Merged applicant profile (first non-empty value per field — Repo A)
    applicant = {}
    for doc in documents:
        for key, value in doc["entities"]["fields"].items():
            applicant.setdefault(key, value)

    fraud = run_fraud_engine(documents, metadata_results)
    shadow = generate_shadow_credit_score(fraud, documents)
    synthetic = calculate_synthetic_borrower_probability(fraud, shadow)

    return {
        "documents": documents,
        "applicant": applicant,
        "metadata": metadata_results,
        "fraud": fraud,
        "shadow": shadow,
        "synthetic": synthetic,
    }
