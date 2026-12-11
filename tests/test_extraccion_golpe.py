"""X1 (cambio de extraccion alrededor del golpe) sin warehouse: la etiqueta mensual, la ventana, el filtro, el veredicto y la
pagina, con paneles a mano. Ningun numero de aca sale de datos reales."""
import datetime as dt

import duckdb
import numpy as np

from pipeline import extraccion_golpe as x
from pipeline.causal import MIN_CONTROLES_CELDA, MIN_TRATADOS, V_NO_FIRME, V_SIN_MUESTRA
from pipeline.causal_exposicion import COLS_VEREDICTO
from pipeline.costo import _escribir

ATT_D2 = 13.8


def test_la_regla_no_cambio():
    assert x.VENTANA == (-6, 1) and x.MESES_BASE == (-6, -4) and x.MESES_RESULTADO == (0, 1)
    assert x.FRACCION_DATO_MIN == 0.5 and x.MIN_CAMBIOS == 20
    assert x.REGLA_HEREDADA == {"MIN_CONTROLES_CELDA": 5, "MIN_TRATADOS": 300, "UMBRAL_AGUA_PP": 2.0, "FRACCION_CURA": 0.5}


def test_etiqueta_del_mes_es_la_mas_frecuente_y_el_empate_va_por_alfabeto():
    assert x.etiqueta_mes({"bombeo mecanico": 1, "surgencia natural": 3}) == "surgencia natural"
    assert x.etiqueta_mes({"surgencia natural": 2, "gas lift": 2}) == "gas lift"


def _D(n=3, T=24, t0=100):
    return {"pozo_id": np.arange(10, 10 + n), "n": n, "T": T, "t0": t0}


def test_matriz_acepta_fechas_e_indices_y_ignora_pozos_y_meses_ajenos():
    D = _D(t0=2020 * 12)
    filas = [(10, dt.date(2020, 1, 1), "surgencia natural", 1), (10, dt.date(2020, 1, 1), "bombeo mecanico", 2),
             (11, 2020 * 12 + 5, "gas lift", 1), (99, dt.date(2020, 1, 1), "otro", 1), (12, dt.date(2030, 1, 1), "otro", 1)]
    M, et = x.matriz_etiquetas(D, filas)
    assert et == ["bombeo mecanico", "gas lift", "surgencia natural"]
    assert M[0, 0] == 0 and M[1, 5] == 1 and (M[2] == -1).all()


def test_estado_dato_y_cambio():
    D = _D(n=4)
    M = np.full((4, 24), -1)
    g = 110
    c = g - D["t0"]
    M[0, c - 6:c + 2] = 0                       # siempre la misma: dato, no cambia
    M[1, c - 6:c + 2] = 0
    M[1, c - 1] = 1                             # cambia en g - 1 (dentro de la ventana)
    M[2, c - 6] = 0                             # base sin resultado: sin dato
    M[3, c - 5], M[3, c + 1], M[3, c + 2] = 0, 0, 1   # el cambio en g + 2 queda fuera
    dato, cambia = x.estado(M, D["t0"], np.arange(4), g)
    assert dato.tolist() == [True, True, False, True]
    assert cambia.tolist() == [False, True, False, False]
    assert x.par_cambio(M, D["t0"], 1, g, ["a", "b"]) == ("a", "a")   # primera y ultima de la ventana


def test_filtrar_saca_pozos_y_celdas_sin_controles_suficientes():
    T, t0, g = 24, 0, 10
    n = 1 + MIN_CONTROLES_CELDA + 1
    M = np.zeros((n, T), dtype=np.int64)
    M[n - 1, g] = 1                              # el ultimo control cambia
    ce = {"g": g, "tratados": np.array([0]), "controles": np.arange(1, n), "base_t": np.zeros(1), "base_c": np.zeros(n - 1)}
    out = x.filtrar([ce], M, t0, lambda d, c: d & ~c)
    assert len(out) == 1 and len(out[0]["controles"]) == MIN_CONTROLES_CELDA and len(out[0]["base_c"]) == MIN_CONTROLES_CELDA
    M[1, g] = 1                                  # otro control cambia: quedan menos del minimo
    assert x.filtrar([ce], M, t0, lambda d, c: d & ~c) == []


def test_veredicto_en_orden():
    v = lambda **k: x.veredicto_x1(**{"n_dato": 400, "n_d2": 447, "n_cambian": 50, "n_sin": 350, "bajo": 9.0,   # noqa: E731
                                     "alto": 18.0, "est": 13.0, "att_d2": ATT_D2, **k})
    assert v(n_dato=200) == x.V_SIN_DATO
    assert v(n_cambian=19) == x.V_RARO
    assert v(n_sin=MIN_TRATADOS - 1) == V_SIN_MUESTRA
    assert v(bajo=-1.0, alto=5.0, est=2.0) == x.V_EXPLICA
    assert v(bajo=1.0, alto=6.0, est=4.0) == x.V_EXPLICA            # IC alto < 0,5 x 13,8
    assert v() == x.V_NO_EXPLICA
    assert v(bajo=1.0, alto=12.0, est=6.5) == V_NO_FIRME             # IC bajo debajo del umbral
    assert v(bajo=3.0, alto=12.0, est=6.0) == V_NO_FIRME             # estimacion debajo de la mitad de D2


def test_pagina_lee_los_marts():
    con = duckdb.connect()
    filas = [("X1", "tasa", "cambia", 300, 900, 1.5, -0.5, 3.0), ("X1", "att", "sin_cambio", 320, 880, 13.1, 9.0, 17.0),
             ("X1", "att", "con_dato", 340, 950, 13.5, 9.5, 17.5), ("X1", "d2", "ATT_W", 447, None, 13.76, 10.0, 17.5),
             ("X1", "par", "surgencia natural -> bombeo mecanico", 12, None, 12.0, None, None)]
    filas += [("X1", "cuenta", k, n, None, float(n), None, None)
              for k, n in zip(x.CUENTAS, (447, 1500, 340, 950, 22, 60))]
    _escribir(con, "mart_extraccion_golpe", x.COLS_X1, filas)
    _escribir(con, "mart_extraccion_golpe_veredicto", COLS_VEREDICTO, [("X1", x.V_NO_EXPLICA, 13.1, 9.0, 17.0, 320, "m")])
    p = x.pagina_extraccion_golpe(con)
    assert "**Veredicto: no lo explica.**" in p
    assert "+13,1 puntos porcentuales (IC 95 %: +9,0 a +17,0), 320 tratados" in p
    assert "340 de 447 tratados de las celdas de D2 (76 %)" in p
    assert "Los tratados se cuentan antes de los filtros del diseño" in p
    assert "| surgencia natural → bombeo mecanico | 12 |" in p
    assert f"regla fijada en {x.SHA_REGLA} antes de calcular" in p
