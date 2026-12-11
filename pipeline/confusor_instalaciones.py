"""Instalaciones compartidas (X2): explica la suba del corte de agua de D2 que padre e hijo compartan instalaciones de superficie?

Se corre despues de pipeline.causal (lee mart_causal_veredicto):  uv run python -m pipeline.confusor_instalaciones

REGLA FIJADA ANTES DE CALCULAR (2026-11-30, chequeo de robustez de D2 pedido por el owner en T72 y por el consejo de Fable
sobre confusores: un padre y un hijo del mismo operador pueden compartir bateria, separador, linea de conduccion o planta
de tratamiento de agua; si el agua del hijo, su flowback o un cambio de la instalacion se asigna al padre en la medicion
compartida, el corte de agua del padre sube sin que el hijo lo toque bajo tierra). Este commit trae solo la regla, las
constantes y el veredicto; no se conto ningun par por operador ni se estimo ningun efecto. Si algo resulta ambiguo al
construirlo, se corrige en un commit nuevo que lo diga (un parrafo "ACLARACION"), nunca despues de ver una cifra.

1. Lo que se conocia al fijarla. D2: ATT_W +13,8 puntos con 447 tratados (mart_causal_veredicto). Que D2 "sin cada operador
   grande" sigue sobre cero (causal_profundo). Nada de cuantos padres tienen hijos de otro operador.

2. Hipotesis. Dos operadores distintos no comparten instalaciones de superficie. Si la suba de D2 viene de la medicion o
   el manejo compartido en superficie, los padres cuyo hijo es de otro operador no tienen que mostrarla.

3. Operador. El de int_pozo_ubicacion (D["operador"] de pipeline.causal.cargar), comparado en mayusculas y sin espacios al
   borde. "Sin dato" o vacio es desconocido.

4. Clase de cada tratado de una celda de D2 con mes de golpe g. Sus hijos son todos los pozos de SQL_GOLPES (pipeline.causal)
   con golpe en g a menos de KM_TRATADO (1 km) del padre: los mismos que lo hacen tratado. Clase:
   * OTRO si el operador del padre se conoce y el de todos sus hijos se conoce y es distinto del suyo;
   * MISMO si el operador del padre se conoce y todos sus hijos son de ese operador;
   * MEZCLA si tiene hijos de los dos tipos; DESCONOCIDO si el padre o algun hijo no tiene operador.
   Los controles no tienen hijo en la ventana: se quedan todos los de la celda, como en los subgrupos de causal_profundo
   (celdas_por_mascara).

5. Cortes (todos con las celdas de D2 de causal_exposicion.preparar, los sorteos W de D3 y dW con k = 0, como D2):
   (a) ATT_W OTRO: D2 con solo los tratados OTRO. Es la cifra del veredicto.
   (b) ATT_W MISMO: D2 con solo los tratados MISMO (el complemento). Sin veredicto.
   Las celdas que quedan sin tratados o con menos de MIN_CONTROLES_CELDA controles salen, como en D2.

6. Veredicto (`veredicto_x2(n_otro, bajo, alto, att_d2, d2_bajo)`, en este orden):
   * V_SIN_MUESTRA si n_otro (tratados de (a) con dW en celdas con controles) < MIN_OTRO = 50 (el minimo de un subgrupo
     por operador, MIN_TRATADOS_OPERADOR);
   * V_NO_EXPLICA = "no lo explica" si el IC bajo de (a) > UMBRAL_AGUA_PP (2 puntos: excluye cero) y su IC alto >= el IC
     bajo de D2 (los intervalos se tocan);
   * V_EXPLICA = "lo explica" si el IC alto de (a) < FRACCION_CURA (0,5) x att_d2;
   * V_EN_PARTE = "lo explica en parte" si el IC bajo de (a) > UMBRAL_AGUA_PP pero su IC alto queda bajo el IC bajo de D2;
   * V_NO_FIRME en otro caso.
   att_d2 y su IC se leen de mart_causal_veredicto en la corrida, nunca escritos a mano.

7. Lo que se publica en cualquier caso. La pagina wiki/hallazgos/confusor_instalaciones.md, generada por el modulo, con el
   veredicto, (a), (b), el ATT_W de D2 con que se compara y las cuentas de tratados por clase. Una frase en el paper, en la
   robustez de D2, cita el veredicto. Marts: `mart_confusor_instalaciones` (parte, corte, n, est, ic) y
   `mart_confusor_instalaciones_veredicto` (columnas de causal_exposicion.COLS_VEREDICTO).

8. Pruebas multiples. X2 es un chequeo de robustez de D2, no una hipotesis nueva: no entra en
   pipeline.inferencia.FAMILIA_CONFIRMATORIA y no cambia el k de Holm.

9. Lo que no dice. El operador es el titular declarado hoy, no el de la fecha del golpe; dos operadores pueden compartir una
   planta de tratamiento por contrato, y eso no se ve. Los pares de otro operador estan casi siempre en el borde entre dos
   areas: si (a) difiere de D2, puede ser por la ubicacion y no por la instalacion.
"""
from __future__ import annotations

