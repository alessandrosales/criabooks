"""Unit of work port: application services commit explicitly (a SQLAlchemy Session fits)."""

from typing import Protocol


class UnitOfWork(Protocol):
    def commit(self) -> None: ...

    def flush(self) -> None:
        """Sends pending writes without committing (parents before children in one transaction)."""
        ...

    def rollback(self) -> None: ...
