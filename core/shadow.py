"""Shadow Credit Score — alternative 300–900 score for thin-file borrowers.

Reimplemented for v2 (Repo B's shadow_score.py was referenced but not
provided). Derived from four consistency factors, each 0–100, mapped
onto the familiar CIBIL-style 300–900 band so bankers read it instantly.
"""


def _factor_scores(fraud_result: dict) -> dict:
    factors = {"Identity": 100, "GST": 100, "Financial": 100,
               "Metadata": 100}
    for category, penalty in fraud_result["riskBreakdown"].items():
        factors[category] = max(0, 100 - penalty)
    return factors


def generate_shadow_credit_score(fraud_result: dict,
                                 documents: list) -> dict:
    factors = _factor_scores(fraud_result)

    # Weighted: identity matters most for synthetic-fraud detection
    weighted = (factors["Identity"] * 0.35
                + factors["Financial"] * 0.30
                + factors["GST"] * 0.15
                + factors["Metadata"] * 0.20)

    # Evidence bonus: more verifiable documents = more reliable score
    evidence_bonus = min(len(documents) * 2, 10)
    composite = min(weighted + evidence_bonus, 100)

    # Fraud-score haircut: category caps alone let a CRITICAL case land
    # in a decent band; the overall fraud score must drag it down.
    composite = max(0.0, composite - fraud_result["fraudScore"] * 0.5)

    shadow_score = int(300 + composite * 6)  # map 0–100 → 300–900

    if shadow_score >= 750:
        tier = "Prime"
    elif shadow_score >= 650:
        tier = "Near Prime"
    elif shadow_score >= 550:
        tier = "Subprime"
    else:
        tier = "High Risk"

    return {
        "shadow_score": shadow_score,
        "tier": tier,
        "identity_score": factors["Identity"],
        "gst_score": factors["GST"],
        "financial_score": factors["Financial"],
        "metadata_score": factors["Metadata"],
        "reality_consistency": round(composite),
    }
