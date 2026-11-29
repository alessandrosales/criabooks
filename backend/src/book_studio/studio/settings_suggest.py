"""AI suggestions for the book texts in the settings (welcome, thank-you, bio, dedication).

Texts are written in the book's language (they go inside the book) and come back with a
Brazilian Portuguese translation, so the author always knows what each one says. A
second endpoint translates whatever the author typed by hand.
"""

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
from book_studio.studio.ai import ai_choice
from book_studio.web.deps import RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(
    prefix="/publications/{publication_id}", tags=["publications"], responses=ERROR_RESPONSES
)

_MAX_CONTEXT = 4000

# What each suggestable field is for: the model writes better with the page's intent.
_GUIDANCE = {
    "welcome_title": "Short, warm heading of the welcome page (2 to 6 words).",
    "welcome_text": (
        "Welcome page addressed to the reader, before the content. Two short paragraphs, "
        "70 to 120 words: introduce the book's world and main character without spoiling the "
        "ending, then invite the reader in (for coloring or activity books, invite them to grab "
        "their pencils). Separate paragraphs with a line break."
    ),
    "thanks_title": "Short heading of the closing thank-you page (1 to 4 words).",
    "thanks_text": (
        "Closing thank-you line, 2 to 16 words, heartfelt, echoing the book's message. Do NOT "
        "ask for reviews here (a fixed, policy-safe review request is printed below it)."
    ),
    "author_bio": (
        "About-the-author paragraph, 40 to 80 words, third person, warm and credible. Use only "
        "facts the author gave; when there are none, keep it general and never invent awards, "
        "degrees or places."
    ),
    "dedication": "Short book dedication, one sentence, up to 25 words.",
}


class SuggestSettingsIn(BaseModel):
    field: str | None = Field(default=None, description="One field, or null for all of them.")
    current: dict[str, Any] = Field(default_factory=dict)


class SuggestSettingsOut(BaseModel):
    suggestions: dict[str, str]
    translations: dict[str, str] = Field(
        default_factory=dict, description="Brazilian Portuguese translation of each suggestion."
    )


class TranslateIn(BaseModel):
    texts: dict[str, str] = Field(description="Field name → text in the book's language.")


class TranslateOut(BaseModel):
    translations: dict[str, str]