from pipeline.causal import MIN_TRATADOS_OPERADOR, UMBRAL_AGUA_PP, V_NO_FIRME, V_SIN_MUESTRA
from pipeline.causal_profundo import FRACCION_CURA

# ---- regla fijada (no cambiar despues de ver cifras)
MIN_OTRO = MIN_TRATADOS_OPERADOR
DISENO_X2 = "X2"
OTRO, MISMO, MEZCLA, DESCONOCIDO = "otro", "mismo", "mezcla", "desconocido"

V_EXPLICA = "lo explica"
V_NO_EXPLICA = "no lo explica"
V_EN_PARTE = "lo explica en parte"


def veredicto_x2(n_otro: int, bajo: float, alto: float, att_d2: float, d2_bajo: float) -> str:
    """Veredicto de X2 en el orden de la regla (punto 6)."""
    if n_otro < MIN_OTRO:
        return V_SIN_MUESTRA
    if bajo > UMBRAL_AGUA_PP and alto >= d2_bajo:
        return V_NO_EXPLICA
    if alto < FRACCION_CURA * att_d2:
        return V_EXPLICA
    if bajo > UMBRAL_AGUA_PP:
        return V_EN_PARTE
    return V_NO_FIRME


# ---- construccion (no es parte de la regla)
import argparse  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402

from pipeline.causal import KM_TRATADO, SQL_GOLPES, _valores_agua  # noqa: E402
from pipeline.causal_exposicion import COLS_VEREDICTO, preparar  # noqa: E402
from pipeline.causal_profundo import celdas_por_mascara, estimar_valores  # noqa: E402
from pipeline.costo import _escribir  # noqa: E402
from pipeline.ingest import DATA  # noqa: E402

SHA_REGLA = "4fe4d1e"
COLS_X2 = [("diseno", "varchar"), ("parte", "varchar"), ("corte", "varchar"), ("n_tratados", "integer"),
           ("n_controles", "integer"), ("est", "double"), ("ic_bajo", "double"), ("ic_alto", "double")]
PAGINA = Path("wiki/hallazgos/confusor_instalaciones.md")
CLASES = (OTRO, MISMO, MEZCLA, DESCONOCIDO)


def _norm(op) -> str | None:
    s = str(op).strip().upper() if op is not None else ""
    return None if s in ("", "SIN DATO") else s


def hijos_por_golpe(filas, km_max: float = KM_TRATADO) -> dict[tuple[int, int], set[int]]:
    """(pozo_id del padre, indice de mes) -> pozo_id de los hijos a menos de km_max. `filas`: (hijo, pozo, mes, km)."""
    out: dict[tuple[int, int], set[int]] = {}
    for hijo, pozo, mes, km in filas:
        if km < km_max:
            out.setdefault((int(pozo), int(mes)), set()).add(int(hijo))
    return out


