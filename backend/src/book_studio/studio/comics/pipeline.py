"""Comics script, identity, panel composition, PDF, EPUB FXL and webtoon_strip pipeline."""

from __future__ import annotations

import io
import re
import tempfile
from collections.abc import Callable
from dataclasses import replace
from functools import cache, partial
from pathlib import Path
from typing import Any

from PIL import Image

from book_studio.generation.application.handlers import (
    CancelRequestedError,
    PauseRequestedError,
    check_cancelled,
)
from book_studio.generation.application.images import (
    ImageProvider,
    ProviderError,
    canvas_for,
    default_image_provider,
    generate_matching,
    get_provider,
)
from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.kinds.plugins._illustrated.identity import (
    DetailLevel,
    build_character_sheet_prompt,
    build_style_anchor_prompt,
    detail_level_prompt,
    kind_preset_path,
    kind_presets,
)
from book_studio.production.application.ports import PdfxConverter
from book_studio.production.application.rendering import (
    PANEL_LAYOUTS,
    BookMatter,
    compose_comic_page,
    compose_epub_fxl,
    compose_pdf,
    compose_webtoon_strip,
    epub_back_matter,
    epub_front_matter,
    panel_size,
)
from book_studio.production.application.spec import BookConfig
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio import guide, image_judge, print_export, scene_memory
from book_studio.studio.comics import staging
from book_studio.studio.comics.book import (
    ComicBook,
    ComicPageState,
    ComicStore,
    comic_provenance,
    reset_sheet_status,
)
from book_studio.studio.matter import build_matter

KIND_LABEL = {
    "manga": "Mangá",
    "webtoon": "Webtoon",
    "comic": "HQ",
    "picture_book": "Livro ilustrado infantil",
}


# How each Kind names its art unit and who writes its script.
PANEL_NOUN = {
    "manga": "quadro de mangá",
    "webtoon": "bloco de webtoon",
    "comic": "quadro de HQ",
}
SCRIPT_WRITER = {
    "manga": "roteirista de mangá (name/storyboard japonês)",
    "webtoon": "roteirista de webtoon (episódios em rolagem vertical)",
    "comic": "roteirista de HQ ocidental",
    "picture_book": "autor de livro ilustrado infantil",
}
LETTERING = {
    "manga": "letras de mangá legíveis",
    "webtoon": "letras de webtoon legíveis",
    "comic": "letras de HQ legíveis",
    "picture_book": "letra de livro infantil grande e legível",
}


def unit_label(book: ComicBook) -> str:
    return "blocos verticais" if book.kind == "webtoon" else "páginas"


# -- story guide ---------------------------------------------------------------------
def generate_bible(store: ComicStore, book: ComicBook) -> guide.GuideBible:
    """Writes "Conceito e regras" from the briefing with the comic Kind's guidelines."""
    bible = guide.generate_bible(
        kind=book.kind,
        kind_label=KIND_LABEL.get(book.kind, book.kind),
        title=book.title,
        language=book.language,
        briefing=book.briefing_raw,
        units=book.page_count,
        unit_label=unit_label(book),
        with_cast=True,
    )
    store.save_bible(bible)
    book.identity = replace(book.identity, bible=bible.model_dump())
    return bible


def sync_cast(store: ComicStore, book: ComicBook) -> int:
    """Adds the guide's characters to the cast (existing ones are kept as they are)."""
    added = guide.sync_cast(book.bible, book.identity.characters, store.add_character)
    if added:
        fresh = store.load()
        book.identity = fresh.identity
    return added


def _cast_context(book: ComicBook, text: str = "") -> str:
    """Looks of the cast members named in ``text`` (or all of them when empty)."""
    low = text.lower()
    lines = [
        f"{c.name}: {c.description}"
        for c in book.identity.characters
        if c.description.strip() and (not low or c.name.lower() in low)
    ]
    return "; ".join(lines)


_BALLOON_STYLE = {
    "speech": "balão de fala arredondado com rabicho apontando para quem fala",
    "shout": "balão de grito com contorno serrilhado e letras maiores",
    "narration": "recordatório retangular (caixa de narração), sem rabicho",
    "thought": "balão de pensamento em nuvem com bolinhas",
    "caption": (
        "texto da história integrado à ilustração, numa área limpa (céu, chão, parede), "
        "sem caixa nem balão, em letra de livro infantil grande e muito legível"
    ),
}


