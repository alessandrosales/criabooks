from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from book_studio.kinds.domain.kind import PublicationKind
from book_studio.web.deps import KindsDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/kinds", tags=["kinds"], responses=ERROR_RESPONSES)


class KindOut(BaseModel):
    key: str
    label: str
    description: str
    stages: list[str]
    sources: list[str]

    @classmethod
    def of(cls, kind: PublicationKind) -> "KindOut":
        d = kind.descriptor
        return cls(
            key=d.key,
            label=d.label,
            description=d.description,
            stages=[s.value for s in d.stages],
            sources=[s.value for s in d.sources],
        )


class KindSchemasOut(BaseModel):
    briefing: dict[str, Any]
    settings: dict[str, Any]


@router.get("", response_model=list[KindOut], operation_id="listKinds")
def list_kinds(kinds: KindsDep) -> list[KindOut]:
    return [KindOut.of(k) for k in kinds.all()]


@router.get("/{key}", response_model=KindOut, operation_id="getKind")
def get_kind(key: str, kinds: KindsDep) -> KindOut:
    return KindOut.of(kinds.get(key))


@router.get("/{key}/schemas", response_model=KindSchemasOut, operation_id="getKindSchemas")
def kind_schemas(key: str, kinds: KindsDep) -> KindSchemasOut:
    kind = kinds.get(key)
    return KindSchemasOut(
        briefing=kind.briefing_schema.model_json_schema(),
        settings=kind.settings_schema.model_json_schema(),
    )
