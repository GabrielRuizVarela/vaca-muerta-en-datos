"""scripts/reglas_ci_fechas.py arma la tabla de registros externos sin red, desde la caché de la API."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("reglas_ci_fechas", REPO / "scripts" / "reglas_ci_fechas.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

DOC = """# Reglas

## `aaaaaaa` · 2026-11-10 10:00 UTC

**Asunto:** regla vieja

**Primer commit posterior que toca los mismos archivos:** `bbbbbbb` · 2026-11-10 11:00 UTC · resultado

Texto agregado en `x.py`:

## `ccccccc` · 2026-11-20 10:00 UTC

**Asunto:** algo

(Commit citado que no fija una regla: se listan solo su fecha, asunto y archivos.)

## `ddddddd` · 2026-11-20 12:00 UTC

**Asunto:** regla fijada

**Primer commit posterior que toca los mismos archivos:** `eeeeeee` · 2026-11-20 13:00 UTC · resultado

## `fffffff` · 2026-11-21 12:00 UTC

**Asunto:** regla sin push propio

**Primer commit posterior que toca los mismos archivos:** `1111111` · 2026-11-21 13:00 UTC · resultado

## Cómo agregar una entrada

Texto que no se toca.
"""

CACHE = {
    "repo_creado": "2026-11-15T04:04:05Z",
    "commits": {
        "aaaaaaa": {"fecha_git": "2026-11-10T10:00:00Z", "corridas": [], "prs": []},
        "bbbbbbb": {"fecha_git": "2026-11-10T11:00:00Z", "corridas": [], "prs": []},
        "ddddddd": {
            "fecha_git": "2026-11-20T12:00:00Z",
            "corridas": [{"created_at": "2026-11-20T12:05:00Z", "event": "push"}],
            "prs": [{"number": 7, "created_at": "2026-11-20T11:00:00Z", "merged_at": "2026-11-21T00:00:00Z"}],
        },
        "eeeeeee": {
            "fecha_git": "2026-11-20T13:00:00Z",
            "corridas": [],
            "prs": [{"number": 7, "created_at": "2026-11-20T11:00:00Z", "merged_at": "2026-11-21T00:00:00Z"}],
        },
        "fffffff": {
            "fecha_git": "2026-11-21T12:00:00Z",
            "corridas": [],
            "prs": [{"number": 8, "created_at": "2026-11-21T12:00:00Z", "merged_at": "2026-11-22T00:00:00Z"}],
        },
        "1111111": {
            "fecha_git": "2026-11-21T13:00:00Z",
            "corridas": [{"created_at": "2026-11-21T13:01:00Z", "event": "pull_request"}],
            "prs": [],
        },
    },
}


def test_lee_solo_las_reglas():
    assert m.reglas(DOC) == [
        ("aaaaaaa", "2026-11-10 10:00", "bbbbbbb"),
        ("ddddddd", "2026-11-20 12:00", "eeeeeee"),
        ("fffffff", "2026-11-21 12:00", "1111111"),
    ]


def test_corrida_gana_y_la_apertura_del_pr_no_cuenta():
    assert m.registro(CACHE["commits"]["ddddddd"]) == ("2026-11-20T12:05:00Z", "corrida de CI (push)")
    assert m.registro(CACHE["commits"]["eeeeeee"]) == ("2026-11-21T00:00:00Z", "fusión del PR #7")


def test_el_descendiente_acota_la_regla():
    hora, que = m.registro_regla("fffffff", "1111111", CACHE)
    assert hora == "2026-11-21T13:01:00Z" and "descendiente `1111111`" in que


def test_sin_registro_dice_por_que():
    s = m.seccion(DOC, CACHE)
    assert "`aaaaaaa` (2026-11-10 10:00 UTC) | sin registro externo: el commit es anterior a la creación" in s
    assert "De 3 reglas, 2 tienen registro externo y 1 no. En 1 el registro" in s


def test_reescribir_es_idempotente_y_no_toca_lo_demas():
    una = m.reescribir(DOC, CACHE)
    assert m.reescribir(una, CACHE) == una
    assert una.startswith(DOC.rstrip("\n"))
    assert una.count(m.INICIO) == 1 and una.rstrip().endswith(m.FIN)


def test_el_documento_esta_al_dia_con_la_cache():
    texto = (REPO / m.ARCHIVO).read_text(encoding="utf-8")
    cache = json.loads((REPO / m.CACHE).read_text(encoding="utf-8"))
    # Una regla que llega después de la última consulta a GitHub queda «pendiente» en la tabla, no rompe esta prueba:
    # scripts/reglas_nueva_entrada.py --escribir rearma la tabla al insertar o recontar.
    assert m.reescribir(texto, cache) == texto, "correr scripts/reglas_nueva_entrada.py --recontar --escribir"


def test_una_regla_nueva_sin_consultar_queda_pendiente():
    doc = DOC.replace("## Cómo agregar", "## `2222222` · 2026-11-22 12:00 UTC\n\n**Asunto:** nueva\n\n"
                      "**Primer commit posterior que toca los mismos archivos:** `3333333` · 2026-11-22 13:00 UTC · x\n\n"
                      "## Cómo agregar")
    s = m.seccion(doc, CACHE)
    assert f"| `2222222` (2026-11-22 12:00 UTC) | {m.PENDIENTE} | `3333333` · {m.PENDIENTE} |" in s
    assert "De 4 reglas, 2 tienen registro externo y 1 no; 1 esperan la consulta a GitHub." in s


def test_la_seccion_dice_que_el_repositorio_es_privado():
    s = m.seccion(DOC, CACHE)
    assert "repositorio de trabajo, que es privado" in s and "a quien lo pida" in s
