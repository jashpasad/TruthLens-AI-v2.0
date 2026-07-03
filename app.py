"""TruthLens AI v2.0 — Cross-Document Fraud Detection for Banking Underwriting.

Single Streamlit deployment (Repo A's FastAPI+Vercel split needed two
hosted services; Streamlit Community Cloud hosts this whole app free).
Analysis is cached in session state keyed on the uploaded file set —
Repo B re-ran OCR and the full engine on every widget interaction.
"""

import hashlib
import os

import pandas as pd
import streamlit as st

from core.pipeline import analyze_documents
from core.graph import save_trust_graph_image
from core.report import generate_pdf_report

UPLOAD_DIR = "uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

st.set_page_config(page_title="TruthLens AI", page_icon="🛡️",
                   layout="wide")

# ------------------------------------------------------------------
# Theme
# ------------------------------------------------------------------
st.markdown("""
<style>
.stApp {
  background: radial-gradient(circle at 15% 0%, #14233f 0%, #0a1220 55%, #060b14 100%);
  color: #e2e8f0;
}
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #060b14 0%, #0f1a2e 100%);
  border-right: 1px solid rgba(148,163,184,.15);
}
h1, h2, h3 { color: #f8fafc; }
.hero {
  padding: 32px 36px; border-radius: 20px;
  background: linear-gradient(120deg, rgba(37,99,235,.28), rgba(6,182,212,.12));
  border: 1px solid rgba(148,163,184,.22); margin-bottom: 22px;
}
.hero-title { font-size: 42px; font-weight: 800; color: #fff; }
.hero-sub { font-size: 17px; color: #cbd5e1; max-width: 860px; }
.verdict {
  padding: 18px 22px; border-radius: 14px; font-size: 15px;
  border: 1px solid; margin: 6px 0 14px 0;
}
.verdict.ok   { background: rgba(22,163,74,.14); border-color: rgba(34,197,94,.45); color:#dcfce7; }
.verdict.warn { background: rgba(234,179,8,.14); border-color: rgba(234,179,8,.45); color:#fef9c3; }
.verdict.bad  { background: rgba(220,38,38,.16); border-color: rgba(248,113,113,.5); color:#fee2e2; }
div[data-testid="stMetric"] {
  background: rgba(15,23,42,.78); padding: 16px; border-radius: 14px;
  border: 1px solid rgba(148,163,184,.18);
}
.stDownloadButton button {
  background: linear-gradient(90deg,#2563eb,#06b6d4); color:#fff;
  border:none; border-radius:10px; padding:10px 22px; font-weight:700;
}
</style>
""", unsafe_allow_html=True)

SEV_ICON = {"high": "🔴", "medium": "🟠", "low": "🔵", "success": "🟢"}


def _verdict_class(score, lo, hi):
    return "ok" if score < lo else ("warn" if score < hi else "bad")


# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🛡️ TruthLens AI v2.0")
    st.caption("Banking Fraud Intelligence · SuRaksha Cyber Hackathon 2.0")
    st.divider()
    st.markdown("""
**Pipeline modules**
- OCR + text-layer extraction
- Document classification
- Entity extraction (dual-mode)
- Cross-document validation
- GSTIN ↔ PAN cross-check
- Metadata & hash forensics
- Fraud scoring engine
- Shadow Credit Score™
- Synthetic Borrower Detection™
- Trust graph + PDF report
""")
    st.divider()
    st.info("Demo tip: upload a clean set first, then a tampered set — "
            "watch fraud score, shadow score, and synthetic probability "
            "move together.")

# ------------------------------------------------------------------
# Hero + upload
# ------------------------------------------------------------------
st.markdown("""
<div class="hero">
  <div class="hero-title">TruthLens AI 🛡️</div>
  <div class="hero-sub">Offline cross-document fraud detection for loan
  underwriting. TruthLens reconstructs the applicant's financial reality
  and flags identity, financial, GST, and metadata inconsistencies —
  with an evidence trail for every point of risk.</div>
</div>
""", unsafe_allow_html=True)

uploaded_files = st.file_uploader(
    "Upload underwriting documents (PDF / PNG / JPG)",
    type=["pdf", "png", "jpg", "jpeg"], accept_multiple_files=True)

if not uploaded_files:
    st.info("Upload an applicant's document set to begin the "
            "investigation. Typical set: bank statement, PAN, income "
            "certificate, GST registration, property record.")
    st.stop()

# ------------------------------------------------------------------
# Run pipeline (cached on the exact file set)
# ------------------------------------------------------------------
batch_key = hashlib.sha256(
    b"".join(sorted(f.getvalue() for f in uploaded_files))).hexdigest()

if st.session_state.get("batch_key") != batch_key:
    paths = []
    for f in uploaded_files:
        p = os.path.join(UPLOAD_DIR, f.name)
        with open(p, "wb") as out:
            out.write(f.getbuffer())
        paths.append(p)

    with st.spinner("Running TruthLens investigation…"):
        analysis = analyze_documents(paths)
        graph_path = save_trust_graph_image(analysis["documents"])
        report_path = generate_pdf_report(analysis, graph_path)

    st.session_state.update(batch_key=batch_key, analysis=analysis,
                            graph_path=graph_path,
                            report_path=report_path)

analysis = st.session_state["analysis"]
fraud = analysis["fraud"]
shadow = analysis["shadow"]
synthetic = analysis["synthetic"]

