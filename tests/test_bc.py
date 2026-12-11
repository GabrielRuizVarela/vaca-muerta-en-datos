"""Columbia Britanica (BCER): ingesta y tablas base con fixtures chicos. Ninguna prueba usa la red ni depende de data/bc."""
from __future__ import annotations

import csv
import zipfile
from pathlib import Path

import duckdb
import pytest

from pipeline import bc as B
from pipeline import colorado as C
from pipeline.bc import build as bb
from pipeline.bc import ingest

PROD_COLS = ["Wa_num", "Compltn_event_seq", "Prod_period", "UWI", "Area_code", "Formtn_code", "Pool_seq", "Gas_prod_vol (e3m3)",
             "Oil_prod_vol (m3)", "Water_prod_vol (m3)", "Cond_prod_vol (m3)", "Prod_days ", "Gas_prod_cum (e3m3)",
             "Oil_prod_cum (m3)", "Water_prod_cum (m3)", "Cond_prod_cum (m3)", "Project_code"]
WELL_COLS = ["Well Surf Loc", "Well Name", "WA Num", "Surf Nad27 Lat", "Surf Nad27 Long", "Surf Nad83 Lat", "Surf Nad83 Long",
             "Oper Abbrev", "Well Area Name", "Directional Flag"]
FRAC_COLS = ["WA NUM", "DRILLNG EVENT", "COMPLTN EVENT", "UWI", "WELL NAME", "COMPLTN DATE", "FRAC START TIME", "FRAC STAGE NUM"]
SURV_COLS = ["UWI", "WA NUM", "Drilling Event", "Measured Depth (m)", "Inclination (deg)", "Azimuth (deg)", "TV Depth (m)",
             "North South (m)", "East West (m)"]


def escribir(path: Path, cols, filas, titulo: str | None) -> Path:
    with path.open("w", newline="", encoding="utf-8") as f:
        if titulo:
            f.write(f'"{titulo}"\n')
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(cols)
        w.writerows(filas)
    return path


def prod(wa, periodo, formacion="5000", gas=100, oil=0, cond=10, agua=5, dias=30, ce="00"):
    return [wa, ce, periodo, "UWI", "3600", formacion, "A", gas, oil, agua, cond, dias, "", "", "", "", "00"]


def pozo(wa, lat="56123456", lon="121304050"):
    return ["LOC", f"POZO {wa}", wa, "", "", lat, lon, "OPA", "AREA A", "Y"]


def relev(wa, ev, md, inc):
    return ["UWI", wa, ev, md, inc, "0", "", "", ""]


@pytest.fixture
def con(tmp_path):
    prod_csv = escribir(tmp_path / "zone_prd_2016_to_2024.csv", PROD_COLS, [
        *[prod("00010", p) for p in ("201801", "201802", "201803")],
        prod("00010", "201801", ce="01", gas=50, cond=5, dias=31),     # segunda terminacion del mismo mes: se suma
        prod("00010", "201801", formacion="6200", gas=999, cond=999),  # Belloy: fuera
        prod("00020", "201906", gas=80, cond=0, oil=0),                # solo gas: sin liquido
        prod("00030", "202001", gas=0, cond=0, oil=3),
        prod("00040", "201801", formacion="6200"),                     # pozo sin Montney/Doig
        prod("00050", "200612"),                                       # antes de 2007: fuera
    ], "ZONE_PRD_2016_TO_2024 FILE")
    pozos_csv = escribir(tmp_path / "wells.csv", WELL_COLS, [
        pozo("00010"), pozo("00020", lat="56123457"), pozo("00030", lat="56200000"), pozo("00040", lat=""),
    ], "WELLS FILE")
    frac_csv = escribir(tmp_path / "hydraulic_fracture.csv", FRAC_COLS, [
        ["00010", "00", "00", "U", "N", "14-DEC-17", "", "1"],
        ["00010", "00", "00", "U", "N", "02-JAN-18", "", "2"],     # el hijo usa la primera etapa: 2017-12, fuera de la ventana
        ["00030", "00", "00", "U", "N", "15-DEC-19", "", "1"],     # 2019-12, en ventana, primer liquido 2020-01
        ["00020", "00", "00", "U", "N", "01-AUG-19", "", "1"],     # en ventana pero sin liquido
    ], None)
    relev_csv = escribir(tmp_path / "dir_survey.csv", SURV_COLS, [
        relev("00010", "00", 0, 0), relev("00010", "00", 2000, 85), relev("00010", "00", 3000, 90),
        relev("00030", "00", 1000, 80), relev("00030", "00", 1400, 89),                              # 400 m: no horizontal
        relev("00030", "01", 1000, 80), relev("00030", "01", 1500, 91),                              # 500 m en el sidetrack
        relev("00020", "00", 0, 0), relev("00020", "00", 2500, 10),
    ], "DIR_SURVEY FILE")
    c = duckdb.connect()
    bb.build(c, [prod_csv], pozos_csv, frac_csv, relev_csv, {"produccion": {"url": "u", "bytes": 1, "sha256": "s"}})
    yield c
    c.close()