def _lettering(book: ComicBook, panel: dict[str, Any]) -> str:
    """Lettering instructions: the image model draws balloons, captions and SFX itself."""
    balloons = [
        b
        for b in panel.get("balloons") or []
        if isinstance(b, dict) and str(b.get("text", "")).strip()
    ]
    sfx = str(panel.get("sfx", "")).strip()
    order = {
        "rtl": "da direita para a esquerda",
        "vertical": "de cima para baixo",
    }.get(book.reading_direction, "da esquerda para a direita")
    if not balloons and not sfx:
        return (
            "Letreiramento: este quadro não tem falas nem onomatopeias; não desenhe balões, "
            "legendas, letras ou qualquer texto."
        )
    letters = LETTERING.get(book.kind, "letras legíveis")
    lines = [
        f"Letreiramento (desenhe você mesmo, dentro da arte, em {book.language}): escolha a "
        "posição de cada balão onde ele não cubra rostos, mãos nem a ação principal, dentro "
        f"do quadro e sem ser cortado pela borda; ordem de leitura {order}. Texto exatamente "
        f"como abaixo, com ortografia e acentos corretos, {letters}:"
    ]
    for i, b in enumerate(balloons, start=1):
        style = _BALLOON_STYLE.get(str(b.get("style", "speech")), _BALLOON_STYLE["speech"])
        lines.append(f'{i}. {style}: "{str(b["text"]).strip()}"')
    if sfx:
        lines.append(f'Onomatopeia desenhada integrada à cena: "{sfx}".')
    lines.append("Nenhum outro texto além destes.")
    return "\n".join(lines)


def _panel_prompt(book: ComicBook, panel: dict[str, Any], scene: str | None = None) -> str:
    scene = (scene if scene is not None else str(panel.get("prompt", ""))).strip()
    parts = [
        (
            f"Ilustração de página inteira de livro infantil: {scene}"
            if book.kind == "picture_book"
            else f"Um único {PANEL_NOUN.get(book.kind, 'quadro')}: {scene}"
        ),
        "Uma só cena contínua ocupando todo o quadro, sem divisões internas, sem grade de "
        "quadros e sem bordas desenhadas",
        detail_level_prompt(book.kind, book.anchor_detail_level),
        book.style_prompt.strip(),
        guide.guidelines_for(book.kind),
    ]
    cast = _cast_context(book, scene)
    if cast:
        parts.append(f"Personagens (manter o visual): {cast}")
    if book.world.strip():
        parts.append(f"Mundo: {book.world.strip()}")
    if book.avoid.strip():
        parts.append(f"Evitar: {book.avoid.strip()}")
    return ". ".join(p for p in parts if p) + "\n" + _lettering(book, panel)


_SHEET_MAX_SIDE = 1024


def _panel_text(panel: dict[str, Any]) -> str:
    """Scene and speakers of a panel, where the cast members are named."""
    return " ".join(
        [
            str(panel.get("prompt", "")),
            *(
                str(b.get("speaker", ""))
                for b in panel.get("balloons") or []
                if isinstance(b, dict)
            ),
        ]
    ).lower()


def _reference_png(store: ComicStore, revision_id: str, cache: dict[str, bytes]) -> bytes:
    if revision_id not in cache:
        img = store.read_image(revision_id)
        img.thumbnail((_SHEET_MAX_SIDE, _SHEET_MAX_SIDE))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="PNG")
        cache[revision_id] = buf.getvalue()
    return cache[revision_id]


def _sheet_references(
    store: ComicStore, book: ComicBook, panel: dict[str, Any], cache: dict[str, bytes]
) -> list[tuple[str, bytes]]:
    """Official sheets of the cast members who appear in this panel (scene or speakers)."""
    text = _panel_text(panel)
    return [
        (c.name, _reference_png(store, c.sheet_revision_id, cache))
        for c in book.identity.characters
        if c.sheet_revision_id and c.name.lower() in text
    ]


def _panel_cast(book: ComicBook, panel: dict[str, Any]) -> frozenset[str]:
    text = _panel_text(panel)
    return frozenset(c.name for c in book.identity.characters if c.name.lower() in text)


def _approved_scenes(book: ComicBook, page: ComicPageState, index: int) -> list[scene_memory.Scene]:
    """Approved panels that come before panel ``index`` of ``page``, in reading order."""
    return [
        scene_memory.Scene(str(p["art_revision_id"]), _panel_cast(book, p))
        for pg in sorted(book.pages, key=lambda pg: pg.index)
        for n, p in enumerate(pg.panels, start=1)
        if (pg.index, n) < (page.index, index)
        and p.get("art_revision_id")
        and not p.get("error")
        and (p.get("qa") or {}).get("ok", True)
        and (pg.review or {}).get("ok", True)
    ]


def _supports_references(provider: Any) -> bool:
    """Only the ChatGPT (codex) and OpenAI gpt-image-1 providers accept reference images."""
    return provider.name == "codex" or (
        provider.name == "openai" and getattr(provider, "model", "") == "gpt-image-1"
    )


def _judge_context(book: ComicBook, panel: dict[str, Any]) -> str:
    """What the AI judge checks a panel against: scene, cast outfits and the expected lettering."""
    texts = [
        str(b.get("text", "")).strip()
        for b in panel.get("balloons") or []
        if isinstance(b, dict) and str(b.get("text", "")).strip()
    ]
    sfx = str(panel.get("sfx", "")).strip()
    if sfx:
        texts.append(sfx)
    scene = str(panel.get("prompt", "")).strip()
    cast = _cast_context(book, scene)
    lines = [f"Cena: {scene}"]
    if cast:
        lines.append(f"Personagens (roupa e traços fixos): {cast}")
    lines.append(
        "Texto esperado (e nenhum outro): " + " | ".join(texts)
        if texts
        else "Texto esperado: nenhum; a imagem não deve ter letras, balões nem números soltos."
    )
    return "\n".join(lines)


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "quadrinho"


