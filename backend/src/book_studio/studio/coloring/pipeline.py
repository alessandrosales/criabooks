"""Coloring book generation pipeline, ported from v1 (``web/book_pipeline.py``,
``web/routers/studio.py``, ``web/line_check.py``).

Every image job of a book is built from the book's own state only: its style prompt,
locked story bible, cast designs, model sheets and style anchor (v1 behaviour kept).
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PIL import Image

from book_studio.generation.application.handlers import (
    CancelRequestedError,
    PauseRequestedError,
    check_cancelled,
)
from book_studio.generation.application.images import (
    generate_matching,
    get_provider,
)
from book_studio.generation.application.llm import call_text_llm, extract_json_object
from book_studio.kinds.plugins._illustrated.identity import DetailLevel
from book_studio.kinds.plugins.coloring_book.brief import (
    BibleCharacter,
    StoryBible,
    build_story_bible,
    reads_right_to_left,
    structure_for_category,
)
from book_studio.kinds.plugins.coloring_book.brief import story_context as build_story_context
from book_studio.kinds.plugins.coloring_book.identity import (
    SHEET_SIZE,
    build_character_sheet_prompt,
    cast_block,
    design_character,
    design_source,
    match_cast_ids,
    render_design,
    sheet_style_for,
    style_anchor_prompt,
    world_block,
)
from book_studio.kinds.plugins.coloring_book.presets import CATEGORY_META
from book_studio.kinds.plugins.coloring_book.prompts import (
    PAGE_LAYOUT_PROMPTS,
    compose_page_prompt,
    effective_negative_prompt,
    line_standard_directive,
)
from book_studio.kinds.plugins.coloring_book.standards import (
    LineStandard,
    caption_word_cap,
    line_standard,
    page_beats,
    reading_standard,
)
from book_studio.kinds.plugins.coloring_book.story import (
    CharacterBrief,
    ScriptedPage,
    StoryGenerationError,
    generate_book_finishing,
    generate_full_book_blueprint,
)
from book_studio.production.application.rendering import (
    AUTO_THICKEN_MM,
    MAX_THICKEN_MM,
    auto_thicken,
    caption_rows,
    fit_color_to_page,
    measure_line_art,
    prepare_page,
    score_line_art,
    thicken,
    thicken_px_needed,
    to_line_art,
)
from book_studio.production.application.spec import BookConfig, ProcessingConfig
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource, Provenance
from book_studio.studio import image_judge, scene_memory
from book_studio.studio.coloring.book import Book, BookCharacter, BookStore, PageState, provenance

log = logging.getLogger("book_studio.studio.coloring")

_ASSETS = Path(__file__).resolve().parents[2] / "kinds" / "plugins" / "coloring_book" / "assets"


# -- provider -------------------------------------------------------------------------
def provider_for(book: Book) -> tuple[str, str | None]:
    """The workspace's image provider, or the first available one (ChatGPT plan first)."""
    return book.ai.image()


def text_provider_for(book: Book) -> tuple[str, str | None]:
    return book.ai.text()


# -- story context (v1 routers/studio.py) -------------------------------------------
def story_context(book: Book) -> str:
    """Bible first; the briefing's raw idea is dropped once the guide has its own premise."""
    brief, bible = book.story_brief, book.story_bible
    if bible is not None and bible.logline.strip():
        brief = brief.model_copy(update={"logline": ""})
    return build_story_context(brief, bible, book.category)


def caption_cap(book: Book) -> int:
    standard = reading_standard(book.story_brief, book.category, book.preset_id)
    return caption_word_cap(standard, book.page_layout)


def beats_for(book: Book, pages: int) -> list[str]:
    return page_beats(
        structure=structure_for_category(book.category),
        pages=pages,
        bible=book.story_bible,
        brief=book.story_brief,
    )


def story_premise(book: Book, premise: str = "") -> str:
    bible = book.story_bible
    for candidate in (
        premise,
        bible.logline if bible is not None and bible.locked else "",
        book.story_brief.logline,
        book.story_premise,
    ):
        if candidate.strip():
            return candidate.strip()
    return ""


def is_rtl(book: Book) -> bool:
    return reads_right_to_left(book.story_brief)


# -- cast (v1 book_pipeline.py) -------------------------------------------------------
def design_is_fresh(character: BookCharacter) -> bool:
    return (
        character.design is not None
        and not character.design.is_empty()
        and character.design_source == design_source(character.name, character.description)
    )


def design_text(character: BookCharacter) -> str:
    return render_design(
        character.name,
        character.design if design_is_fresh(character) else None,
        character.description,
    )


