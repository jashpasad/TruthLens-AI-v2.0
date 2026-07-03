# TruthLens AI v2.0 🛡️

Offline cross-document fraud detection for banking underwriting.
Built for the Canara Bank SuRaksha Cyber Hackathon 2.0.

Upload an applicant's loan document set (bank statement, PAN, income
certificate, GST registration, property record…) and TruthLens
reconstructs the applicant's financial reality, flags contradictions with
an evidence trail, and produces an underwriter-ready investigation report.

## Run locally

```bash
pip install -r requirements.txt
# OCR fallback for scanned documents (optional but recommended):
#   Ubuntu:  sudo apt install tesseract-ocr
#   Windows: install Tesseract-OCR to C:\Program Files\Tesseract-OCR
streamlit run app.py
```

## Deploy to Streamlit Community Cloud

Push this folder to GitHub and point Streamlit Cloud at `app.py`.
`packages.txt` (containing `tesseract-ocr`) makes OCR work on the cloud
runtime — no other configuration needed.

## Architecture

```
app.py                  # Streamlit UI only — no business logic
core/
  pipeline.py           # single entry point: analyze_documents(paths)
  extraction.py         # PDF text-layer → OCR fallback → image OCR
  classifier.py         # evidence-scored document type detection
  entities.py           # named fields + multi-value entity extraction
  forensics.py          # SHA-256, PDF metadata, duplicate detection
  fraud.py              # unified scoring engine + confidence + breakdown
  shadow.py             # Shadow Credit Score™ (300–900)
  synthetic.py          # Synthetic Borrower Probability™
  graph.py              # color-coded applicant trust graph
  report.py             # investigation report PDF
```

## Detection capabilities

| Signal | Example |
|---|---|
| Cross-document field mismatch | PAN differs between bank statement and income certificate |
| Intra-document contradiction | one file contains two different PANs |
| GSTIN ↔ PAN cross-validation | GSTIN chars 3–12 must equal the holder's PAN |
| Financial reality check | declared income ≫ actual bank credits |
| Metadata forensics | PDF produced by Canva/Photoshop, modified after creation |
| Duplicate detection | two "different" documents with identical SHA-256 |
| Missing-document penalties | no PAN / Aadhaar / bank statement in the set |

## v2.0 vs the original prototypes

- Single Streamlit deployment (v1-A needed FastAPI + Vercel, two services)
- Evidence-scored classifier (v1's first-match if-chain misclassified
  multi-keyword filenames)
- Dual-mode entity extraction: named fields for the comparison matrix
  **and** multi-value lists for intra-document contradictions
- New GSTIN↔PAN embedded validation and SHA-256 duplicate detection
- Fixed: confidence no longer equals the fraud score; shadow score is
  coupled to the fraud score (a CRITICAL case can't land "Near Prime")
- Session-state caching — analysis runs once per upload set, not on
  every widget interaction
- Timestamped report files (v1 overwrote one shared file — race
  condition and no audit trail)
- Trust graph nodes color-coded: corroborated / conflicting / single-source

## Future enhancements

- Aadhaar Verhoeff checksum + PAN 4th-letter entity-type validation
- Bank statement transaction-level analysis (salary regularity, circular
  transfers)
- Pixel-level forgery detection (ELA / copy-move) for scanned images
- Case management: persist investigations, compare applicants across
  applications to catch fraud rings
- LLM layer for narrative summaries and unstructured document types