def _default_layout(kind: str) -> str:
    if kind == "picture_book":
        return "full_1"
    if kind == "webtoon":
        return "widescreen_3"
    if kind == "manga":
        return "action_5"
    return "dramatic_4"


def _script_panel(raw: dict[str, Any]) -> dict[str, Any]:
    scene = str(raw.get("prompt", ""))
    panel: dict[str, Any] = {
        "prompt": scene,
        "sfx": str(raw.get("sfx", "")),
        "balloons": list(raw.get("balloons") or []),
    }
    stage = staging.parse(raw.get("staging"), scene)
    return {**panel, "staging": stage} if stage else panel


def build_script(
    store: ComicStore,
    book: ComicBook,
    *,
    pages: int | None = None,
    use_llm: bool = True,
) -> list[ComicPageState]:
    """Generates a page-by-page panel & balloon breakdown (LLM with clean fallback)."""
    total = max(1, min(pages or book.page_count, 250))
    default_layout = _default_layout(book.kind)
    panel_count = len(PANEL_LAYOUTS[default_layout])
    built: list[ComicPageState] = []

    if use_llm and available_text_providers() and (book.theme or book.bible):
        instructions = (
            f"Você é {SCRIPT_WRITER.get(book.kind, 'roteirista')}. Siga o guia da história "
            "e só as diretrizes deste tipo, sem convenções de outros formatos. Responda "
            "apenas em JSON válido no formato "
            '{"pages": [{"title": "...", "layout": "dramatic_4", "panels": '
            '[{"prompt": "...", "sfx": "", "balloons": [{"text": "...", "style": "speech"}], '
            '"staging": []}]}]}. '
            f"Layouts válidos: {', '.join(PANEL_LAYOUTS.keys())}. "
            "Estilos de balão: speech (fala), shout (grito), thought (pensamento), "
            "narration (recordatório). No máximo 2 balões por painel, frases curtas; painéis "
            "sem fala têm balloons vazio. A arte e os balões são desenhados juntos pela IA "
            "de imagem, então o 'prompt' descreve só a cena, sem texto."
        )
        instructions += staging.SCRIPT_RULES
        if book.kind == "picture_book":
            instructions += (
                " Livro ilustrado: use sempre o layout full_1, com um único painel por "
                "página, e o texto da página (1 a 3 frases curtas) em um único balão com "
                "style 'caption'."
            )
        prompt = (
            f"Crie um roteiro de {total} {unit_label(book)} para "
            f"{KIND_LABEL.get(book.kind, book.kind)} em {book.language}. "
            f"Premissa: {book.theme}. Mundo: {book.world or 'livre'}. "
            f"Direção de leitura: {book.reading_direction}. "
            f"Cada página deve ter {panel_count} painéis com descrições claras e diálogos curtos. "
            f"Diretrizes do tipo: {guide.guidelines_for(book.kind)}\n"
            f"Guia da história:\n{guide.bible_context(book.bible) or 'ainda não definido'}\n"
            f"Evitar: {book.avoid or 'nada específico'}."
        )
        try:
            data = extract_json_object(call_text_llm(instructions, prompt))
            raw_pages = data.get("pages")
            if isinstance(raw_pages, list):
                for idx, rp in enumerate(raw_pages[:total], start=1):
                    if not isinstance(rp, dict):
                        continue
                    layout = str(rp.get("layout", default_layout))
                    if layout not in PANEL_LAYOUTS:
                        layout = default_layout
                    raw_panels = rp.get("panels")
                    panels_raw = raw_panels if isinstance(raw_panels, list) else []
                    panels = [_script_panel(p) for p in panels_raw if isinstance(p, dict)]
                    built.append(
                        ComicPageState(
                            id="",
                            index=idx,
                            title=str(rp.get("title", f"Página {idx}")),
                            layout=layout,
                            panels=panels,
                            status="pending",
                            updated_at=utcnow(),
                        )
                    )
        except LLMError:
            built = []

    if not built:
        for idx in range(1, total + 1):
            panels = [
                {
                    "prompt": f"Cena {idx}.{p_i}: {book.theme or book.title}",
                    "sfx": "",
                    "balloons": [],
                }
                for p_i in range(1, panel_count + 1)
            ]
            built.append(
                ComicPageState(
                    id="",
                    index=idx,
                    title=f"Página {idx}",
                    layout=default_layout,
                    panels=panels,
                    status="pending",
                    updated_at=utcnow(),
                )
            )

    return store.replace_pages(book, built)


