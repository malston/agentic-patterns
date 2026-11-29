"""Document extraction with review: classify in code, extract, one critic
pass, per-field confidence and cut-offs in code."""

from pathlib import Path

from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.stages import CodeStage, ModelStage

from . import decide
from .contracts import (
    Classified,
    Critique,
    Document,
    Extracted,
    Extraction,
    ExtractionPolicy,
    ExtractionResult,
    Reviewed,
)

POLICY = Path(__file__).with_name("policy.toml")


def extract_prompt(c: Classified) -> str:
    return (
        f"Form type: {c.form_type}. Extract these fields: {c.required}. For each, give the value and the "
        "exact words that hold it. If the form has no value, leave value empty. Do not guess.\n" + c.doc.text
    )


def critic_prompt(e: Extracted) -> str:
    rows = "\n".join(f"{f.name} = {f.value!r} from {f.quote.text if f.quote else None!r}" for f in e.fields)
    return (
        "Review each extracted field with a critical eye. Score 1 to 5. List issues: extraction error, "
        f"ambiguity (two plausible values), or schema problem.\n{rows}\n---\n{e.classified.doc.text}"
    )


def build(model: ModelClient, policy_path: Path = POLICY) -> Pipeline:
    policy = load_policy(policy_path, ExtractionPolicy)
    return Pipeline(
        "document_extraction",
        [
            CodeStage("classify", Document, Classified, decide.classify(policy)),
            ModelStage(
                "extract",
                Classified,
                Extracted,
                model,
                extract_prompt,
                schema=Extraction,
                merge=lambda c, x: Extracted(classified=c, fields=x.fields),
            ),
            ModelStage(
                "critic",
                Extracted,
                Reviewed,
                model,
                critic_prompt,
                schema=Critique,
                merge=lambda e, k: Reviewed(extracted=e, critique=k),
            ),
            CodeStage("score", Reviewed, ExtractionResult, decide.score(policy)),
        ],
    )
