"""One-shot importer: v1 books (``color-book-studio/output/web/<id>/``) → v2 (ADR-0002).

    uv run book-studio-import-v1 ../../color-book-studio/output/web [--dry-run]

Idempotent by v1 id (stored in the identity story as ``v1_id``): importing twice skips
books already imported. Never writes into the v1 folder.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from pathlib import Path
from typing import Any

from PIL import Image

from book_studio.bootstrap import Runtime, build_runtime
from book_studio.kinds.plugins.coloring_book.brief import StoryBible
from book_studio.kinds.plugins.coloring_book.identity import parse_design
from book_studio.shared.errors import DomainError
from book_studio.shared.ids import LOCAL_WORKSPACE_ID, WorkspaceId
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio.coloring.book import BookCharacter, BookStore, PageState, provenance

log = logging.getLogger("book_studio.import_v1")

_LANGUAGE_RE = re.compile(r"^[a-z]{2,3}(-[A-Z]{2})?$")


def _imported(v1_id: str, kind: str) -> Any:
    return provenance(GeneratorSource.IMPORTED, v1_id=v1_id, item=kind)


def _already_imported(runtime: Runtime, ws: WorkspaceId) -> set[str]:
    out: set[str] = set()
    with runtime.db.session() as s:
        pubs = runtime.publication_service(s).summaries(ws)
        identity = runtime.identity_service(s)
        for summary in pubs:
            story = identity.get(ws, summary.publication.id).story
            if story.get("v1_id"):
                out.add(str(story["v1_id"]))
    return out


def _clean(runtime: Runtime, schema: str, data: dict[str, Any]) -> dict[str, Any]:
    """Validates a document field by field, dropping the values v2 does not accept."""
    validate = (
        runtime.kinds.validate_briefing if schema == "briefing" else runtime.kinds.validate_settings
    )
    kept: dict[str, Any] = {}
    for key, value in data.items():
        if value is None:
            continue
        try:
            validate(
                "coloring_book",
                {**kept, key: value}
                if schema == "settings"
                else {"theme": "importado", **kept, key: value},
            )
        except DomainError:
            log.info("  dropping %s.%s=%r (not valid in v2)", schema, key, value)
            continue
        kept[key] = value
    return kept


def _briefing(state: dict[str, Any]) -> dict[str, Any]:
    brief = state.get("story_brief") or {}
    theme = (
        brief.get("logline") or state.get("story_premise") or state.get("title") or "Livro"
    ).strip()
    return {
        "theme": theme[:1200] if len(theme) >= 3 else f"{theme} (importado)",
        "category": state.get("category"),
        "age_band": brief.get("age_band") or "",
        "page_count": max(1, min(200, len(state.get("pages") or []) or 12)),
        "story_mode": state.get("story_mode"),
        "avoid": (brief.get("avoid") or "")[:1200],
    }


def _settings(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "preset_id": state.get("preset_id"),
        "page_size": state.get("page_size"),
        "page_layout": state.get("page_layout"),
        "print_profile": state.get("print_profile"),
        "paper": state.get("paper"),
        "author": (state.get("author") or "")[:120],
        "blank_verso": state.get("blank_verso"),
        "include_title_page": state.get("include_title_page"),
        "include_belongs_to_page": state.get("include_belongs_to_page"),
        "include_color_test_page": state.get("include_color_test_page"),
        "caption_enabled": state.get("caption_enabled"),
        "caption_style": state.get("caption_style"),
        "caption_position": state.get("caption_position"),
        "caption_font_family": state.get("caption_font_family"),
        "caption_font_bold": state.get("caption_font_bold"),
        "caption_font_size": state.get("caption_font_size"),
        "cover_include": state.get("cover_include"),
        "cover_color": state.get("cover_color"),
        "provider": state.get("provider"),
        "model": (state.get("model") or "")[:80],
        "style_prompt": (state.get("context_prompt") or "")[:4000],
        "negative_prompt": (state.get("negative_prompt") or "")[:2000],
    }


def _open(path: Path) -> Image.Image | None:
    if not path.is_file():
        return None
    img = Image.open(path)
    img.load()
    return img


def import_book(runtime: Runtime, ws: WorkspaceId, folder: Path) -> str:
    state = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    v1_id = str(state["id"])
    language = state.get("language") or "pt-BR"
    if not _LANGUAGE_RE.fullmatch(language):
        language = "pt-BR"
    with runtime.db.session() as s:
        svc = runtime.publication_service(s)
        tree = svc.create(
            ws, "coloring_book", (state.get("title") or "Livro importado")[:200], language
        )
        pub_id = tree.publication.id
        svc.set_briefing(ws, pub_id, _clean(runtime, "briefing", _briefing(state)))
        svc.set_settings(ws, pub_id, _clean(runtime, "settings", _settings(state)))

    store = BookStore(runtime, ws, pub_id)
    book = store.load()

    # Identity: story, bible, cast (v1 ids kept: pages reference them), sheets, anchor.
    store.save_story(
        book,
        v1_id=v1_id,
        premise=state.get("story_premise", ""),
        synopsis=state.get("story_synopsis", ""),
        mode=state.get("story_mode", "narrative"),
    )
    if state.get("story_bible"):
        try:
            store.save_bible(book, StoryBible.model_validate(state["story_bible"]))
        except ValueError:
            log.warning("  bible not imported (invalid)")
    else:
        # v2 keeps tone, moral and world in the story guide, not in the briefing.
        brief = state.get("story_brief") or {}
        seed = StoryBible(
            tone=(brief.get("tone") or "")[:200],
            moral=(brief.get("moral") or "")[:200],
            world_rules=[w for w in [(brief.get("world") or "").strip()[:600]] if w],
        )
        if seed.tone or seed.moral or seed.world_rules:
            store.save_bible(book, seed)
    characters: list[BookCharacter] = []
    for raw in state.get("characters") or []:
        char = BookCharacter(
            id=str(raw["id"]),
            name=str(raw.get("name", ""))[:80] or "Personagem",
            description=str(raw.get("description", ""))[:600],
            approved=bool(raw.get("approved", False)),
            design=parse_design(raw["design"]) if raw.get("design") else None,
            design_source=str(raw.get("design_source", "")),
            sheet_status="empty",
            sheet_source=str(raw.get("sheet_source", "")),
        )
        sheet = _open(folder / "characters" / f"{char.id}.png")
        if sheet is not None:
            _, char.sheet_revision_id = store.put_png(
                sheet, f"sheet-{char.name}", _imported(v1_id, "sheet")
            )
            char.sheet_status = "ready"
        upload = _open(folder / "characters" / f"{char.id}-upload.png")
        if upload is not None:
            _, char.upload_revision_id = store.put_png(
                upload, f"reference-{char.name}", _imported(v1_id, "reference")
            )
        characters.append(char)
    book.characters = characters
    store.save_cast(book)
    anchor = _open(folder / "style" / "anchor.png")
    if anchor is not None:
        _, revision = store.put_png(anchor, "style-anchor", _imported(v1_id, "anchor"))
        store.set_anchor(book, revision)

    # Pages: script + final art + model original.
    pages: list[PageState] = []
    for raw in sorted(state.get("pages") or [], key=lambda p: p.get("index", 0)):
        status = raw.get("status", "pending")
        pages.append(
            PageState(
                id="",
                index=int(raw.get("index", len(pages) + 1)),
                title=raw.get("title", ""),
                prompt=raw.get("prompt", ""),
                caption_text=raw.get("caption_text", ""),
                character_ids=list(raw.get("character_ids") or []),
                beat=raw.get("beat", ""),
                line_main_mm=raw.get("line_main_mm"),
                line_detail_mm=raw.get("line_detail_mm"),
                tiny_regions=raw.get("tiny_regions"),
                line_fixed_px=int(raw.get("line_fixed_px") or 0),
                status="pending" if status == "generating" else status,
                error=raw.get("error"),
                seed=raw.get("seed"),
                width_px=raw.get("width_px"),
                height_px=raw.get("height_px"),
            )
        )
    store.replace_pages(book, pages)
    for page in book.pages:
        name = f"page-{page.index:03d}.png"
        art = _open(folder / "pages" / name)
        if art is None:
            if page.status == "done":
                page.status = "pending"
                store.save_page(page)
            continue
        raw_img = _open(folder / "raw" / name)
        raw_revision = (
            store.put_png(raw_img, f"page-{page.index:03d}-raw", _imported(v1_id, "page_raw"))[1]
            if raw_img is not None
            else None
        )
        _, art_revision = store.put_png(art, f"page-{page.index:03d}", _imported(v1_id, "page"))
        store.set_page_art(page, art_revision, raw_revision)
        page.status = "done"
        store.save_page(page)

    # Cover.
    cover = book.cover
    cover.title = state.get("cover_title", "")
    cover.prompt = state.get("cover_prompt", "")
    cover_img = _open(folder / "cover" / "cover.png")
    if cover_img is not None:
        _, revision = store.put_png(cover_img, "cover", _imported(v1_id, "cover"))
        store.set_cover_art(cover, revision)
        cover.status = "done"
    store.save_cover(cover)
    return pub_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Importa os livros da v1 (output/web) para a v2.")
    parser.add_argument("source", type=Path, help="pasta output/web da v1")
    parser.add_argument("--dry-run", action="store_true", help="só lista o que seria importado")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    source: Path = args.source.resolve()
    folders = sorted(p for p in source.iterdir() if (p / "session.json").is_file())
    if not folders:
        raise SystemExit(f"nenhum livro da v1 encontrado em {source}")
    runtime = build_runtime()
    ws = LOCAL_WORKSPACE_ID
    done = _already_imported(runtime, ws)
    imported = skipped = failed = 0
    for folder in folders:
        state = json.loads((folder / "session.json").read_text(encoding="utf-8"))
        title = state.get("title") or folder.name
        if str(state.get("id")) in done:
            log.info("= %s (%s): já importado", title, folder.name)
            skipped += 1
            continue
        if args.dry_run:
            log.info("+ %s (%s): %d páginas", title, folder.name, len(state.get("pages") or []))
            continue
        try:
            pub_id = import_book(runtime, ws, folder)
        except Exception:
            log.exception("! %s (%s): falhou", title, folder.name)
            failed += 1
            continue
        log.info("+ %s (%s) → %s", title, folder.name, pub_id)
        imported += 1
    log.info("importados: %d · já existentes: %d · falhas: %d", imported, skipped, failed)


if __name__ == "__main__":
    main()
