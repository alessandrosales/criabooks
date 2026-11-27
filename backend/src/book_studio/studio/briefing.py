"""AI briefing suggestions endpoint (works for every registered Kind)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.shared.errors import InvalidInputError
from book_studio.web.deps import RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(
    prefix="/publications/{publication_id}/briefing",
    tags=["publications"],
    responses=ERROR_RESPONSES,
)


class SuggestBriefingIn(BaseModel):
    field: str | None = Field(
        default=None,
        description="Specific field name to suggest, or null to suggest all text/list fields.",
    )
    current: dict[str, Any] = Field(default_factory=dict)


class SuggestBriefingOut(BaseModel):
    suggestions: dict[str, Any]


def _suggestable_fields(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Extracts text/list fields from a Kind's Pydantic JSON schema."""
    props = schema.get("properties")
    if not isinstance(props, dict):
        return {}
    out: dict[str, dict[str, Any]] = {}
    for name, raw in props.items():
        if not isinstance(raw, dict):
            continue
        if "enum" in raw or "$ref" in raw:
            continue
        ftype = raw.get("type")
        if ftype == "string" or (
            ftype == "array"
            and isinstance(raw.get("items"), dict)
            and raw["items"].get("type") == "string"
        ):
            out[name] = {
                "title": raw.get("title", name),
                "description": raw.get("description", ""),
                "type": ftype,
            }
    return out


@router.post(
    "/suggest",
    response_model=SuggestBriefingOut,
    operation_id="suggest_briefing",
)
def suggest_briefing(
    publication_id: str,
    body: SuggestBriefingIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> SuggestBriefingOut:
    with runtime.db.session() as session:
        pub = runtime.publication_service(session).get(ws, publication_id)

    kind = runtime.kinds.get(pub.kind)
    schema = kind.briefing_schema.model_json_schema()
    fields = _suggestable_fields(schema)
    if not fields:
        return SuggestBriefingOut(suggestions={})

    if body.field is not None:
        if body.field not in fields:
            raise InvalidInputError(f"Campo '{body.field}' não suporta sugestão automática.")
        targets = {body.field: fields[body.field]}
    else:
        targets = fields

    if not available_text_providers():
        raise InvalidInputError(
            "Nenhum provedor de texto conectado. Conecte o ChatGPT em Configurações ou defina "
            "OPENAI_API_KEY / GEMINI_API_KEY."
        )

    instructions = (
        "Você é um editor experiente ajudando um autor a preencher o briefing de um livro. "
        "Responda APENAS com um objeto JSON válido contendo exatamente as chaves pedidas. "
        "Escreva de forma natural, direta e criativa, sem clichês, no idioma da publicação. "
        "Para campos de tipo 'array', retorne uma lista de strings curtas (5 a 8 itens)."
    )
    user_prompt = (
        f"Tipo da publicação: {kind.descriptor.label} ({kind.descriptor.description})\n"
        f"Título do livro: {pub.title}\n"
        f"Idioma do conteúdo: {pub.language}\n"
        f"Campos já preenchidos pelo autor: {json.dumps(body.current, ensure_ascii=False)}\n"
        f"Campos a sugerir agora: {json.dumps(targets, ensure_ascii=False)}\n"
        "Retorne apenas o JSON com os valores sugeridos para esses campos."
    )
    try:
        raw = call_text_llm(instructions, user_prompt)
        parsed = extract_json_object(raw)
    except LLMError as exc:
        raise InvalidInputError(str(exc)) from exc

    suggestions: dict[str, Any] = {}
    for key, meta in targets.items():
        if key not in parsed:
            continue
        val = parsed[key]
        if meta["type"] == "array":
            if isinstance(val, list):
                suggestions[key] = [str(item).strip() for item in val if str(item).strip()]
            elif isinstance(val, str):
                suggestions[key] = [line.strip() for line in val.splitlines() if line.strip()]
        elif isinstance(val, str):
            suggestions[key] = val.strip()

    return SuggestBriefingOut(suggestions=suggestions)
