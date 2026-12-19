import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import APITimeoutError, AuthenticationError, OpenAI
from pydantic import BaseModel, Field
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _get_setting(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except StreamlitSecretNotFoundError:
        return default


class ExplanationOutput(BaseModel):
    summary_markdown: str
    cited_doc_pages: list[int] = Field(default_factory=list)
    cited_regulation_ids: list[str] = Field(default_factory=list)


def _preliminary_eligibility_note(risk_result: dict[str, Any]) -> str:
    final_risk = risk_result.get("final_risk")
    escalate = risk_result.get("escalate")
    if final_risk not in {"low", "medium", "high"} or not isinstance(
        escalate, bool
    ):
        raise ValueError("risk_result must include final_risk and escalate.")

    if final_risk == "low" and not escalate:
        return (
            "**Preliminary eligibility indication: PASSES the initial risk screen.** "
            "This is based on the values entered for assessment; it is not a loan "
            "approval or final eligibility decision. An underwriter must verify "
            "the documents, collateral, and lender policy."
        )
    return (
        "**Preliminary eligibility indication: NOT ESTABLISHED — review required.** "
        "The initial risk screen requires underwriter review. This is not a final "
        "rejection or ineligibility decision."
    )


def generate_explanation(
    parsed_doc: dict[str, Any],
    regulation_context: list[dict[str, Any]],
    risk_result: dict[str, Any] | None = None,
    loan_application: dict[str, Any] | None = None,
    regeneration_instruction: str | None = None,
) -> ExplanationOutput:
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = _get_setting("NVIDIA_API_KEY")
    if not api_key:
        raise RuntimeError(
            "NVIDIA_API_KEY is required to generate an explanation. "
            "Set it in Streamlit Cloud app Secrets or the local .env file."
        )

    prompt_data = {
        "document_filename": parsed_doc.get("filename", "unknown"),
        "document_pages": parsed_doc.get("pages", {}),
        "assessed_loan_application": loan_application,
        "risk_result": risk_result,
        "regulatory_evidence": [
            {
                "regulation_id": item["metadata"].get("para_id"),
                "section_path": item["metadata"].get("section_path"),
                "text": item["text"],
            }
            for item in regulation_context
        ],
        "regeneration_instruction": regeneration_instruction,
    }
    prompt = (
        "Explain the document and its relevant regulatory evidence using only "
        "the supplied data. Return concise, factual Markdown in no more than "
        "100 words. Cite document pages "
        "using their supplied page numbers and regulations only with supplied "
        "regulation IDs. Do not invent facts, rules, or citations. If an issue "
        "cannot be determined from the evidence, say so. Keep document-stated "
        "values distinct from the assessed_loan_application values. Do not claim "
        "final loan eligibility or approval. Return a JSON object "
        "matching this schema, without Markdown fences:\n"
        f"{json.dumps(ExplanationOutput.model_json_schema())}\n\n"
        f"Evidence JSON:\n{json.dumps(prompt_data, ensure_ascii=False, default=str)}"
    )
    client = OpenAI(
        api_key=api_key,
        base_url="https://integrate.api.nvidia.com/v1",
        timeout=180.0,
        max_retries=0,
    )
    model = _get_setting("NVIDIA_MODEL", "moonshotai/kimi-k3.1-pro")
    messages = [
        {
            "role": "system",
            "content": (
                "You are a careful financial-document compliance explainer. "
                "Use only the supplied evidence and return valid JSON."
            ),
        },
        {"role": "user", "content": prompt},
    ]
    content_parts: list[str] = []
    finish_reason: str | None = None
    try:
        response_stream = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            extra_body={"reasoning_effort": "low"},
            temperature=0.1,
            max_tokens=1000,
            stream=True,
        )
        for chunk in response_stream:
            if not chunk.choices:
                continue
            choice = chunk.choices[0]
            if isinstance(choice.delta.content, str):
                content_parts.append(choice.delta.content)
            if choice.finish_reason is not None:
                finish_reason = choice.finish_reason
    except AuthenticationError as error:
        raise RuntimeError(
            "NVIDIA rejected the API key (401). Create or check your key in "
            "your NVIDIA account, update NVIDIA_API_KEY in the "
            ".env file or process environment, and restart the app. Do not share "
            "the key."
        ) from error
    except APITimeoutError as error:
        raise RuntimeError(
            "NVIDIA did not complete the streamed response within 180 seconds. "
            "Try a faster model with NVIDIA_MODEL or a shorter document."
        ) from error

    if finish_reason == "length":
        raise RuntimeError(
            "NVIDIA truncated the explanation at its token limit. "
            "Try a shorter document or a model with a larger output limit."
        )
    content = "".join(content_parts)
    if not content.strip():
        raise RuntimeError("NVIDIA returned an empty explanation.")

    explanation = ExplanationOutput.model_validate_json(content)
    if risk_result is not None:
        eligibility_note = _preliminary_eligibility_note(risk_result)
        explanation = explanation.model_copy(
            update={
                "summary_markdown": (
                    f"{eligibility_note}\n\n{explanation.summary_markdown}"
                )
            }
        )
    return explanation
