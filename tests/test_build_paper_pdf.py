"""Build del paper en PDF con Chrome headless."""
import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_paper_pdf.sh"
PDF = ROOT / "docs" / "paper" / "vaca-muerta-paper.pdf"
PAPER_MD = ROOT / "docs" / "paper" / "paper.md"
PDF_HASH = PDF.with_suffix(".paper.sha256")

needs_chrome = pytest.mark.skipif(
    shutil.which("google-chrome") is None, reason="google-chrome no disponible"
)
needs_npx = pytest.mark.skipif(
    shutil.which("npx") is None, reason="npx no disponible"
)


@needs_chrome
@needs_npx
def test_build_paper_pdf(tmp_path):
    antes = PDF.read_bytes() if PDF.exists() else None
    out = tmp_path / "paper.pdf"
    r = subprocess.run(["bash", str(SCRIPT), str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    assert out.read_bytes()[:4] == b"%PDF"
    # a clone stays clean after the tests: the tracked PDF is untouched and the intermediate page is gone
    assert (PDF.read_bytes() if PDF.exists() else None) == antes
    assert not (PDF.parent / "vaca-muerta-paper.html").exists()


def test_el_pdf_esta_al_dia_con_paper_md():
    """The tracked PDF was built from the current paper.md: its stored hash equals the hash of paper.md now.

    A timestamp check does not survive git (checkout resets mtimes) and the PDF is not byte-reproducible, so the build
    script writes the sha256 of paper.md next to the PDF. When paper.md changes, rebuild with scripts/build_paper_pdf.sh
    (it rewrites the PDF and this hash), and commit both.
    """
    assert PDF.exists() and PDF_HASH.exists(), "faltan el PDF o su hash: corré scripts/build_paper_pdf.sh"
    actual = hashlib.sha256(PAPER_MD.read_bytes()).hexdigest()
    assert PDF_HASH.read_text().strip() == actual, (
        "docs/paper/vaca-muerta-paper.pdf quedó atrás de docs/paper/paper.md: corré scripts/build_paper_pdf.sh y subí el PDF y su hash"
    )
