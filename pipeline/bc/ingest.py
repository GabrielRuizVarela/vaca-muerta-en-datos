"""Baja los archivos masivos de BCER a data/bc/raw (git-ignorado) y extrae solo los miembros que usa el armado.

    uv run python -m pipeline.bc.ingest

Fuente: BC Energy Regulator, https://iris.bcogc.ca/download/ (sin cuenta). Se bajan con `curl -C -` (reanudable, tiempo largo):
prod_csv.zip (124 MB) se corto a mitad en una prueba. Terminos (https://www.bc-er.ca/terms/): el material es del Province of
British Columbia y "may not be reproduced or redistributed without the prior written permission of the Province". Por eso nada
de data/bc se versiona, se sube a una release ni entra en la copia publica (.gitignore y scripts/no_publicar.txt): cada corrida
lo baja de la fuente, y solo se publican cifras derivadas (decision D161 "b" del dueno).

Los archivos bajados son datos no confiables: no se ejecuta nada de ellos. De cada zip se extraen solo los miembros de la lista
(el zip de fracturas trae, ademas, logs de un servidor que no se tocan). El manifiesto guarda por fuente la URL, los bytes, el
sha256, la fecha y los terminos. Idempotente: un zip presente con el sha256 del manifiesto no se baja otra vez.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from pipeline.ingest import DATA

RAW = DATA / "bc" / "raw"
MANIFEST = RAW / "manifest.json"
BASE = "https://iris.bcogc.ca/download/"
TERMINOS_URL = "https://www.bc-er.ca/terms/"
TERMINOS = ("Copyright Province of British Columbia: the material may not be reproduced or redistributed without the prior "
            "written permission of the Province. Raw files are not redistributed; only derived figures are published (D161 b).")

# nombre en el manifiesto -> (archivo remoto, miembros a extraer)
FUENTES: dict[str, tuple[str, tuple[str, ...]]] = {
    "produccion": ("prod_csv.zip", ("zone_prd_2007_to_2015.csv", "zone_prd_2016_to_2024.csv", "zone_prd_2025_to_present.csv")),
    "fracturas": ("hydraulic_fracture_csv.zip", ("hydraulic_fracture.csv", "readme.txt")),
    "relevamientos": ("dir_survey_csv.zip", ("dir_survey.csv",)),
    "perforacion": ("drill_csv.zip", ("wells.csv", "codes.csv")),
}


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_archivo(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def cargar_manifiesto(path: Path = MANIFEST) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def guardar_manifiesto(m: dict, path: Path = MANIFEST) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    tmp.replace(path)


def comando_curl(url: str, destino: Path) -> list[str]:
    """curl reanudable: -C - sigue desde los bytes del .part; reintentos y un tope de una hora por intento."""
    return ["curl", "-sS", "-f", "-L", "-C", "-", "--retry", "5", "--retry-delay", "10", "--connect-timeout", "60",
            "--max-time", "3600", "-A", "vaca-muerta-data/0.1", "-o", str(destino), url]


def descargar(url: str, destino: Path, correr=subprocess.run) -> None:
    """Baja a `destino`.part con curl -C - y lo mueve al final; un corte deja el .part para reanudar."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    part = destino.with_name(destino.name + ".part")
    r = correr(comando_curl(url, part))
    if getattr(r, "returncode", 1) != 0 or not part.exists() or part.stat().st_size == 0:
        raise RuntimeError(f"{url}: curl fallo (codigo {getattr(r, 'returncode', '?')}); el .part queda para reanudar")
    part.replace(destino)


def extraer(zip_path: Path, miembros: tuple[str, ...], destino: Path) -> dict[str, int]:
    """Solo los miembros de la lista, por nombre exacto, a `destino`. Devuelve bytes por miembro; un miembro que falta frena."""
    out = {}
    with zipfile.ZipFile(zip_path) as z:
        nombres = set(z.namelist())
        for m in miembros:
            if m not in nombres:
                raise ValueError(f"{zip_path.name}: falta el miembro {m}")
            with z.open(m) as src, (destino / m).open("wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            out[m] = (destino / m).stat().st_size
    return out


def asegurar(nombre: str, manifiesto: dict, raw: Path = RAW, base: str = BASE, bajar=descargar) -> str:
    archivo, miembros = FUENTES[nombre]
    zip_path = raw / "zip" / archivo
    url = base + archivo
    e = manifiesto.get(nombre)
    estado = "sin cambios"
    if not (zip_path.exists() and e and e.get("sha256") == sha256_archivo(zip_path)):
        if not zip_path.exists():
            bajar(url, zip_path)
            estado = "descargado"
        else:
            estado = "registrado (zip presente)"
        if not zipfile.is_zipfile(zip_path):
            zip_path.unlink()
            raise RuntimeError(f"{archivo}: no es un zip valido; se borro para bajarlo de nuevo")
    faltan = [m for m in miembros if not (raw / m).exists()]
    tamanos = extraer(zip_path, miembros, raw) if faltan or estado != "sin cambios" else (e or {}).get("miembros", {})
    manifiesto[nombre] = {"url": url, "ruta": f"zip/{archivo}", "bytes": zip_path.stat().st_size,
                          "sha256": (e or {}).get("sha256") if estado == "sin cambios" else sha256_archivo(zip_path),
                          "miembros": tamanos, "terminos_url": TERMINOS_URL, "terminos": TERMINOS,
                          "redistribuible": False, "registrado": (e or {}).get("registrado") if estado == "sin cambios" else _ahora()}
    return estado


def main(argv: list[str] | None = None) -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    m = cargar_manifiesto()
    try:
        for nombre in FUENTES:
            print(f"{nombre}: {asegurar(nombre, m)}", flush=True)
            guardar_manifiesto(m)
    except (RuntimeError, ValueError, zipfile.BadZipFile) as err:
        guardar_manifiesto(m)
        print(f"FRENADO: {err}", file=sys.stderr)
        return 1
    print(f"manifiesto: {MANIFEST} ({len(m)} fuentes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
