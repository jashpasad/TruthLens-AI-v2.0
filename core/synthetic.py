"""Synthetic Borrower Probability — likelihood the applicant profile is
stitched together from multiple real/fake identities.

Reimplemented for v2 (Repo B's synthetic_borrower.py was referenced but
not provided). Signals weighted by how diagnostic they are of identity
stitching specifically, rather than general sloppiness.
"""

_IDENTITY_TITLES = {"Name Mismatch", "Pan Mismatch", "PAN Mismatch",
                    "Aadhaar Mismatch", "Dob Mismatch",
                    "Multiple PANs In One Document",
                    "GSTIN Does Not Match PAN"}


def calculate_synthetic_borrower_probability(fraud_result: dict,
                                             shadow: dict) -> dict:
    probability = 0
    reasons = []

    for finding in fraud_result["findings"]:
        title = finding["title"]
        if title in _IDENTITY_TITLES or title.startswith(
                ("Name", "Pan", "PAN", "Aadhaar", "Dob", "GSTIN")):
            weight = 25 if finding["severity"] == "high" else 12
            probability += weight
            reasons.append(
                f"{title} (+{weight}%): {finding['description']}")
        elif title == "Duplicate Document Detected":
            probability += 15
            reasons.append(f"{title} (+15%): recycled document across "
                           f"identity claims.")
        elif finding["category"] == "Metadata" \
                and finding["severity"] == "high":
            probability += 8
            reasons.append(f"{title} (+8%): fabricated-document signal.")

    # Low identity consistency in the shadow score compounds the risk
    if shadow["identity_score"] < 50:
        probability += 10
        reasons.append("Identity consistency below 50% (+10%).")

    probability = min(probability, 97)

    if probability >= 70:
        label = "LIKELY SYNTHETIC"
    elif probability >= 40:
        label = "SUSPICIOUS"
    else:
        label = "GENUINE PROFILE"

    return {"probability": probability, "risk_label": label,
            "reasons": reasons}