def sheet_is_fresh(character: BookCharacter) -> bool:
    if character.sheet_status != "ready" or character.sheet_revision_id is None:
        return False
    return character.sheet_source in {"", design_source(character.name, character.description)}


def sync_bible_cast(store: BookStore, book: Book) -> int:
    """Registers the locked bible's cast as book characters (matched by name)."""
    bible = book.story_bible
    if bible is None:
        return 0
    existing = {c.name.strip().lower() for c in book.characters}
    created = 0
    with store.services() as sv:
        for char in bible.characters:
            key = char.name.strip().lower()
            if not key or key in existing:
                continue
            description = "; ".join(p for p in (char.look.strip(), char.personality.strip()) if p)
            added = sv.identity.add_character(book.ws, book.id, char.name, description[:600])
            book.characters.append(BookCharacter.of(added))
            existing.add(key)
            created += 1
    return created


def fallback_cast_ids(book: Book) -> list[str]:
    return [book.characters[0].id] if len(book.characters) == 1 else []


def page_character_ids(book: Book, page: PageState) -> list[str]:
    own = {c.id for c in book.characters}
    return [cid for cid in dict.fromkeys(page.character_ids) if cid in own]


def character_references(store: BookStore, book: Book, ids: list[str]) -> list[tuple[str, bytes]]:
    by_id = {c.id: c for c in book.characters}
    refs: list[tuple[str, bytes]] = []
    for cid in ids:
        character = by_id.get(cid)
        if character is not None and character.sheet_revision_id:
            refs.append((character.name, store.read(character.sheet_revision_id)))
    return refs


def world_rules(book: Book) -> list[str]:
    bible = book.story_bible
    return list(bible.world_rules) if bible is not None and bible.locked else []


def book_world(book: Book) -> str:
    bible = book.story_bible
    if bible is not None and bible.locked:
        if bible.world_rules:
            return "; ".join(bible.world_rules[:3])
        if bible.summary.strip():
            return bible.summary.strip()[:400]
    if book.story_brief.world.strip():
        return book.story_brief.world.strip()
    return story_premise(book)[:400]


def page_processing(book: Book, page: PageState, cfg: BookConfig) -> ProcessingConfig:
    """Lettered pages keep smaller specks (dots, accents)."""
    if book.caption_enabled and page.caption_text.strip():
        return cfg.processing.model_copy(
            update={"min_component_px": min(cfg.processing.min_component_px, 12)}
        )
    return cfg.processing


@dataclass
class ImageJob:
    prompt: str
    negative_prompt: str
    processing: ProcessingConfig
    references: list[tuple[str, bytes]]
    style_reference: bytes | None


def approved_scene(store: BookStore, book: Book, page: PageState) -> list[bytes]:
    """The approved earlier page that shows most of this page's cast, if any."""
    earlier = [
        scene_memory.Scene(p.art_revision_id, frozenset(page_character_ids(book, p)))
        for p in sorted(book.pages, key=lambda p: p.index)
        if p.index < page.index
        and p.status == "done"
        and p.art_revision_id
        and (p.qa or {}).get("ok", True)
        and (p.review or {}).get("ok", True)
    ]
    revision = scene_memory.best_match(frozenset(page_character_ids(book, page)), earlier)
    return [_review_image(store, revision)] if revision else []


def page_job(store: BookStore, book: Book, page: PageState, cfg: BookConfig) -> ImageJob:
    layout = book.page_layout
    embedded_text = page.caption_text.strip() if book.caption_enabled else ""
    base = compose_page_prompt(
        book.context_prompt,
        page.prompt,
        page.index,
        len(book.pages),
        page_layout=layout,
        caption_text=embedded_text,
        caption_position=book.caption_position,
        caption_font_family=book.caption_font_family,
        caption_font_bold=book.caption_font_bold,
    )
    ids = page_character_ids(book, page)
    by_id = {c.id: c for c in book.characters}
    std = standard_for(book)
    prompt = "\n\n".join(
        part
        for part in (
            base,
            line_standard_directive(std),
            world_block(world_rules(book)),
            cast_block([design_text(by_id[cid]) for cid in ids]) if book.characters else "",
        )
        if part
    )
    negative = effective_negative_prompt(
        cfg.negative_prompt, has_embedded_text=bool(embedded_text), page_layout=layout
    )
    anchor = book.identity.anchor_revision_id
    return ImageJob(
        prompt=prompt,
        negative_prompt=negative,
        processing=page_processing(book, page, cfg),
        references=character_references(store, book, ids),
        style_reference=store.read(anchor) if anchor else None,
    )


# -- style anchor --------------------------------------------------------------------
_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}
_MAX_ANCHOR_REFERENCES = 6


