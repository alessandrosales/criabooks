"""Every registered Kind must satisfy the plugin contract (ADR-0013)."""

import pytest

from book_studio.kinds.application.registry import default_registry
from book_studio.kinds.domain.kind import PublicationKind, Stage

KINDS = default_registry().all()


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.descriptor.key)
def test_kind_contract(kind: PublicationKind) -> None:
    d = kind.descriptor
    assert d.key and d.key == d.key.lower()
    assert Stage.BRIEFING in d.stages
    assert Stage.EXPORT in d.stages
    assert d.sources
    assert kind.briefing_schema.model_json_schema()["type"] == "object"
    assert kind.settings_schema.model_json_schema()["type"] == "object"