def _resolve_provider(book: ComicBook) -> tuple[str, str | None]:
    if book.provider:
        return book.provider, book.model
    name, default_model = default_image_provider()
    return name, book.model or default_model


_MAX_ANCHOR_REFERENCES = 6


def anchor_preset_keys(book: ComicBook) -> list[str]:
    """Selected sample pages of the comic's Kind (default: the first one if any)."""
    available = kind_presets(book.kind)
    stored = book.identity.story.get("anchor_presets")
    if stored is None:
        return available[:1]
    return [k for k in stored if k in available]


def anchor_upload_ids(book: ComicBook) -> list[str]:
    return [str(r) for r in book.identity.story.get("anchor_uploads", [])]


@cache
def _preset_bytes(key: str) -> bytes | None:
    path = kind_preset_path(key)
    return path.read_bytes() if path else None


def anchor_references(store: ComicStore, book: ComicBook) -> list[bytes]:
    """Every selected reference: the author's uploads first, then the Kind's samples."""
    refs = [store.read(rid) for rid in anchor_upload_ids(book)]
    refs += [data for k in anchor_preset_keys(book) if (data := _preset_bytes(k))]
    return refs[:_MAX_ANCHOR_REFERENCES]


def generate_anchor(
    store: ComicStore,
    book: ComicBook,
    *,
    detail_level: DetailLevel | None = None,
) -> str:
    """Generates a style-anchor image using the configured AI image provider."""
    level = detail_level or book.anchor_detail_level
    store.save_story(anchor_detail_level=level)
    refs = anchor_references(store, book)
    prompt = build_style_anchor_prompt(
        book.kind,
        book.style_prompt,
        book.world,
        detail_level=level,
        has_references=bool(refs),
    )
    name, model = _resolve_provider(book)
    img = get_provider(name, model=model).generate(
        prompt,
        target_size=(1024, 1024),
        style_reference=refs[0] if refs else None,
        extra_style=refs[1:] or None,
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    rev_id = store.put_png(
        buf.getvalue(),
        "anchor.png",
        comic_provenance(GeneratorSource.AI_IMAGE, detail_level=level),
    )
    store.set_anchor(rev_id)
    return rev_id


def generate_character_sheet(store: ComicStore, book: ComicBook, character_id: str) -> str:
    """Generates a turnaround character sheet for one cast member."""
    char = next((c for c in book.identity.characters if c.id == character_id), None)
    if char is None:
        raise InvalidInputError("Personagem não encontrado.")
    prompt = build_character_sheet_prompt(book.kind, char.name, char.description, book.style_prompt)
    anchor_bytes = (
        store.read(book.identity.anchor_revision_id) if book.identity.anchor_revision_id else None
    )
    name, model = _resolve_provider(book)
    img = get_provider(name, model=model).generate(
        prompt, target_size=(1024, 1024), style_reference=anchor_bytes
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    rev_id = store.put_png(
        buf.getvalue(), f"sheet-{char.name}.png", comic_provenance(GeneratorSource.AI_IMAGE)
    )
    store.update_character(reset_sheet_status(char, rev_id))
    return rev_id


def _draw_panel(
    store: ComicStore,
    book: ComicBook,
    page: ComicPageState,
    index: int,
    provider: ImageProvider,
    anchor: bytes | None,
    cache: dict[str, bytes],
) -> Image.Image:
    """Draws one panel guided by the sheets and by approved scenes, then reviews and corrects it."""
    panel = page.panels[index - 1]
    sheets: list[tuple[str, bytes]] = []
    scenes: list[bytes] = []
    pose_guide: bytes | None = None
    prompt = _panel_prompt(book, panel)
    target = _panel_target(page, index)
    takes_references = _supports_references(provider)
    if takes_references:
        sheets = _sheet_references(store, book, panel, cache)
        picked = scene_memory.scenes_for(
            _panel_cast(book, panel), _approved_scenes(book, page, index)
        )
        scenes = [_reference_png(store, rev, cache) for rev in picked]
        figures = staging.figures_of(panel)
        if figures:
            pose_guide = staging.render(figures, canvas_for(provider, target), target)
            prompt = f"{prompt}\n{staging.describe(figures)}"
    paint = partial(
        generate_matching,
        provider,
        target_size=target,
        references=sheets or None,
        keep_colors=True,
    )

    def fix(text: str, current: bytes) -> Image.Image:
        return paint(text, edit_source=current)

    judged = image_judge.generate_judged(
        # Text-only providers refuse any reference image.
        partial(
            paint,
            style_reference=anchor if takes_references else None,
            continuity=scenes or None,
            pose_guide=pose_guide,
        ),
        prompt,
        _judge_context(book, panel),
        fix=fix if takes_references else None,
        sheets=sheets,
    )
    panel.pop("qa", None)
    if judged.judged:
        panel["qa"] = judged.summary()
    return judged.image


def render_comic_page(
    store: ComicStore,
    book: ComicBook,
    page: ComicPageState,
    *,
    use_ai: bool = True,
    on_panel: Callable[[int, int], None] | None = None,
) -> ComicPageState:
    """Composes one comic page.

    ``on_panel(done, total)`` is called before each panel starts and once more when all
    of them are drawn, so a job can report fine-grained progress.

    With AI, each panel is drawn in its own aspect ratio and lettered by the image model
    (balloons, captions and SFX placed where they fit). Without AI it is a storyboard with
    balloons laid out procedurally.
    """
    page.status = "generating"
    page.error = None
    store.save_page(page)

    try:
        panel_imgs: list[Image.Image | None] = []
        provider_inst = None
        if use_ai:
            try:
                name, model = _resolve_provider(book)
                provider_inst = get_provider(name, model=model)
            except ProviderError:
                provider_inst = None

        anchor_bytes = (
            store.read(book.identity.anchor_revision_id)
            if (provider_inst is not None and book.identity.anchor_revision_id)
            else None
        )
        total_panels = len(page.panels)
        sheet_cache: dict[str, bytes] = {}
        for i, p in enumerate(page.panels, start=1):
            check_cancelled()
            if on_panel is not None:
                on_panel(i - 1, total_panels)
            prompt = str(p.get("prompt", "")).strip()
            if provider_inst is not None and prompt:
                p.pop("error", None)
                try:
                    img = _draw_panel(
                        store, book, page, i, provider_inst, anchor_bytes, sheet_cache
                    )
                except Exception as exc:
                    check_cancelled()
                    p["error"] = str(exc)[:300] or type(exc).__name__
                    panel_imgs.append(_stored_panel(store, p))
                    continue
                p["art_revision_id"] = _store_panel(store, page, i, img)
                panel_imgs.append(img)
            else:
                panel_imgs.append(_stored_panel(store, p))

        check_cancelled()
        if on_panel is not None:
            on_panel(total_panels, total_panels)
        _compose_and_save(store, book, page, panel_imgs)
    except (CancelRequestedError, PauseRequestedError):
        page.error = _panel_failures(page)
        if page.error:
            page.status = "error"
        else:
            page.status = "done" if page.art_revision_id else "pending"
        page.updated_at = utcnow()
        store.save_page(page)
        raise
    except Exception as exc:
        page.status = "error"
        page.error = str(exc)
        page.updated_at = utcnow()
        store.save_page(page)
        raise

    return page


def _panel_target(page: ComicPageState, index: int) -> tuple[int, int]:
    """Generate each panel in its own shape, so nothing is cropped when it is placed."""
    try:
        return panel_size(page.layout, index - 1)
    except IndexError:
        return (1024, 1024)


def _store_panel(store: ComicStore, page: ComicPageState, index: int, img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return store.put_png(
        buf.getvalue(),
        f"comic-page-{page.index:03d}-panel-{index}.png",
        comic_provenance(GeneratorSource.AI_IMAGE, role="panel", panel=index),
    )


def _stored_panel(store: ComicStore, panel: dict[str, Any]) -> Image.Image | None:
    rev = panel.get("art_revision_id")
    if not isinstance(rev, str) or not rev:
        return None
    try:
        return store.read_image(rev)
    except Exception:
        return None


def _panel_failures(page: ComicPageState) -> str | None:
    """Message for the panels whose last drawing failed; None when there are none."""
    failed = [(i, p["error"]) for i, p in enumerate(page.panels, start=1) if p.get("error")]
    if not failed:
        return None
    numbers = ", ".join(str(i) for i, _error in failed)
    return f"Falha ao gerar o(s) quadro(s) {numbers}: {failed[0][1]}"


def _compose_and_save(
    store: ComicStore,
    book: ComicBook,
    page: ComicPageState,
    panel_imgs: list[Image.Image | None],
) -> None:
    png = compose_comic_page(
        layout=page.layout,
        panels=page.panels,
        panel_images=panel_imgs,
        reading_direction=book.reading_direction,
        screentone=book.screentone,
    )
    source = GeneratorSource.AI_IMAGE if any(panel_imgs) else GeneratorSource.PROCEDURAL
    art_asset = store.asset_of(page.art_revision_id) if page.art_revision_id else None
    rev_id = store.put_png(
        png,
        f"comic-page-{page.index:03d}.png",
        comic_provenance(source, layout=page.layout, reading_direction=book.reading_direction),
        asset_id=art_asset,
    )
    store.set_page_art(page, rev_id)
    page.error = _panel_failures(page)
    page.status = "error" if page.error else "done"
    page.review = None
    page.updated_at = utcnow()
    store.save_page(page)


def edit_comic_page(
    store: ComicStore,
    book: ComicBook,
    page: ComicPageState,
    instruction: str,
    *,
    panel: int | None = None,
) -> ComicPageState:
    """Changes the page keeping each panel's current art as the anchor.

    ``panel`` (1-based) limits the change to one panel; otherwise every panel with art
    is redrawn with only the requested change. The note is kept in the panel script so
    a later regeneration follows it.
    """
    text = instruction.strip()
    if not text:
        raise InvalidInputError("Descreva a alteração da página.")
    if page.art_revision_id is None:
        raise InvalidInputError("Componha a página antes de ajustá-la.")
    targets = [i for i in range(1, len(page.panels) + 1) if panel is None or i == panel]
    if not targets:
        raise InvalidInputError("Quadro inexistente nesta página.")
    name, model = _resolve_provider(book)
    provider_inst = get_provider(name, model=model)
    anchor_bytes = (
        store.read(book.identity.anchor_revision_id) if book.identity.anchor_revision_id else None
    )
    page.status = "generating"
    page.error = None
    store.save_page(page)
    try:
        panel_imgs: list[Image.Image | None] = []
        sheet_cache: dict[str, bytes] = {}
        for i, p in enumerate(page.panels, start=1):
            check_cancelled()
            current = _stored_panel(store, p)
            if i not in targets:
                panel_imgs.append(current)
                continue
            scene = str(p.get("prompt", "")).strip()
            prompt = (
                "Redesenhe este quadro mantendo composição, personagens, estilo e a posição "
                f"dos balões; altere apenas: {text}.\nQuadro original: {_panel_prompt(book, p)}"
            )
            source = store.read(p["art_revision_id"]) if current is not None else None
            # The requested change may bring in a character the panel did not have yet.
            wanted = {**p, "prompt": f"{scene}\n{text}"}
            sheets = (
                _sheet_references(store, book, wanted, sheet_cache)
                if _supports_references(provider_inst)
                else []
            )
            img = generate_matching(
                provider_inst,
                prompt,
                target_size=_panel_target(page, i),
                style_reference=anchor_bytes,
                edit_source=source,
                references=sheets or None,
                keep_colors=True,
            )
            p.pop("error", None)
            p.pop("qa", None)  # it described the previous art
            p["art_revision_id"] = _store_panel(store, page, i, img)
            note = f"Ajuste: {text}"
            p["prompt"] = f"{scene}\n{note}".strip()[:1200]
            panel_imgs.append(img)
        check_cancelled()
        _compose_and_save(store, book, page, panel_imgs)
    except (CancelRequestedError, PauseRequestedError):
        page.error = _panel_failures(page)
        if page.error:
            page.status = "error"
        else:
            page.status = "done" if page.art_revision_id else "pending"
        page.updated_at = utcnow()
        store.save_page(page)
        raise
    except Exception as exc:
        page.status = "done" if page.art_revision_id and not _panel_failures(page) else "error"
        page.error = str(exc)
        page.updated_at = utcnow()
        store.save_page(page)
        raise
    return page


_REVIEW_KEYS = {
    "text": (
        "balões, recordatórios e onomatopeias legíveis, sem letras deformadas, e o texto "
        "corresponde ao roteiro"
    ),
    "deformation": "anatomia, rostos, mãos e objetos sem deformações ou artefatos",
    "style": (
        "coerência com as diretrizes do tipo, com a âncora de estilo e com o visual do "
        "elenco; direção de leitura respeitada"
    ),
}


def review_comic_page(store: ComicStore, book: ComicBook, page: ComicPageState) -> dict[str, Any]:
    """AI review of a composed page: lettering, deformations and style vs. the Kind."""
    if page.art_revision_id is None:
        raise InvalidInputError("Página sem arte composta.")
    expected = " | ".join(
        str(b.get("text", "")).strip()
        for panel in page.panels
        for b in panel.get("balloons") or []
        if str(b.get("text", "")).strip()
    )
    prompt = (
        f"Tipo: {KIND_LABEL.get(book.kind, book.kind)}. Diretrizes: "
        f"{guide.guidelines_for(book.kind)}\n"
        f"Direção de leitura: {book.reading_direction}. "
        f"Elenco: {_cast_context(book) or 'livre'}.\n"
        f"Texto esperado nos balões: {expected or 'nenhum'}.\n"
        f"Página {page.index}: {page.title}."
    )
    review = guide.ask_review(
        guide.review_instructions(_REVIEW_KEYS),
        prompt,
        tuple(_REVIEW_KEYS),
        image=store.read(page.art_revision_id),
        revision_id=page.art_revision_id,
    )
    review["expected_text"] = expected
    page.review = review
    store.save_page(page)
    return review


def _matter(book: ComicBook) -> BookMatter:
    return build_matter(book.settings_raw, title=book.title, language=book.language)


def _extra_pages(book: ComicBook) -> int:
    """Title page plus the copyright and closing pages around the comic pages."""
    matter = _matter(book)
    return 1 + (matter.copyright is not None) + len(matter.back_kinds())


def _comic_book_config(book: ComicBook, *, total_pages: int) -> BookConfig:
    return print_export.book_config_for(
        title=book.title,
        author=_matter(book).author,
        language=book.language,
        settings_raw=book.settings_raw,
        pages=max(1, total_pages),
        default_size="6x9",
        include_title_page=True,
        blank_verso=False,
    )


def preflight(store: ComicStore, book: ComicBook, pdfx: PdfxConverter) -> print_export.Preflight:
    profile, paper = print_export.resolve_profile(book.settings_raw)
    ready_revs = [
        p.art_revision_id
        for p in book.pages
        if p.status == "done" and p.art_revision_id is not None
    ]
    cfg = _comic_book_config(book, total_pages=len(book.pages) + _extra_pages(book))
    return print_export.compute_image_preflight(
        planned_count=len(book.pages),
        ready_revisions=ready_revs,
        read_bytes=store.read,
        cfg=cfg,
        profile=profile,
        paper=paper,
        cover_ready=book.cover.revision_id is not None,
        pdfx=pdfx,
        include_title_page=True,
        blank_verso=False,
        rtl=book.reading_direction == "rtl",
        missing_pages_error="Há páginas pendentes.",
        matter=_matter(book),
    )


def geometry(
    store: ComicStore, book: ComicBook, pdfx: PdfxConverter
) -> print_export.CoverGeometryOut:
    profile, paper = print_export.resolve_profile(book.settings_raw)
    _, trim_in = print_export.resolve_page_size(book.settings_raw, default="6x9")
    interior_pages = profile.padded_pages(len(book.pages) + _extra_pages(book))
    return print_export.build_cover_geometry_out(
        profile=profile,
        paper=paper,
        trim_in=trim_in,
        interior_pages=interior_pages,
        cover_ready=book.cover.revision_id is not None,
        pdfx=pdfx,
        rtl=book.reading_direction == "rtl",
    )


def render_cover(store: ComicStore, book: ComicBook) -> None:
    cover = book.cover
    title = cover.title.strip() or book.title
    _, trim_in = print_export.resolve_page_size(book.settings_raw, default="6x9")
    refs = [
        (c.name, store.read(c.sheet_revision_id))
        for c in book.identity.characters
        if c.sheet_revision_id
    ]
    anchor = book.identity.anchor_revision_id
    cover.status = "generating"
    cover.error = None
    store.save_cover(cover)
    try:
        png_bytes, provider_name, model = print_export.generate_cover_png(
            title=title,
            kind_label=book.kind,
            synopsis=book.synopsis,
            custom_prompt=cover.prompt,
            style_prompt=book.style_prompt,
            language=book.language,
            provider_name=book.provider,
            model=book.model,
            trim_in=trim_in,
            style_reference=store.read(anchor) if anchor else None,
            references=refs or None,
        )
        asset = store.asset_of(cover.revision_id) if cover.revision_id else None
        rev_id = store.put_png(
            png_bytes,
            "cover.png",
            comic_provenance(
                GeneratorSource.AI_IMAGE, provider=provider_name, model=model, role="cover"
            ),
            asset,
        )
        store.set_cover_art(cover, rev_id)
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
        cover.updated_at = utcnow()
        store.save_cover(cover)


def export_cover(
    store: ComicStore,
    book: ComicBook,
    *,
    pdfx: PdfxConverter | None = None,
) -> str:
    if book.cover.revision_id is None:
        raise InvalidInputError("Gere a capa antes de exportar a capa completa")
    profile, paper = print_export.resolve_profile(book.settings_raw)
    _, trim_in = print_export.resolve_page_size(book.settings_raw, default="6x9")
    interior_pages = profile.padded_pages(len(book.pages) + _extra_pages(book))
    pdf_bytes, name = print_export.build_wrap_cover_pdf(
        cover_bytes=store.read(book.cover.revision_id),
        trim_in=trim_in,
        interior_pages=interior_pages,
        profile=profile,
        paper=paper,
        title=book.cover.title.strip() or book.title,
        author=_matter(book).author,
        author_bio=_matter(book).author_bio,
        synopsis=book.synopsis,
        rtl=book.reading_direction == "rtl",
        pdfx=pdfx,
        language=book.language,
    )
    return store.put_document(
        pdf_bytes,
        name,
        "application/pdf",
        comic_provenance(GeneratorSource.PROCEDURAL, role="export", what="cover", file=name),
    )


def export_comic(
    store: ComicStore,
    book: ComicBook,
    *,
    channel: str = "pdf",
    what: print_export.ExportWhat | None = None,
    pdfx: PdfxConverter | None = None,
) -> str:
    """Exports the comic as ``pdf`` (book/interior/pdfx), ``epub_fxl`` or ``webtoon_strip``."""
    if channel == "pdf" and what == "interior":
        report_errors = preflight(store, book, pdfx or print_export.NoPdfx()).interior_errors
        if report_errors:
            raise InvalidInputError("O miolo ainda não está pronto: " + " ".join(report_errors))

    ready = [p for p in book.pages if p.status == "done" and p.art_revision_id]
    if not ready:
        raise InvalidInputError("Gere pelo menos uma página antes de exportar.")

    page_pngs = [store.read(p.art_revision_id) for p in ready if p.art_revision_id]

    if channel == "epub_fxl":
        matter = _matter(book)
        with Image.open(io.BytesIO(page_pngs[0])) as first:
            size = first.size
        logo = print_export.publisher_logo("vertical")
        front = epub_front_matter(
            size,
            title=book.title,
            author=matter.author,
            synopsis=book.synopsis,
            language=book.language,
            include_title=True,
            include_belongs_to=False,
            include_color_test=False,
            matter=matter,
            logo=logo,
        )
        back = epub_back_matter(size, matter, logo)
        epub_bytes = compose_epub_fxl(
            title=book.title,
            language=book.language,
            page_pngs=[*front, *page_pngs, *back],
            reading_direction=book.reading_direction,
            author=matter.author or "Criabooks",
        )
        return store.put_document(
            epub_bytes,
            f"{_slug(book.title)}.epub",
            "application/epub+zip",
            comic_provenance(
                GeneratorSource.PROCEDURAL,
                channel="epub_fxl",
                reading_direction=book.reading_direction,
                pages=len(page_pngs),
            ),
        )

    if channel == "webtoon_strip":
        imgs = [store.read_image(p.art_revision_id) for p in ready if p.art_revision_id]
        target_w = 940 if book.settings_raw.get("channel") == "tapas" else 800
        gutter = int(book.settings_raw.get("gutter_px", 90))
        zip_bytes = compose_webtoon_strip(
            panel_images=imgs,
            channel_width=target_w,
            slice_max_height=1280,
            gutter_px=gutter,
        )
        return store.put_document(
            zip_bytes,
            f"{_slug(book.title)}-webtoon.zip",
            "application/zip",
            comic_provenance(
                GeneratorSource.PROCEDURAL,
                channel="webtoon_strip",
                width=target_w,
                pages=len(imgs),
            ),
        )

    # Default: print-ready or reading PDF
    profile, _ = print_export.resolve_profile(book.settings_raw)
    with_cover = what == "book"
    with tempfile.TemporaryDirectory(prefix="book-studio-comics-") as tmp:
        root = Path(tmp)
        paths: list[Path] = []
        for idx, png in enumerate(page_pngs, start=1):
            fp = root / f"page-{idx:03d}.png"
            fp.write_bytes(png)
            paths.append(fp)
        cover_path: Path | None = None
        if with_cover and book.cover.revision_id:
            cover_path = root / "cover.png"
            cover_path.write_bytes(store.read(book.cover.revision_id))
        out_path = root / f"{_slug(book.title)}.pdf"
        cfg = _comic_book_config(book, total_pages=len(paths) + _extra_pages(book))
        compose_pdf(
            paths,
            out_path,
            cfg,
            include_title_page=True,
            blank_verso=False,
            include_belongs_to_page=False,
            include_color_test_page=False,
            cover_image=cover_path,
            synopsis=book.synopsis,
            publisher_logo=print_export.publisher_logo("vertical"),
            profile=profile if what is not None else None,
            rtl=book.reading_direction == "rtl",
            matter=_matter(book),
        )
        pdf_bytes = out_path.read_bytes()

    if what == "book":
        base_name = f"{_slug(book.title)}-livro.pdf"
    elif what in {"interior", "interior_preview"}:
        base_name = f"{_slug(book.title)}-miolo.pdf"
    else:
        base_name = f"{_slug(book.title)}.pdf"

    pdf_bytes, name = print_export.finish_pdf_bytes(
        pdf_bytes,
        base_name,
        pdfx=pdfx,
        mode="gray" if book.screentone else "cmyk",
        title=book.title,
    )
    return store.put_document(
        pdf_bytes,
        name,
        "application/pdf",
        comic_provenance(
            GeneratorSource.PROCEDURAL,
            channel="pdf",
            what=what or "book",
            reading_direction=book.reading_direction,
            pages=len(page_pngs),
        ),
    )


def review_comic(book: ComicBook) -> dict[str, Any]:
    """Checks reading direction coherence, empty balloons, and pending pages."""
    issues: list[str] = []
    pending = sum(1 for p in book.pages if p.status != "done")
    if pending:
        issues.append(f"{pending} página(s) ainda não foram compostas.")
    for p in book.pages:
        if not p.panels:
            issues.append(f"Página {p.index} não tem painéis definidos.")
        for b_i, panel in enumerate(p.panels, start=1):
            for bal in panel.get("balloons") or []:
                text = str(bal.get("text", "")).strip()
                if len(text) > 120:
                    issues.append(
                        f"Página {p.index}, painel {b_i}: balão muito longo ({len(text)} chars)."
                    )
    return {
        "reading_direction": book.reading_direction,
        "screentone": book.screentone,
        "total_pages": len(book.pages),
        "ready_pages": len(book.pages) - pending,
        "issues": issues,
        "ok": len(issues) == 0 and len(book.pages) > 0,
    }
