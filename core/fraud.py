"""Unified fraud engine.

Kept from Repo A: generic field-mismatch loop over the comparison matrix,
    income-vs-credits reality check, missing-document penalties, and the
    real confidence formula (doc count + extraction quality + consistency).
Kept from Repo B: intra-document multi-value contradictions (two PANs in
    one file), amount-spread reality check, metadata warning penalties.
Fixed: Repo B set underwriter confidence = fraud score (a bug — a clean
    application reported "0% confidence").
New in v2: GSTIN↔PAN embedded cross-validation (chars 3–12 of a GSTIN
    are the holder's PAN), duplicate-file detection penalty.
"""

from .entities import clean_number
from .forensics import find_duplicates

HIGH_RISK_FIELDS = {"pan", "aadhaar", "accountnumber", "gstin",
                    "passport", "licensenumber"}


def _finding(title, description, severity, points, category):
    return {"title": title, "description": description,
            "severity": severity, "points": points, "category": category}


def build_comparison(documents: list) -> dict:
    """field -> {documentType: value} matrix (from Repo A)."""
    comparison = {}
    for doc in documents:
        for key, value in doc["entities"]["fields"].items():
            comparison.setdefault(key, {})[doc["documentType"]] = value
    return comparison


def run_fraud_engine(documents: list, metadata_results: dict) -> dict:
    findings = []
    comparison = build_comparison(documents)

    # 1. Cross-document field mismatches (Repo A's generic loop)
    for field, docs in comparison.items():
        values = [str(v).strip() for v in docs.values() if str(v).strip()]
        if len(set(values)) <= 1:
            continue
        high = field.lower() in HIGH_RISK_FIELDS
        findings.append(_finding(
            f"{field[0].upper() + field[1:]} Mismatch",
            f"'{field}' differs across documents: "
            + " vs ".join(sorted(set(values))[:4]),
            "high" if high else "medium",
            25 if high else 12,
            "Identity" if field.lower() in
            {"name", "pan", "aadhaar", "dob", "passport"} else
            ("GST" if field.lower() == "gstin" else "Financial"
             if field.lower() in {"annualincome", "credits", "balance",
                                  "salary", "businessrevenue"}
             else "Identity"),
        ))

    # 2. Intra-document contradictions (Repo B's insight A missed)
    for doc in documents:
        ents = doc["entities"]
        if len(ents["pans"]) > 1:
            findings.append(_finding(
                "Multiple PANs In One Document",
                f"{doc['filename']} contains {len(ents['pans'])} different "
                f"PANs: {', '.join(ents['pans'])}",
                "high", 30, "Identity"))
        if len(ents["gstins"]) > 1:
            findings.append(_finding(
                "Multiple GSTINs In One Document",
                f"{doc['filename']} contains multiple GSTINs: "
                f"{', '.join(ents['gstins'])}",
                "high", 25, "GST"))

    # 3. NEW: GSTIN ↔ PAN embedded validation
    all_pans = {p for d in documents for p in d["entities"]["pans"]}
    all_gstins = {g for d in documents for g in d["entities"]["gstins"]}
    for gstin in all_gstins:
        embedded_pan = gstin[2:12]
        if all_pans and embedded_pan not in all_pans:
            findings.append(_finding(
                "GSTIN Does Not Match PAN",
                f"GSTIN {gstin} embeds PAN {embedded_pan}, which does not "
                f"match any PAN found in the documents "
                f"({', '.join(sorted(all_pans))}). A genuine GSTIN always "
                f"contains the holder's PAN in characters 3–12.",
                "high", 30, "GST"))

    # 4. Income vs bank credits reality check (Repo A)
    income = credits = None
    for doc in documents:
        f = doc["entities"]["fields"]
        income = clean_number(f.get("annualIncome")) or income
        credits = clean_number(f.get("credits")) or credits
    if income and credits:
        if income > credits * 2:
            findings.append(_finding(
                "Declared Income Exceeds Bank Reality",
                f"Declared income ₹{income:,} is more than double the bank "
                f"credits ₹{credits:,}.",
                "high", 25, "Financial"))
        elif credits > income * 2:
            findings.append(_finding(
                "Unexplained Cash Flow",
                f"Bank credits ₹{credits:,} far exceed declared income "
                f"₹{income:,}.",
                "medium", 18, "Financial"))

    # 5. Amount spread check (Repo B) — only when reality check above
    #    couldn't run (needs labelled fields)
    if not (income and credits):
        values = []
        for doc in documents:
            for amt in doc["entities"]["amounts"]:
                v = clean_number(amt)
                if v and v > 1000:
                    values.append(v)
        if len(values) >= 2 and min(values) > 0 \
                and max(values) / min(values) >= 100:
            findings.append(_finding(
                "Financial Reality Spread",
                f"Amounts across documents span ₹{min(values):,} to "
                f"₹{max(values):,} — an unusually wide range.",
                "medium", 15, "Financial"))

    # 6. Missing critical items (Repo A)
    if not all_pans:
        findings.append(_finding("PAN Missing",
                                 "No PAN found in any document.",
                                 "medium", 10, "Identity"))
    if not any(d["entities"]["fields"].get("aadhaar") for d in documents):
        findings.append(_finding("Aadhaar Missing",
                                 "No Aadhaar found in any document.",
                                 "medium", 10, "Identity"))
    if not any(d["documentType"] == "Bank Statement" for d in documents):
        findings.append(_finding("Bank Statement Missing",
                                 "No bank statement uploaded.",
                                 "medium", 10, "Financial"))

    # 7. Metadata forensics penalties (Repo B)
    for doc_name, result in metadata_results.items():
        for warning in result.get("warnings", []):
            low = warning.lower()
            if "modified after creation" in low:
                pts, sev = 20, "high"
            elif "suspicious metadata" in low:
                pts, sev = 15, "high"
            elif "missing pdf creation date" in low:
                pts, sev = 10, "medium"
            else:
                pts, sev = 5, "low"
            findings.append(_finding(
                "Metadata Warning", f"{doc_name}: {warning}", sev, pts,
                "Metadata"))

    # 8. NEW: duplicate file detection
    for a, b in find_duplicates(metadata_results):
        findings.append(_finding(
            "Duplicate Document Detected",
            f"'{a}' and '{b}' are byte-identical (same SHA-256) despite "
            f"different filenames.",
            "high", 25, "Metadata"))

    # -----------------------------------------------------------
    # Score, risk level, decision
    # -----------------------------------------------------------
    score = min(sum(f["points"] for f in findings), 100)

    if score < 25:
        risk, decision = "LOW", "APPROVE"
    elif score < 50:
        risk, decision = "MEDIUM", "MANUAL REVIEW"
    elif score < 75:
        risk, decision = "HIGH", "MANUAL REVIEW"
    else:
        risk, decision = "CRITICAL", "REJECT / ESCALATE"

    # -----------------------------------------------------------
    # Analysis confidence (Repo A's formula — quality of the ANALYSIS,
    # independent of the fraud score; fixes Repo B's confidence bug)
    # -----------------------------------------------------------
    confidence = 60.0
    confidence += min(len(documents) * 5, 20)

    total_fields = sum(len(d["entities"]["fields"]) for d in documents)
    filled = sum(1 for d in documents
                 for v in d["entities"]["fields"].values()
                 if str(v).strip())
    if total_fields:
        confidence += (filled / total_fields) * 10

    consistent = total = 0
    for field, docs in comparison.items():
        vals = [str(v).strip() for v in docs.values() if str(v).strip()]
        if vals:
            total += 1
            consistent += len(set(vals)) == 1
    if total:
        confidence += (consistent / total) * 10

    ai_confidence = round(max(50, min(confidence, 99.0)), 1)

    if not findings:
        findings.append(_finding(
            "No Major Issues",
            "TruthLens found no significant inconsistencies.",
            "success", 0, "Identity"))

    # -----------------------------------------------------------
    # Risk category breakdown (Repo B, capped)
    # -----------------------------------------------------------
    breakdown = {"Identity": 0, "GST": 0, "Financial": 0, "Metadata": 0}
    for f in findings:
        breakdown[f["category"]] = min(
            breakdown[f["category"]] + f["points"], 100)

    return {
        "fraudScore": score,
        "risk": risk,
        "decision": decision,
        "aiConfidence": ai_confidence,
        "findings": findings,
        "comparison": comparison,
        "riskBreakdown": breakdown,
    }
