"""Arma el warehouse de Columbia Britanica (data/bc/warehouse.duckdb) desde data/bc/raw.

    uv run python -m pipeline.bc.build

Es un warehouse APARTE: no toca data/warehouse.duckdb. Las reglas estan fijadas en pipeline/bc/__init__.py (commit b13c00e). Las
tablas usan los nombres y columnas que consume pipeline.replicacion (fct_produccion, ultimo_mes, dim_pozo, co_pozo_pad, co_hijo)
y se reconstruyen enteras con create or replace. Fase 1: solo CUENTA (mart_co_conciliacion); no arma eventos ni calcula brecha,
indice o caudal relativo, y no escribe pagina. Nada de data/bc se publica crudo (terminos de BCER, decision D161 "b").
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb

from pipeline import bc as B
from pipeline.bc import ingest
from pipeline.ingest import DATA

SQL_DIR = Path(__file__).parent / "sql"
DB = DATA / "bc" / "warehouse.duckdb"


def tiene_titulo(path: Path) -> bool:
    """Los CSV de BCER traen una primera linea de titulo con un solo campo ("WELLS FILE"); hydraulic_fracture.csv no."""
    with path.open(encoding="utf-8", errors="replace") as f:
        primera = f.readline().strip()
    return primera.startswith('"') and primera.count(",") == 0 and primera.strip('"').upper().endswith("FILE")


def _lit(p: Path) -> str:
    return str(p).replace("'", "''")


def parametros() -> dict:
    return {
        "formaciones": "(" + ", ".join(f"'{c}'" for c in B.FORMACIONES_MONTNEY_DOIG) + ")",
        "produccion_desde": B.PRODUCCION_DESDE, "inclinacion_min": B.INCLINACION_HORIZONTAL_GRADOS, "rama_min_m": B.RAMA_MIN_M,
        "ventana_ini": B.VENTANA_FRAC[0], "ventana_fin": B.VENTANA_FRAC[1], "fecha_dudosa_dias": B.FECHA_DUDOSA_DIAS,
        "pad_km": B.PAD_KM, "km_por_grado": B.KM_POR_GRADO,
    }


def build(con: duckdb.DuckDBPyConnection, prod_csvs: list[Path], pozos_csv: Path, frac_csv: Path, relev_csv: Path,
          fuentes: dict | None = None) -> None:
    """Corre los SQL en orden sobre los CSV de BCER. `fuentes` (el manifiesto) llena co_fuentes."""
    skip = lambda p: int(tiene_titulo(p))  # noqa: E731
    params = parametros() | {
        "prod_csvs": "[" + ", ".join(f"'{_lit(p)}'" for p in prod_csvs) + "]",
        "pozos_csv": _lit(pozos_csv), "frac_csv": _lit(frac_csv), "relev_csv": _lit(relev_csv),
        "skip_prod": skip(prod_csvs[0]), "skip_pozos": skip(pozos_csv), "skip_frac": skip(frac_csv), "skip_relev": skip(relev_csv),
    }
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        con.execute(sql_file.read_text().format(**params))
    con.execute("create or replace table co_fuentes (nombre varchar, url varchar, bytes bigint, sha256 varchar, terminos varchar)")
    for nombre, e in sorted((fuentes or {}).items()):
        con.execute("insert into co_fuentes values (?, ?, ?, ?, ?)",
                    [nombre, e.get("url"), e.get("bytes"), e.get("sha256"), e.get("terminos_url")])


def controles(con) -> list[tuple[str, bool, str]]:
    """Controles bloqueantes del warehouse de BC: (nombre, ok, detalle)."""
    q = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
    n, d = con.execute("select count(*), count(distinct (pozo_id, mes)) from fct_produccion").fetchone()
    return [
        ("fct_produccion: un registro por pozo y mes", n == d, f"{n} filas, {d} claves"),
        ("fct_produccion: sin negativos ni dias fuera de rango", q(
            "select count(*) from fct_produccion where petroleo_m3 < 0 or gas_miles_m3 < 0 or agua_m3 < 0 "
            "or dias_efectivos < 0 or dias_efectivos > dias_mes") == 0, "liquido, gas, agua y dias"),
        ("dim_pozo: un registro por pozo", q("select count(*) - count(distinct pozo_id) from dim_pozo") == 0, "pozo_id unico"),
        ("dim_pozo: coordenadas dentro de BC", q(
            "select count(*) from dim_pozo where lat is not null and not (lat between 48 and 60.1 and lon between -139.1 and -114)") == 0,
            "latitud 48 a 60, longitud -139 a -114"),
        ("dim_pozo: todo pozo con ubicacion tiene pad", q(
            "select count(*) from dim_pozo d left join co_pozo_pad p using (pozo_id) where d.lat is not null and p.pad_id is null") == 0,
            "pad_id completo"),
        ("co_hijo: un registro por pozo", q("select count(*) - count(distinct pozo_id) from co_hijo") == 0, "pozo_id unico"),
        ("co_hijo: ningun hijo tiene fecha dudosa", q("select count(*) from co_hijo where hijo and fecha_dudosa") == 0, "excluidos"),
    ]


def entradas(raw: Path) -> tuple[list[Path], Path, Path, Path]:
    prod = [raw / m for m in ingest.FUENTES["produccion"][1]]
    return prod, raw / "wells.csv", raw / "hydraulic_fracture.csv", raw / "dir_survey.csv"


def construir(raw: Path = ingest.RAW, db: Path = DB) -> int:
    m = ingest.cargar_manifiesto(raw / "manifest.json")
    prod, pozos, frac, relev = entradas(raw)
    faltan = [p.name for p in [*prod, pozos, frac, relev] if not p.exists()]
    if faltan:
        print(f"faltan datos en {raw}: {', '.join(faltan)}. Corre `uv run python -m pipeline.bc.ingest`.", file=sys.stderr)
        return 2
    db.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db))
    try:
        build(con, prod, pozos, frac, relev, m)
        res = controles(con)
        for nombre, ok, detalle in res:
            print(f"[{'OK ' if ok else 'NO '}] {nombre} ({detalle})")
        for clave, valor in con.execute("select clave, valor from mart_co_conciliacion order by orden").fetchall():
            print(f"  {clave}: {valor}")
    finally:
        con.close()
    if not all(ok for _, ok, _ in res):
        print("FALLO un control bloqueante", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pipeline.bc.build", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw-dir", default=str(ingest.RAW))
    ap.add_argument("--db", default=str(DB))
    a = ap.parse_args(argv)
    return construir(Path(a.raw_dir), Path(a.db))


if __name__ == "__main__":
    sys.exit(main())