def layout_presets(category: str) -> list[str]:
    """Keys (``category/file``) of the category's sample pages shipped with the plugin."""
    directory = _ASSETS / "page-layouts" / category
    if not directory.is_dir():
        return []
    return [
        f"{category}/{p.name}"
        for p in sorted(directory.iterdir())
        if p.suffix.lower() in _IMAGE_SUFFIXES
    ]


def layout_preset_path(key: str) -> Path | None:
    """The file of a preset key, only if it is one of the plugin's own sample pages."""
    category, _, name = key.partition("/")
    if key not in layout_presets(category):
        return None
    return _ASSETS / "page-layouts" / category / name


def layout_preset_label(key: str) -> str:
    stem = Path(key).stem
    return re.sub(r"^\d+-", "", stem).replace("-", " ").capitalize()


def anchor_preset_keys(book: Book) -> list[str]:
    """Selected sample pages of the book's category (default: the first one, as in v1)."""
    available = layout_presets(book.category)
    stored = book.identity.story.get("anchor_presets")
    if stored is None:
        return available[:1]
    return [k for k in stored if k in available]


def anchor_upload_ids(book: Book) -> list[str]:
    return [str(r) for r in book.identity.story.get("anchor_uploads", [])]


@cache
def _preset_bytes(key: str) -> bytes | None:
    path = layout_preset_path(key)
    return path.read_bytes() if path else None


def anchor_references(store: BookStore, book: Book) -> list[bytes]:
    """Every selected reference: the author's uploads first, then the category samples."""
    refs = [store.read(rid) for rid in anchor_upload_ids(book)]
    refs += [data for k in anchor_preset_keys(book) if (data := _preset_bytes(k))]
    return refs[:_MAX_ANCHOR_REFERENCES]


def generate_anchor(
    store: BookStore,
    book: Book,
    world: str = "",
    *,
    detail_level: DetailLevel | None = None,
) -> None:
    """Draws and saves the book's own style anchor, guided by the chosen references."""
    cfg = book.config()
    provider_name, model = provider_for(book)
    refs = anchor_references(store, book)
    level = detail_level or book.anchor_detail_level
    store.save_story(book, anchor_detail_level=level)
    prompt = style_anchor_prompt(
        style_context=book.context_prompt,
        world=world or book_world(book),
        page_layout_rule=PAGE_LAYOUT_PROMPTS.get(book.page_layout, ""),
        layout_reference=bool(refs),
        detail_level=level,
    )
    img = generate_matching(
        get_provider(provider_name, model),
        prompt,
        target_size=cfg.image_px,
        negative_prompt=cfg.negative_prompt,
        style_reference=refs[0] if refs else None,
        extra_style=refs[1:] or None,
    )
    line_art = to_line_art(img, book.processing)
    asset = (
        store.asset_of(book.identity.anchor_revision_id)
        if book.identity.anchor_revision_id
        else None
    )
    _, revision = store.put_png(
        line_art,
        "style-anchor",
        provenance(
            GeneratorSource.AI_IMAGE,
            provider=provider_name,
            model=model,
            role="style_anchor",
            detail_level=level,
        ),
        asset,
    )
    store.set_anchor(book, revision)


def ensure_anchor(store: BookStore, book: Book) -> None:
    """Every generation starts from the book's anchor (v1 ``ensure_book_anchor``)."""
    if book.identity.anchor_revision_id is None:
        generate_anchor(store, book)


# -- characters ----------------------------------------------------------------------
def ensure_design(store: BookStore, book: Book, char: BookCharacter) -> None:
    """Expands the description into a detailed design; a failure keeps the description."""
    if design_is_fresh(char):
        return
    provider_name, model = text_provider_for(book)
    try:
        design = design_character(
            name=char.name,
            description=char.description,
            category=book.category,
            style_context=book.context_prompt,
            story_context=story_context(book),
            others=[c.name for c in book.characters if c.id != char.id],
            provider=provider_name,
            model=model,
        )
    except Exception:
        log.warning("character design failed for %s; using its description", char.name)
        return
    char.design = design
    char.design_source = design_source(char.name, char.description)
    store.save_character(char)


