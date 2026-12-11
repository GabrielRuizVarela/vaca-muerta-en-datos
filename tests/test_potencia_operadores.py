"""Pruebas de pipeline.potencia_operadores sin warehouse: el factor del MDE, la potencia, el veredicto y la pagina."""
import math

from pipeline import potencia_operadores as po


def test_factor_mde_80_alfa_05():
    assert abs(po.factor_mde() - (1.959964 + 0.841621)) < 1e-4


def test_potencia_en_el_mde_es_80():
    assert abs(po.potencia_para(po.mde(3.0), 3.0) - 0.80) < 1e-6


def test_veredicto():
    assert po.veredicto(5.0, 14.0, 13.8, -0.6, 18.1) == "falta de potencia"
    assert po.veredicto(4.8, 13.5, 13.8, -0.6, 18.1) == "nulo informativo"
    assert po.veredicto(2.0, 5.6, 13.8, 0.5, 9.0) == "se detecta"
    assert po.veredicto(float("nan"), math.nan, 13.8, -1, 1) == "sin medida"
    assert po.veredicto(0.0, 0.0, 13.8, -1, 1) == "sin medida"


def test_pagina():
    f = ("YPF", 129, 449, 7.08, -0.60, 18.11, 4.82, 13.49, 13.76, 0.82, "nulo informativo")
    t = po.pagina(f)
    assert "**Sin YPF: 7,1 puntos (IC 95% -0,6 a 18,1, 129 tratados), MDE al 80% 13,5 puntos, contra 13,8 de D2." in t
    assert "| 82% |" in t and po.COMMIT_REGLA in t
