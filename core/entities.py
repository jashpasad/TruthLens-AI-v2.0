"""Entity extraction — the merge point of both repos.

Repo A: rich set of NAMED fields (income, credits, balance, loan amount,
        property value...) → enables the cross-document comparison matrix
        and the income-vs-credits reality check.
Repo B: MULTI-VALUE lists (all PANs / GSTINs / amounts in a doc) →
        catches a single document that contains two different PANs,
        which A's first-match-only extractor silently missed.

v2 does both. Also fixes A's bug where the pattern r"Name[:\\s]*(.*)"
greedily matched "Business Name" and "Account Holder Name" lines.
"""

import re


def _clean(value: str) -> str:
    value = re.sub(r"\s+", " ", str(value).replace("\n", " "))
    return value.strip(" :-")


def _unique(items) -> list:
    out = []
    for item in items:
        item = _clean(item)
        if item and item not in out:
            out.append(item)
    return out


def _find_first(patterns, text) -> str:
    if isinstance(patterns, str):
        patterns = [patterns]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if m:
            return _clean(m.group(1))
    return ""


# ---------------------------------------------------------------
# Multi-value extractors (from Repo B)
# ---------------------------------------------------------------

PAN_RE = r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"
GSTIN_RE = r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"
AADHAAR_RE = r"\b\d{4}\s?\d{4}\s?\d{4}\b"
IFSC_RE = r"\b[A-Z]{4}0[A-Z0-9]{6}\b"


def extract_all_pans(text):
    return _unique(re.findall(PAN_RE, text.upper()))


def extract_all_gstins(text):
    return _unique(re.findall(GSTIN_RE, text.upper()))


def extract_all_amounts(text):
    patterns = [
        r"(?:₹|Rs\.?|INR)\s?\d{1,3}(?:,\d{2,3})*(?:\.\d+)?",
        r"\b\d{1,3}(?:,\d{2,3})+(?:\.\d+)?\b",
    ]
    amounts = []
    for p in patterns:
        amounts.extend(re.findall(p, text, flags=re.IGNORECASE))
    return _unique(amounts)


def extract_all_dates(text):
    patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b",
    ]
    dates = []
    for p in patterns:
        dates.extend(re.findall(p, text))
    return _unique(dates)


# ---------------------------------------------------------------
# Line-anchored name/address extraction (from Repo B — safer than
# Repo A's greedy fallback regexes)
# ---------------------------------------------------------------

_NAME_KEYS = [
    "account holder name", "account holder", "applicant name",
    "customer name", "borrower name", "owner name",
    "property owner name", "employee name", "beneficiary name", "name",
]
_ADDR_KEYS = [
    "residential address", "permanent address", "communication address",
    "property address", "office address", "business address", "address",
]
_STOP_WORDS = ["pan", "gstin", "address", "date", "amount", "turnover",
               "bank", "loan", "property", "account", "mobile", "email"]


def _line_values(text, keywords, min_check):
    values = []
    for line in text.split("\n"):
        original = line.strip()
        lower = original.lower()
        for key in keywords:
            if lower.startswith(key):
                parts = re.split(r":|-", original, maxsplit=1)
                if len(parts) > 1:
                    value = _clean(parts[1])
                    for stop in _STOP_WORDS:
                        value = re.split(r"\b" + re.escape(stop) + r"\b",
                                         value, flags=re.IGNORECASE)[0]
                    value = _clean(value)
                    if min_check(value):
                        values.append(value.title())
                break  # longest matching keyword wins; don't re-match "name"
    return _unique(values)


def extract_names(text):
    return _line_values(text, _NAME_KEYS,
                        lambda v: len(v.split()) >= 2)


def extract_addresses(text):
    return _line_values(text, _ADDR_KEYS,
                        lambda v: len(v) >= 8)


# ---------------------------------------------------------------
# Named-field extraction (from Repo A) — powers the comparison matrix
# ---------------------------------------------------------------

_AMOUNT = r"[:\s]*(?:Rs\.?|₹|INR)?\s*([0-9,]+)"


def extract_fields(text: str) -> dict:
    names = extract_names(text)
    addresses = extract_addresses(text)

    fields = {
        "name": names[0] if names else "",
        "address": addresses[0] if addresses else "",
        "pan": _find_first(PAN_RE.replace(r"\b", r"\b(", 1) + ")", text)
                or (extract_all_pans(text)[0] if extract_all_pans(text) else ""),
        "aadhaar": _find_first(r"(\d{4}\s?\d{4}\s?\d{4})", text),
        "gstin": _find_first([r"GSTIN[:\s]*([A-Z0-9]{15})",
                              r"GST No[:\s]*([A-Z0-9]{15})"], text),
        "passport": _find_first([r"Passport Number[:\s]*([A-Z0-9]+)",
                                 r"Passport No[:\s]*([A-Z0-9]+)"], text),
        "phone": _find_first(r"(\+91[- ]?\d{10}|\b\d{10}\b)", text),
        "email": _find_first(
            r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", text),
        "accountNumber": _find_first([r"Account Number[:\s]*([\w\-Xx*]+)",
                                      r"A/C Number[:\s]*([\w\-Xx*]+)"], text),
        "ifsc": _find_first("(" + IFSC_RE + ")", text),
        "balance": _find_first([
            r"Average Monthly Balance" + _AMOUNT,
            r"Closing Balance" + _AMOUNT,
            r"Balance" + _AMOUNT], text),
        "credits": _find_first([
            r"Total Credits Last Year" + _AMOUNT,
            r"Total Credits" + _AMOUNT,
            r"Credits" + _AMOUNT], text),
        "annualIncome": _find_first([
            r"Certified Annual Income" + _AMOUNT,
            r"Annual Income" + _AMOUNT,
            r"Declared Income" + _AMOUNT,
            r"Gross Income" + _AMOUNT], text),
        "salary": _find_first([r"Monthly Salary" + _AMOUNT,
                               r"Salary" + _AMOUNT], text),
        "businessName": _find_first([r"Business Name[:\s]*(.*)",
                                     r"Company Name[:\s]*(.*)",
                                     r"Firm Name[:\s]*(.*)",
                                     r"Trade Name[:\s]*(.*)"], text),
        "licenseNumber": _find_first([r"Licen[cs]e Number[:\s]*(\S+)",
                                      r"Registration Number[:\s]*(\S+)",
                                      r"Certificate Number[:\s]*(\S+)"], text),
        "businessRevenue": _find_first([r"Business Revenue" + _AMOUNT,
                                        r"Annual Revenue" + _AMOUNT], text),
        "loanAmount": _find_first([r"Loan Amount" + _AMOUNT,
                                   r"Sanction Amount" + _AMOUNT], text),
        "propertyValue": _find_first([r"Property Value" + _AMOUNT,
                                      r"Market Value" + _AMOUNT], text),
        "employer": _find_first([r"Employer[:\s]*(.*)"], text),
        "dob": _find_first([r"Date of Birth[:\s]*(\S+)",
                            r"DOB[:\s]*(\S+)"], text),
        "issueDate": _find_first([r"Issue Date[:\s]*(\S+)"], text),
    }
    return {k: v for k, v in fields.items() if v}


def extract_entities(text: str) -> dict:
    """Full extraction: named fields + multi-value lists."""
    return {
        "fields": extract_fields(text),
        "names": extract_names(text),
        "addresses": extract_addresses(text),
        "pans": extract_all_pans(text),
        "gstins": extract_all_gstins(text),
        "amounts": extract_all_amounts(text),
        "dates": extract_all_dates(text),
    }


def clean_number(value):
    if not value:
        return None
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else None
