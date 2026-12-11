"""Pruebas del balance de agua de D2 (pipeline.balance_agua): veredicto, agua de mas y estimador con datos chicos armados."""

import numpy as np
import pytest

from pipeline import balance_agua as ba


@pytest.mark.parametrize("args, esperado", [
    ((199, 0.9, 10.0, 0.1, 0.2), ba.V_SIN_MUESTRA),
    ((300, 0.6, 10.0, 0.1, 0.2), ba.V_SIN_DATO),
    ((300, float("nan"), 10.0, 0.1, 0.2), ba.V_SIN_DATO),
    ((300, 0.9, 0.0, 0.1, 0.2), ba.V_SIN_AGUA),
    ((300, 0.9, -5.0, -0.1, 0.2), ba.V_SIN_AGUA),
    ((300, 0.9, 10.0, 1.2, 2.0), ba.V_EXCEDE),
    ((300, 0.9, 10.0, 0.01, 1.0), ba.V_CABE),
    ((300, 0.9, 10.0, 0.5, 1.5), ba.V_NO_FIRME),
])
def test_veredicto_en_orden(args, esperado):
    assert ba.veredicto_balance(*args) == esperado


def test_agua_de_mas_suma_volumen_sobre_la_base():
    # 2 pozos, 6 meses; g en la columna 2, ventana de 3 meses
    A = np.array([[1, 1, 3, 4, 5, 9], [1, 1, 2, np.nan, 2, 2]], dtype=float)
    dias = np.full((2, 6), 30.0)
    base = np.full((2, 6), 1.0)
    x = ba.agua_de_mas(A, base, dias, np.array([0, 1]), g=2, t0=0, k=3)
    assert x[0] == pytest.approx((2 + 3 + 4) * 30)
    assert np.isnan(x[1])   # un mes sin dato saca al pozo de la ventana
    assert np.isnan(ba.agua_de_mas(A, base, dias, np.array([0]), g=4, t0=0, k=3)[0])   # la ventana se sale del panel


def test_estimar_fraccion_con_datos_armados():
    D = {"n": 20}
    cel = [{"g": 0, "tratados": np.array([0, 1]), "controles": np.arange(2, 8)},
           {"g": 1, "tratados": np.array([8, 9]), "controles": np.arange(10, 16)}]
    vt = [np.array([300.0, 500.0]), np.array([1000.0, np.nan])]
    vc = [np.full(6, 100.0), np.full(6, 0.0)]
    ft = [np.array([1000.0, 1000.0]), np.array([4000.0, 5000.0])]
    W = np.ones((10, 20))
    r = ba.estimar(D, cel, W, vt, vc, ft)
    # celda 1: 400 - 100 = 300 con 2 tratados; celda 2: 1000 - 0 con 1 tratado
    assert r["att"] == pytest.approx((300 * 2 + 1000) / 3)
    assert r["F"] == pytest.approx(6000 / 3)
    assert r["f"] == pytest.approx(r["att"] / r["F"])
    assert r["f_ic"][0] == pytest.approx(r["f"]) and r["f_ic"][1] == pytest.approx(r["f"])
    assert r["n_t"] == 3 and r["n_celdas"] == 2
    assert r["mediana_f"] == pytest.approx(0.25)   # (0,2; 0,4; 0,25)
    v = ba.fila_veredicto(r, 0.9)
    assert v[0] == ba.V_SIN_MUESTRA


def test_celda_sin_controles_suficientes_queda_afuera():
    D = {"n": 10}
    cel = [{"g": 0, "tratados": np.array([0]), "controles": np.array([1, 2])}]
    r = ba.estimar(D, cel, np.ones((3, 10)), [np.array([5.0])], [np.array([1.0, 1.0])], [np.array([10.0])])
    assert r["n_t"] == 0 and np.isnan(r["att"])


def test_fluido_del_sorteo_usa_los_mismos_tratados_que_att():
    """Un sorteo que deja sin peso a los controles de una celda saca esa celda del ATT_X; F tiene que sacarla tambien."""
    D = {"n": 20}
    cel = [{"g": 0, "tratados": np.array([0, 1]), "controles": np.arange(2, 8)},
           {"g": 1, "tratados": np.array([8, 9]), "controles": np.arange(10, 16)}]
    vt = [np.array([300.0, 500.0]), np.array([1000.0, 2000.0])]
    vc = [np.full(6, 100.0), np.full(6, 0.0)]
    ft = [np.array([1000.0, 1000.0]), np.array([9000.0, 9000.0])]
    w = np.ones(20)
    w[10:16] = 0.0   # en este sorteo la celda 2 se queda sin controles
    r = ba.estimar(D, cel, w[None, :], vt, vc, ft)
    # solo la celda 1: ATT_X = 300, F = 1000
    assert r["f_ic"][0] == pytest.approx(0.3)
    assert r["f_ic"][1] == pytest.approx(0.3)