def render_sheet(store: BookStore, book: Book, char: BookCharacter) -> None:
    """Designs (if needed) and draws one character's model sheet in the book's own style."""
    cfg = book.config()
    ensure_anchor(store, book)
    ensure_design(store, book, char)
    provider_name, model = provider_for(book)
    prompt = build_character_sheet_prompt(
        name=char.name,
        design_text=design_text(char),
        style_context=book.context_prompt,
        sheet_style=sheet_style_for(book.preset),
    )
    identity_refs = (
        [(char.name, store.read(char.upload_revision_id))] if char.upload_revision_id else None
    )
    anchor = book.identity.anchor_revision_id
    img = generate_matching(
        get_provider(provider_name, model),
        prompt,
        target_size=SHEET_SIZE,
        negative_prompt=cfg.negative_prompt,
        references=identity_refs,
        style_reference=store.read(anchor) if anchor else None,
    )
    sheet = to_line_art(img, book.processing)
    asset = store.asset_of(char.sheet_revision_id) if char.sheet_revision_id else None
    _, revision = store.put_png(
        sheet,
        f"sheet-{char.name}",
        provenance(
            GeneratorSource.AI_IMAGE, provider=provider_name, model=model, role="character_sheet"
        ),
        asset,
    )
    char.sheet_revision_id = revision
    char.sheet_status = "ready"
    char.approved = True
    char.error = None
    char.sheet_source = design_source(char.name, char.description)
    store.save_character(char)


# -- line QA (v1 web/line_check.py) ----------------------------------------------------
def standard_for(book: Book) -> LineStandard:
    return line_standard(book.story_brief, book.category, book.preset_id)


def _exclude_rows(book: Book, page: PageState, height: int) -> tuple[int, int] | None:
    if book.caption_enabled and page.caption_text.strip():
        return caption_rows(height, book.settings.caption_position.value)
    return None


def record_metrics(book: Book, page: PageState, img: Image.Image, dpi: int) -> None:
    std = standard_for(book)
    metrics = measure_line_art(
        img,
        dpi,
        min_region_mm=std.min_region_mm,
        exclude_rows=_exclude_rows(book, page, img.height),
    )
    page.line_main_mm = metrics.main_line_mm
    page.line_detail_mm = metrics.detail_line_mm
    page.tiny_regions = metrics.tiny_regions


def finish_new_page(book: Book, page: PageState, img: Image.Image, dpi: int) -> Image.Image:
    """Quietly thickens a freshly processed page when it is only slightly thin, then measures."""
    fixed, added = auto_thicken(img, dpi, standard_for(book).line_min_mm, max_mm=AUTO_THICKEN_MM)
    page.line_fixed_px = added
    record_metrics(book, page, fixed, dpi)
    return fixed


def thicken_page(store: BookStore, book: Book, page: PageState) -> int:
    """Thickens the saved page up to the standard (measured on the current file, never stale)."""
    if page.art_revision_id is None:
        return 0
    cfg = book.config()
    img = store.read_image(page.art_revision_id).convert("L")
    record_metrics(book, page, img, cfg.dpi)
    add = thicken_px_needed(
        page.line_main_mm, standard_for(book).line_min_mm, cfg.dpi, MAX_THICKEN_MM
    )
    if not add:
        store.save_page(page)
        return 0
    fixed = thicken(img, add)
    asset = store.asset_of(page.art_revision_id)
    _, revision = store.put_png(
        fixed,
        f"page-{page.index:03d}",
        provenance(GeneratorSource.PROCEDURAL, step="thicken", px=add),
        asset,
    )
    store.set_page_art(page, revision, page.raw_revision_id)
    page.line_fixed_px += add
    record_metrics(book, page, fixed, cfg.dpi)
    store.save_page(page)
    return add


def reprocess_page(store: BookStore, book: Book, page: PageState) -> bool:
    """Rebuilds the page from the model's original image (drops manual thickening)."""
    if page.raw_revision_id is None or page.art_revision_id is None:
        return False
    cfg = book.config()
    raw = store.read_image(page.raw_revision_id)
    processed = prepare_page(raw, cfg.image_px, page_processing(book, page, cfg))
    processed = finish_new_page(book, page, processed, cfg.dpi)
    asset = store.asset_of(page.art_revision_id)
    _, revision = store.put_png(
        processed,
        f"page-{page.index:03d}",
        provenance(GeneratorSource.PROCEDURAL, step="reprocess"),
        asset,
    )
    store.set_page_art(page, revision, page.raw_revision_id)
    page.width_px, page.height_px = processed.size
    store.save_page(page)
    return True


# -- pages ---------------------------------------------------------------------------
def _save_page_image(
    store: BookStore, book: Book, page: PageState, raw: Image.Image, job: ImageJob, prov: Provenance
) -> None:
    """Processes the model's image into the page's line art, saves both and clears the review."""
    cfg = book.config()
    processed = prepare_page(raw, cfg.image_px, job.processing)
    processed = finish_new_page(book, page, processed, cfg.dpi)
    raw_asset = store.asset_of(page.raw_revision_id) if page.raw_revision_id else None
    _, raw_revision = store.put_png(raw, f"page-{page.index:03d}-raw", prov, raw_asset)
    art_asset = store.asset_of(page.art_revision_id) if page.art_revision_id else None
    _, art_revision = store.put_png(processed, f"page-{page.index:03d}", prov, art_asset)
    store.set_page_art(page, art_revision, raw_revision)
    page.width_px, page.height_px = processed.size
    page.review = None
    page.qa = None
    page.status = "done"


