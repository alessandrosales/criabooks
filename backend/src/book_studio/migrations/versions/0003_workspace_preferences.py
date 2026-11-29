"""workspace preferences (global AI provider and model)

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29 13:00:00
"""

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("workspaces", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("preferences", sa.JSON(), nullable=False, server_default=sa.text("'{}'"))
        )
    _seed_from_books()


def _seed_from_books() -> None:
    """Provider and model used to be per-book settings: keep the latest book's choice."""
    conn = op.get_bind()
    workspaces = [row[0] for row in conn.execute(sa.text("SELECT id FROM workspaces"))]
    for ws in workspaces:
        rows = conn.execute(
            sa.text(
                "SELECT settings FROM publications WHERE workspace_id = :ws "
                "ORDER BY updated_at DESC"
            ),
            {"ws": ws},
        )
        for (raw,) in rows:
            settings = json.loads(raw) if isinstance(raw, str) else (raw or {})
            provider = str(settings.get("provider") or "")
            if provider in {"codex", "openai", "gemini"}:
                ai = {"provider": provider, "model": str(settings.get("model") or "")[:80]}
                conn.execute(
                    sa.text("UPDATE workspaces SET preferences = :p WHERE id = :ws"),
                    {"p": json.dumps({"ai": ai}), "ws": ws},
                )
                break


def downgrade() -> None:
    with op.batch_alter_table("workspaces", schema=None) as batch_op:
        batch_op.drop_column("preferences")
