import hashlib
import html
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from graph.workflow import workflow as app_graph
from schemas.loan import LoanApplication


def _apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #14243a;
            --muted: #65758b;
            --line: #e3e9f1;
            --accent: #13877e;
            --accent-dark: #0d6b64;
            --canvas: #f4f7fb;
        }
        [data-testid="stAppViewContainer"] {
            background: var(--canvas);
            color: var(--ink);
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        .block-container {
            max-width: 1320px;
            padding: 1.8rem 2.5rem 3rem;
        }
        [data-testid="stSidebar"] {
            background: #14243a;
            border-right: 1px solid #203650;
        }
        [data-testid="stSidebar"] .block-container {
            padding: 1.5rem 1rem 2rem;
        }
        h1, h2, h3 {
            color: var(--ink);
            letter-spacing: -0.025em;
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span {
            color: #eaf0f7;
        }
        .brand-lockup {
            display: flex;
            align-items: center;
            gap: 0.7rem;
            margin: 0.15rem 0 2rem;
        }
        .brand-mark {
            display: grid;
            place-items: center;
            width: 2.45rem;
            height: 2.45rem;
            border-radius: 0.7rem;
            background: #d9f3ee;
            color: #086c62;
            font-size: 0.88rem;
            font-weight: 800;
        }
        .brand-name {
            color: #ffffff;
            font-size: 1rem;
            font-weight: 750;
        }
        .brand-caption {
            color: #a9bacd;
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
        }
        .dashboard-header {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 1.25rem;
            margin: 0.1rem 0 1.3rem;
        }
        .dashboard-header h1 {
            margin: 0.3rem 0 0.35rem;
            font-size: clamp(1.8rem, 3vw, 2.35rem);
            line-height: 1.15;
        }
        .dashboard-header p {
            max-width: 720px;
            margin: 0;
            color: var(--muted);
            font-size: 0.96rem;
        }
        .eyebrow {
            color: var(--accent-dark);
            font-size: 0.7rem;
            font-weight: 750;
            letter-spacing: 0.12em;
            text-transform: uppercase;
        }
        .demo-pill {
            flex: 0 0 auto;
            margin-top: 0.3rem;
            padding: 0.42rem 0.7rem;
            border: 1px solid #bce3dc;
            border-radius: 999px;
            background: #e8f7f3;
            color: #116c63;
            font-size: 0.68rem;
            font-weight: 750;
            letter-spacing: 0.06em;
        }
        .section-heading {
            margin: 0 0 0.2rem;
            color: var(--ink);
            font-size: 1.12rem;
            font-weight: 750;
        }
        .form-section-heading {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            margin: 1rem 0 0.75rem;
            padding-top: 1rem;
            border-top: 1px solid #edf1f5;
        }
        .form-section-heading:first-child {
            margin-top: 0;
            padding-top: 0;
            border-top: 0;
        }
        .form-section-number {
            display: grid;
            place-items: center;
            width: 1.6rem;
            height: 1.6rem;
            border-radius: 0.5rem;
            background: #e8f5f2;
            color: var(--accent-dark);
            font-size: 0.72rem;
            font-weight: 800;
        }
        .form-section-title {
            color: var(--ink);
            font-size: 0.92rem;
            font-weight: 750;
        }
        .metric-card {
            min-height: 6rem;
            padding: 1rem 1.1rem;
            border: 1px solid var(--line);
            border-radius: 0.8rem;
            background: #ffffff;
            box-shadow: 0 2px 8px rgba(20, 36, 58, 0.025);
        }
        .metric-card span {
            display: block;
            margin-bottom: 0.5rem;
            color: var(--muted);
            font-size: 0.67rem;
            font-weight: 750;
            letter-spacing: 0.1em;
            text-transform: uppercase;
        }
        .metric-card strong {
            display: block;
            color: var(--ink);
            font-size: 1rem;
            font-weight: 750;
        }
        .support-card, .document-card, .review-card {
            padding: 1.1rem 1.2rem;
            border: 1px solid var(--line);
            border-radius: 0.85rem;
            background: #ffffff;
            box-shadow: 0 2px 8px rgba(20, 36, 58, 0.025);
        }
        .support-card {
            min-height: 100%;
        }
        .support-card strong, .document-card strong {
            color: var(--ink);
        }
        .support-card p, .document-card p {
            margin: 0.35rem 0 0;
            color: var(--muted);
            font-size: 0.9rem;
        }
        .document-card {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin: 1rem 0 1.4rem;
        }
        .file-tag {
            padding: 0.32rem 0.6rem;
            border-radius: 999px;
            background: #e8f5f3;
            color: var(--accent-dark);
            font-size: 0.74rem;
            font-weight: 750;
            white-space: nowrap;
        }
        div[data-testid="stFileUploader"] {
            padding: 0.5rem;
            border: 1px dashed #b2c2d3;
            border-radius: 0.75rem;
            background: #ffffff;
        }
        div[data-testid="stFileUploader"] label {
            color: var(--ink) !important;
        }
        div[data-testid="stFileUploader"] section {
            border-color: #d7e0e9;
            background: #ffffff !important;
            color: var(--ink) !important;
        }
        div[data-testid="stFileUploader"] section button {
            border: 1px solid #d5dee8;
            background: #ffffff !important;
            color: var(--ink) !important;
        }
        div[data-testid="stFileUploader"] section button:hover {
            border-color: var(--accent);
            color: var(--accent-dark) !important;
        }
        div[data-testid="stTextInput"] [data-baseweb="input"] > div,
        div[data-testid="stNumberInput"] [data-baseweb="input"] > div,
        div[data-testid="stTextArea"] [data-baseweb="textarea"] > div,
        div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
            border: 1px solid #cbd6e2 !important;
            border-radius: 0.55rem !important;
            background: #ffffff !important;
            color: var(--ink) !important;
        }
        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stTextArea"] textarea,
        div[data-testid="stSelectbox"] [role="combobox"] {
            background: #ffffff !important;
            color: var(--ink) !important;
            -webkit-text-fill-color: var(--ink) !important;
        }
        div[data-testid="stTextInput"] label,
        div[data-testid="stTextInput"] p,
        div[data-testid="stNumberInput"] label,
        div[data-testid="stNumberInput"] p,
        div[data-testid="stTextArea"] label,
        div[data-testid="stTextArea"] p,
        div[data-testid="stSelectbox"] label,
        div[data-testid="stSelectbox"] p {
            color: var(--muted) !important;
        }
        div[data-testid="stNumberInput"] button {
            background: #ffffff !important;
            color: var(--muted) !important;
        }
        div[data-testid="stTextInput"] input:focus,
        div[data-testid="stNumberInput"] input:focus,
        div[data-testid="stTextArea"] textarea:focus {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 1px var(--accent) !important;
        }
        div.stButton > button {
            min-height: 2.65rem;
            border-radius: 0.6rem;
            font-weight: 700;
        }
        div.stButton > button[kind="primary"] {
            border-color: var(--accent);
            background: var(--accent);
        }
        div.stButton > button[kind="primary"]:hover {
            border-color: var(--accent-dark);
            background: var(--accent-dark);
        }
        div[data-testid="stForm"] {
            padding: 1.1rem 1.25rem 0.55rem;
            border: 1px solid var(--line);
            border-radius: 0.85rem;
            background: #ffffff;
            box-shadow: 0 2px 8px rgba(20, 36, 58, 0.025);
        }
        div[data-testid="stStatusWidget"] {
            border-radius: 0.7rem;
        }
        @media (max-width: 760px) {
            .block-container {
                padding: 1.2rem 1rem 2rem;
            }
            .dashboard-header {
                display: block;
            }
            .demo-pill {
                display: inline-block;
                margin-top: 0.9rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            """
            <div class="brand-lockup">
                <div class="brand-mark">DI</div>
                <div>
                    <div class="brand-name">DocIntel</div>
                    <div class="brand-caption">Credit review workspace</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("#### Review type")
        review_type = st.radio(
            "Choose a workflow",
            ("Loan review", "Contract review"),
            label_visibility="collapsed",
        )
        st.markdown("---")
        st.markdown("#### Review stages")
        st.markdown(
            """
            <div class="sidebar-steps">
                <p>01 &nbsp; Document intake</p>
                <p>02 &nbsp; Evidence analysis</p>
                <p>03 &nbsp; Citation validation</p>
                <p>04 &nbsp; Underwriter review</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")
        st.caption("Human decision required · Demo workspace")
    return "loan" if review_type == "Loan review" else "contract"


def _parse_uploaded_document(path: Path) -> dict[str, Any]:
    from parsers.parse import parse_file

    return parse_file(path).model_dump(mode="json")


def _read_snapshot(config: dict[str, Any]) -> Any:
    return app_graph.get_state(config)


def _run_analysis(
    initial_state: dict[str, Any],
    config: dict[str, Any],
    status: Any,
) -> None:
    started_at = time.perf_counter()
    for update in app_graph.stream(
        initial_state,
        config=config,
        stream_mode="updates",
    ):
        for node in update:
            elapsed = time.perf_counter() - started_at
            if node in {"loan_analysis", "contract_analysis"}:
                status.update(
                    label=(
                        f"Risk scoring and regulation search finished "
                        f"({elapsed:.1f}s). Waiting for OpenRouter explanation..."
                    ),
                    state="running",
                    expanded=True,
                )
            elif node == "explain":
                status.update(
                    label=(
                        f"OpenRouter explanation received ({elapsed:.1f}s); checking citations..."
                    ),
                    state="running",
                    expanded=True,
                )
            elif node == "validate_explanation":
                valid = update[node].get("citations_valid", False)
                label = (
                    "Citations checked. Preparing underwriter review..."
                    if valid
                    else "Citations need correction. Retrying the explanation..."
                )
                status.update(label=label, state="running", expanded=True)
            elif node == "regenerate_explanation":
                status.update(
                    label="Retry received. Checking citations...",
                    state="running",
                    expanded=True,
                )


def _render_report(state: dict[str, Any]) -> None:
    report_path = state.get("report_path")
    if not report_path:
        return
    path = Path(report_path)
    if not path.is_file():
        st.error(f"The workflow completed, but the report file is missing: {path}")
        return
    st.markdown(
        '<div class="review-card"><div class="eyebrow">Review complete</div>'
        f'<p><strong>Status:</strong> '
        f'{html.escape(str(state.get("human_review_status", "unknown")))}</p></div>',
        unsafe_allow_html=True,
    )
    st.download_button(
        "Download executive memo",
        data=path.read_bytes(),
        file_name=path.name,
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
    )


def _render_human_gate(config: dict[str, Any], snapshot: Any) -> None:
    if snapshot.next != ("human_review",):
        if snapshot.values:
            _render_report(snapshot.values)
        return

    st.markdown("### Human review")
    st.warning("This case requires a human underwriter decision.")
    explanation = snapshot.values.get("explanation", {})
    summary = explanation.get("summary_markdown")
    if summary:
        st.markdown(summary)

    st.markdown("#### Reviewer decision")
    reviewer_name = st.text_input("Reviewer name", key="reviewer_name")
    reviewer_notes = st.text_area("Reviewer notes", key="reviewer_notes")
    approve_col, reject_col = st.columns(2)
    decision: str | None = None
    if approve_col.button("Approve", type="primary"):
        decision = "Approved"
    if reject_col.button("Reject"):
        decision = "Rejected"

    if decision is not None:
        app_graph.update_state(config, {"human_decision": decision})
        app_graph.update_state(
            config,
            {
                "reviewer_name": reviewer_name,
                "reviewer_notes": reviewer_notes,
            },
        )
        app_graph.invoke(None, config)
        st.rerun()


def _loan_application_form() -> dict[str, Any]:
    st.markdown(
        '<div class="section-heading">Applicant and facility details</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Enter the review figures and the page where each value appears in the document."
    )
    with st.form("loan_application"):
        st.markdown(
            '<div class="form-section-heading"><span class="form-section-number">'
            '01</span><span class="form-section-title">Applicant profile</span></div>',
            unsafe_allow_html=True,
        )
        profile_col, employment_col = st.columns(2)
        with profile_col:
            applicant_name = st.text_input("Applicant name")
            applicant_name_page = st.number_input(
                "Applicant name source page", min_value=1, value=1, step=1
            )
        with employment_col:
            employment_type = st.selectbox(
                "Employment type", ("salaried", "self_employed")
            )
            employment_type_page = st.number_input(
                "Employment type source page", min_value=1, value=1, step=1
            )

        st.markdown(
            '<div class="form-section-heading"><span class="form-section-number">'
            '02</span><span class="form-section-title">Repayment capacity</span></div>',
            unsafe_allow_html=True,
        )
        income_col, emi_col = st.columns(2)
        with income_col:
            monthly_income = st.number_input(
                "Monthly income (INR)",
                min_value=1.0,
                value=50000.0,
                step=1000.0,
            )
            monthly_income_page = st.number_input(
                "Monthly income source page", min_value=1, value=1, step=1
            )
        with emi_col:
            existing_emi = st.number_input(
                "Existing monthly EMIs (INR)",
                min_value=0.0,
                value=0.0,
                step=500.0,
            )
            existing_emi_page = st.number_input(
                "Existing EMIs source page", min_value=1, value=1, step=1
            )

        st.markdown(
            '<div class="form-section-heading"><span class="form-section-number">'
            '03</span><span class="form-section-title">Requested facility</span></div>',
            unsafe_allow_html=True,
        )
        amount_col, tenure_col, score_col = st.columns(3)
        with amount_col:
            loan_amount = st.number_input(
                "Loan amount (INR)",
                min_value=1.0,
                value=500000.0,
                step=10000.0,
            )
            loan_amount_page = st.number_input(
                "Loan amount source page", min_value=1, value=1, step=1
            )
        with tenure_col:
            tenure = st.number_input(
                "Tenure (months)", min_value=1, value=60, step=1
            )
            tenure_page = st.number_input(
                "Tenure source page", min_value=1, value=1, step=1
            )
        with score_col:
            credit_score = st.number_input(
                "Credit score", min_value=0, max_value=900, value=720, step=1
            )
            credit_score_page = st.number_input(
                "Credit score source page", min_value=1, value=1, step=1
            )

        submitted = st.form_submit_button(
            "Analyze document", type="primary", use_container_width=True
        )
    if not submitted:
        return {}

    application = LoanApplication(
        applicant_name=applicant_name.strip(),
        applicant_name_page=applicant_name_page,
        monthly_income_inr=monthly_income,
        monthly_income_page=monthly_income_page,
        loan_amount_inr=loan_amount,
        loan_amount_page=loan_amount_page,
        tenure_months=tenure,
        tenure_page=tenure_page,
        credit_score=credit_score,
        credit_score_page=credit_score_page,
        existing_monthly_emi_inr=existing_emi,
        existing_emi_page=existing_emi_page,
        employment_type=employment_type,
        employment_type_page=employment_type_page,
    )
    return application.model_dump(mode="json")


def main() -> None:
    st.set_page_config(page_title="BFSI DocIntel", layout="wide")
    _apply_styles()
    doc_type = _render_sidebar()
    st.markdown(
        """
        <div class="dashboard-header">
          <div>
            <div class="eyebrow">AI-assisted document review</div>
            <h1>Review dashboard</h1>
            <p>Prepare evidence-linked loan and contract reviews with regulatory context
            and a clear human decision step.</p>
          </div>
          <span class="demo-pill">DEMO · HUMAN OVERSIGHT</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    metric_cols = st.columns(3)
    metrics = (
        ("ACTIVE WORKFLOW", "Loan review" if doc_type == "loan" else "Contract review"),
        ("SOURCE FORMATS", "PDF and DOCX"),
        ("DECISION CONTROL", "Underwriter sign-off"),
    )
    for column, (label, value) in zip(metric_cols, metrics):
        column.markdown(
            f'<div class="metric-card"><span>{label}</span><strong>{value}</strong></div>',
            unsafe_allow_html=True,
        )

    upload_col, guide_col = st.columns([1.7, 1], gap="large")
    with upload_col:
        st.markdown('<div class="section-heading">New document review</div>', unsafe_allow_html=True)
        st.caption("Upload a source document to begin the evidence review.")
        uploaded_file = st.file_uploader(
            "Source document",
            type=["docx", "pdf"],
            help="Supported formats: PDF and DOCX.",
        )
    with guide_col:
        st.markdown(
            """
            <div class="support-card">
                <div class="eyebrow">Review workflow</div>
                <p><strong>01 &nbsp; Intake</strong><br>Upload a PDF or DOCX source.</p>
                <p><strong>02 &nbsp; Analysis</strong><br>Review risk indicators and regulatory evidence.</p>
                <p><strong>03 &nbsp; Decision</strong><br>An underwriter reviews the evidence and memo.</p>
                <p>Outputs support review and do not make automated lending decisions.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if uploaded_file is None:
        st.markdown(
            """
            <div class="document-card">
                <div>
                    <div class="eyebrow">No document selected</div>
                    <strong>Ready to start a review</strong>
                    <p>Add a source file above. Loan reviews also request applicant
                    and repayment details before analysis.</p>
                </div>
                <span class="file-tag">PDF &nbsp;·&nbsp; DOCX</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    uploaded_bytes = uploaded_file.getvalue()
    safe_filename = html.escape(uploaded_file.name)
    size_kb = len(uploaded_bytes) / 1024
    st.markdown(
        f"""
        <div class="document-card">
            <div>
                <div class="eyebrow">Document selected</div>
                <strong>{safe_filename}</strong>
                <p>{size_kb:,.0f} KB · Ready for
                {html.escape("loan" if doc_type == "loan" else "contract")} review</p>
            </div>
            <span class="file-tag">READY FOR REVIEW</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    thread_id = hashlib.sha256(uploaded_bytes).hexdigest()[:12]
    config = {"configurable": {"thread_id": thread_id}}
    (PROJECT_ROOT / "data" / "parsed").mkdir(parents=True, exist_ok=True)
    loan_application: dict[str, Any] = {}
    if doc_type == "loan":
        loan_application = _loan_application_form()

    snapshot = _read_snapshot(config)
    if loan_application:
        try:
            suffix = Path(uploaded_file.name).suffix.lower()
            if suffix not in {".docx", ".pdf"}:
                raise ValueError("Only DOCX and PDF documents are supported.")
            temporary_path: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    suffix=suffix,
                    dir=PROJECT_ROOT / "data" / "parsed",
                    delete=False,
                ) as temporary_file:
                    temporary_file.write(uploaded_bytes)
                    temporary_path = Path(temporary_file.name)
                with st.status("Parsing uploaded document...", expanded=True) as status:
                    parsed_doc = _parse_uploaded_document(temporary_path)
                    status.update(
                        label="Document parsed. Starting analysis...",
                        state="complete",
                        expanded=False,
                    )
            finally:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)

            initial_state = {
                "doc_type": doc_type,
                "parsed_doc": parsed_doc,
                "loan_application": loan_application,
                "query": (
                    "microfinance household repayment obligations, risk and "
                    "key facts statement disclosures"
                ),
                "report_id": thread_id,
            }
            with st.status(
                "Running local risk scoring and regulation search...",
                expanded=True,
            ) as status:
                _run_analysis(initial_state, config, status)
                status.update(
                    label="Analysis ready. Preparing underwriter review...",
                    state="complete",
                    expanded=False,
                )
            snapshot = _read_snapshot(config)
        except Exception as error:
            st.error(f"Document analysis failed: {error}")
            st.exception(error)
            return

    elif doc_type == "contract" and st.button(
        "Analyze contract", type="primary", use_container_width=True
    ):
        try:
            suffix = Path(uploaded_file.name).suffix.lower()
            temporary_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    suffix=suffix,
                    dir=PROJECT_ROOT / "data" / "parsed",
                    delete=False,
                ) as temporary_file:
                    temporary_file.write(uploaded_bytes)
                    temporary_path = Path(temporary_file.name)
                with st.status("Parsing uploaded document...", expanded=True) as status:
                    parsed_doc = _parse_uploaded_document(temporary_path)
                    status.update(
                        label="Document parsed. Starting analysis...",
                        state="complete",
                        expanded=False,
                    )
            finally:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)

            initial_state = {
                "doc_type": "contract",
                "parsed_doc": parsed_doc,
                "query": "contract clauses and applicable RBI lending disclosures",
                "report_id": thread_id,
            }
            with st.status(
                "Searching regulations...",
                expanded=True,
            ) as status:
                _run_analysis(initial_state, config, status)
                status.update(
                    label="Analysis ready. Preparing underwriter review...",
                    state="complete",
                    expanded=False,
                )
            snapshot = _read_snapshot(config)
        except Exception as error:
            st.error(f"Contract analysis failed: {error}")
            st.exception(error)
            return

    _render_human_gate(config, snapshot)


if __name__ == "__main__":
    main()
