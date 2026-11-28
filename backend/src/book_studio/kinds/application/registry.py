"""In-process registry of Publication Kinds, plus the validation entry points."""

from collections.abc import Iterable, Mapping
from typing import Any

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from book_studio.kinds.domain.kind import KindDescriptor, PublicationKind
from book_studio.shared.errors import InvalidInputError, Issue, NotFoundError


class KindAlreadyRegisteredError(ValueError):
    pass


class UnknownKindError(NotFoundError):
    def __init__(self, key: str) -> None:
        super().__init__(f"Tipo desconhecido: {key}")
        self.key = key


def _issues_from_pydantic(exc: PydanticValidationError) -> list[Issue]:
    return [
        Issue(code=str(err["type"]), message=str(err["msg"]), path=tuple(err["loc"]))
        for err in exc.errors()
    ]


def _validate(schema: type[BaseModel], data: Mapping[str, Any], what: str) -> BaseModel:
    try:
        return schema.model_validate(dict(data))
    except PydanticValidationError as exc:
        raise InvalidInputError(f"{what} inválido", _issues_from_pydantic(exc)) from exc


class KindRegistry:
    def __init__(self, kinds: Iterable[PublicationKind] = ()) -> None:
        self._kinds: dict[str, PublicationKind] = {}
        for kind in kinds:
            self.register(kind)

    def register(self, kind: PublicationKind) -> None:
        key = kind.descriptor.key
        if key in self._kinds:
            raise KindAlreadyRegisteredError(key)
        self._kinds[key] = kind

    def get(self, key: str) -> PublicationKind:
        try:
            return self._kinds[key]
        except KeyError as exc:
            raise UnknownKindError(key) from exc

    def descriptor(self, key: str) -> KindDescriptor:
        return self.get(key).descriptor

    def all(self) -> list[PublicationKind]:
        return sorted(self._kinds.values(), key=lambda k: k.descriptor.key)

    def validate_briefing(self, key: str, data: Mapping[str, Any]) -> dict[str, Any]:
        """Schema + kind rules. Returns the normalized briefing (defaults filled in)."""
        kind = self.get(key)
        model = _validate(kind.briefing_schema, data, "Briefing")
        issues = [i for i in kind.validate_briefing(model) if i.severity == "error"]
        if issues:
            raise InvalidInputError(
                "Briefing inválido", [Issue(code=i.code, message=i.message) for i in issues]
            )
        return model.model_dump(mode="json")

    def validate_settings(self, key: str, data: Mapping[str, Any]) -> dict[str, Any]:
        return _validate(self.get(key).settings_schema, data, "Configuração").model_dump(
            mode="json"
        )

    def default_settings(self, key: str) -> dict[str, Any]:
        return self.validate_settings(key, {})


def default_registry() -> KindRegistry:
    from book_studio.kinds.plugins.activity_book.kind import ActivityBookKind
    from book_studio.kinds.plugins.coloring_book.kind import ColoringBookKind
    from book_studio.kinds.plugins.comic.kind import ComicKind
    from book_studio.kinds.plugins.crossword.kind import CrosswordKind
    from book_studio.kinds.plugins.cryptogram.kind import CryptogramKind
    from book_studio.kinds.plugins.dot_to_dot.kind import DotToDotKind
    from book_studio.kinds.plugins.gamebook.kind import GamebookKind
    from book_studio.kinds.plugins.magazine.kind import MagazineKind
    from book_studio.kinds.plugins.manga.kind import MangaKind
    from book_studio.kinds.plugins.maze.kind import MazeKind
    from book_studio.kinds.plugins.papercraft.kind import PapercraftKind
    from book_studio.kinds.plugins.picture_book.kind import PictureBookKind
    from book_studio.kinds.plugins.planner.kind import PlannerKind
    from book_studio.kinds.plugins.prose_book.kind import ProseBookKind
    from book_studio.kinds.plugins.sudoku.kind import SudokuKind
    from book_studio.kinds.plugins.tutorial.kind import TutorialKind
    from book_studio.kinds.plugins.webtoon.kind import WebtoonKind
    from book_studio.kinds.plugins.word_search.kind import WordSearchKind
    from book_studio.kinds.plugins.workbook.kind import WorkbookKind

    return KindRegistry(
        [
            ColoringBookKind(),
            WordSearchKind(),
            CrosswordKind(),
            MazeKind(),
            DotToDotKind(),
            SudokuKind(),
            CryptogramKind(),
            ActivityBookKind(),
            MangaKind(),
            WebtoonKind(),
            ComicKind(),
            ProseBookKind(),
            PictureBookKind(),
            WorkbookKind(),
            GamebookKind(),
            TutorialKind(),
            MagazineKind(),
            PlannerKind(),
            PapercraftKind(),
        ]
    )