def clase(op_padre, ops_hijos: list) -> str:
    """Clase del punto 4."""
    p = _norm(op_padre)
    hs = [_norm(o) for o in ops_hijos]
    if p is None or not hs or any(h is None for h in hs):
        return DESCONOCIDO
    if all(h != p for h in hs):
        return OTRO
    if all(h == p for h in hs):
        return MISMO
    return MEZCLA


def clases_celdas(D: dict, cel: list[dict], hijos: dict, op_de: dict) -> list[np.ndarray]:
    """Clase de cada tratado de cada celda (punto 4)."""
    out = []
    for ce in cel:
        cl = []
        for i in ce["tratados"]:
            pid = int(D["pozo_id"][i])
            hs = sorted(hijos.get((pid, int(ce["g"])), set()))
            cl.append(clase(D["operador"][i], [op_de.get(h) for h in hs]))
        out.append(np.array(cl, dtype=object))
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


def _subgrupo(D: dict, cel: list[dict], cls: list[np.ndarray], W: np.ndarray, c: str) -> dict:
    por_id = {id(ce): k for ce, k in zip(cel, cls)}
    return _att(D, celdas_por_mascara(cel, lambda ce: por_id[id(ce)] == c), W)


def _d2(con) -> tuple[float, float, float, int]:
    """El ATT_W de D2 con su IC y n, de mart_causal_veredicto en la corrida (nunca escrito a mano)."""
    r = con.execute("select valor, ic_bajo, ic_alto, n_tratados from mart_causal_veredicto where diseno = 'D2'").fetchone()
    if r is None:
        raise ValueError("falta la fila D2 de mart_causal_veredicto")
    return float(r[0]), float(r[1]), float(r[2]), int(r[3])


def _fila(parte: str, corte: str, r: dict) -> tuple:
    return (DISENO_X2, parte, corte, int(r["n_tratados"]), int(r["n_controles"]), float(r["est"]), float(r["ic_bajo"]),
            float(r["ic_alto"]))


def calcular(D: dict, cel: list[dict], W: np.ndarray, hijos: dict, op_de: dict,
             d2: tuple[float, float, float, int]) -> tuple[list[tuple], tuple]:
    """X2 sobre las celdas de D2. Devuelve (filas de mart_confusor_instalaciones, fila de veredicto)."""
    att_d2, d2_bajo, d2_alto, n_d2 = d2
    cls = clases_celdas(D, cel, hijos, op_de)
    cuenta = Counter(str(x) for k in cls for x in k)
    otro = _subgrupo(D, cel, cls, W, OTRO)
    mismo = _subgrupo(D, cel, cls, W, MISMO)
    v = veredicto_x2(int(otro["n_tratados"]), float(otro["ic_bajo"]), float(otro["ic_alto"]), att_d2, d2_bajo)
    filas = [_fila("att", OTRO, otro), _fila("att", MISMO, mismo),
             (DISENO_X2, "d2", "ATT_W", n_d2, None, att_d2, d2_bajo, d2_alto)]
    for c in CLASES:
        filas.append((DISENO_X2, "cuenta", c, int(cuenta[c]), None, float(cuenta[c]), None, None))
    motivo = (f"ATT_W otro operador {otro['est']:+.2f} (IC {otro['ic_bajo']:+.2f} a {otro['ic_alto']:+.2f}), tratados "
              f"{otro['n_tratados']}; mismo operador {mismo['est']:+.2f} (IC {mismo['ic_bajo']:+.2f} a "
              f"{mismo['ic_alto']:+.2f}), tratados {mismo['n_tratados']}; D2 {att_d2:+.2f} (IC {d2_bajo:+.2f} a "
              f"{d2_alto:+.2f}) con {n_d2}; clases " + ", ".join(f"{c} {cuenta[c]}" for c in CLASES))
    print(f"X2: veredicto {v}; {motivo}")
    return filas, (DISENO_X2, v, float(otro["est"]), float(otro["ic_bajo"]), float(otro["ic_alto"]),
                   int(otro["n_tratados"]), motivo)


