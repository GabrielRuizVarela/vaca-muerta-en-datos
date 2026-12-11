"""Cambio de extraccion alrededor del golpe (X1): explica la suba del corte de agua de D2 un cambio del sistema de extraccion?

Se corre despues de pipeline.causal (lee mart_causal_veredicto):  uv run python -m pipeline.extraccion_golpe

REGLA FIJADA ANTES DE CALCULAR (2026-11-29, chequeo de robustez de D2 pedido por el consejo de Fable: la primera pregunta de
un operador ante +13,8 puntos de agua es "no le pusieron una bomba al padre?"). Este commit trae solo la regla, las constantes
y el veredicto; no se leyo ningun valor de `extraccion` (stg_produccion.extraccion, tipoextraccion de la fuente), ninguna
cuenta de cambios, ningun efecto. Si algo resulta ambiguo al construirlo, se corrige en un commit nuevo que lo diga (un
parrafo "ACLARACION"), nunca despues de ver una cifra.

1. Lo que se conocia al fijarla. D2: ATT_W +13,8 puntos con 447 tratados (mart_causal_veredicto). Que `extraccion` esta en
   staging (pipeline/sql/01_staging.sql) y que ningun analisis la usa. Nada de su contenido: ni sus valores, ni cuantos meses
   la tienen, ni cuantas veces cambia.

2. Hipotesis. El corte de agua del padre sube en los meses 0 y 1 despues del golpe porque en esos meses (o justo antes)
   cambio su sistema de extraccion (por ejemplo de surgencia natural a bombeo), no por el hijo. Si es asi, el efecto de D2
   tiene que caer cuando se sacan los pozos cuyo sistema cambio alrededor del golpe.

3. Etiqueta mensual. Para cada (pozo, mes) de stg_produccion, la etiqueta es lower(trim(extraccion)); vacia o nula es "sin
   dato". Si un pozo tiene varias filas en el mes con etiquetas distintas, la etiqueta del mes es la mas frecuente (empate:
   la primera en orden alfabetico).

4. Ventana del golpe. Para un pozo de una celda de D2 con mes de golpe g: los meses g - 6 a g + 1, de la base de W (g - 6 a
   g - 4) a los meses de resultado de dW (g y g + 1). El pozo tiene dato si hay etiqueta en al menos un mes de la base y en
   al menos un mes de resultado. CAMBIA si tiene dato y entre las etiquetas de los meses g - 6 a g + 1 hay mas de una
   distinta. Vale igual para tratados y controles, con el g de su celda.

5. Cortes (todos con las celdas de D2 de causal_exposicion.preparar, los sorteos W de D3 y dW con k = 0, como D2):
   (a) Tasa de cambio: tratados menos controles del indicador CAMBIA (0 o 1, en puntos porcentuales), solo pozos con dato,
       pesado por tratados y con IC de bootstrap por bloques (causal_profundo.estimar_valores). Sin veredicto.
   (b) ATT_W sin cambios: D2 con solo los tratados y los controles con dato que NO cambian. Es la cifra del veredicto.
   (c) ATT_W solo con dato: D2 con solo los pozos con dato (cambien o no), para separar el efecto de la cobertura del de
       sacar a los que cambian. Sin veredicto.
   Las celdas que quedan con menos de MIN_CONTROLES_CELDA controles salen, como en D2.

6. Veredicto (`veredicto_x1(n_dato, n_d2, n_cambian, n_sin, bajo, alto, est, att_d2)`, en este orden):
   * V_SIN_DATO = "el dato no alcanza" si los tratados de D2 con dato son menos de FRACCION_DATO_MIN = 0,5 de los n_d2
     tratados de D2 (leido de mart_causal_veredicto);
   * V_RARO = "el sistema casi nunca cambia" si los tratados con dato que cambian son menos de MIN_CAMBIOS = 20: con tan
     pocos no pueden mover un promedio de cientos, y se publica (b) igual;
   * V_SIN_MUESTRA si n_sin (tratados de (b) con dW en celdas con controles) < MIN_TRATADOS = 300, el minimo de D2;
   * V_EXPLICA = "lo explica" si el IC de (b) incluye cero, o si su IC alto < FRACCION_CURA (0,5) x att_d2;
   * V_NO_EXPLICA = "no lo explica" si el IC bajo de (b) > UMBRAL_AGUA_PP y su estimacion >= FRACCION_CURA x att_d2;
   * V_NO_FIRME en otro caso.
   att_d2 es el ATT_W de D2 leido de mart_causal_veredicto en la corrida, nunca escrito a mano.

7. Lo que se publica en cualquier caso. La pagina wiki/hallazgos/extraccion_golpe.md, generada por el modulo, con el
   veredicto, (a), (b), (c), el ATT_W de D2 con que se compara, y las cuentas: tratados y controles de D2, cuantos con dato,
   cuantos cambian, y las etiquetas de extraccion mas frecuentes entre los que cambian (de cual a cual, hasta cinco pares).
   Si el veredicto es V_SIN_DATO o V_RARO se dice tal cual: el dato no puede contestar la pregunta, o la contesta porque el
   cambio casi no existe. Una frase en los textos que discuten la robustez de D2 cita el veredicto. Mart:
   `mart_extraccion_golpe` (parte, corte, n, est, ic) y `mart_extraccion_golpe_veredicto` (columnas de
   causal_exposicion.COLS_VEREDICTO).

8. Pruebas multiples. X1 es un chequeo de robustez de D2, no una hipotesis nueva: no entra en
   pipeline.inferencia.FAMILIA_CONFIRMATORIA y no cambia el k de Holm.

9. Lo que no dice. La etiqueta es la que declara el operador a la Secretaria, mes a mes; un cambio de equipo sin cambio de
   etiqueta (otra bomba del mismo tipo, otro regimen de bombeo) no se ve. Sacar a los que cambian es condicionar en algo
   que el golpe podria causar (el operador pone una bomba porque el hijo lo ahogo): si (b) cae, no separa "la bomba causa el
   agua" de "el hijo causa el agua y la bomba", y la pagina lo dice.
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np

from pipeline.causal import (MIN_CONTROLES_CELDA, MIN_TRATADOS, UMBRAL_AGUA_PP, V_NO_FIRME, V_SIN_MUESTRA, _mes,
                             _valores_agua)
from pipeline.causal_exposicion import COLS_VEREDICTO, _recortar, preparar
from pipeline.causal_profundo import FRACCION_CURA, estimar_valores
from pipeline.costo import _escribir
from pipeline.ingest import DATA

REGLA_HEREDADA = {"MIN_CONTROLES_CELDA": MIN_CONTROLES_CELDA, "MIN_TRATADOS": MIN_TRATADOS,
                  "UMBRAL_AGUA_PP": UMBRAL_AGUA_PP, "FRACCION_CURA": FRACCION_CURA}

# ---- regla fijada (no cambiar despues de ver cifras)
VENTANA = (-6, 1)                     # meses relativos a g: de la base de W a los meses de resultado de dW
MESES_BASE = (-6, -4)
MESES_RESULTADO = (0, 1)
FRACCION_DATO_MIN = 0.5
MIN_CAMBIOS = 20
DISENO_X1 = "X1"
SHA_REGLA = "24ecc27"                 # el commit que fijo la regla (construccion, no regla)

V_SIN_DATO = "el dato no alcanza"
V_RARO = "el sistema casi nunca cambia"
V_EXPLICA = "lo explica"
V_NO_EXPLICA = "no lo explica"


def veredicto_x1(n_dato: int, n_d2: int, n_cambian: int, n_sin: int, bajo: float, alto: float, est: float,
                 att_d2: float) -> str:
    """Veredicto de X1 en el orden de la regla (punto 6)."""
    if n_dato < FRACCION_DATO_MIN * n_d2:
        return V_SIN_DATO
    if n_cambian < MIN_CAMBIOS:
        return V_RARO
    if n_sin < MIN_TRATADOS:
        return V_SIN_MUESTRA
    if bajo <= 0 <= alto or alto < FRACCION_CURA * att_d2:
        return V_EXPLICA
    if bajo > UMBRAL_AGUA_PP and est >= FRACCION_CURA * att_d2:
        return V_NO_EXPLICA
    return V_NO_FIRME


# ---- constantes de construccion (no son parte de la regla)
COLS_X1 = [("diseno", "varchar"), ("parte", "varchar"), ("corte", "varchar"), ("n_tratados", "integer"),
           ("n_controles", "integer"), ("est", "double"), ("ic_bajo", "double"), ("ic_alto", "double")]
PAGINA = Path("wiki/hallazgos/extraccion_golpe.md")
CUENTAS = ("tratados", "controles", "tratados_con_dato", "controles_con_dato", "tratados_cambian", "controles_cambian")
SQL_ETIQUETAS = """
select pozo_id, mes, lower(trim(extraccion)) as e, count(*) as n
from stg_produccion
where pozo_id is not null and mes is not null and nullif(trim(extraccion), '') is not null
group by 1, 2, 3
"""


# ---- etiqueta mensual (punto 3)

def etiqueta_mes(conteos: dict[str, int]) -> str:
    """La etiqueta mas frecuente del mes; empate: la primera en orden alfabetico."""
    return min(conteos, key=lambda e: (-conteos[e], e))


def matriz_etiquetas(D: dict, filas) -> tuple[np.ndarray, list[str]]:
    """(pozos x meses) con el codigo de la etiqueta del mes (-1 sin dato) y las etiquetas por codigo.
    `filas`: (pozo_id, mes como fecha o indice de mes, etiqueta, n)."""
    idx = {int(p): i for i, p in enumerate(D["pozo_id"])}
    por_celda: dict[tuple[int, int], dict[str, int]] = {}
    for pozo, mes, e, n in filas:
        i = idx.get(int(pozo))
        if i is None:
            continue
        t = int(mes if isinstance(mes, (int, np.integer)) else _mes(mes)) - D["t0"]
        if 0 <= t < D["T"]:
            c = por_celda.setdefault((i, t), {})
            c[e] = c.get(e, 0) + int(n)
    etiquetas = sorted({e for c in por_celda.values() for e in c})
    cod = {e: k for k, e in enumerate(etiquetas)}
    M = np.full((D["n"], D["T"]), -1, dtype=np.int64)
    for (i, t), c in por_celda.items():
        M[i, t] = cod[etiqueta_mes(c)]
    return M, etiquetas


# ---- ventana del golpe (punto 4)

def _ventana_et(M: np.ndarray, t0: int, pozos: np.ndarray, g: int, a: int, b: int) -> np.ndarray:
    cols = np.arange(g + a, g + b + 1) - t0
    out = np.full((len(pozos), len(cols)), -1, dtype=np.int64)
    ok = (cols >= 0) & (cols < M.shape[1])
    if len(pozos) and ok.any():
        out[:, ok] = M[np.asarray(pozos)[:, None], cols[ok][None, :]]
    return out


def estado(M: np.ndarray, t0: int, pozos: np.ndarray, g: int) -> tuple[np.ndarray, np.ndarray]:
    """(tiene dato, cambia) por pozo para el golpe en g (punto 4)."""
    base = _ventana_et(M, t0, pozos, g, *MESES_BASE)
    res = _ventana_et(M, t0, pozos, g, *MESES_RESULTADO)
    todo = _ventana_et(M, t0, pozos, g, *VENTANA)
    dato = (base >= 0).any(axis=1) & (res >= 0).any(axis=1)
    distintas = np.array([len(set(f[f >= 0].tolist())) for f in todo], dtype=np.int64)
    return dato, dato & (distintas > 1)


def par_cambio(M: np.ndarray, t0: int, pozo: int, g: int, etiquetas: list[str]) -> tuple[str, str]:
    """(primera, ultima) etiqueta con dato en la ventana de un pozo que cambia."""
    f = _ventana_et(M, t0, np.array([pozo]), g, *VENTANA)[0]
    f = f[f >= 0]
    return etiquetas[f[0]], etiquetas[f[-1]]


def filtrar(cel: list[dict], M: np.ndarray, t0: int, quedarse) -> list[dict]:
    """Celdas con los tratados y controles para los que quedarse(dato, cambia) es True; salen las que quedan sin tratados o
    con menos de MIN_CONTROLES_CELDA controles (punto 5)."""
    out = []
    for ce in cel:
        mt = quedarse(*estado(M, t0, ce["tratados"], ce["g"]))
        mc = quedarse(*estado(M, t0, ce["controles"], ce["g"]))
        if not mt.any() or int(mc.sum()) < MIN_CONTROLES_CELDA:
            continue
        out.append(_recortar(ce, mt, mc))
    return out


def _vacio() -> dict:
    nan = float("nan")
    return {"est": nan, "ic_bajo": nan, "ic_alto": nan, "n_tratados": 0, "n_controles": 0}


def _att(D: dict, cel: list[dict], W: np.ndarray) -> dict:
    """ATT de dW (k = 0, como D2) en las celdas dadas."""
    if not cel:
        return _vacio()
    vt, vc = _valores_agua(D, cel, 0)
    return estimar_valores(D, cel, W, vt, vc)


def _tasa(D: dict, cel: list[dict], W: np.ndarray, M: np.ndarray) -> dict:
    """(a): tratados menos controles del indicador CAMBIA (0 o 1; el estimador lo pasa a puntos), solo pozos con dato."""
    cel = filtrar(cel, M, D["t0"], lambda dato, _c: dato)
    if not cel:
        return _vacio()
    vt = [estado(M, D["t0"], ce["tratados"], ce["g"])[1].astype(float) for ce in cel]
    vc = [estado(M, D["t0"], ce["controles"], ce["g"])[1].astype(float) for ce in cel]
    return estimar_valores(D, cel, W, vt, vc)


def _d2(con) -> tuple[float, float, float, int]:
    """El ATT_W de D2 con su IC y n, de mart_causal_veredicto en la corrida (nunca escrito a mano)."""
    r = con.execute("select valor, ic_bajo, ic_alto, n_tratados from mart_causal_veredicto where diseno = 'D2'").fetchone()
    if r is None:
        raise ValueError("falta la fila D2 de mart_causal_veredicto")
    return float(r[0]), float(r[1]), float(r[2]), int(r[3])


def _fila(parte: str, corte: str, r: dict) -> tuple:
    return (DISENO_X1, parte, corte, int(r["n_tratados"]), int(r["n_controles"]), float(r["est"]), float(r["ic_bajo"]),
            float(r["ic_alto"]))


def calcular(D: dict, cel: list[dict], W: np.ndarray, M: np.ndarray, etiquetas: list[str],
             d2: tuple[float, float, float, int]) -> tuple[list[tuple], tuple]:
    """X1 sobre las celdas de D2. Devuelve (filas de mart_extraccion_golpe, fila de veredicto)."""
    att_d2, d2_bajo, d2_alto, n_d2 = d2
    t0 = D["t0"]
    cuenta: Counter = Counter()
    pares: Counter = Counter()
    for ce in cel:
        dt, ct = estado(M, t0, ce["tratados"], ce["g"])
        dc, cc = estado(M, t0, ce["controles"], ce["g"])
        cuenta.update({"tratados": len(dt), "controles": len(dc), "tratados_con_dato": int(dt.sum()),
                       "controles_con_dato": int(dc.sum()), "tratados_cambian": int(ct.sum()),
                       "controles_cambian": int(cc.sum())})
        for p in ce["tratados"][ct]:
            pares[par_cambio(M, t0, int(p), ce["g"], etiquetas)] += 1
    tasa = _tasa(D, cel, W, M)
    sin = _att(D, filtrar(cel, M, t0, lambda dato, c: dato & ~c), W)
    con_dato = _att(D, filtrar(cel, M, t0, lambda dato, _c: dato), W)
    v = veredicto_x1(cuenta["tratados_con_dato"], n_d2, cuenta["tratados_cambian"], int(sin["n_tratados"]),
                     float(sin["ic_bajo"]), float(sin["ic_alto"]), float(sin["est"]), att_d2)
    filas = [_fila("tasa", "cambia", tasa), _fila("att", "sin_cambio", sin), _fila("att", "con_dato", con_dato),
             (DISENO_X1, "d2", "ATT_W", n_d2, None, att_d2, d2_bajo, d2_alto)]
    for nombre in CUENTAS:
        filas.append((DISENO_X1, "cuenta", nombre, int(cuenta[nombre]), None, float(cuenta[nombre]), None, None))
    for (a, b), n in sorted(pares.items(), key=lambda x: (-x[1], x[0]))[:5]:
        filas.append((DISENO_X1, "par", f"{a} -> {b}", int(n), None, float(n), None, None))
    motivo = (f"ATT_W sin cambio {sin['est']:+.2f} (IC {sin['ic_bajo']:+.2f} a {sin['ic_alto']:+.2f}), tratados "
              f"{sin['n_tratados']}; D2 {att_d2:+.2f} con {n_d2}; tratados con dato {cuenta['tratados_con_dato']} de "
              f"{cuenta['tratados']}, cambian {cuenta['tratados_cambian']}; controles con dato "
              f"{cuenta['controles_con_dato']} de {cuenta['controles']}, cambian {cuenta['controles_cambian']}")
    print(f"X1: veredicto {v}; {motivo}")
    return filas, (DISENO_X1, v, float(sin["est"]), float(sin["ic_bajo"]), float(sin["ic_alto"]), int(sin["n_tratados"]),
                   motivo)


# ---- pagina

def _pp(x) -> str:
    return "—" if x is None or x != x else f"{x:+.1f}".replace(".", ",")


def _pct(a: int, b: int) -> str:
    return "—" if not b else f"{100 * a / b:.0f}"


def pagina_extraccion_golpe(con) -> str:
    """wiki/hallazgos/extraccion_golpe.md a partir de mart_extraccion_golpe y su veredicto."""
    v = con.execute("select veredicto from mart_extraccion_golpe_veredicto where diseno = ?", [DISENO_X1]).fetchone()[0]
    filas = con.execute("select * from mart_extraccion_golpe").fetchall()
    d = {(f[1], f[2]): f for f in filas}
    c = {f[2]: int(f[3]) for f in filas if f[1] == "cuenta"}
    d2, sin, cd, tasa = d[("d2", "ATT_W")], d[("att", "sin_cambio")], d[("att", "con_dato")], d[("tasa", "cambia")]
    L = ["# Cambio de extracción alrededor del golpe (X1)", "",
         "La primera pregunta de un operador ante la suba del corte de agua de D2 es si al padre no le cambiaron el sistema "
         "de extracción justo en esos meses (de surgencia natural a una bomba, por ejemplo). X1 lo prueba con la etiqueta "
         "mensual de extracción que declara el operador (`tipoextraccion`): marca los pozos cuya etiqueta cambia en los "
         "meses −6 a +1 alrededor del golpe (de la base a los meses de resultado) y vuelve a estimar D2 sin ellos. La regla "
         f"se fijó en {SHA_REGLA} antes de leer ningún valor de la columna (\"regla fijada en {SHA_REGLA} antes de "
         "calcular\").", "",
         f"**Veredicto: {v}.**", "",
         f"- D2 sin los pozos que cambian de extracción (tratados y controles): {_pp(sin[5])} puntos porcentuales "
         f"(IC 95 %: {_pp(sin[6])} a {_pp(sin[7])}), {sin[3]} tratados.",
         f"- D2 completo, con el que se compara: {_pp(d2[5])} (IC 95 %: {_pp(d2[6])} a {_pp(d2[7])}), {d2[3]} tratados.",
         f"- D2 solo con los pozos que tienen la etiqueta (cambien o no): {_pp(cd[5])} (IC 95 %: {_pp(cd[6])} a "
         f"{_pp(cd[7])}), {cd[3]} tratados.",
         f"- Cobertura: {c['tratados_con_dato']} de {c['tratados']} tratados de las celdas de D2 "
         f"({_pct(c['tratados_con_dato'], c['tratados'])} %) y {c['controles_con_dato']} de {c['controles']} controles "
         "tienen la etiqueta en la base y en el resultado. Los tratados se cuentan antes de los filtros del diseño (dW válido y "
         "controles suficientes por celda), así que solo una parte entra: su cantidad está en la línea de la comparación, arriba.",
         f"- Cambian de etiqueta: {c['tratados_cambian']} tratados y {c['controles_cambian']} controles. Tasa de cambio, "
         f"tratados menos controles: {_pp(tasa[5])} puntos (IC 95 %: {_pp(tasa[6])} a {_pp(tasa[7])}).",
         ""]
    if v == V_SIN_DATO:
        L += ["Menos de la mitad de los tratados tiene la etiqueta: el dato no puede contestar la pregunta.", ""]
    elif v == V_RARO:
        L += [f"Menos de {MIN_CAMBIOS} tratados cambian de etiqueta: el cambio de extracción es demasiado raro para mover "
              "un promedio de cientos de pozos.", ""]
    pares = [f for f in filas if f[1] == "par"]
    if pares:
        L += ["## Cambios más frecuentes entre los tratados", "", "| De → a | Tratados |", "|---|---|"]
        L += [f"| {f[2].replace(' -> ', ' → ')} | {f[3]} |" for f in pares]
        L += ["", "Cada par es la primera y la última etiqueta de los meses −6 a +1; un par con la misma etiqueta a los dos "
              "lados es un cambio de ida y vuelta dentro de la ventana.", ""]
    L += ["**Lo que no dice:** la etiqueta es la que declara el operador mes a mes, y un cambio de equipo sin cambio de "
          "etiqueta no se ve. Sacar a los que cambian condiciona en algo que el golpe podría causar (un operador pone una "
          "bomba porque el hijo ahogó al padre): una caída de la cifra no separaría «la bomba trae el agua» de «el hijo trae "
          "el agua y después viene la bomba». Es un chequeo de robustez de D2 y no entra en la familia de pruebas "
          "múltiples.", ""]
    return "\n".join(L)


def main(path=DATA / "warehouse.duckdb") -> None:
    con = duckdb.connect(str(path))
    D, cel, W, _wells, _coh = preparar(con)
    M, etiquetas = matriz_etiquetas(D, con.execute(SQL_ETIQUETAS).fetchall())
    filas, fila_v = calcular(D, cel, W, M, etiquetas, _d2(con))
    _escribir(con, "mart_extraccion_golpe", COLS_X1, filas)
    _escribir(con, "mart_extraccion_golpe_veredicto", COLS_VEREDICTO, [fila_v])
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(pagina_extraccion_golpe(con), encoding="utf-8")
    print(f"escrito {PAGINA}")
    con.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(DATA / "warehouse.duckdb"))
    main(ap.parse_args().db)
