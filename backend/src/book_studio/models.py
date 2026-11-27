"""Imports every context's ORM module so ``Base.metadata`` is complete (Alembic, tests)."""


def import_all_models() -> None:
    import book_studio.assets.infrastructure.orm
    import book_studio.generation.infrastructure.orm
    import book_studio.identity.infrastructure.orm
    import book_studio.publishing.infrastructure.orm
    import book_studio.workspace.infrastructure.orm  # noqa: F401