st.success(f"{len(analysis['documents'])} document(s) analysed.")

# ------------------------------------------------------------------
# Decision dashboard
# ------------------------------------------------------------------
st.markdown("## 🧾 Underwriting Decision")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Fraud Score", f"{fraud['fraudScore']} / 100")
m2.metric("Risk Level", fraud["risk"])
m3.metric("Decision", fraud["decision"])
m4.metric("Analysis Confidence", f"{fraud['aiConfidence']}%")

cls = _verdict_class(fraud["fraudScore"], 25, 60)
msg = {
    "ok": "✅ Documents are largely consistent. Application may be "
          "considered for approval.",
    "warn": "⚠️ Moderate risk detected. Human verification recommended "
            "before approval.",
    "bad": "🚨 High risk detected. Reject or escalate to the fraud "
           "investigation team.",
}[cls]
st.markdown(f"<div class='verdict {cls}'>{msg}</div>",
            unsafe_allow_html=True)

# ------------------------------------------------------------------
# Tabs
# ------------------------------------------------------------------
tab_findings, tab_matrix, tab_scores, tab_graph, tab_docs = st.tabs(
    ["🚩 Findings", "🧮 Comparison Matrix", "🏦 Credit Intelligence",
     "🕸️ Trust Graph", "📄 Documents"])

with tab_findings:
    st.markdown("### Explainable Risk Trail")
    for i, f in enumerate(fraud["findings"], 1):
        icon = SEV_ICON.get(f["severity"], "⚪")
        with st.expander(
                f"{icon} {i}. {f['title']}  ·  +{f['points']} pts  ·  "
                f"{f['severity'].upper()}"):
            st.write(f["description"])
            st.caption(f"Risk category: {f['category']}")

    st.markdown("### Risk Category Breakdown")
    risk_df = pd.DataFrame(list(fraud["riskBreakdown"].items()),
                           columns=["Category", "Score"])
    st.bar_chart(risk_df.set_index("Category"))

with tab_matrix:
    st.markdown("### Cross-Document Comparison Matrix")
    st.caption("Every extracted field across every document. "
               "Rows with more than one distinct value are the "
               "contradictions driving the fraud score.")
    if fraud["comparison"]:
        matrix = pd.DataFrame(fraud["comparison"]).T.fillna("—")
        st.dataframe(matrix, use_container_width=True)
    else:
        st.warning("No comparable fields were extracted.")

with tab_scores:
    st.markdown("### 🏦 Shadow Credit Score™")
    s1, s2, s3 = st.columns(3)
    s1.metric("Shadow Credit Score", f"{shadow['shadow_score']} / 900")
    s2.metric("Credit Tier", shadow["tier"])
    s3.metric("Reality Consistency", f"{shadow['reality_consistency']}%")

    score_df = pd.DataFrame({
        "Factor": ["Identity", "Financial", "GST", "Authenticity"],
        "Score": [shadow["identity_score"], shadow["financial_score"],
                  shadow["gst_score"], shadow["metadata_score"]],
    })
    st.bar_chart(score_df.set_index("Factor"))

    st.markdown("### 🕵️ Synthetic Borrower Probability™")
    b1, b2 = st.columns(2)
    b1.metric("Probability", f"{synthetic['probability']}%")
    b2.metric("Risk Label", synthetic["risk_label"])

    cls = _verdict_class(synthetic["probability"], 40, 70)
    msg = {
        "ok": "✅ The applicant profile appears structurally consistent.",
        "warn": "⚠️ Some signals suggest manual borrower verification.",
        "bad": "🚨 Profile shows signs of a stitched/synthetic identity.",
    }[cls]
    st.markdown(f"<div class='verdict {cls}'>{msg}</div>",
                unsafe_allow_html=True)

    if synthetic["reasons"]:
        st.markdown("**Why this probability was assigned**")
        for reason in synthetic["reasons"]:
            st.write(f"- {reason}")

with tab_graph:
    st.markdown("### Applicant Trust Graph")
    st.caption("🟢 corroborated across documents · 🔴 conflicting values "
               "· 🟠 single source")
    st.image(st.session_state["graph_path"], use_container_width=True)

with tab_docs:
    for doc in analysis["documents"]:
        conf = doc["extraction"]["confidence"]
        with st.expander(
                f"📄 {doc['filename']} — {doc['documentType']} "
                f"(extraction: {conf['level']}, "
                f"method: {doc['extraction']['method']})"):
            t1, t2, t3 = st.tabs(["Entities", "Document DNA", "Raw Text"])
            with t1:
                st.json(doc["entities"]["fields"])
                if doc["completeness"]:
                    st.warning("Completeness issues:")
                    for issue in doc["completeness"]:
                        st.write(f"- {issue}")
            with t2:
                meta = analysis["metadata"][doc["filename"]]
                st.code(meta["sha256"], language=None)
                st.json(meta["metadata"])
                for warning in meta["warnings"]:
                    st.warning(warning)
            with t3:
                st.text(doc["text"][:3000] or "(no text extracted)")

# ------------------------------------------------------------------
# Report download
# ------------------------------------------------------------------
st.markdown("## 📥 Investigation Report")
with open(st.session_state["report_path"], "rb") as pdf:
    st.download_button("📄 Download TruthLens Investigation Report",
                       data=pdf,
                       file_name=os.path.basename(
                           st.session_state["report_path"]),
                       mime="application/pdf")
