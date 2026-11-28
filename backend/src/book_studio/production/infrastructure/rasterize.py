"""PDF to PNG with Ghostscript, for the AI review of composed pages (cover wrap, front matter)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from book_studio.production.infrastructure.pdfx import ghostscript_binary

TIMEOUT_S = 120


class RasterizeError(RuntimeError):
    pass


class GhostscriptRasterizer:
    """Implements ``production.application.ports.PdfRasterizer``."""

    def available(self) -> bool:
        return ghostscript_binary() is not None

    def rasterize(self, src: Path, *, dpi: int, pages: list[int] | None = None) -> list[bytes]:
        gs = ghostscript_binary()
        if gs is None:
            raise RasterizeError("Ghostscript (gs) não está instalado")
        wanted = pages or [0]
        out: list[bytes] = []
        with tempfile.TemporaryDirectory(prefix="bs-raster-") as tmp:
            for page in wanted:
                pattern = Path(tmp) / f"p{page}-%03d.png"
                args = [gs, "-dBATCH", "-dNOPAUSE", "-dSAFER", "-dQUIET", "-sDEVICE=png16m"]
                args += [f"-r{dpi}", "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4"]
                if page:
                    args += [f"-dFirstPage={page}", f"-dLastPage={page}"]
                args += [f"-sOutputFile={pattern}", str(src)]
                try:
                    proc = subprocess.run(
                        args, capture_output=True, text=True, timeout=TIMEOUT_S, check=False
                    )
                except subprocess.TimeoutExpired as exc:
                    raise RasterizeError("a renderização do PDF demorou demais") from exc
                if proc.returncode != 0:
                    detail = (proc.stderr or proc.stdout).strip().splitlines()[-2:]
                    raise RasterizeError("falha ao renderizar o PDF: " + " ".join(detail))
                out.extend(p.read_bytes() for p in sorted(Path(tmp).glob(f"p{page}-*.png")))
        return out
