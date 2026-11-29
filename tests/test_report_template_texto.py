"""The static prose of the dashboard template must match the committed page.

A sentence edited only into site/index.html is lost on the next full rerun
(run_all rebuilds the page from pipeline/report_template.html), which then
fails pipeline.claims on a GitHub runner. This test catches that drift.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _parrafos(texto: str) -> set[str]:
    out = set()
    for p in re.findall(r"<p>(.*?)</p>", texto, flags=re.S):
        if "__" in p or "<!--" in p or len(p) < 200:
            continue
        out.add(p.strip())
    return out


def test_template_prose_is_in_committed_page():
    plantilla = (ROOT / "pipeline" / "report_template.html").read_text(encoding="utf-8")
    pagina = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    faltan = [p[:160] for p in _parrafos(plantilla) if p not in pagina]
    assert not faltan, f"template paragraphs not in site/index.html: {faltan}"


def test_water_paragraph_matches_page():
    plantilla = (ROOT / "pipeline" / "report_template.html").read_text(encoding="utf-8")
    pagina = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    pat = r"<p>El agua sigue arriba\. El corte.*?</p>"
    a = re.search(pat, plantilla, flags=re.S)
    b = re.search(pat, pagina, flags=re.S)
    assert a and b and a.group(0) == b.group(0)