def test_constantes_identicas_a_colorado():
    for n in ("VENTANA_FRAC", "FECHA_DUDOSA_DIAS", "EDAD_MIN_MESES", "KM_CERCANO", "KM_CONTROL", "KM_MAX", "BASE_MIN_M3_D",
              "PAD_KM", "KM_POR_GRADO"):
        assert getattr(B, n) == getattr(C, n), n
    assert B.RAMA_MIN_M == pytest.approx(C.HORIZONTAL_LATERAL_MIN_FT * C.FT_A_M)


def test_titulo_detectado(tmp_path):
    assert bb.tiene_titulo(escribir(tmp_path / "a.csv", ["X", "Y"], [], "WELLS FILE"))
    assert not bb.tiene_titulo(escribir(tmp_path / "b.csv", ["X", "Y"], [], None))


def test_coordenadas_dms(con):
    lat, lon = con.execute("select lat, lon from stg_bc_pozos where pozo_id = 10").fetchone()
    assert lat == pytest.approx(56 + 12 / 60 + 34.56 / 3600)
    assert lon == pytest.approx(-(121 + 30 / 60 + 40.50 / 3600))
    assert con.execute("select lat from stg_bc_pozos where pozo_id = 40").fetchone()[0] is None


def test_produccion_montney_doig_suma_terminaciones_y_condensado(con):
    filas = dict(((p, str(m)), (o, g, d)) for p, m, o, g, d in con.execute(
        "select pozo_id, mes, petroleo_m3, gas_miles_m3, dias_efectivos from fct_produccion").fetchall())
    assert filas[(10, "2018-01-01")] == (15.0, 150.0, 31)
    assert (40, "2018-01-01") not in filas and not any(p == 50 for p, _ in filas)
    assert filas[(20, "2019-06-01")][0] == 0.0


def test_rama_horizontal_por_evento(con):
    d = dict(con.execute("select pozo_id, horizontal from dim_pozo where pozo_id in (10, 20, 30)").fetchall())
    assert d == {10: True, 20: False, 30: True}
    assert con.execute("select rama_horizontal_m from dim_pozo where pozo_id = 30").fetchone()[0] == 500


def test_fecha_de_fractura_y_hijos(con):
    h = {r[0]: r[1:] for r in con.execute("select pozo_id, fecha_frac, en_ventana, hijo from co_hijo").fetchall()}
    assert str(h[10][0]) == "2017-12-14" and not h[10][1] and not h[10][2]
    assert h[30][1] and h[30][2]
    assert h[20][1] and not h[20][2]   # sin liquido


def test_pads_a_50_m(con):
    pads = dict(con.execute("select pozo_id, pad_id from co_pozo_pad").fetchall())
    assert pads[10] == pads[20] and pads[30] != pads[10]
    v = dict(con.execute("select clave, valor from mart_co_conciliacion").fetchall())
    assert v["hijos"] == 1 and v["frac_etapas"] == 4 and v["prod_pozos"] == 3