# ---- pagina

def _pp(x) -> str:
    return "—" if x is None or x != x else f"{x:+.1f}".replace(".", ",")


def pagina_confusor_instalaciones(con) -> str:
    """wiki/hallazgos/confusor_instalaciones.md a partir de los marts."""
    v = con.execute("select veredicto from mart_confusor_instalaciones_veredicto where diseno = ?",
                    [DISENO_X2]).fetchone()[0]
    filas = con.execute("select * from mart_confusor_instalaciones").fetchall()
    d = {(f[1], f[2]): f for f in filas}
    c = {f[2]: int(f[3]) for f in filas if f[1] == "cuenta"}
    d2, otro, mismo = d[("d2", "ATT_W")], d[("att", OTRO)], d[("att", MISMO)]
    L = ["# Instalaciones compartidas (X2)", "",
         "Un padre y un hijo del mismo operador pueden compartir batería, separador, línea o planta de agua. Si el agua "
         "del hijo se mide o se asigna en una instalación común, el corte de agua del padre puede subir sin que el hijo lo "
         "toque bajo tierra. Dos operadores distintos no comparten esas instalaciones, así que X2 vuelve a estimar D2 solo "
         "con los padres cuyos hijos a menos de 1 km son todos de otro operador, y aparte con los que son todos del mismo. "
         f"La regla se fijó en {SHA_REGLA} antes de contar ningún par (\"regla fijada en {SHA_REGLA} antes de "
         "calcular\").", "",
         f"**Veredicto: {v}.**", "",
         f"- D2 con hijos de otro operador: {_pp(otro[5])} puntos porcentuales (IC 95 %: {_pp(otro[6])} a "
         f"{_pp(otro[7])}), {otro[3]} tratados.",
         f"- D2 con hijos del mismo operador: {_pp(mismo[5])} (IC 95 %: {_pp(mismo[6])} a {_pp(mismo[7])}), "
         f"{mismo[3]} tratados.",
         f"- D2 completo, con el que se compara: {_pp(d2[5])} (IC 95 %: {_pp(d2[6])} a {_pp(d2[7])}), {d2[3]} tratados.",
         f"- Tratados de las celdas de D2 por clase, antes de los filtros del diseño: otro operador {c.get(OTRO, 0)}, "
         f"mismo operador {c.get(MISMO, 0)}, hijos de los dos {c.get(MEZCLA, 0)}, sin operador {c.get(DESCONOCIDO, 0)}. "
         "Los controles de cada celda son los mismos en los dos cortes.", ""]
    L += ["**Lo que no dice:** el operador es el titular que figura hoy, no el de la fecha del golpe, y dos operadores "
          "pueden compartir una planta por contrato sin que se vea. Los pares de operadores distintos están en el borde "
          "entre dos áreas, así que una diferencia con D2 puede venir de la ubicación y no de la instalación. Es un "
          "chequeo de robustez de D2 y no entra en la familia de pruebas múltiples.", ""]
    return "\n".join(L)


def main(path=DATA / "warehouse.duckdb") -> None:
    con = duckdb.connect(str(path))
    D, cel, W, _wells, _coh = preparar(con)
    hijos = hijos_por_golpe(con.execute(SQL_GOLPES).fetchall())
    op_de = {int(p): o for p, o in con.execute("select pozo_id, operador from int_pozo_ubicacion").fetchall()}
    filas, fila_v = calcular(D, cel, W, hijos, op_de, _d2(con))
    _escribir(con, "mart_confusor_instalaciones", COLS_X2, filas)
    _escribir(con, "mart_confusor_instalaciones_veredicto", COLS_VEREDICTO, [fila_v])
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(pagina_confusor_instalaciones(con), encoding="utf-8")
    print(f"escrito {PAGINA}")
    con.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(DATA / "warehouse.duckdb"))
    main(ap.parse_args().db)
