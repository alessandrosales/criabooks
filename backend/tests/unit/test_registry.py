import pytest

from book_studio.kinds.application.registry import (
    KindAlreadyRegisteredError,
    KindRegistry,
    UnknownKindError,
)
from book_studio.kinds.plugins.word_search.kind import WordSearchKind


def test_duplicate_kind_is_rejected() -> None:
    with pytest.raises(KindAlreadyRegisteredError):
        KindRegistry([WordSearchKind(), WordSearchKind()])


def test_unknown_kind_raises() -> None:
    with pytest.raises(UnknownKindError):
        KindRegistry().get("missing")
