"""Unit tests for Fase 3, 4, 5 and prose_book procedural engines and packagers."""

from __future__ import annotations

import io
import zipfile

from PIL import Image

from book_studio.kinds.plugins.crossword.generator import (
    generate_crossword,
    is_valid_clue,
    validate_crossword,
)
from book_studio.kinds.plugins.cryptogram.kind import generate_cryptogram, validate_cryptogram
from book_studio.kinds.plugins.dot_to_dot.kind import generate_dot_to_dot, validate_dot_to_dot
from book_studio.kinds.plugins.maze.kind import MazeAlgorithm, generate_maze, validate_maze
from book_studio.kinds.plugins.sudoku.kind import (
    SudokuDifficulty,
    generate_sudoku,
    validate_sudoku,
)
from book_studio.kinds.plugins.word_search.generator import (
    generate_word_search,
    validate_word_search,
)
from book_studio.kinds.plugins.word_search.kind import Difficulty
from book_studio.production.application.rendering import (
    PAPERCRAFT_MODELS,
    compose_comic_page,
    compose_epub_fxl,
    compose_epub_reflow,
    compose_prose_pdf,
    compose_webtoon_strip,
    papercraft_model_for,
    render_crossword_page,
    render_cryptogram_page,
    render_dot_to_dot_page,
    render_maze_page,
    render_papercraft_page,
    render_sudoku_page,
    render_word_search_page,
)


def test_word_search_deterministic_and_valid_with_palindrome() -> None:
    words = ["ARARA", "ONÇA", "LOBO", "CORUJA", "TUCANO", "BALEIA"]
    p1 = generate_word_search(words, size=12, difficulty=Difficulty.MEDIUM, seed=42)
    p2 = generate_word_search(words, size=12, difficulty=Difficulty.MEDIUM, seed=42)
    assert p1.grid == p2.grid
    assert validate_word_search(p1).ok
    png = render_word_search_page(
        title="Teste",
        subtitle="Animais",
        grid=p1.grid,
        words=[pl.display for pl in p1.placements],
        solution_paths=[pl.cells() for pl in p1.placements],
    )
    assert png.startswith(b"\x89PNG")


def test_crossword_direct_arrow_generation_and_validation() -> None:
    cw = generate_crossword(rows=11, cols=11, seed=42, theme="animais")
    assert len(cw.entries) >= 5
    assert validate_crossword(cw).ok
    assert not is_valid_clue("Ave chamada ARARA", "ARARA")
    assert is_valid_clue("Ave tropical colorida", "ARARA")
    png = render_crossword_page(
        title="Cruzadas",
        subtitle="Animais",
        grid=[[c.model_dump() for c in r] for r in cw.grid],
        show_solution=True,
    )
    assert png.startswith(b"\x89PNG")


def test_maze_backtracker_and_kruskal_are_perfect() -> None:
    for algo in (MazeAlgorithm.BACKTRACKER, MazeAlgorithm.KRUSKAL):
        mz = generate_maze(rows=10, cols=10, algorithm=algo, seed=7)
        assert validate_maze(mz).ok
        assert mz.solution[0] == mz.start
        assert mz.solution[-1] == mz.end
        png = render_maze_page(
            title="Labirinto",
            subtitle=algo.value,
            cells=[[c.model_dump() for c in r] for r in mz.cells],
            solution=mz.solution,
        )
        assert png.startswith(b"\x89PNG")


def test_dot_to_dot_non_overlapping() -> None:
    dt = generate_dot_to_dot(dot_count=20, seed=5, theme="estrela")
    assert validate_dot_to_dot(dt).ok
    png = render_dot_to_dot_page(
        title="Ligar pontos",
        subtitle="Estrela",
        points=[p.model_dump() for p in dt.points],
        show_solution=True,
    )
    assert png.startswith(b"\x89PNG")


def test_sudoku_unique_solution() -> None:
    sd = generate_sudoku(difficulty=SudokuDifficulty.MEDIUM, seed=9)
    assert sd.clues >= 17
    assert validate_sudoku(sd).ok
    png = render_sudoku_page(
        title="Sudoku",
        subtitle="Médio",
        puzzle=sd.puzzle,
        solution=sd.solution,
        show_solution=True,
    )
    assert png.startswith(b"\x89PNG")


