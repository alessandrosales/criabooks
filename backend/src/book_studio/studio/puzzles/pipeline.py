"""Puzzle & mixed-section activity pipeline (Fases 3 & 4)."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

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
from book_studio.production.application.rendering import (
    compose_pdf,
    render_crossword_page,
    render_cryptogram_page,
    render_dot_to_dot_page,
    render_maze_page,
    render_sudoku_page,
    render_text_page,
    render_word_search_page,
)
from book_studio.production.application.spec import BookConfig, CaptionConfig
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio.puzzles.book import (
    PuzzleBook,
    PuzzlePageState,
    PuzzleStore,
    puzzle_provenance,
)

KIND_PREFIX: dict[str, str] = {
    "word_search": "Caça-palavras",
    "crossword": "Cruzadas",
    "maze": "Labirinto",
    "dot_to_dot": "Ligar pontos",
    "sudoku": "Sudoku",
    "cryptogram": "Criptograma",
}


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "puzzles"


def build_outline(
    store: PuzzleStore,
    book: PuzzleBook,
    *,
    count: int | None = None,
    use_llm: bool = True,
) -> list[PuzzlePageState]:
    """Creates puzzle slots distributed across the book's typed sections."""
    themes = book.themes or [book.title]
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
            theme = themes[(global_idx - 1) % len(themes)]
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
                    title=f"{prefix} #{local_i}",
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


def render_puzzle_page(store: PuzzleStore, book: PuzzleBook, page: PuzzlePageState) -> None:
    """Renders current puzzle payload (page + solution) to PNG revisions and persists."""
    if not page.payload:
        raise InvalidInputError("O puzzle ainda não foi gerado.")
    subtitle = f"Tema: {page.theme}" if page.theme else ""
    title = page.title or f"{KIND_PREFIX.get(page.kind, 'Puzzle')} #{page.index}"
    sol_title = f"Gabarito — {title}"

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
    else:
        raise InvalidInputError(f"Tipo de puzzle não suportado: {page.kind}")

    prov = puzzle_provenance(
        GeneratorSource.PROCEDURAL, seed=page.seed, page_index=page.index, kind=page.kind
    )
    p_rev = store.put_png_bytes(puzzle_png, f"puzzle-{page.index:03d}.png", prov)
    s_rev = store.put_png_bytes(solution_png, f"solution-{page.index:03d}.png", prov)
    store.set_page_images(page, p_rev, s_rev)
    page.status = "done"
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
            page.payload = generate_dot_to_dot(
                dot_count=dt_cfg.dot_count, seed=page.seed, theme=page.theme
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
        else:
            raise InvalidInputError(f"Tipo de puzzle não suportado: {page.kind}")

        render_puzzle_page(store, book, page)
    except Exception as exc:
        page.status = "error"
        page.error = str(exc)
        page.updated_at = utcnow()
        store.save_page(page)
        raise

    return page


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


def export_pdf(
    store: PuzzleStore,
    book: PuzzleBook,
    *,
    include_answer_key: bool | None = None,
) -> str:
    """Composes the printable interior PDF across all sections + optional answer key."""
    ready = [p for p in book.pages if p.status == "done" and p.puzzle_revision_id]
    if not ready:
        raise InvalidInputError("Gere pelo menos uma atividade antes de exportar o PDF.")

    with_key = book.answer_key if include_answer_key is None else include_answer_key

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

        if with_key:
            divider = root / "answer-key-divider.png"
            render_text_page(
                (1650, 2250),
                "Gabarito",
                f"Respostas das {len(ready)} atividades de {book.title}.",
                CaptionConfig(),
            ).save(divider, "PNG")
            back_images.append(divider)

            for p in ready:
                if p.solution_revision_id:
                    s_path = root / f"solution-{p.index:03d}.png"
                    s_path.write_bytes(store.read(p.solution_revision_id))
                    back_images.append(s_path)

        out_path = root / f"{_slug(book.title)}.pdf"
        cfg = BookConfig(
            title=book.title,
            author="",
            language=book.language,
            page_size="6x9",
            bleed_in=0,
            dpi=300,
            pages=len(puzzle_images) + len(back_images) + 1,
            include_title_page=True,
            blank_verso=False,
        )
        compose_pdf(
            puzzle_images,
            out_path,
            cfg,
            include_title_page=True,
            blank_verso=False,
            include_belongs_to_page=False,
            include_color_test_page=False,
            back_extra_images=back_images or None,
        )
        pdf_bytes = out_path.read_bytes()

    suffix = "completo" if with_key else "sem-gabarito"
    name = f"{_slug(book.title)}-{suffix}.pdf"
    prov = puzzle_provenance(GeneratorSource.PROCEDURAL, pages=len(ready), answer_key=with_key)
    return store.put_pdf(pdf_bytes, name, prov)