def generate_page(
    store: BookStore, book: Book, page: PageState, *, candidates: int = 1, seed: int | None = None
) -> None:
    """Draws one interior page: anchor + cast sheets + designs, then line art and QA."""
    cfg = book.config()
    ensure_anchor(store, book)
    provider_name, model = provider_for(book)
    job = page_job(store, book, page, cfg)
    page.status = "generating"
    page.error = None
    page.seed = seed
    store.save_page(page)
    try:
        best: image_judge.JudgedImage | None = None
        best_score = float("-inf")
        provider = get_provider(provider_name, model)
        continuity = approved_scene(store, book, page)
        for _ in range(max(1, candidates)):
            check_cancelled()

            def draw(text: str) -> Image.Image:
                return generate_matching(
                    provider,
                    text,
                    target_size=cfg.image_px,
                    negative_prompt=job.negative_prompt,
                    seed=seed,
                    references=job.references or None,
                    style_reference=job.style_reference,
                    continuity=continuity or None,
                )

            def fix(text: str, current: bytes) -> Image.Image:
                return generate_matching(
                    provider,
                    text,
                    target_size=cfg.image_px,
                    negative_prompt=job.negative_prompt,
                    references=job.references or None,
                    edit_source=current,
                )

            judged = image_judge.generate_judged(
                draw,
                job.prompt,
                f"Página de livro de colorir (arte de linha). Pedido: {job.prompt}",
                fix=fix,
                sheets=job.references,
            )
            if candidates <= 1:
                best = judged
                break
            score = score_line_art(prepare_page(judged.image, cfg.image_px, job.processing))
            if score > best_score:
                best, best_score = judged, score
            if best_score >= 0.98:
                break
        if best is None:
            raise RuntimeError("o provedor não retornou nenhuma imagem")
        prov = provenance(
            GeneratorSource.AI_IMAGE,
            provider=provider_name,
            model=model,
            seed=seed if provider.supports_seed else None,
            role="page",
            index=page.index,
        )
        _save_page_image(store, book, page, best.image, job, prov)
        page.qa = best.summary() if best.judged else None
    except (CancelRequestedError, PauseRequestedError):
        page.status = "done" if page.art_revision_id else "pending"
        page.error = None
        raise
    except Exception as exc:  # provider/processing failures surface on the page
        page.status = "error"
        page.error = str(exc)
        raise
    finally:
        page.updated_at = utcnow()
        store.save_page(page)


_MAX_PROMPT = 4000


def _edit_prompt(book: Book, page: PageState, instruction: str) -> str:
    parts = [
        book.context_prompt.strip(),
        "PAGE EDIT: this is a revision of an existing coloring page, not a new drawing.",
        f"REQUESTED CHANGE: {instruction.strip()}",
        f"SCENE OF THIS PAGE (context only, already drawn): {page.prompt.strip()}"
        if page.prompt.strip()
        else "",
    ]
    if book.caption_enabled and page.caption_text.strip():
        clean = page.caption_text.strip().replace('"', "'")
        parts.append(f'The lettered caption in the drawing must read exactly: "{clean}".')
    parts.append(
        "Add any new element in the same drawing style and line weight as the rest of the "
        "page, integrated into the scene. Keep it a clean black-and-white coloring page."
    )
    return "\n\n".join(p for p in parts if p)


def edit_page(store: BookStore, book: Book, page: PageState, instruction: str) -> None:
    """Changes one page using its current image as the anchor ("put a bird in this scene").

    The model receives the page itself as the first reference and redraws it with only the
    requested change; the change is appended to the page's scene so a later regeneration
    keeps it.
    """
    source = page.raw_revision_id or page.art_revision_id
    if source is None:
        raise InvalidInputError("Gere a ilustração da página antes de editá-la")
    if not instruction.strip():
        raise InvalidInputError("Descreva a alteração da página")
    cfg = book.config()
    provider_name, model = provider_for(book)
    job = page_job(store, book, page, cfg)
    page.status = "generating"
    page.error = None
    store.save_page(page)
    try:
        img = generate_matching(
            get_provider(provider_name, model),
            _edit_prompt(book, page, instruction),
            target_size=cfg.image_px,
            negative_prompt=job.negative_prompt,
            references=job.references or None,
            edit_source=store.read(source),
        )
        prov = provenance(
            GeneratorSource.AI_IMAGE,
            provider=provider_name,
            model=model,
            role="page_edit",
            index=page.index,
            instruction=instruction.strip()[:400],
        )
        _save_page_image(store, book, page, img, job, prov)
        note = f"Ajuste: {instruction.strip()}"
        merged = f"{page.prompt.strip()}\n{note}".strip()
        if len(merged) <= _MAX_PROMPT:
            page.prompt = merged
    except (CancelRequestedError, PauseRequestedError):
        page.status = "done" if page.art_revision_id else "pending"
        page.error = None
        raise
    except Exception as exc:
        page.status = "error" if page.art_revision_id is None else "done"
        page.error = str(exc)
        raise
    finally:
        page.updated_at = utcnow()
        store.save_page(page)


