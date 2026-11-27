"""Provenance: how an asset revision came to be (ADR-0023). Shared kernel, no business rules."""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class GeneratorSource(StrEnum):
    AI_IMAGE = "ai_image"
    LLM_TEXT = "llm_text"
    PROCEDURAL = "procedural"
    UPLOAD = "upload"
    IMPORTED = "imported"


@dataclass(frozen=True, slots=True)
class Provenance:
    source: GeneratorSource
    created_at: datetime
    provider: str | None = None
    model: str | None = None
    prompt_template: str | None = None
    prompt_template_version: str | None = None
    generator_version: str | None = None
    seed: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source"] = self.source.value
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Provenance":
        return cls(
            source=GeneratorSource(data["source"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            provider=data.get("provider"),
            model=data.get("model"),
            prompt_template=data.get("prompt_template"),
            prompt_template_version=data.get("prompt_template_version"),
            generator_version=data.get("generator_version"),
            seed=data.get("seed"),
            extra=dict(data.get("extra") or {}),
        )