def test_extraer_solo_miembros_de_la_lista(tmp_path):
    z = tmp_path / "f.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("hydraulic_fracture.csv", "a\n")
        zf.writestr("readme.txt", "r\n")
        zf.writestr("compile.log", "no\n")
    out = tmp_path / "raw"
    out.mkdir()
    assert ingest.extraer(z, ("hydraulic_fracture.csv", "readme.txt"), out) == {"hydraulic_fracture.csv": 2, "readme.txt": 2}
    assert not (out / "compile.log").exists()
    with pytest.raises(ValueError):
        ingest.extraer(z, ("falta.csv",), out)


def test_curl_reanudable_y_manifiesto_con_terminos(tmp_path):
    cmd = ingest.comando_curl("https://x/y.zip", tmp_path / "y.zip.part")
    assert cmd[cmd.index("-C") + 1] == "-"

    def bajar(url, destino):
        destino.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(destino, "w") as zf:
            zf.writestr("dir_survey.csv", "x\n")
    m = {}
    assert ingest.asegurar("relevamientos", m, raw=tmp_path, bajar=bajar) == "descargado"
    e = m["relevamientos"]
    assert e["redistribuible"] is False and e["terminos_url"] == "https://www.bc-er.ca/terms/" and len(e["sha256"]) == 64
    assert ingest.asegurar("relevamientos", m, raw=tmp_path, bajar=bajar) == "sin cambios"


def test_descargar_falla_sin_borrar_el_part(tmp_path):
    class R:
        returncode = 28
    with pytest.raises(RuntimeError):
        ingest.descargar("https://x/y.zip", tmp_path / "y.zip", correr=lambda cmd: R())


def test_bc_en_la_familia_y_las_cuencas():
    """Fase 2: BC entra en CUENCAS y en FAMILIA (regla b13c00e, enmienda 5cd04f7) y su hipotesis lee mart_replicacion_bc."""
    from pipeline.cuencas import CUENCAS
    from pipeline.familia import FAMILIA
    from pipeline.hallazgos import HIPOTESIS
    assert CUENCAS["bc"].tabla_veredicto == "mart_replicacion_bc"
    assert [i for i, _ in FAMILIA] == ["colorado", "wyoming", "bc"]
    h = {x.id: x for x in HIPOTESIS}["replicacion_bc"]
    assert h.almacen == "bc" and "mart_replicacion_bc" in h.sql


def test_corte_de_gas_reemplaza_el_liquido_en_el_filtro_de_padres():
    """El corte de gas (lectura del chief, D-pendiente): edad desde el primer gas, gas en la columna que lee el estimador, padres
    horizontales, un padre sin liquido entra; no toca el warehouse (tablas temporales)."""
    import duckdb

    from pipeline.bc import gas
    con = duckdb.connect(":memory:")
    con.execute("create table fct_produccion as select * from (values (1, date '2020-01-01', 0.0, 5.0, 31, 31), "
                "(2, date '2020-01-01', 3.0, 0.0, 31, 31)) t(pozo_id, mes, petroleo_m3, gas_miles_m3, dias_efectivos, dias_mes)")
    con.execute("create table dim_pozo as select * from (values (1, 'a', 'x', null, -120.0, 56.0, true), "
                "(2, 'a', 'x', null, -120.0, 56.1, true), (3, 'a', 'x', null, -120.0, 56.2, false)) "
                "t(pozo_id, operador, area, tipo_pozo, lon, lat, horizontal)")
    con.execute("create table co_pozo_pad as select * from (values (1, 'p1'), (2, 'p2'), (3, 'p3')) t(pozo_id, pad_id)")
    con.execute("create table co_hijo as select 9 as pozo_id, date '2021-01-01' as mes_frac, false as hijo")
    gas.preparar_gas(con)
    assert con.execute("select pozo_id from int_pozo_ubicacion order by 1").fetchall() == [(1,)]   # sin liquido entra; sin gas no
    assert float(con.execute("select petroleo_m3 from fct_produccion where pozo_id = 1").fetchone()[0]) == 5.0
    assert float(con.execute("select petroleo_m3 from memory.main.fct_produccion where pozo_id = 1").fetchone()[0]) == 0.0
