"""Unit of work port: application services commit explicitly (a SQLAlchemy Session fits)."""

from typing import Protocol


class UnitOfWork(Protocol):
    def commit(self) -> None: ...

    def rollback(self) -> None: ...