# -- AI review -------------------------------------------------------------------------
_REVIEW_INSTRUCTIONS = (
    "You are the art editor of a coloring book publisher. You inspect one finished page "
    "image and answer ONLY with a JSON object. Write every note in Brazilian Portuguese, "
    "short and concrete (what is wrong and where). Do not comment on line thickness in "
    "millimetres, print margins or resolution."
)


def _review_prompt(book: Book, page: PageState) -> str:
    meta = next((c for c in CATEGORY_META if c["id"] == book.category), None)
    category = f"{meta['name']} ({meta['tagline']})" if meta else book.category
    expected = page.caption_text.strip() if book.caption_enabled else ""
    text_rule = (
        f'The page must show exactly this lettered text, spelled correctly: "{expected}". '
        "Report the text you can read in the image."
        if expected
        else "The page must contain NO text, letters, numbers or signatures. Report any text "
        "you can read in the image."
    )
    style = book.context_prompt.strip()[:1200]
    return "\n\n".join(
        [
            f"Category of the book: {category}. Style preset: {book.preset.name}.",
            f"Style the drawing must follow:\n{style}" if style else "",
            f"Scene of this page: {page.prompt.strip()[:1200]}" if page.prompt.strip() else "",
            "Check exactly three things:",
            f"1. TEXT. {text_rule}",
            "2. DEFORMATION. Look for anatomical or structural errors: extra or missing "
            "fingers, limbs or eyes, melted or merged faces, broken objects, impossible "
            "perspective, garbled shapes.",
            "3. STYLE. Do the strokes and the drawing style match the category and style "
            "above (e.g. bold and simple for cozy, cute chibi for kawaii, manga inking for "
            "manga, intricate patterns for adult)? Is it clean black-and-white line art?",
            "Answer with this JSON shape:\n"
            '{"text": {"ok": true, "found": "<text read in the image, or empty>", '
            '"notes": ""}, "deformation": {"ok": true, "notes": ""}, '
            '"style": {"ok": true, "notes": ""}}',
        ]
    )


def _review_image(store: BookStore, revision_id: str) -> bytes:
    img = store.read_image(revision_id).convert("L")
    img.thumbnail((1024, 1024))
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def _check(raw: object) -> dict[str, object]:
    data = raw if isinstance(raw, dict) else {}
    return {
        "ok": bool(data.get("ok", False)),
        "notes": str(data.get("notes") or "").strip(),
        **({"found": str(data.get("found") or "").strip()} if "found" in data else {}),
    }


def review_page(store: BookStore, book: Book, page: PageState) -> dict[str, object]:
    """AI review of one page: expected text, deformations and strokes vs. the category."""
    if page.art_revision_id is None:
        raise InvalidInputError("Página sem ilustração")
    provider_name, model = text_provider_for(book)
    answer = call_text_llm(
        _REVIEW_INSTRUCTIONS,
        _review_prompt(book, page),
        provider=provider_name,
        model=model,
        image=_review_image(store, page.art_revision_id),
    )
    parsed = extract_json_object(answer)
    checks = {key: _check(parsed.get(key)) for key in ("text", "deformation", "style")}
    review: dict[str, object] = {
        "revision_id": page.art_revision_id,
        "checked_at": utcnow().isoformat(),
        "expected_text": page.caption_text.strip() if book.caption_enabled else "",
        **checks,
        "ok": all(bool(c["ok"]) for c in checks.values()),
    }
    page.review = review
    store.save_page(page)
    return review


# -- cover ---------------------------------------------------------------------------
def _cover_story_memory(book: Book) -> str:
    lines: list[str] = []
    if book.story_synopsis.strip():
        lines.append(book.story_synopsis.strip())
    bible = book.story_bible
    if bible is not None and bible.locked:
        if bible.tone.strip():
            lines.append(f"Tone: {bible.tone.strip()}")
        for char in bible.characters:
            lines.append(f"Character {char.name}: {char.look}")
    for page in book.pages:
        bits = [part for part in (page.title.strip(), page.caption_text.strip()) if part]
        if bits:
            lines.append(f"Page {page.index}: " + " — ".join(bits))
    return "\n".join(lines)


