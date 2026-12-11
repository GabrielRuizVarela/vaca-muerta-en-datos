"""Potencia del corte de agua sin YPF: el efecto minimo detectable (MDE) de D6 "sin_operador YPF" (refinamiento 6 de Fable).

REGLA FIJADA ANTES DE CALCULAR (2026-11-30, owner T72, refinamiento 6 de Fable). Este commit trae la regla, las constantes y
las funciones puras. Antes de fijarla no se calculo el error estandar bootstrap de ningun corte de D6 ni ningun MDE. Si algo
resulta ambiguo al calcular, se corrige en un commit nuevo que lo diga, nunca despues de ver una cifra.
Regla informada en esto: se conocen D2 (ATT_W de la muestra completa, 13,8 puntos) y el corte de D6 sin YPF (7,1 puntos,
IC 95% percentil -0,6 a 18,1, 129 tratados). El ancho de ese IC ya da una idea del error estandar; por eso el umbral se
fija en una cifra que no se elige aca (el ATT_W de D2, que ya estaba publicado) y no en un numero redondo a eleccion.

Pregunta. "Sin YPF el corte de agua incluye el cero": ¿es un nulo (el efecto sin YPF es chico) o falta de potencia (con
129 tratados no se podria ver ni un efecto del tamano de D2)?

Muestra y estimador: los de D6 sin cambios. D, cel_pri y W como en pipeline.replicacion_operadores_agua._entradas (el orden
de construccion y la semilla de causal.main, los mismos sorteos de D2); las celdas sin YPF son
causal_profundo._celdas_sin_operador(D, cel_pri, "YPF"); el estimador es causal_profundo._estimador_agua(D, W) (dW de D2 en
el mes 0). Control: la estimacion puntual y el IC tienen que coincidir con la fila sin_operador / YPF de
mart_causal_profundo_d6 a 1e-6; si no, el modulo falla.

Metodo (analitico, desde el bootstrap): SE = desvio estandar (ddof = 1) de los REPS valores bootstrap del estimador sin YPF.
MDE_80 = (z_{1 - ALFA/2} + z_{POTENCIA}) * SE, con ALFA = 0,05 y POTENCIA = 0,80 (factor 2,8016). Es el efecto verdadero
que una prueba de dos colas al 5% detecta 80 veces de cada 100 bajo normalidad aproximada del estimador. Se publica tambien
la potencia para un efecto del tamano de D2: Phi(D2 / SE - z_{1 - ALFA/2}) (se ignora la cola opuesta, que es despreciable).

Que cuenta como falta de potencia (veredicto):
- "falta de potencia": MDE_80 > ATT_W de D2 (muestra completa). Sin YPF no se veria con confianza ni un efecto del tamano
  del que muestra la cuenca entera, asi que el IC que incluye el cero no dice que el efecto sin YPF sea chico.
- "nulo informativo": MDE_80 <= ATT_W de D2 y el IC 95% de D6 sin YPF incluye el cero. Un efecto del tamano de D2 se habria
  detectado con 80% de potencia o mas; el IC con cero dice que sin YPF el efecto es menor que el de la cuenca.
- "se detecta": el IC 95% de D6 sin YPF excluye el cero (la pregunta ya no aplica).
Si SE no es finito o positivo: "sin medida".

Que no prueba: el MDE supone un estimador aproximadamente normal; el bootstrap por bloques puede ser asimetrico, y el IC
percentil publicado no es simetrico. Es una lectura de potencia ex post sobre un solo corte, no una prueba nueva.
"""

from __future__ import annotations

import math
from pathlib import Path

import duckdb
import numpy as np

from pipeline.costo import _escribir
from pipeline.ingest import DATA

ALFA = 0.05
POTENCIA = 0.80
OPERADOR = "YPF"
TOLERANCIA_CONTROL = 1e-6
COMMIT_REGLA = "c62e359"  # el commit que fijo la regla
PAGINA = Path("wiki/hallazgos/potencia_operadores.md")
COLS = [("operador", "varchar"), ("n_tratados", "integer"), ("n_controles", "integer"), ("est", "double"),
        ("ic_bajo", "double"), ("ic_alto", "double"), ("se_boot", "double"), ("mde_80", "double"), ("att_d2", "double"),
        ("potencia_d2", "double"), ("veredicto", "varchar")]


def _z(p: float) -> float:
    """Cuantil de la normal estandar (biseccion sobre erf, sin scipy)."""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def factor_mde(alfa: float = ALFA, potencia: float = POTENCIA) -> float:
    return _z(1 - alfa / 2) + _z(potencia)


def mde(se: float, alfa: float = ALFA, potencia: float = POTENCIA) -> float:
    return factor_mde(alfa, potencia) * se


def potencia_para(efecto: float, se: float, alfa: float = ALFA) -> float:
    return _phi(abs(efecto) / se - _z(1 - alfa / 2))