def test_cryptogram_derangement() -> None:
    cr = generate_cryptogram(seed=3, hint_letters=2)
    assert validate_cryptogram(cr).ok
    assert all(k != v for k, v in cr.cipher_map.items())
    png = render_cryptogram_page(
        title="Criptograma",
        subtitle="",
        ciphertext=cr.ciphertext,
        plaintext=cr.plaintext,
        attribution=cr.attribution,
        hints=cr.hints,
        show_solution=True,
    )
    assert png.startswith(b"\x89PNG")


def test_comics_rtl_epub_fxl_and_webtoon_strip() -> None:
    panels = [
        {"prompt": "Cena 1", "sfx": "BOOM", "balloons": [{"text": "Olá!", "style": "speech"}]},
        {"prompt": "Cena 2", "sfx": "", "balloons": [{"text": "Cuidado!", "style": "shout"}]},
    ]
    png = compose_comic_page(
        layout="splash_2",
        panels=panels,
        panel_images=[None, None],
        reading_direction="rtl",
        screentone=True,
    )
    assert png.startswith(b"\x89PNG")

    epub = compose_epub_fxl(
        title="Mangá Teste", language="pt-BR", page_pngs=[png], reading_direction="rtl"
    )
    with zipfile.ZipFile(io.BytesIO(epub)) as zf:
        opf = zf.read("OEBPS/content.opf").decode()
        assert 'page-progression-direction="rtl"' in opf
        assert "pre-paginated" in opf

    img = Image.open(io.BytesIO(png))
    strip_zip = compose_webtoon_strip(panel_images=[img, img], channel_width=800)
    with zipfile.ZipFile(io.BytesIO(strip_zip)) as zf:
        assert any(name.endswith(".jpg") for name in zf.namelist())


def test_prose_pdf_and_epub_reflow() -> None:
    chapters = [
        {"title": "Capítulo 1", "body": "Primeiro parágrafo.\n\nSegundo parágrafo."},
        {"title": "Capítulo 2", "body": "Continuação da história."},
    ]
    pdf = compose_prose_pdf(
        title="Romance Teste",
        author="Autora",
        chapters=chapters,
        trim="6x9",
        isbn="978-0-00-000000-0",
        dedication="Para todos os leitores.",
    )
    assert pdf.startswith(b"%PDF")

    epub = compose_epub_reflow(
        title="Romance Teste",
        author="Autora",
        language="pt-BR",
        chapters=chapters,
        isbn="978-0-00-000000-0",
        dedication="Para todos os leitores.",
    )
    with zipfile.ZipFile(io.BytesIO(epub)) as zf:
        assert "OEBPS/chapter-001.xhtml" in zf.namelist()
        assert "OEBPS/chapter-002.xhtml" in zf.namelist()
        assert "OEBPS/nav.xhtml" in zf.namelist()


def test_papercraft_never_repeats_shapes_and_supports_two_part_assemblies() -> None:
    chosen = [papercraft_model_for(["cube", "box", "pyramid"], i) for i in range(1, 32)]
    assert len(chosen) == len(set(chosen))
    assert len(PAPERCRAFT_MODELS) >= 16
    # Verify every model (singles, 2-part assemblies, and custom prisms) renders cleanly
    for idx, model in enumerate(chosen, start=1):
        png = render_papercraft_page(
            title=f"Molde #{idx}",
            subtitle="Teste",
            model=model,
            label="Tema",
            variant=idx,
        )
        assert png.startswith(b"\x89PNG")


def test_dot_to_dot_never_repeats_shapes_across_book() -> None:
    used: set[str] = set()
    for i in range(1, 31):
        dt = generate_dot_to_dot(dot_count=20, seed=100 + i, theme="", exclude_shapes=used)
        assert dt.shape not in used
        assert validate_dot_to_dot(dt).ok
        used.add(dt.shape)
    assert len(used) == 30
