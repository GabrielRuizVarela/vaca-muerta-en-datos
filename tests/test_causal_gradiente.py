"""Pruebas sinteticas de pipeline.causal_gradiente (sin warehouse)."""
from __future__ import annotations

import numpy as np

from pipeline import causal
from pipeline import causal_gradiente as cg

NAN = float("nan")


def test_apaga():
    assert cg.veredicto_apaga(True, 5.0, -1.0, 2.0) == cg.V_SE_APAGA
    assert cg.veredicto_apaga(True, 5.0, 0.5, 2.0) == cg.V_BAJA_NO_CERO
    assert cg.veredicto_apaga(True, -0.5, -1.0, 2.0) == cg.V_NO_SE_APAGA
    assert cg.veredicto_apaga(True, NAN, -1.0, 2.0) == cg.V_NO_SE_APAGA
    assert cg.veredicto_apaga(False, 5.0, -1.0, 2.0) == cg.V_SIN_MUESTRA


def test_cero_limpio():
    quietas = [(5.0, True, 0.5, -1.0, 2.0), (10.0, True, 1.0, -0.5, 3.0), (20.0, False, NAN, NAN, NAN)]
    assert cg.veredicto_cero(quietas, (True, 0.5, -1.0, 2.0)) == (cg.V_CERO_LIMPIO, [])
    movida = [(5.0, True, 3.0, 1.0, 5.0)] + quietas[1:]
    assert cg.veredicto_cero(movida, (True, 0.5, -1.0, 2.0)) == (cg.V_NO_CERO_LIMPIO, [5.0])
    # movimiento chico con IC que excluye cero no cuenta
    chica = [(5.0, True, 1.0, 0.2, 1.8)] + quietas[1:]
    assert cg.veredicto_cero(chica, (True, 0.5, -1.0, 2.0)) == (cg.V_CERO_LIMPIO, [])
    assert cg.veredicto_cero(quietas, (True, 3.0, 1.0, 5.0))[0] == cg.V_NO_CERO_LIMPIO
    assert cg.veredicto_cero(quietas, (True, -3.0, -5.0, -1.0))[0] == cg.V_NO_FIRME
    nada = [(x, False, NAN, NAN, NAN) for x in (5.0, 10.0, 20.0)]
    assert cg.veredicto_cero(nada, (False, NAN, NAN, NAN))[0] == cg.V_NO_SE_PUEDE


def _datos(km20: np.ndarray) -> dict:
    n, T = km20.shape
    tasa = np.full((n, T), 10.0)
    w = np.full((n, T), 0.3)
    D = causal._armar(np.arange(n), ["X"] * n, np.zeros(n), np.linspace(0, 1, n), np.zeros(n, dtype=np.int64),
                      np.arange(n), 0, T - 1, tasa, w, np.ones((n, T)), tasa, np.ones((n, T), dtype=bool),
                      np.where(km20 < 5, km20, np.nan), np.full((n, T), np.nan), np.full((n, T), -1), {})
    filas = [(i, j, km20[i, j]) for i in range(n) for j in range(T) if not np.isnan(km20[i, j])]
    return cg.agregar_km(D, filas)


def test_cohorte_banda():
    T = 60
    km = np.full((4, T), np.nan)
    km[0, 30] = 0.5          # banda 0 a 1
    km[1, 30] = 3.0          # banda 2 a 5
    km[2, 30] = 3.0          # banda 2 a 5, pero con un golpe a 1 km dentro del horizonte: sale
    km[2, 33] = 1.0
    km[3, 25] = 8.0          # golpe a 8 km antes: no saca de la banda 2 a 5; en 5 a 10 sale por el golpe a 3 km despues
    km[3, 30] = 3.0
    D = _datos(km)
    t, g = cg.cohorte_banda(D, (0.0, 1.0))
    assert t.tolist() == [0] and g.tolist() == [30]
    t, g = cg.cohorte_banda(D, (2.0, 5.0))
    assert sorted(t.tolist()) == [1, 3]
    t, g = cg.cohorte_banda(D, (5.0, 10.0))
    assert t.tolist() == []


def test_controles_limpios():
    T = 60
    km = np.full((3, T), np.nan)
    km[0, 50] = 0.5          # aun no tratado, limpio
    km[1, 50] = 0.5
    km[1, 32] = 4.0          # golpe a 4 km en la ventana: control limpio a 2 km si, a 5 km no
    km[2, 31] = 1.5          # golpe a 1,5 km: no es control ni a 2 km
    km[2, 50] = 0.5
    D = _datos(km)
    assert cg.controles_limpios(D, 30, 2.0).tolist() == [0, 1]
    assert cg.controles_limpios(D, 30, 5.0).tolist() == [0]
