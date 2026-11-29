"""Puzzle & mixed-section activity pipeline (Fases 3 & 4)."""

from __future__ import annotations

import io
import re
import tempfile
from pathlib import Path

from book_studio.generation.application.handlers import (
    CancelRequestedError,
    PauseRequestedError,
    check_cancelled,
)
from book_studio.generation.application.images import (
    ProviderError,
    default_image_provider,
    generate_matching,
    get_provider,
)
from book_studio.generation.application.llm import (
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.kinds.plugins._puzzles.dictionary import theme_fallback_words
from book_studio.kinds.plugins.crossword.generator import (
    CrosswordPuzzle,
    enrich_clues_with_llm,
    generate_crossword,
    validate_crossword,
)
from book_studio.kinds.plugins.cryptogram.kind import (
    CryptogramPuzzle,
    generate_cryptogram,
    validate_cryptogram,
)
from book_studio.kinds.plugins.dot_to_dot.kind import (
    DotToDotPuzzle,
    generate_dot_to_dot,
    validate_dot_to_dot,
)
from book_studio.kinds.plugins.maze.kind import (
    MazePuzzle,
    generate_maze,
    validate_maze,
)
from book_studio.kinds.plugins.sudoku.kind import (
    SudokuDifficulty,
    SudokuPuzzle,
    generate_sudoku,
    validate_sudoku,
)
from book_studio.kinds.plugins.word_search.generator import (
    WordSearchPuzzle,
    generate_word_search,
    suggest_words_for_theme,
    validate_word_search,
)
from book_studio.kinds.plugins.word_search.kind import Difficulty
from book_studio.production.application.ports import PdfxConverter
from book_studio.production.application.rendering import (
    PAPERCRAFT_LABELS,
    BookMatter,
    compose_pdf,
    papercraft_model_for,
    planner_template_for,
    render_crossword_page,
    render_cryptogram_page,
    render_dot_to_dot_page,
    render_maze_page,
    render_papercraft_page,
    render_planner_page,
    render_sudoku_page,
    render_text_page,
    render_word_search_page,
)
from book_studio.production.application.spec import BookConfig, CaptionConfig
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio import guide, print_export
from book_studio.studio.matter import build_matter
from book_studio.studio.puzzles.book import (
    NO_SOLUTION_KINDS,
    PuzzleBook,
    PuzzlePageState,
    PuzzleStore,
    puzzle_provenance,
)
from book_studio.studio.puzzles.dot_contour import ContourError, extract_dots, silhouette_prompt

KIND_PREFIX: dict[str, str] = {
    "word_search": "Caça-palavras",
    "crossword": "Cruzadas",
    "maze": "Labirinto",
    "dot_to_dot": "Ligar pontos",
    "sudoku": "Sudoku",
    "cryptogram": "Criptograma",
    "planner": "Página",
    "papercraft": "Molde",
}
PLANNER_TITLES = {
    "monthly": "Mês",
    "weekly": "Semana",
    "daily": "Dia",
    "habit_tracker": "Hábitos",
    "lined": "Notas",
    "dot_grid": "Pontilhado",
    "journal": "Diário",
}


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "puzzles"


def _slot_title(book: PuzzleBook, kind: str, prefix: str, local_i: int) -> str:
    if kind == "planner":
        template = planner_template_for(book.planner_settings.templates, local_i)
        return f"{PLANNER_TITLES[template]} #{local_i}"
    if kind == "papercraft":
        model = papercraft_model_for(book.papercraft_settings.models, local_i)
        label = PAPERCRAFT_LABELS.get(model, f"Prisma #{local_i}")
        return f"{label} #{local_i}"
    return f"{prefix} #{local_i}"


def _section_position(book: PuzzleBook, page: PuzzlePageState) -> int:
    """1-based position of the page inside its section."""
    same = [p.id for p in book.pages if p.section_id == page.section_id]
    return same.index(page.id) + 1 if page.id in same else page.index


def _journal_prompt(book: PuzzleBook, theme: str, seed: int) -> str:
    fallback = (
        f"{theme}: o que você quer lembrar de hoje?",
        f"{theme}: pelo que você é grato agora?",
        f"{theme}: qual pequeno passo você pode dar amanhã?",
        f"{theme}: o que te fez sorrir esta semana?",
    )[seed % 4]
    if not available_text_providers():
        return fallback
    try:
        answer = call_text_llm(
            "Escreva uma única pergunta de diário, curta, positiva e aberta. "
            "Responda só com a pergunta.",
            f"Tema: {theme}. Público: {book.audience}. Idioma: {book.language}. Variação {seed}.",
        )
    except Exception:
        return fallback
    return answer.strip().strip('"')[:220] or fallback


def build_outline(
    store: PuzzleStore,
    book: PuzzleBook,
    *,
    count: int | None = None,
    use_llm: bool = True,
) -> list[PuzzlePageState]:
    """Creates puzzle slots distributed across the book's typed sections."""
    themes = book.guide_themes or book.themes or [book.title]
    animal_themes = book.themes or themes
    total = max(1, min(count or book.puzzle_count, 500))
    sections = book.sections
    base_seed = book.base_seed

    # Distribute total across sections evenly
    per_sec = [total // len(sections)] * len(sections)
    for i in range(total % len(sections)):
        per_sec[i] += 1

    all_pages: list[PuzzlePageState] = []
    global_idx = 1
    ws_cache: dict[str, list[str]] = {}

    for sec, sec_count in zip(sections, per_sec, strict=True):
        sec_pages: list[PuzzlePageState] = []
        prefix = KIND_PREFIX.get(sec.kind, "Atividade")
        for local_i in range(1, sec_count + 1):
            pool_t = animal_themes if sec.kind == "dot_to_dot" else themes
            theme = pool_t[(global_idx - 1) % len(pool_t)]
            words: list[str] = []
            if sec.kind == "word_search":
                ws_cfg = book.word_search_settings
                w_count = max(6, min(18, ws_cfg.grid_size - 2))
                if theme not in ws_cache:
                    ws_cache[theme] = suggest_words_for_theme(
                        theme,
                        count=w_count * 2,
                        max_len=ws_cfg.grid_size,
                        language=book.language,
                        audience=book.audience,
                        strip_accents=ws_cfg.strip_accents,
                        use_llm=use_llm,
                    )
                pool = ws_cache[theme]
                offset = ((local_i - 1) * 5) % max(1, len(pool))
                words = (pool[offset:] + pool[:offset])[:w_count]
            elif sec.kind == "crossword":
                cw_cfg = book.crossword_settings
                words = theme_fallback_words(
                    theme, count=16, max_len=max(cw_cfg.rows, cw_cfg.cols) - 1
                )

            sec_pages.append(
                PuzzlePageState(
                    id="",
                    section_id=sec.id,
                    kind=sec.kind,
                    index=global_idx,
                    title=_slot_title(book, sec.kind, prefix, local_i),
                    theme=theme,
                    seed=base_seed + global_idx,
                    status="pending",
                    words=words,
                    updated_at=utcnow(),
                )
            )
            global_idx += 1
        created = store.replace_section_pages(sec.id, sec_pages)
        all_pages.extend(created)

    book.pages = all_pages
    return all_pages


VISUAL_AI_KINDS = frozenset({"papercraft", "dot_to_dot", "planner"})
# Kinds whose AI image is the final page (dot_to_dot uses code-rendered dots instead).
_AI_FINAL_KINDS = frozenset({"papercraft", "planner"})


def _resolve_image_provider(book: PuzzleBook) -> tuple[str, str | None]:
    if book.provider:
        return book.provider, book.model
    name, default_model = default_image_provider()
    return name, book.model or default_model


def _visual_ai_prompt(book: PuzzleBook, page: PuzzlePageState) -> str:
    """Creative print-ready AI image prompt for visual activity/stationery pages."""
    theme = (page.theme or book.title).strip()
    title = (page.title or f"Página {page.index}").strip()
    other_themes = [
        p.theme.strip()
        for p in book.pages
        if p.id != page.id and p.kind == page.kind and p.theme.strip()
    ][:12]
    unique_note = (
        "Already used on other pages (make a completely different, unique design and silhouette): "
        f"{', '.join(other_themes)}."
        if other_themes
        else ""
    )
    style = book.style_prompt.strip()
    bible = guide.bible_context(book.bible)

    if page.kind == "papercraft":
        parts = [
            "Printable creative 3D papercraft cut-and-fold template sheet on a pure white portrait "
            "page.",
            f"Subject / model to build: {title} — theme: {theme}. Audience: {book.audience}.",
            "Design an imaginative, recognizable, fun 3D papercraft character, creature, vehicle, "
            "building or object inspired by the theme (NEVER a plain blank geometric cube or box).",
            "Include complete unfolded net pieces arranged neatly on the page with crisp solid "
            "black outer cut lines, clear dashed interior fold lines, light gray glue tabs, and "
            "charming clean artwork printed directly on the faces so it looks amazing once cut, "
            "folded and glued.",
            "Keep generous white margins, clear visual hierarchy, and a small neat title at top "
            f"in {book.language}: '{title}'. No watermarks or random gibberish text.",
        ]
    elif page.kind == "dot_to_dot":
        dot_count = book.dot_to_dot_settings.dot_count
        parts = [
            "Printable connect-the-dots (dot-to-dot) activity page in crisp black-and-white line "
            "art on a pure white portrait background.",
            f"Subject: {theme} ({title}). Audience: {book.audience}.",
            f"Create an imaginative, charming, recognizable illustration of '{theme}' with "
            f"about {dot_count} clearly spaced, sequential numbered dots (1 to {dot_count}) "
            "forming the main silhouette so the reader reveals the drawing by connecting the "
            "numbers.",
            "Use clean readable numerals next to each dot without overlapping, light minimal "
            "interior/background hints that don't spoil the puzzle, generous white margins, and "
            f"a neat title at the top in {book.language}: '{title}'. Pure black ink on white, no "
            "gray washes.",
        ]
    else:  # planner
        pl = page.payload or {}
        template = str(pl.get("template", "lined"))
        prompt_text = str(pl.get("prompt", "")).strip()
        parts = [
            "Printable editorial planner / journal stationery page on a clean white portrait page.",
            f"Layout type: {template}. Title in {book.language}: '{title}'. Theme: {theme}. "
            f"Audience: {book.audience}.",
            f"Journal prompt to display cleanly: '{prompt_text}'." if prompt_text else "",
            "Design a tasteful, creative, print-ready stationery layout with delicate themed "
            "illustrative borders or corner accents, crisp structured writing lines/boxes/grids, "
            f"generous open writing space and legible typography in {book.language}.",
        ]
    if unique_note:
        parts.append(unique_note)
    if style:
        parts.append(f"Style notes: {style}.")
    if bible:
        parts.append(f"Book guide: {bible[:600]}.")
    return " ".join(p for p in parts if p)


def _render_visual_ai_png(book: PuzzleBook, page: PuzzlePageState) -> bytes | None:
    """Renders a visual page with the configured AI image provider; None if unavailable."""
    check_cancelled()
    try:
        name, model = _resolve_image_provider(book)
        provider = get_provider(name, model=model)
    except ProviderError:
        return None
    img = generate_matching(
        provider,
        _visual_ai_prompt(book, page),
        target_size=(1024, 1536),
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


def _dot_subject(book: PuzzleBook, page: PuzzlePageState) -> str:
    """Animal/subject of a dot-to-dot page: briefing themes win over guide category labels."""
    if book.themes:
        return book.themes[(page.index - 1) % len(book.themes)].strip()
    return (page.theme or book.title).strip()


def _fill_dot_payload_from_silhouette(book: PuzzleBook, page: PuzzlePageState) -> None:
    """AI draws only a solid silhouette; dots are extracted and numbered by code."""
    subject = _dot_subject(book, page)
    page.theme = subject
    try:
        name, model = _resolve_image_provider(book)
        provider = get_provider(name, model=model)
    except ProviderError:
        return
    count = book.dot_to_dot_settings.dot_count
    prompt = silhouette_prompt(subject, book.audience, book.style_prompt.strip())
    last: Exception | None = None
    for _ in range(4):
        check_cancelled()
        img = generate_matching(provider, prompt, target_size=(1024, 1536))
        try:
            payload = extract_dots(img, count)
        except ContourError as exc:
            last = exc
            continue
        payload["seed"] = page.seed
        page.payload = payload
        return
    raise InvalidInputError(f"Não foi possível extrair os pontos de {subject}: {last}")


def render_puzzle_page(
    store: PuzzleStore,
    book: PuzzleBook,
    page: PuzzlePageState,
    *,
    use_ai: bool = True,
) -> None:
    """Renders current puzzle payload (page + solution) to PNG revisions and persists."""
    if not page.payload:
        raise InvalidInputError("O puzzle ainda não foi gerado.")
    subtitle = f"Tema: {page.theme}" if page.theme else ""
    title = page.title or f"{KIND_PREFIX.get(page.kind, 'Puzzle')} #{page.index}"
    sol_title = f"Gabarito — {title}"

    if use_ai and page.kind == "dot_to_dot":
        _fill_dot_payload_from_silhouette(book, page)
        subtitle = page.theme

    if use_ai and page.kind in _AI_FINAL_KINDS:
        ai_png = _render_visual_ai_png(book, page)
        if ai_png is not None:
            page.validation_issues = []
            prov = puzzle_provenance(
                GeneratorSource.AI_IMAGE, seed=page.seed, page_index=page.index, kind=page.kind
            )
            p_asset = store.asset_of(page.puzzle_revision_id) if page.puzzle_revision_id else None
            s_asset = (
                store.asset_of(page.solution_revision_id) if page.solution_revision_id else None
            )
            p_rev = store.put_png_bytes(
                ai_png, f"puzzle-{page.index:03d}.png", prov, asset_id=p_asset
            )
            s_rev = store.put_png_bytes(
                ai_png, f"solution-{page.index:03d}.png", prov, asset_id=s_asset
            )
            store.set_page_images(page, p_rev, s_rev)
            page.status = "done"
            page.review = None
            page.error = None
            page.updated_at = utcnow()
            store.save_page(page)
            return

    if page.kind == "word_search":
        ws_p = WordSearchPuzzle.model_validate(page.payload)
        page.validation_issues = validate_word_search(ws_p, language=book.language).issues
        words = [p.display for p in ws_p.placements]
        paths = [p.cells() for p in ws_p.placements]
        puzzle_png = render_word_search_page(
            title=title, subtitle=subtitle, grid=ws_p.grid, words=words
        )
        solution_png = render_word_search_page(
            title=sol_title, subtitle=subtitle, grid=ws_p.grid, words=words, solution_paths=paths
        )
    elif page.kind == "crossword":
        cw_p = CrosswordPuzzle.model_validate(page.payload)
        page.validation_issues = validate_crossword(cw_p).issues
        raw_grid = [[cell.model_dump() for cell in row] for row in cw_p.grid]
        puzzle_png = render_crossword_page(
            title=title, subtitle=subtitle, grid=raw_grid, show_solution=False
        )
        solution_png = render_crossword_page(
            title=sol_title, subtitle=subtitle, grid=raw_grid, show_solution=True
        )
    elif page.kind == "maze":
        mz = MazePuzzle.model_validate(page.payload)
        page.validation_issues = validate_maze(mz).issues
        raw_cells = [[c.model_dump() for c in row] for row in mz.cells]
        puzzle_png = render_maze_page(title=title, subtitle=subtitle, cells=raw_cells)
        solution_png = render_maze_page(
            title=sol_title, subtitle=subtitle, cells=raw_cells, solution=mz.solution
        )
    elif page.kind == "dot_to_dot":
        dt = DotToDotPuzzle.model_validate(page.payload)
        page.validation_issues = validate_dot_to_dot(dt).issues
        raw_pts = [p.model_dump() for p in dt.points]
        puzzle_png = render_dot_to_dot_page(
            title=title, subtitle=subtitle, points=raw_pts, closed=dt.closed, show_solution=False
        )
        solution_png = render_dot_to_dot_page(
            title=sol_title, subtitle=subtitle, points=raw_pts, closed=dt.closed, show_solution=True
        )
    elif page.kind == "sudoku":
        sd = SudokuPuzzle.model_validate(page.payload)
        page.validation_issues = validate_sudoku(sd).issues
        puzzle_png = render_sudoku_page(
            title=title, subtitle=subtitle, puzzle=sd.puzzle, show_solution=False
        )
        solution_png = render_sudoku_page(
            title=sol_title,
            subtitle=subtitle,
            puzzle=sd.puzzle,
            solution=sd.solution,
            show_solution=True,
        )
    elif page.kind == "cryptogram":
        cr = CryptogramPuzzle.model_validate(page.payload)
        page.validation_issues = validate_cryptogram(cr).issues
        puzzle_png = render_cryptogram_page(
            title=title,
            subtitle=subtitle,
            ciphertext=cr.ciphertext,
            plaintext=cr.plaintext,
            attribution=cr.attribution,
            hints=cr.hints,
            show_solution=False,
        )
        solution_png = render_cryptogram_page(
            title=sol_title,
            subtitle=subtitle,
            ciphertext=cr.ciphertext,
            plaintext=cr.plaintext,
            attribution=cr.attribution,
            hints=cr.hints,
            show_solution=True,
        )
    elif page.kind == "planner":
        pl = page.payload or {}
        page.validation_issues = []
        puzzle_png = render_planner_page(
            title=title,
            subtitle=subtitle if pl.get("template") != "monthly" else "",
            template=str(pl.get("template", "lined")),
            year=int(pl.get("year", 2027)),
            month=int(pl.get("month", 1)),
            prompt=str(pl.get("prompt", "")),
        )
        solution_png = puzzle_png
    elif page.kind == "papercraft":
        pc = page.payload or {}
        page.validation_issues = []
        puzzle_png = render_papercraft_page(
            title=title,
            subtitle=subtitle,
            model=str(pc.get("model", "cube")),
            label=str(pc.get("label", "")),
            variant=int(pc.get("variant", page.index)),
        )
        solution_png = puzzle_png
    else:
        raise InvalidInputError(f"Tipo de puzzle não suportado: {page.kind}")

    prov = puzzle_provenance(
        GeneratorSource.PROCEDURAL, seed=page.seed, page_index=page.index, kind=page.kind
    )
    p_asset = store.asset_of(page.puzzle_revision_id) if page.puzzle_revision_id else None
    s_asset = store.asset_of(page.solution_revision_id) if page.solution_revision_id else None
    p_rev = store.put_png_bytes(puzzle_png, f"puzzle-{page.index:03d}.png", prov, asset_id=p_asset)
    s_rev = store.put_png_bytes(
        solution_png, f"solution-{page.index:03d}.png", prov, asset_id=s_asset
    )
    store.set_page_images(page, p_rev, s_rev)
    page.status = "done"
    page.review = None
    page.error = None
    page.updated_at = utcnow()
    store.save_page(page)


def generate_puzzle_page(
    store: PuzzleStore,
    book: PuzzleBook,
    page: PuzzlePageState,
    *,
    new_seed: int | None = None,
    use_llm_clues: bool = True,
    use_ai: bool = True,
) -> PuzzlePageState:
    """Generates (or regenerates) one puzzle deterministically according to its section kind."""
    if new_seed is not None:
        page.seed = new_seed
    page.status = "generating"
    page.error = None
    store.save_page(page)

    try:
        if page.kind == "word_search":
            ws_cfg = book.word_search_settings
            diff = (
                book.word_search_briefing.difficulty
                if book.word_search_briefing
                else Difficulty.MEDIUM
            )
            words = page.words or suggest_words_for_theme(
                page.theme or book.title,
                count=max(6, min(16, ws_cfg.grid_size - 2)),
                max_len=ws_cfg.grid_size,
                language=book.language,
                audience=book.audience,
                strip_accents=ws_cfg.strip_accents,
                use_llm=False,
            )
            page.words = words
            page.payload = generate_word_search(
                words,
                size=ws_cfg.grid_size,
                difficulty=diff,
                strip_accents=ws_cfg.strip_accents,
                seed=page.seed,
                language=book.language,
            ).model_dump(mode="json")
        elif page.kind == "crossword":
            cw_cfg = book.crossword_settings
            cw = generate_crossword(
                rows=cw_cfg.rows,
                cols=cw_cfg.cols,
                seed=page.seed,
                theme=page.theme,
                preferred_words=page.words or None,
            )
            if use_llm_clues:
                cw = enrich_clues_with_llm(cw, theme=page.theme, language=book.language)
            page.payload = cw.model_dump(mode="json")
        elif page.kind == "maze":
            mz_cfg = book.maze_settings
            page.payload = generate_maze(
                rows=mz_cfg.rows, cols=mz_cfg.cols, algorithm=mz_cfg.algorithm, seed=page.seed
            ).model_dump(mode="json")
        elif page.kind == "dot_to_dot":
            dt_cfg = book.dot_to_dot_settings
            used_shapes = {
                str(other.payload.get("shape", ""))
                for other in book.pages
                if other.id != page.id
                and other.kind == "dot_to_dot"
                and isinstance(other.payload, dict)
                and other.payload.get("shape")
            }
            page.payload = generate_dot_to_dot(
                dot_count=dt_cfg.dot_count,
                seed=page.seed,
                theme=page.theme,
                exclude_shapes=used_shapes,
            ).model_dump(mode="json")
        elif page.kind == "sudoku":
            sd_diff = (
                book.sudoku_briefing.difficulty if book.sudoku_briefing else SudokuDifficulty.MEDIUM
            )
            page.payload = generate_sudoku(difficulty=sd_diff, seed=page.seed).model_dump(
                mode="json"
            )
        elif page.kind == "cryptogram":
            cr_cfg = book.cryptogram_settings
            page.payload = generate_cryptogram(
                seed=page.seed, hint_letters=cr_cfg.hint_letters
            ).model_dump(mode="json")
        elif page.kind == "planner":
            pl_cfg = book.planner_settings
            position = _section_position(book, page)
            template = planner_template_for(pl_cfg.templates, position)
            monthly_before = sum(
                1
                for i in range(1, position)
                if planner_template_for(pl_cfg.templates, i) == "monthly"
            )
            month0 = pl_cfg.start_month - 1 + monthly_before
            page.payload = {
                "template": template,
                "year": pl_cfg.year + month0 // 12,
                "month": month0 % 12 + 1,
                "prompt": (
                    _journal_prompt(book, page.theme or book.title, page.seed)
                    if template == "journal"
                    else ""
                ),
            }
        elif page.kind == "papercraft":
            pc_cfg = book.papercraft_settings
            position = _section_position(book, page)
            model = papercraft_model_for(pc_cfg.models, position)
            page.payload = {"model": model, "label": page.theme, "variant": position}
        else:
            raise InvalidInputError(f"Tipo de puzzle não suportado: {page.kind}")

        render_puzzle_page(store, book, page, use_ai=use_ai)
    except (CancelRequestedError, PauseRequestedError):
        page.status = "done" if page.puzzle_revision_id else "pending"
        page.error = None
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


# -- story guide, AI edit and review -------------------------------------------------
KIND_LABEL = {
    "planner": "Planner / diário",
    "papercraft": "Papercraft",
    "word_search": "Caça-palavras",
    "crossword": "Palavras cruzadas",
    "maze": "Labirintos",
    "dot_to_dot": "Ligue os pontos",
    "sudoku": "Sudoku",
    "cryptogram": "Criptogramas",
    "activity_book": "Livro de atividades",
}
WORD_KINDS = frozenset({"word_search", "crossword"})


def generate_bible(store: PuzzleStore, book: PuzzleBook) -> guide.GuideBible:
    """Concept and rules of the puzzle book; each beat is one themed block of pages."""
    bible = guide.generate_bible(
        kind=book.kind,
        kind_label=KIND_LABEL.get(book.kind, book.kind),
        title=book.title,
        language=book.language,
        briefing=book.briefing_raw,
        units=book.puzzle_count,
        unit_label="páginas",
        with_cast=False,
    )
    store.save_bible(bible)
    return bible


def edit_puzzle_page(
    store: PuzzleStore, book: PuzzleBook, page: PuzzlePageState, instruction: str
) -> PuzzlePageState:
    """Applies a change to a visual page (image edit) or word puzzle (theme/word list)."""
    text = instruction.strip()
    if not text:
        raise InvalidInputError("Descreva a alteração da página.")
    if page.kind in _AI_FINAL_KINDS:
        if page.puzzle_revision_id is None:
            raise InvalidInputError("Gere a página antes de ajustá-la.")
        name, model = _resolve_image_provider(book)
        provider = get_provider(name, model=model)
        page.status = "generating"
        page.error = None
        store.save_page(page)
        try:
            prompt = (
                "Edite esta página mantendo o estilo editorial e o formato imprimível; "
                f"altere apenas: {text}.\nReferência original: {_visual_ai_prompt(book, page)}"
            )
            img = generate_matching(
                provider,
                prompt,
                target_size=(1024, 1536),
                edit_source=store.read(page.puzzle_revision_id),
            )
            buf = io.BytesIO()
            img.save(buf, format="PNG", dpi=(300, 300))
            png = buf.getvalue()
            prov = puzzle_provenance(
                GeneratorSource.AI_IMAGE, seed=page.seed, page_index=page.index, kind=page.kind
            )
            p_asset = store.asset_of(page.puzzle_revision_id)
            s_asset = (
                store.asset_of(page.solution_revision_id) if page.solution_revision_id else None
            )
            p_rev = store.put_png_bytes(png, f"puzzle-{page.index:03d}.png", prov, asset_id=p_asset)
            s_rev = store.put_png_bytes(
                png, f"solution-{page.index:03d}.png", prov, asset_id=s_asset
            )
            store.set_page_images(page, p_rev, s_rev)
            page.status = "done"
            page.review = None
            page.error = None
            page.updated_at = utcnow()
            store.save_page(page)
        except (CancelRequestedError, PauseRequestedError):
            page.status = "done" if page.puzzle_revision_id else "pending"
            page.error = None
            page.updated_at = utcnow()
            store.save_page(page)
            raise
        except Exception as exc:
            page.status = "done" if page.puzzle_revision_id else "error"
            page.error = str(exc)
            page.updated_at = utcnow()
            store.save_page(page)
            raise
        return page

    if page.kind not in WORD_KINDS:
        raise InvalidInputError(
            "O ajuste vale para papercraft, ligar pontos, planner, caça-palavras e cruzadas."
        )
    if not available_text_providers():
        raise InvalidInputError("Configure um provedor de texto para ajustar com IA.")
    instructions = (
        "Você ajusta passatempos. Responda apenas com JSON válido no formato "
        '{"theme": "...", "words": ["..."]}. Palavras simples, sem espaços, adequadas ao '
        "público e ao tema; mantenha a quantidade atual de palavras."
    )
    prompt = (
        f"{KIND_LABEL.get(page.kind, page.kind)} para {book.audience}, idioma {book.language}.\n"
        f"Diretrizes: {guide.guidelines_for(book.kind)}\n"
        f"Guia: {guide.bible_context(book.bible) or 'sem guia'}\n"
        f"Tema atual: {page.theme}. Palavras atuais: {', '.join(page.words)}.\n"
        f"Alteração pedida: {text}"
    )
    data = extract_json_object(call_text_llm(instructions, prompt))
    words = [re.sub(r"\s+", "", str(w)).upper() for w in data.get("words") or [] if str(w).strip()]
    if words:
        page.words = words[: max(len(page.words), 6)]
    if str(data.get("theme") or "").strip():
        page.theme = str(data["theme"]).strip()[:120]
    page.review = None
    return generate_puzzle_page(store, book, page)


_REVIEW_KEYS = {
    "content": (
        "palavras, pistas e textos corretos, sem erros de grafia, adequados ao tema e ao público"
    ),
    "layout": "página legível: grade completa, numeração e instruções claras, nada cortado",
}


def review_puzzle_page(
    store: PuzzleStore, book: PuzzleBook, page: PuzzlePageState
) -> dict[str, object]:
    """AI review of a rendered page (content and legibility) next to the procedural check."""
    if page.puzzle_revision_id is None:
        raise InvalidInputError("Página ainda não gerada.")
    prompt = (
        f"{KIND_LABEL.get(page.kind, page.kind)} para {book.audience}. "
        f"Diretrizes: {guide.guidelines_for(book.kind)}\n"
        f"Tema: {page.theme or 'livre'}. Palavras esperadas: {', '.join(page.words) or '—'}.\n"
        f"Guia: {guide.bible_context(book.bible) or 'sem guia'}"
    )
    review = guide.ask_review(
        guide.review_instructions(_REVIEW_KEYS),
        prompt,
        tuple(_REVIEW_KEYS),
        image=store.read(page.puzzle_revision_id),
        revision_id=page.puzzle_revision_id,
    )
    if page.validation_issues:
        review["ok"] = False
        review["validation"] = {"ok": False, "notes": "; ".join(page.validation_issues)}
    page.review = review
    store.save_page(page)
    return review


def update_crossword_clues(
    store: PuzzleStore,
    book: PuzzleBook,
    page: PuzzlePageState,
    clues_by_id: dict[str, str],
) -> PuzzlePageState:
    """Applies inline clue edits to an existing crossword grid and re-renders its PNGs."""
    if page.kind != "crossword" or not page.payload:
        raise InvalidInputError("Esta página não tem grade de palavras cruzadas.")
    puzzle = CrosswordPuzzle.model_validate(page.payload)
    updated_entries = [
        e.model_copy(update={"clue": clues_by_id.get(e.id, e.clue).strip() or e.clue})
        for e in puzzle.entries
    ]
    clue_map = {e.id: e.clue for e in updated_entries}
    new_grid = []
    for row in puzzle.grid:
        new_row = []
        for cell in row:
            if cell.kind == "clue":
                new_clues = [
                    c.model_copy(update={"text": clue_map.get(c.entry_id, c.text)})
                    for c in cell.clues
                ]
                new_row.append(cell.model_copy(update={"clues": new_clues}))
            else:
                new_row.append(cell)
        new_grid.append(new_row)

    updated = puzzle.model_copy(update={"grid": new_grid, "entries": updated_entries})
    page.payload = updated.model_dump(mode="json")
    render_puzzle_page(store, book, page)
    return page


def _puzzle_extra_pages(book: PuzzleBook, *, with_key: bool) -> int:
    ready = [p for p in book.pages if p.status == "done" and p.puzzle_revision_id]
    extra = 0
    if len(book.sections) > 1:
        extra += len({p.section_id for p in ready})
    solvable = [p for p in ready if p.kind not in NO_SOLUTION_KINDS]
    if with_key and solvable:
        extra += 1 + sum(1 for p in solvable if p.solution_revision_id)
    return extra


def _matter(book: PuzzleBook) -> BookMatter:
    return build_matter(
        book.settings_raw,
        title=book.title,
        language=book.language,
        personal_use=True,  # activity, planner and papercraft pages are meant to be copied
    )


def _matter_pages(book: PuzzleBook) -> int:
    """Copyright and closing pages around the activities."""
    matter = _matter(book)
    return (matter.copyright is not None) + len(matter.back_kinds())


def _puzzle_book_config(book: PuzzleBook, *, total_pages: int) -> BookConfig:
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


def preflight(store: PuzzleStore, book: PuzzleBook, pdfx: PdfxConverter) -> print_export.Preflight:
    profile, paper = print_export.resolve_profile(book.settings_raw)
    ready_revs = [
        p.puzzle_revision_id
        for p in book.pages
        if p.status == "done" and p.puzzle_revision_id is not None
    ]
    extra = _puzzle_extra_pages(book, with_key=book.answer_key)
    cfg = _puzzle_book_config(book, total_pages=len(book.pages) + extra + 1 + _matter_pages(book))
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
        extra_pages=extra,
        rtl=False,
        missing_pages_error="Há atividades pendentes.",
        matter=_matter(book),
    )


def geometry(
    store: PuzzleStore, book: PuzzleBook, pdfx: PdfxConverter
) -> print_export.CoverGeometryOut:
    profile, paper = print_export.resolve_profile(book.settings_raw)
    _, trim_in = print_export.resolve_page_size(book.settings_raw, default="6x9")
    extra = _puzzle_extra_pages(book, with_key=book.answer_key)
    physical_pages = len(book.pages) + extra + 1 + _matter_pages(book)  # +1 title page
    interior_pages = profile.padded_pages(physical_pages)
    return print_export.build_cover_geometry_out(
        profile=profile,
        paper=paper,
        trim_in=trim_in,
        interior_pages=interior_pages,
        cover_ready=book.cover.revision_id is not None,
        pdfx=pdfx,
        rtl=False,
    )


def render_cover(store: PuzzleStore, book: PuzzleBook) -> None:
    cover = book.cover
    title = cover.title.strip() or book.title
    _, trim_in = print_export.resolve_page_size(book.settings_raw, default="6x9")
    cover.status = "generating"
    cover.error = None
    store.save_cover(cover)
    try:
        png_bytes, provider_name, model = print_export.generate_cover_png(
            title=title,
            kind_label=KIND_PREFIX.get(book.kind, book.kind),
            synopsis=book.synopsis,
            custom_prompt=cover.prompt,
            style_prompt=book.style_prompt,
            language=book.language,
            provider_name=book.provider,
            model=book.model,
            trim_in=trim_in,
        )
        asset = store.asset_of(cover.revision_id) if cover.revision_id else None
        rev_id = store.put_png_bytes(
            png_bytes,
            "cover.png",
            puzzle_provenance(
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
    store: PuzzleStore,
    book: PuzzleBook,
    *,
    pdfx: PdfxConverter | None = None,
) -> str:
    if book.cover.revision_id is None:
        raise InvalidInputError("Gere a capa antes de exportar a capa completa")
    profile, paper = print_export.resolve_profile(book.settings_raw)
    _, trim_in = print_export.resolve_page_size(book.settings_raw, default="6x9")
    extra = _puzzle_extra_pages(book, with_key=book.answer_key)
    interior_pages = profile.padded_pages(len(book.pages) + extra + 1 + _matter_pages(book))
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
        rtl=False,
        pdfx=pdfx,
        language=book.language,
    )
    prov = puzzle_provenance(GeneratorSource.PROCEDURAL, role="export", what="cover", file=name)
    return store.put_pdf(pdf_bytes, name, prov)


def export_pdf(
    store: PuzzleStore,
    book: PuzzleBook,
    *,
    include_answer_key: bool | None = None,
    what: print_export.ExportWhat | None = None,
    pdfx: PdfxConverter | None = None,
) -> str:
    """Composes the printable interior or reading PDF across all sections + optional answer key."""
    if what == "interior":
        report_errors = preflight(store, book, pdfx or print_export.NoPdfx()).interior_errors
        if report_errors:
            raise InvalidInputError("O miolo ainda não está pronto: " + " ".join(report_errors))

    ready = [p for p in book.pages if p.status == "done" and p.puzzle_revision_id]
    if not ready:
        raise InvalidInputError("Gere pelo menos uma atividade antes de exportar o PDF.")

    with_key = book.answer_key if include_answer_key is None else include_answer_key
    with_cover = what == "book"
    profile, _ = print_export.resolve_profile(book.settings_raw)

    with tempfile.TemporaryDirectory(prefix="book-studio-puzzles-") as tmp:
        root = Path(tmp)
        puzzle_images: list[Path] = []
        back_images: list[Path] = []

        # Insert section divider pages when the book has multiple typed sections
        multi_section = len(book.sections) > 1
        seen_sections: set[str] = set()
        sec_map = {s.id: s for s in book.sections}

        for p in ready:
            if multi_section and p.section_id not in seen_sections:
                seen_sections.add(p.section_id)
                sec = sec_map.get(p.section_id)
                if sec:
                    sec_div = root / f"section-{sec.position:02d}.png"
                    render_text_page(
                        (1650, 2250),
                        sec.title,
                        "",
                        CaptionConfig(),
                    ).save(sec_div, "PNG")
                    puzzle_images.append(sec_div)

            assert p.puzzle_revision_id is not None
            path = root / f"puzzle-{p.index:03d}.png"
            path.write_bytes(store.read(p.puzzle_revision_id))
            puzzle_images.append(path)

        solvable = [p for p in ready if p.kind not in NO_SOLUTION_KINDS]
        if with_key and solvable:
            divider = root / "answer-key-divider.png"
            render_text_page(
                (1650, 2250),
                "Gabarito",
                f"Respostas das {len(solvable)} atividades de {book.title}.",
                CaptionConfig(),
            ).save(divider, "PNG")
            back_images.append(divider)

            for p in solvable:
                if p.solution_revision_id:
                    s_path = root / f"solution-{p.index:03d}.png"
                    s_path.write_bytes(store.read(p.solution_revision_id))
                    back_images.append(s_path)

        cover_path: Path | None = None
        if with_cover and book.cover.revision_id:
            cover_path = root / "cover.png"
            cover_path.write_bytes(store.read(book.cover.revision_id))

        out_path = root / f"{_slug(book.title)}.pdf"
        cfg = _puzzle_book_config(
            book, total_pages=len(puzzle_images) + len(back_images) + 1 + _matter_pages(book)
        )
        compose_pdf(
            puzzle_images,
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
            back_extra_images=back_images or None,
            matter=_matter(book),
        )
        pdf_bytes = out_path.read_bytes()

    if what == "book":
        base_name = f"{_slug(book.title)}-livro.pdf"
    elif what in {"interior", "interior_preview"}:
        base_name = f"{_slug(book.title)}-miolo.pdf"
    else:
        suffix = "completo" if with_key else "sem-gabarito"
        base_name = f"{_slug(book.title)}-{suffix}.pdf"

    pdf_bytes, name = print_export.finish_pdf_bytes(
        pdf_bytes,
        base_name,
        pdfx=pdfx,
        mode="gray",
        title=book.title,
    )
    prov = puzzle_provenance(
        GeneratorSource.PROCEDURAL,
        role="export",
        what=what or "book",
        pages=len(ready),
        answer_key=with_key,
    )
    return store.put_pdf(pdf_bytes, name, prov)
