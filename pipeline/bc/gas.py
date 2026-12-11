"""Columbia Britanica: el corte de gas que la regla (b13c00e, enmienda 5cd04f7) pide al lado del veredicto, sin veredicto.

    uv run python -m pipeline.bc.gas      # despues de `pipeline.replicacion --cuenca bc`: escribe mart_replicacion_bc_gas y agrega
                                          # la seccion del corte de gas al final de wiki/hallazgos/replicacion_bc.md

Lectura del corte (elegida por el chief, bajo T73 del dueno, despues del veredicto de liquido y antes de calcular el gas): "el mismo
corte con el gas en lugar del liquido" se lee literal, y el gas reemplaza al liquido en todo el filtro de padres:
  * edad: primer mes con gas al menos 6 meses antes del mes de fractura;
  * base: gas medio por dia calendario en los meses -3 a -1 mayor que 1 e3m3/d (BASE_MIN_GAS_MILES_M3_D);
  * un padre sin liquido puede entrar;
  * la brecha es la del indice de gas; solo padres horizontales; mismo estimador, semillas y bandas (pipeline.replicacion).
No tiene veredicto y no cambia la lectura de la familia. Decision pendiente del dueno, revisable.
"""
from __future__ import annotations

import re
import sys

import duckdb

from pipeline import placebo, replicacion as R
from pipeline.bc import BASE_MIN_GAS_MILES_M3_D
from pipeline.cuencas import BC

TABLA = "mart_replicacion_bc_gas"
NOTA = ("Lectura del corte de gas elegida por el chief después del veredicto de líquido y antes de calcular el gas: se reemplaza el "
        "líquido por el gas en todo el filtro de padres (lectura literal de la regla). Decisión D-pendiente del dueño, revisable.")
TITULO = "## Corte de gas (sin veredicto)"


def preparar_gas(con) -> None:
    """Las entradas de placebo.cargar con el gas en lugar del liquido: tablas temporales que tapan fct_produccion (gas en la columna
    que lee el estimador) e int_pozo_ubicacion (primer mes con gas en la columna de la edad). Mismos hijos, solo padres horizontales."""
    db = con.execute("select current_database()").fetchone()[0]     # "main." tambien nombraria la tabla temporal
    con.execute(f"""
        create or replace temp table int_pozo_ubicacion as
        with g as (select pozo_id, min(mes) filter (where gas_miles_m3 > 0) as primer_mes_gas from {db}.main.fct_produccion group by pozo_id)
        select d.pozo_id, d.operador, d.area, d.tipo_pozo, d.lon, d.lat, g.primer_mes_gas as primer_mes_petroleo, p.pad_id
        from {db}.main.dim_pozo d
        join {db}.main.co_pozo_pad p using (pozo_id)
        left join g using (pozo_id)
        left join (select pozo_id, true as hijo from {db}.main.co_hijo where hijo) h using (pozo_id)
        where d.lon is not null and d.lat is not null and (g.primer_mes_gas is not null or h.hijo) and (d.horizontal or h.hijo)
        order by d.pozo_id""")
    con.execute(f"create or replace temp table int_frac_hijo as select pozo_id as hijo, mes_frac from {db}.main.co_hijo where hijo order by pozo_id")
    con.execute(f"""create or replace temp table fct_produccion as
        select pozo_id, mes, gas_miles_m3 as petroleo_m3, dias_efectivos, dias_mes from {db}.main.fct_produccion""")


def calcular(con, reps: int = R.REPS_BOOT) -> tuple:
    assert BASE_MIN_GAS_MILES_M3_D == placebo.BASE_MIN   # el umbral de la base de marco() es el de la regla: 1 e3m3/d
    preparar_gas(con)
    D = placebo.cargar(con)
    fila = R.fila_robustez("gas", D, R.bloque_por_pad(con, D), reps)
    con.execute("drop table temp.fct_produccion")
    return fila


def seccion(f: dict) -> str:
    p = lambda x: f"{100 * x:.1f}".replace(".", ",")  # noqa: E731
    n = lambda x: f"{int(x):,}".replace(",", ".")  # noqa: E731
    return "\n".join([
        TITULO, "", NOTA, "",
        "La regla pide, al lado del veredicto y sin veredicto, el mismo corte con el gas (e3m3 por día calendario, base mayor que "
        "1 e3m3/d) en lugar del líquido, porque el gas es el producto principal de Montney. El padre entra si su primer mes con gas "
        "cae al menos 6 meses antes del mes de fractura, aunque no tenga líquido; solo padres horizontales, mismo estimador, semillas "
        "y bandas.", "",
        f"- Brecha del mes 1 del índice de gas: {p(f['brecha_mes1'])} puntos. IC 95% por pads hijo: {p(f['ic_bajo_pad'])} a "
        f"{p(f['ic_alto_pad'])}; por bloques de 5 km: {p(f['ic_bajo_bloque'])} a {p(f['ic_alto_bloque'])}.",
        f"- Eventos con dato al mes 1: {n(f['n_cercanos'])} cercanos y {n(f['n_controles'])} controles.",
        f"- Brecha previa con base limpia (mes -1): {p(f['brecha_previa_limpia'])} puntos (IC 95% por bloques de 5 km: "
        f"{p(f['ic_bajo_previa_bloque'])} a {p(f['ic_alto_previa_bloque'])}; {n(f['n_cercanos_previa'])} eventos cercanos).",
        "", "No es un veredicto y no cambia la lectura de la familia, que usa el índice de líquido.", ""])


def main() -> int:
    if not BC.db.exists():
        print(f"falta {BC.db}", file=sys.stderr)
        return 2
    con = duckdb.connect(str(BC.db))
    try:
        fila = calcular(con)
        R._escribir(con, TABLA, R.COLS_ROBUSTEZ, [fila])
    finally:
        con.close()
    f = dict(zip([c[0] for c in R.COLS_ROBUSTEZ], fila))
    print(f"[bc.gas] {fila}")
    t = BC.pagina.read_text(encoding="utf-8")
    t = re.sub(r"\n" + re.escape(TITULO) + r"\n.*\Z", "\n", t, flags=re.S).rstrip("\n") + "\n\n" + seccion(f)
    BC.pagina.write_text(t, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
