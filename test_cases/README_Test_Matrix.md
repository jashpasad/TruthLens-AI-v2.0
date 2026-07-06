# TruthLens AI — Test Case Document Sets

Every set below was run through the actual TruthLens v2.0 engine before
delivery; the results shown are verified outputs, not estimates. Upload
each folder's PDFs together as one applicant.

Your existing 6 realistic demo documents are the ninth case — the
"everything at once" CRITICAL set — and stay your grand finale.

---

## Test Matrix

| Set | Isolates | Verified result | Key finding |
|---|---|---|---|
| **A_Clean_Approve** (5 docs) | Baseline — no false positives | **0/100 · LOW · APPROVE** · Shadow 900 Prime · Synthetic 0% | No Major Issues |
| **B_Income_Inflation** (4 docs) | Financial reality check | **25/100 · MEDIUM · MANUAL REVIEW** | Declared Income Exceeds Bank Reality (₹48L declared vs ₹4.2L credits) |
| **C_GSTIN_PAN_Fraud** (4 docs) | GSTIN↔PAN embedded validation | **30/100 · MEDIUM · MANUAL REVIEW** | GSTIN Does Not Match PAN (+30) |
| **D_Tampered_Metadata** (4 docs) | Metadata forensics | **50/100 · HIGH · MANUAL REVIEW** | Canva producer ×2 + modified-after-creation (+50 total) |
| **E_Duplicate_Documents** (4 docs) | SHA-256 duplicate detection | **25/100 · MEDIUM · MANUAL REVIEW** | Duplicate Document Detected — two filenames, identical hash |
| **F_Intra_Document_Fraud** (3 docs) | Contradiction inside ONE file | **30/100 · MEDIUM · MANUAL REVIEW** | Multiple PANs In One Document |
| **G_Missing_Documents** (2 docs) | Completeness penalties | **30/100 · MEDIUM · MANUAL REVIEW** | PAN Missing + Aadhaar Missing + Bank Statement Missing |
| **H_Scanned_OCR** (3 docs) | OCR fallback path | **10/100 · LOW · APPROVE** | Scanned certificate extracted via **ocr** method (visible in Documents tab) |
| **Your realistic set** (6 docs) | Everything — synthetic borrower | CRITICAL · REJECT/ESCALATE | Grand finale |

## What each set proves (one line to say per set)

- **A** — "Clean applicants sail through: zero false positives, so this never slows down good business."
- **B** — "Identity is perfect here — only the money doesn't add up. Documents vs bank reality."
- **C** — "One character of domain knowledge: the GSTIN's embedded PAN doesn't match. String matching finds typos; domain knowledge finds fraud."
- **D** — "Content is flawless; the file itself confesses — made in Canva, modified after creation."
- **E** — "Same file, two names. The SHA-256 hash can't be fooled by a rename — this is how you catch document mills."
- **F** — "The fraud is inside a single document: two PANs in one certificate. Field-level extraction alone would miss it."
- **G** — "The system also scores what's absent — missing PAN, Aadhaar, bank statement each carry weight."
- **H** — "This certificate is a scanned image with no text layer. Watch the Documents tab: extraction method = OCR. Scans don't silently pass."

## Suggested demo order (if you have time for 3 sets)

1. **A_Clean_Approve** → establishes trust (no paranoia)
2. **C_GSTIN_PAN_Fraud** → the domain-intelligence wow moment in isolation
3. **Your 6 realistic docs** → CRITICAL finale where every signal fires together

Time-boxed to one extra set only? Use **D_Tampered_Metadata** — judges
love "the file itself confesses."

## Notes

- Every PDF carries the "DEMO DOCUMENT — NOT VALID FOR REAL BANKING USE"
  disclaimer, matching your existing realistic set.
- H_Scanned_OCR requires Tesseract on the deployment (your `packages.txt`
  already provides it on Streamlit Cloud).
- Set D's tampering is invisible in the content — only forensics sees it.
  Opening the PDF looks perfectly normal, which is exactly the point.
