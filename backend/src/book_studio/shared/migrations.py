"""Programmatic Alembic entry points (used at startup and in tests)."""

from alembic import command
from alembic.config import Config

SCRIPT_LOCATION = "book_studio:migrations"


def alembic_config(url: str) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", SCRIPT_LOCATION)
    cfg.set_main_option("sqlalchemy.url", url)
    cfg.attributes["configure_logging"] = False
    return cfg


def upgrade_head(url: str) -> None:
    command.upgrade(alembic_config(url), "head")
