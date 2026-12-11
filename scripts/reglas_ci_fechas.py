"""Da a cada regla de docs/reglas-fijadas.md una fecha que no sale del propio git: la que guarda GitHub.

Uso (desde la raíz del repositorio de trabajo):

    uv run python scripts/reglas_ci_fechas.py --actualizar   # consulta GitHub (gh api) y guarda las respuestas
    uv run python scripts/reglas_ci_fechas.py --escribir     # rearma la sección generada, sin red

Las fechas de autor y de commit de git las pone quien escribe el commit y se pueden fijar a mano. Lo que GitHub
registra al recibir un push no: la hora de creación de una corrida de CI sobre ese commit exacto
(``actions/runs?head_sha=SHA``) y la de fusión de un PR que lo contiene (``commits/SHA/pulls``). Para cada regla del
archivo (las entradas que copian texto, es decir las que no dicen «no fija una regla») se busca el registro más temprano
de su commit y del primer commit posterior que toca los mismos archivos, el primer resultado.

Qué cuenta como registro, del más preciso al menos:

* una corrida de CI con ``head_sha`` igual al commit: prueba que el commit ya estaba en GitHub a esa hora;
* la fusión de un PR que contiene el commit: prueba que estaba, a más tardar, a esa hora. La hora de apertura del PR no
  sirve, porque un commit se puede empujar a un PR ya abierto.

Un commit sin ninguno de los dos queda «sin registro externo», con la causa: anterior a la creación del repositorio en
GitHub, o ninguna corrida lo tiene como cabeza y ningún PR fusionado lo contiene.

Las respuestas se guardan en data/reglas_ci_fechas.json para que el documento se rearme sin red. La sección va entre
dos comentarios marcadores al final del archivo, después de «Cómo agregar una entrada», y no se edita a mano.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = "docs/reglas-fijadas.md"
CACHE = "data/reglas_ci_fechas.json"
REPO = "GabrielRuizVarela/vaca-muerta-data"
INICIO = "<!-- reglas_ci_fechas: inicio (generado por scripts/reglas_ci_fechas.py; no editar a mano) -->"
FIN = "<!-- reglas_ci_fechas: fin -->"
SECCION_USO = "## Cómo agregar una entrada"
ENTRADA = re.compile(r"(?m)^(?=## `[0-9a-f]{7}` · )")
CABECERA = re.compile(r"## `([0-9a-f]{7})` · (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC")
POSTERIOR = re.compile(r"\*\*Primer commit posterior que toca los mismos archivos:\*\* `([0-9a-f]{7})` · ")
NO_REGLA = "(Commit citado que no fija una regla"
SIN = "sin registro externo"
PENDIENTE = "pendiente: falta consultar GitHub (`scripts/reglas_ci_fechas.py --actualizar --escribir`)"


def reglas(texto: str) -> list[tuple[str, str, str | None]]:
    """(sha corto, fecha de git ``YYYY-MM-DD HH:MM``, sha corto del primer resultado o None) por regla."""
    corte = texto.find("\n" + SECCION_USO + "\n")
    cuerpo = texto[: corte + 1] if corte >= 0 else texto
    salida = []
    for trozo in ENTRADA.split(cuerpo)[1:]:
        if NO_REGLA in trozo:
            continue
        cab = CABECERA.match(trozo)
        if not cab:
            continue
        post = POSTERIOR.search(trozo)
        salida.append((cab.group(1), cab.group(2), post.group(1) if post else None))
    return salida


def _iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def _fmt(s: str) -> str:
    return _iso(s).strftime("%Y-%m-%d %H:%M UTC")


def registro(dato: dict | None) -> tuple[str, str] | None:
    """(hora ISO, qué la prueba) del registro externo más temprano de un commit, o None."""
    if not dato:
        return None
    candidatos = []
    for c in dato.get("corridas", []):
        candidatos.append((c["created_at"], f"corrida de CI ({c['event']})"))
    for p in dato.get("prs", []):
        if p.get("merged_at"):
            candidatos.append((p["merged_at"], f"fusión del PR #{p['number']}"))
    if not candidatos:
        return None
    return min(candidatos, key=lambda c: _iso(c[0]))


def causa_sin(dato: dict | None, repo_creado: str) -> str:
    if dato and dato.get("fecha_git") and _iso(dato["fecha_git"]) < _iso(repo_creado):
        return f"{SIN}: el commit es anterior a la creación del repositorio en GitHub ({_fmt(repo_creado)})"
    return (
        f"{SIN}: ninguna corrida de CI lo tiene como cabeza (la CI corre solo sobre el último commit de cada push) "
        "y ningún PR fusionado lo contiene"
    )


def registro_regla(sha: str, post: str | None, cache: dict) -> tuple[str, str] | None:
    """El registro de la regla, acotado también por el de su primer resultado.

    El primer resultado desciende de la regla (``--ancestry-path``), así que si GitHub ya tenía el resultado, ya tenía la
    regla: un push lleva todos los ancestros que faltan.
    """
    propio = registro(cache["commits"].get(sha))
    hijo = registro(cache["commits"].get(post)) if post else None
    if hijo and (propio is None or _iso(hijo[0]) < _iso(propio[0])):
        return hijo[0], f"{hijo[1]} sobre su descendiente `{post}`"
    return propio


def celda(sha: str | None, cache: dict, r: tuple[str, str] | None | bool = False) -> str:
    if sha is None:
        return "—"
    dato = cache["commits"].get(sha)
    if r is False:
        r = registro(dato)
    if r is None:
        return f"`{sha}` · {PENDIENTE if dato is None else causa_sin(dato, cache['repo_creado'])}"
    return f"`{sha}` · {_fmt(r[0])} · {r[1]}"


def pendiente(sha: str, post: str | None, cache: dict) -> bool:
    """Sin registro todavía porque algún commit de la fila no está en la caché: no se afirma nada sobre él."""
    faltan = sha not in cache["commits"] or (post is not None and post not in cache["commits"])
    return faltan and registro_regla(sha, post, cache) is None


def seccion(texto: str, cache: dict) -> str:
    filas = reglas(texto)
    pend = sum(1 for s, _, p in filas if pendiente(s, p, cache))
    con = sum(1 for s, _, p in filas if registro_regla(s, p, cache))
    sin = len(filas) - con - pend
    antes = 0
    for s, _, p in filas:
        rr, rp = registro_regla(s, p, cache), registro(cache["commits"].get(p)) if p else None
        if rr and rp and _iso(rr[0]) < _iso(rp[0]):
            antes += 1
    out = [
        INICIO,
        "## Registro externo de cada regla",
        "",
        "Las fechas de las entradas de arriba salen de git, y git las deja fijar a quien escribe el commit. Esta tabla "
        "da, para cada regla, la primera hora en que GitHub registró su commit y el del primer resultado (el primer "
        "commit posterior que toca los mismos archivos): la creación de una corrida de CI sobre ese commit exacto, o, "
        "si no hay, la fusión de un PR que lo contiene, que solo dice «a más tardar». La apertura de un PR no cuenta, "
        "porque se le pueden empujar commits después. Como el resultado desciende de la regla, una corrida sobre el "
        "resultado también prueba que la regla ya estaba en GitHub. Esas horas las pone GitHub y no se pueden escribir "
        "desde el repositorio. Los registros son del repositorio de trabajo, que es privado: no se ven desde la copia "
        "pública, y a quien lo pida se le da acceso de lectura para comprobarlos contra la API de GitHub. "
        f"Las respuestas de la API están en `{CACHE}` y la tabla la arma `scripts/reglas_ci_fechas.py`.",
        "",
        f"De {len(filas)} reglas, {con} tienen registro externo y {sin} no"
        + (f"; {pend} esperan la consulta a GitHub" if pend else "")
        + f". En {antes} el registro de la "
        "regla es anterior al del primer resultado; en las demás los dos llegaron a GitHub en el mismo push o en el "
        "mismo PR, y el registro externo no separa la regla del resultado: para esas vale solo el orden de git. Desde "
        "D159, cada regla nueva se publica sola en la copia pública antes de calcular (`scripts/publicar_regla.sh`).",
        "",
        "| Regla (fecha de git) | Registro externo de la regla | Primer resultado y su registro externo |",
        "|---|---|---|",
    ]
    for s, f, p in filas:
        regla = celda(s, cache, registro_regla(s, p, cache)).split(" · ", 1)[1]
        out.append(f"| `{s}` ({f} UTC) | {regla} | {celda(p, cache)} |")
    out += ["", FIN, ""]
    return "\n".join(out)


def reescribir(texto: str, cache: dict) -> str:
    i = texto.find(INICIO)
    if i >= 0:
        j = texto.find(FIN, i)
        texto = texto[:i] + texto[j + len(FIN) :].lstrip("\n")
    texto = texto.rstrip("\n") + "\n\n"
    return texto + seccion(texto, cache)


def gh(ruta: str) -> object:
    r = subprocess.run(["gh", "api", ruta], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()


def actualizar(texto: str, cache: dict) -> dict:
    cache.setdefault("commits", {})
    cache["repo"] = REPO
    cache["repo_creado"] = gh(f"repos/{REPO}")["created_at"]
    shas = sorted({x for s, _, p in reglas(texto) for x in (s, p) if x})
    for corto in shas:
        if corto in cache["commits"]:
            continue
        completo = git("rev-parse", f"{corto}^{{commit}}")
        corridas = gh(f"repos/{REPO}/actions/runs?head_sha={completo}&per_page=100")["workflow_runs"]
        prs = gh(f"repos/{REPO}/commits/{completo}/pulls")
        cache["commits"][corto] = {
            "sha": completo,
            "fecha_git": git("log", "-1", "--format=%cI", completo),
            "corridas": sorted(
                ({"created_at": c["created_at"], "event": c["event"]} for c in corridas),
                key=lambda c: c["created_at"],
            ),
            "prs": sorted(
                ({"number": p["number"], "created_at": p["created_at"], "merged_at": p["merged_at"]} for p in prs),
                key=lambda p: p["number"],
            ),
        }
    return cache


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--actualizar", action="store_true", help="consulta GitHub por los commits que falten")
    ap.add_argument("--escribir", action="store_true", help="rearma la sección en el documento")
    a = ap.parse_args(argv)
    doc, ruta_cache = RAIZ / ARCHIVO, RAIZ / CACHE
    texto = doc.read_text(encoding="utf-8")
    cache = json.loads(ruta_cache.read_text(encoding="utf-8")) if ruta_cache.exists() else {"commits": {}}
    if a.actualizar:
        cache = actualizar(texto, cache)
        ruta_cache.write_text(json.dumps(cache, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    nuevo = reescribir(texto, cache)
    if a.escribir:
        doc.write_text(nuevo, encoding="utf-8")
    else:
        sys.stdout.write(seccion(texto, cache))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
