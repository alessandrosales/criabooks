"""Typed identifiers shared by every context."""

from typing import NewType
from uuid import uuid4

WorkspaceId = NewType("WorkspaceId", str)

# Local mode runs with one implicit workspace; SaaS mode will resolve it from auth (ADR-0001).
LOCAL_WORKSPACE_ID = WorkspaceId("local")


def new_id() -> str:
    return uuid4().hex
