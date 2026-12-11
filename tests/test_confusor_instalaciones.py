"""X2 (instalaciones compartidas: hijo de otro operador) sin warehouse: la clase de cada padre, el veredicto y la pagina,
con datos a mano. Ningun numero de aca sale de datos reales."""
import duckdb
import numpy as np

from pipeline import confusor_instalaciones as x
from pipeline.causal import V_NO_FIRME, V_SIN_MUESTRA
from pipeline.causal_exposicion import COLS_VEREDICTO
from pipeline.costo import _escribir

ATT_D2, D2_BAJO = 13.8, 9.0


def test_la_regla_no_cambio():
    assert x.MIN_OTRO == 50 and x.UMBRAL_AGUA_PP == 2.0 and x.FRACCION_CURA == 0.5
    assert x.SHA_REGLA == "4fe4d1e"


def test_clase_del_padre():
    assert x.clase("YPF S.A.", ["Vista"]) == x.OTRO
    assert x.clase(" ypf s.a. ", ["YPF S.A.", "YPF S.A. "]) == x.MISMO
    assert x.clase("YPF S.A.", ["YPF S.A.", "Vista"]) == x.MEZCLA
    assert x.clase("Sin dato", ["Vista"]) == x.DESCONOCIDO
    assert x.clase("YPF S.A.", [None]) == x.DESCONOCIDO
    assert x.clase("YPF S.A.", []) == x.DESCONOCIDO


def test_hijos_solo_a_menos_de_un_km():
    h = x.hijos_por_golpe([(1, 10, 500, 0.4), (2, 10, 500, 0.99), (3, 10, 500, 1.0), (4, 10, 501, 0.2)])
    assert h == {(10, 500): {1, 2}, (10, 501): {4}}


def test_clases_por_celda_usan_el_mes_de_la_celda():
    D = {"pozo_id": np.array([10, 11, 12]), "operador": np.array(["A", "A", "B"], dtype=object)}
    hijos = {(10, 500): {90}, (11, 500): {91}, (10, 501): {91}}
    op_de = {90: "B", 91: "A"}
    cel = [{"g": 500, "tratados": np.array([0, 1, 2]), "controles": np.array([])}]
    assert x.clases_celdas(D, cel, hijos, op_de)[0].tolist() == [x.OTRO, x.MISMO, x.DESCONOCIDO]


def test_veredicto_en_orden():
    v = lambda **k: x.veredicto_x2(**{"n_otro": 80, "bajo": 5.0, "alto": 20.0, "att_d2": ATT_D2,  # noqa: E731
                                     "d2_bajo": D2_BAJO, **k})
    assert v(n_otro=49) == V_SIN_MUESTRA
    assert v() == x.V_NO_EXPLICA
    assert v(bajo=-1.0, alto=6.0) == x.V_EXPLICA
    assert v(bajo=2.5, alto=8.0) == x.V_EN_PARTE
    assert v(bajo=1.0, alto=20.0) == V_NO_FIRME


def test_pagina_dice_veredicto_y_cifras():
    con = duckdb.connect()
    filas = [("X2", "att", x.OTRO, 80, 900, 12.0, 4.0, 20.0), ("X2", "att", x.MISMO, 350, 900, 14.0, 9.0, 19.0),
             ("X2", "d2", "ATT_W", 447, None, 13.8, 9.0, 19.0)]
    filas += [("X2", "cuenta", c, n, None, float(n), None, None) for c, n in zip(x.CLASES, (100, 500, 30, 28))]
    _escribir(con, "mart_confusor_instalaciones", x.COLS_X2, filas)
    _escribir(con, "mart_confusor_instalaciones_veredicto", COLS_VEREDICTO, [("X2", x.V_NO_EXPLICA, 12.0, 4.0, 20.0, 80, "m")])
    p = x.pagina_confusor_instalaciones(con)
    assert "**Veredicto: no lo explica.**" in p and "+12,0" in p and "otro operador 100" in p
    assert "regla fijada en 4fe4d1e antes de calcular" in p