def _cover_lettering(book: Book, title: str) -> str:
    clean = (title.strip() or book.title).replace('"', "'")
    author = book.author.strip().replace('"', "'")
    lines = [
        "TITLE LETTERING (part of the artwork, not a caption): letter the book title "
        f'exactly as "{clean}", with every word and letter spelled correctly and '
        "nothing added or left out.",
        "Design the lettering like a bestselling picture-book cover: large, playful and "
        "easy to read, with hand-crafted typography that belongs to this story (shapes, "
        "textures or small motifs taken from its world). Place it wherever it best suits "
        "the composition, usually across the top, and compose the scene around it so it "
        "never covers the character's face or key action. No banner or plain band behind "
        "it unless it is part of the illustration.",
    ]
    if author:
        lines.append(f'Add the author line "{author}" in small, simple letters.')
    lines.append(
        "PRINT SAFE ZONE: the cover is trimmed and cropped in print. Keep the title and the "
        "author line entirely inside the central area, at least 10% of the image width away "
        "from the left and right edges and at least 8% of the image height away from the top "
        "and bottom edges. Break a long title into several lines and size it so no letter "
        "gets close to an edge. Place the author line well above the bottom edge, never "
        "touching it."
    )
    lines.append(
        "Render no other text: no subtitle, slogan, page numbers, publisher name, "
        "barcode or watermark."
    )
    return " ".join(lines)


_TEXT_BANS = re.compile(r"^(?:\w+ )?(?:text|lettering|letters|typography)$|speech bubbles?")


def _cover_negative_prompt(book_negative: str, color: bool) -> str:
    base = (
        "watermark, signature, blurry, low quality, distorted proportions"
        if color
        else ", ".join(
            term
            for term in (t.strip() for t in book_negative.split(","))
            if term and not _TEXT_BANS.search(term.lower())
        )
    )
    return f"misspelled title, garbled letters, extra text, {base}".rstrip(", ")


def _compose_cover_prompt(book: Book, title: str, direction: str, color: bool) -> str:
    memory = _cover_story_memory(book)
    characters = "\n".join(f"- {design_text(c)}" for c in book.characters if c.name.strip())
    parts = [
        book.context_prompt.strip(),
        "COVER ART DIRECTION:\n"
        + (
            direction.strip()
            or "Design a captivating, friendly cover that represents the whole story."
        ),
        "STORY MEMORY (use only as conceptual reference, do not render body text):\n" + memory
        if memory
        else "",
        "MAIN CHARACTERS (identical to their model sheet reference images):\n" + characters
        if characters
        else "",
        (
            "COVER OVERRIDE: ignore any black-and-white, line-art-only or 'no text' "
            "instruction from the book context for this cover. Create one single "
            "full-bleed cover illustration in FULL COLOR, with a cohesive and inviting "
            "palette suitable for children. Keep the drawing style and characters "
            "consistent with the book."
            if color
            else "COVER OVERRIDE: ignore any 'no text' instruction from the book context "
            "for this cover. Create one single full-page coloring-book cover in clean "
            "black-and-white line art, with the title drawn as outlined letters that "
            "can be colored in."
        ),
        _cover_lettering(book, title),
    ]
    return "\n\n".join(part for part in parts if part)


def render_cover(store: BookStore, book: Book) -> None:
    cfg = book.config()
    cover = book.cover
    color = book.settings.cover_color
    title = cover.title.strip() or book.title
    ensure_anchor(store, book)
    provider_name, model = provider_for(book)
    prompt = _compose_cover_prompt(book, title, cover.prompt, color)
    negative = _cover_negative_prompt(cfg.negative_prompt, color)
    refs = [
        (c.name, store.read(c.sheet_revision_id)) for c in book.characters if c.sheet_revision_id
    ]
    anchor = book.identity.anchor_revision_id
    cover.status = "generating"
    cover.error = None
    store.save_cover(cover)
    try:
        img = generate_matching(
            get_provider(provider_name, model),
            prompt,
            target_size=cfg.image_px,
            negative_prompt=negative,
            references=refs or None,
            style_reference=store.read(anchor) if anchor else None,
        )
        canvas = (
            fit_color_to_page(img, cfg.image_px)
            if color
            else prepare_page(img, cfg.image_px, book.processing)
        )
        asset = store.asset_of(cover.revision_id) if cover.revision_id else None
        _, revision = store.put_png(
            canvas,
            "cover",
            provenance(GeneratorSource.AI_IMAGE, provider=provider_name, model=model, role="cover"),
            asset,
        )
        store.set_cover_art(cover, revision)
        cover.status = "done"
    except (CancelRequestedError, PauseRequestedError):
        cover.status = "done" if cover.revision_id else "pending"
        cover.error = None
        raise
    except Exception as exc:
        cover.status = "error"
        cover.error = str(exc)
        raise
    finally:
        from book_studio.shared.clock import utcnow

        cover.updated_at = utcnow()
        store.save_cover(cover)