def veredicto(se: float, mde_80: float, att_d2: float, ic_bajo: float, ic_alto: float) -> str:
    if not (math.isfinite(se) and se > 0):
        return "sin medida"
    if ic_bajo > 0 or ic_alto < 0:
        return "se detecta"
    return "falta de potencia" if mde_80 > att_d2 else "nulo informativo"


def calcular(con) -> tuple:
    """La fila de COLS para el corte sin OPERADOR, con el control contra mart_causal_profundo_d6."""
    from pipeline import causal_profundo
    from pipeline.replicacion_operadores_agua import _entradas
    D, cel_pri, _ff, _fd, W = _entradas(con)
    r = causal_profundo._estimador_agua(D, W)(causal_profundo._celdas_sin_operador(D, cel_pri, OPERADOR))
    fila = con.execute("select valor, ic_bajo, ic_alto from mart_causal_profundo_d6 "
                       "where corte = 'sin_operador' and grupo = ?", [OPERADOR]).fetchone()
    dif = max(abs(float(r["est"]) - fila[0]), abs(float(r["ic_bajo"]) - fila[1]), abs(float(r["ic_alto"]) - fila[2]))
    print(f"control D6 sin {OPERADOR}: diferencia maxima {dif:.3e}")
    if dif > TOLERANCIA_CONTROL:
        raise RuntimeError(f"el control contra mart_causal_profundo_d6 no coincide: {dif:.3e}")
    att_d2 = float(con.execute("select valor from mart_causal_profundo_d6 where corte = 'todos' and grupo = 'todos'").fetchone()[0])
    se = float(np.std(r["vals"], ddof=1))
    m = mde(se)
    return (OPERADOR, int(r["n_tratados"]), int(r["n_controles"]), float(r["est"]), float(r["ic_bajo"]),
            float(r["ic_alto"]), se, m, att_d2, potencia_para(att_d2, se),
            veredicto(se, m, att_d2, float(r["ic_bajo"]), float(r["ic_alto"])))


def _d(x: float, n: int = 1) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def pagina(f: tuple) -> str:
    op, n_t, n_c, est, bajo, alto, se, m, d2, pot, v = f
    lectura = {"falta de potencia": "falta de potencia: sin YPF no se vería con confianza ni un efecto del tamaño del de la cuenca",
               "nulo informativo": "nulo informativo: un efecto del tamaño del de la cuenca se habría visto",
               "se detecta": "se detecta: el IC ya excluye el cero",
               "sin medida": "sin medida"}[v]
    L = ["# Potencia del corte de agua sin YPF", "",
         "En D6 ([causal_profundo.md](causal_profundo.md)) el corte de agua de D2 sin los pozos de YPF incluye el cero. "
         "Esta página pregunta si eso es un nulo o falta de potencia: el efecto mínimo detectable (MDE) del mismo "
         "estimador, con la misma muestra y los mismos sorteos.", "",
         "## Cómo se lee", "",
         f"La regla se fijó en el commit `{COMMIT_REGLA}` (2026-11-30), antes de calcular el error estándar; el texto está en "
         "`pipeline/potencia_operadores.py`. El MDE al 80% de potencia con alfa 0,05 de dos colas es "
         f"{_d(factor_mde(), 2)} veces el desvío estándar de los sorteos bootstrap. Hay falta de potencia si el MDE supera "
         "el corte de agua de D2 en la muestra completa; si no lo supera y el IC incluye el cero, es un nulo informativo.", "",
         "## Resultado", "",
         f"**Sin {op}: {_d(est)} puntos (IC 95% {_d(bajo)} a {_d(alto)}, {n_t} tratados), MDE al 80% {_d(m)} puntos, "
         f"contra {_d(d2)} de D2. Veredicto: {lectura}.**", "",
         "| Corte | Tratados | Controles | Estimación (puntos) | IC 95% | Desvío bootstrap | MDE 80% | D2 | Potencia para D2 |",
         "| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |",
         f"| sin {op} | {n_t} | {n_c} | {_d(est)} | {_d(bajo)} a {_d(alto)} | {_d(se)} | {_d(m)} | {_d(d2)} | {_d(100 * pot, 0)}% |",
         "", "## Qué no prueba", "",
         "- El MDE supone un estimador cerca de normal; el bootstrap por bloques puede ser asimétrico, como su IC percentil.",
         "- Es una lectura de potencia sobre un solo corte, después de conocer su IC, no una prueba nueva.",
         "- El margen entre el MDE y D2 es chico: un efecto bastante menor que el de la cuenca no se habría visto.", ""]
    return "\n".join(L)


def main(path=DATA / "warehouse.duckdb") -> None:
    con = duckdb.connect(str(path))
    f = calcular(con)
    _escribir(con, "mart_potencia_operadores", COLS, [f])
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(pagina(f), encoding="utf-8")
    print(f"[potencia_operadores] sin {f[0]}: est={f[3]:+.2f} IC {f[4]:+.2f} a {f[5]:+.2f} se={f[6]:.2f} "
          f"mde80={f[7]:.2f} d2={f[8]:.2f} potencia_d2={f[9]:.2f} -> {f[10]}")


if __name__ == "__main__":
    main()
