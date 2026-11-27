"""Prints the OpenAPI document (``book-studio-openapi > openapi.json``); no server needed."""

import json
import sys
import tempfile
from pathlib import Path

from book_studio.config import Settings
from book_studio.main import create_app


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(
            database_url=f"sqlite:///{Path(tmp) / 'openapi.db'}", blob_root=Path(tmp) / "blobs"
        )
        json.dump(create_app(settings).openapi(), sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