# -- text: bible, blueprint, finishing --------------------------------------------------
def generate_bible(store: BookStore, book: Book) -> StoryBible:
    if book.briefing is None:
        raise StoryGenerationError("Preencha e salve o briefing antes de gerar o guia da história.")
    provider_name, model = text_provider_for(book)
    bible = build_story_bible(
        brief=book.story_brief,
        category=book.category,
        preset=book.preset,
        pages=book.briefing.page_count,
        language=book.language,
        cast_size=book.preset.cast,
        provider=provider_name,
        model=model,
    )
    store.save_bible(book, bible)
    return bible


def apply_blueprint(store: BookStore, book: Book, pages: int) -> None:
    """Writes concept, cast and every page's scene (v1 autopilot phase 1)."""
    provider_name, model = text_provider_for(book)
    bible = book.story_bible
    if bible is not None and bible.locked:
        sync_bible_cast(store, book)
    fixed_cast = [
        CharacterBrief(id=c.id, name=c.name, description=c.description) for c in book.characters
    ]
    blueprint = generate_full_book_blueprint(
        pages=pages,
        preset=book.preset,
        style_context=book.context_prompt,
        premise_hint=story_premise(book),
        mode=book.story_mode,  # type: ignore[arg-type]
        language=book.language,
        story_context=story_context(book),
        page_beats=beats_for(book, pages),
        caption_max_words=caption_cap(book),
        fixed_cast=fixed_cast or None,
        provider=provider_name,
        model=model,
    )
    store.set_title(book, blueprint.title)
    store.save_story(
        book, premise=blueprint.premise, synopsis=blueprint.synopsis, mode=blueprint.mode
    )
    if not fixed_cast:
        with store.services() as sv:
            for gen in blueprint.characters:
                added = sv.identity.add_character(book.ws, book.id, gen.name, gen.description)
                book.characters.append(BookCharacter.of(added))
    cast_pairs = [(c.id, c.name) for c in book.characters]
    new_pages = [
        PageState(
            id="",
            index=p.index,
            title=p.title,
            prompt=p.scene_prompt,
            caption_text=p.caption_text,
            beat=p.beat,
            character_ids=(
                match_cast_ids(p.character_names, p.scene_prompt, cast_pairs)
                or fallback_cast_ids(book)
            ),
        )
        for p in blueprint.pages
    ]
    store.replace_pages(book, new_pages)


def apply_finishing(store: BookStore, book: Book) -> None:
    """Reads the finished book and writes its title, synopsis and cover direction."""
    provider_name, model = text_provider_for(book)
    finishing = generate_book_finishing(
        book_title=book.title,
        author=book.author,
        premise=story_premise(book),
        synopsis=book.story_synopsis,
        language=book.language,
        preset=book.preset,
        style_context=book.context_prompt,
        characters=[
            CharacterBrief(id=c.id, name=c.name, description=c.description) for c in book.characters
        ],
        pages=[
            ScriptedPage(
                index=p.index,
                title=p.title,
                scene_prompt=p.prompt,
                caption_text=p.caption_text,
                beat=p.beat,
            )
            for p in book.pages
        ],
        story_context=story_context(book),
        provider=provider_name,
        model=model,
    )
    if finishing.title:
        store.set_title(book, finishing.title)
        book.cover.title = finishing.title
    if finishing.synopsis:
        store.save_story(book, synopsis=finishing.synopsis)
    if finishing.cover_prompt:
        book.cover.prompt = finishing.cover_prompt
    store.save_cover(book.cover)
    # The welcome and thank-you pages the model wrote; editable in the settings.
    store.save_settings(
        book,
        welcome_title=finishing.front.title[:120],
        welcome_text=finishing.front.text[:1500],
        thanks_title=finishing.back.title[:120],
        thanks_text=finishing.back.text[:600],
    )


def bible_character(
    name: str, look: str = "", personality: str = "", role: str = ""
) -> BibleCharacter:
    return BibleCharacter(name=name, look=look, personality=personality, role=role)


def provenance_upload() -> Provenance:
    return provenance(GeneratorSource.UPLOAD)


def upload_as_anchor_image(book: Book, image: Image.Image) -> Image.Image:
    """An uploaded drawing becomes the anchor after the same line-art cleanup."""
    return to_line_art(image, book.processing)
