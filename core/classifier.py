"""Document type classification.

Repo A had the only classifier, but it was a first-match if-chain —
"business_loan_statement.pdf" would classify by whichever keyword the
code happened to check first. Rewritten as evidence scoring: every
filename and text signal votes, highest total wins.
"""

import os

# (document type, filename keywords, text keywords, text weight bonus)
_SIGNALS = [
    ("Bank Statement",
     ["bank statement", "bank_statement", "statement"],
     ["account holder", "ifsc", "closing balance", "statement date",
      "average monthly balance"]),
    ("PAN Card",
     ["pan"],
     ["income tax department", "permanent account number"]),
    ("Aadhaar",
     ["aadhaar", "aadhar"],
     ["aadhaar", "unique identification authority"]),
    ("Income Certificate",
     ["income"],
     ["income certificate", "certified annual income"]),
    ("Business License",
     ["business", "license", "licence"],
     ["business revenue", "license number", "licence number",
      "trade name"]),
    ("GST Registration",
     ["gst"],
     ["gstin", "goods and services tax"]),
    ("Loan Application",
     ["loan"],
     ["loan amount", "sanction amount", "loan application"]),
    ("Property Record",
     ["property"],
     ["property value", "market value", "sale deed"]),
    ("Salary Slip",
     ["salary", "payslip"],
     ["salary slip", "monthly salary", "gross salary", "net pay"]),
    ("Passport",
     ["passport"],
     ["passport", "republic of india"]),
]

FILENAME_WEIGHT = 3
TEXT_WEIGHT = 2


def detect_document(filename: str, text: str) -> str:
    fname = os.path.basename(filename).lower()
    body = text.lower()

    scores = {}
    for doc_type, fname_keys, text_keys in _SIGNALS:
        score = 0
        score += sum(FILENAME_WEIGHT for k in fname_keys if k in fname)
        score += sum(TEXT_WEIGHT for k in text_keys if k in body)
        if score:
            scores[doc_type] = score

    if not scores:
        return "Unknown"
    return max(scores, key=scores.get)