def suggestable_fields(schema: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Settings fields marked ``x-ui-suggest`` (text only)."""
    out: dict[str, dict[str, str]] = {}
    for name, raw in (schema.get("properties") or {}).items():
        if isinstance(raw, dict) and raw.get("x-ui-suggest") and raw.get("type") == "string":
            out[name] = {
                "title": str(raw.get("title", name)),
                "description": str(raw.get("description", "")),
                "guidance": _GUIDANCE.get(name, ""),
                "max_length": str(raw.get("maxLength", "")),
            }
    return out


def _is_portuguese(language: str) -> bool:
    return language.lower().startswith("pt")


def _llm(runtime: RuntimeDep, instructions: str, prompt: str) -> dict[str, Any]:
    if not available_text_providers():
        raise InvalidInputError(
            "Nenhum provedor de texto conectado. Conecte o ChatGPT no rodapé da barra lateral "
            "ou defina OPENAI_API_KEY / GEMINI_API_KEY."
        )
    with runtime.db.session() as session:
        provider, model = ai_choice(runtime, session).text()
    try:
        return extract_json_object(
            call_text_llm(instructions, prompt, provider=provider, model=model)
        )
    except LLMError as exc:
        raise InvalidInputError(str(exc)) from exc


def _book_context(runtime: RuntimeDep, ws: WorkspaceDep, publication_id: str) -> tuple[Any, str]:
    with runtime.db.session() as session:
        pub = runtime.publication_service(session).get(ws, publication_id)
        identity = runtime.identity_service(session).document(ws, publication_id)
    context = {
        "briefing": pub.briefing,
        "story": identity.get("story"),
        "bible": identity.get("bible"),
        "characters": [
            {"name": c.get("name"), "description": c.get("description")}
            for c in identity.get("characters") or []
        ],
    }
    return pub, json.dumps(context, ensure_ascii=False)[:_MAX_CONTEXT]


def _strings(raw: Any, keys: dict[str, Any]) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {k: str(raw[k]).strip() for k in keys if isinstance(raw.get(k), str) and raw[k].strip()}


@router.post(
    "/settings/suggest", response_model=SuggestSettingsOut, operation_id="suggest_settings"
)
def suggest_settings(
    publication_id: str, body: SuggestSettingsIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> SuggestSettingsOut:
    """Writes the book texts in the book's language, each with a pt-BR translation."""
    pub, context = _book_context(runtime, ws, publication_id)
    kind = runtime.kinds.get(pub.kind)
    fields = suggestable_fields(kind.settings_schema.model_json_schema())
    if body.field is not None:
        if body.field not in fields:
            raise InvalidInputError(f"Campo '{body.field}' não suporta sugestão automática.")
        fields = {body.field: fields[body.field]}
    if not fields:
        return SuggestSettingsOut(suggestions={})

    portuguese = _is_portuguese(pub.language)
    shape = (
        '{"values": {"<field>": "<text>"}}'
        if portuguese
        else '{"values": {"<field>": "<text in the book language>"}, '
        '"pt_BR": {"<field>": "<Brazilian Portuguese translation>"}}'
    )
    instructions = (
        "You are a bestselling children's and KDP book editor writing the texts that frame a "
        "book sold on Amazon. Return ONLY valid JSON shaped as "
        f"{shape}. Write every value strictly in the book language "
        f"({pub.language}), natural for native readers of that market, plain text without "
        "markdown or surrounding quotes, and within each field's max_length."
        + ("" if portuguese else " The pt_BR values translate each text faithfully.")
    )
    filled = {k: v for k, v in body.current.items() if k in ("author", "imprint") and v}
    prompt = (
        f"Book type: {kind.descriptor.label} ({kind.descriptor.description})\n"
        f"Title: {pub.title}\n"
        f"Book language: {pub.language}\n"
        f"Publishing data: {json.dumps(filled, ensure_ascii=False)}\n"
        f"Current texts (improve or replace them): "
        f"{json.dumps({k: body.current.get(k, '') for k in fields}, ensure_ascii=False)}\n"
        f"Book context: {context}\n"
        f"Fields to write now: {json.dumps(fields, ensure_ascii=False)}"
    )
    parsed = _llm(runtime, instructions, prompt)
    suggestions = _strings(parsed.get("values"), fields)
    if not suggestions:
        raise InvalidInputError("A IA não retornou sugestões válidas. Tente de novo.")
    if portuguese:
        return SuggestSettingsOut(suggestions=suggestions, translations=suggestions)
    translations = _strings(_pt_block(parsed), suggestions)
    missing = {k: v for k, v in suggestions.items() if k not in translations}
    if missing:  # the model skipped some translations: ask for them, so the tooltip is ready
        translations.update(_translate(runtime, pub.language, missing))
    return SuggestSettingsOut(suggestions=suggestions, translations=translations)


@router.post("/translate", response_model=TranslateOut, operation_id="translate_book_texts")
def translate_texts(
    publication_id: str, body: TranslateIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> TranslateOut:
    """Brazilian Portuguese translation of texts written in the book's language."""
    with runtime.db.session() as session:
        pub = runtime.publication_service(session).get(ws, publication_id)
    texts = {k: v[:3000] for k, v in body.texts.items() if v.strip()}
    if not texts or _is_portuguese(pub.language):
        return TranslateOut(translations=texts)
    return TranslateOut(translations=_translate(runtime, pub.language, texts))


def _pt_block(parsed: dict[str, Any]) -> Any:
    """The translations object, whatever spelling the model used for its key."""
    for key in ("pt_BR", "pt-BR", "ptBR", "pt_br", "translations", "translation"):
        if isinstance(parsed.get(key), dict):
            return parsed[key]
    return None


def _translate(runtime: RuntimeDep, language: str, texts: dict[str, str]) -> dict[str, str]:
    parsed = _llm(
        runtime,
        "Translate each value into Brazilian Portuguese, faithfully and naturally. Return ONLY "
        'valid JSON shaped as {"pt_BR": {"<key>": "<translation>"}} with the same keys.',
        f"Source language: {language}\nTexts: {json.dumps(texts, ensure_ascii=False)}",
    )
    return _strings(_pt_block(parsed), texts)
