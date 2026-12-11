"""Balance de agua de D2: si el agua de mas que produce el padre despues del golpe cabe en el fluido de fractura del hijo.

Se corre despues de pipeline.causal_exposicion:  uv run python -m pipeline.balance_agua

REGLA FIJADA ANTES DE CORRER (2026-11-30). Este archivo, en su primer commit, trae solo este encabezado, las constantes y la
funcion de veredicto. Antes de fijarla no se calculo ninguna cifra de este diseno: ni volumen de agua de mas de tratados o
controles, ni agua de fractura de los hijos de D2, ni ninguna fraccion. Si algo resulta ambiguo al calcular, se corrige en un
commit nuevo que lo diga, nunca despues de ver una cifra.

Que se conocia al fijarla: D2 (pipeline.causal, regla 8f52ff1): el corte de agua del padre sube 13,8 puntos porcentuales
(IC 9,5 a 19,9, 447 tratados) en el mayor de los meses 0 y 1 despues de que un hijo a menos de 1 km se fractura; el veredicto
de D3 (pipeline.causal_profundo) sobre el agua por dia; y los terciles de agua de fractura del hijo de D4. No se conocia
ninguna cifra en metros cubicos del agua de mas ni su relacion con el agua inyectada.

Pregunta (balance de masa). Si el agua de mas del padre es fluido de fractura del hijo que llega por las fracturas, su volumen
en los primeros meses tiene que caber en lo que el hijo inyecto. Si el padre produce mas agua de la que el hijo inyecto, al
menos una parte es agua de la formacion (o de otro origen) y "fluido del hijo" no alcanza para explicarla. Esta prueba no
puede probar que el agua sea del hijo (no hay trazadores ni quimica en el dato publico): solo puede descartarlo por volumen.

Muestra (la de D2, sin cambiar nada):
  * Las celdas de D2 de pipeline.causal (cohortes, celdas con H = H_CORTO, controles aun no tratados del mismo mes y grupo de
    edad) y los mismos sorteos W, armados con pipeline.causal_exposicion.preparar. Antes de calcular se comprueba que el D2
    recalculado coincide con mart_causal_profundo_d6 (corte 'todos'), como hace causal_exposicion.
  * El hijo de un tratado es hijo_min del padre en el mes g (el golpe mas cercano de ese mes). Su agua de fractura es
    dim_fractura_pozo.agua_m3 del hijo, con dato si es mayor que cero.

Agua de mas de un pozo (padre o control) en metros cubicos, ventana de K meses (e = 0 .. K - 1, relativos a g):
  * A(m) = agua_m3 / dias_mes del mes m (pipeline.causal_profundo.cargar_volumenes) y su base, la media de A en los meses
    -6 a -4 (pipeline.causal_profundo.preparar_bases, base de A).
  * X_K = suma sobre e de (A(g + e) - base de A) x dias_mes(g + e). Entra solo si los K meses tienen A y dias_mes y la base
    de A existe. Un pozo sin fila en un mes de la ventana queda afuera de esa ventana (no se imputa cero).
  * Ventana principal K = K_PRINCIPAL = 3 (meses 0, 1 y 2: el mes del golpe y los dos siguientes, donde D2 mide la suba).
    Se publican tambien K = 6 y K = 12, sin veredicto.

Estimador:
  * ATT_X = el ATT de pipeline.causal (`_att`: diferencia de medias tratado menos control por celda, pesada por tratados)
    sobre X_K, en m3 por padre. Entran los tratados con X_K y con agua de fractura del hijo; los controles con X_K.
  * F = media del agua de fractura del hijo sobre esos mismos tratados (pesada como ATT_X, por tratado).
  * Fraccion recuperada f = ATT_X / F (el agua de mas del padre como parte del agua que inyecto el hijo).
  * IC 95%: percentiles 2,5 y 97,5 de f (y de ATT_X) recalculados con cada sorteo W (bloques de 5 km de pipeline.causal,
    SEMILLA_CAUSAL, REPS repeticiones). Un sorteo con F nulo se descarta.

Veredicto (`veredicto_balance`), solo con K = K_PRINCIPAL, en este orden:
  * "sin muestra": menos de MIN_TRATADOS_BALANCE tratados con X_K y agua de fractura del hijo.
  * "sin dato": menos de COBERTURA_MIN_BALANCE de los tratados de D2 con X_K tienen el agua de fractura de su hijo.
  * "sin agua de mas": el IC bajo de ATT_X es cero o menor. El corte de agua sube pero el volumen de agua no sube de forma
    medible: no hay agua que balancear (lo que sube el corte es el petroleo que cae).
  * "excede el fluido del hijo": el IC bajo de f es mayor que FRACCION_MAXIMA = 1. El padre produce de mas mas agua que la
    que el hijo inyecto: el fluido del hijo no alcanza a explicarla.
  * "cabe en el fluido del hijo": el IC alto de f es FRACCION_MAXIMA o menor. El volumen es compatible con fluido del hijo
    (compatible, no probado: puede ser agua de la formacion en la misma cantidad).
  * "no firme": cualquier otro caso (el IC de f cruza FRACCION_MAXIMA).
  Se informa ademas, sin cambiar el veredicto, si el IC alto de f queda debajo de FRACCION_CHICA = 0,05 (el padre recibe menos
  del 5 % del fluido del hijo en la ventana): un volumen chico frente al inyectado.

Se publica todo lo calculado (nada cambia el veredicto): ATT_X, F y f con sus IC para K = 3, 6 y 12; los conteos de tratados,
controles y celdas; la cobertura del agua de fractura; la media del agua de mas de tratados y de controles sin restar; y la
mediana por tratado de (X_K del tratado menos la media de X_K de los controles de su celda) sobre el agua de fractura de su
hijo, sin IC, como lectura que no depende de los padres de mucha agua.

Mart: mart_balance_agua (una fila por ventana K) y mart_balance_agua_veredicto. Pagina: wiki/hallazgos/balance_agua.md, escrita
por este modulo.
"""

from __future__ import annotations

K_PRINCIPAL = 3                       # meses 0, 1 y 2 relativos al golpe
VENTANAS = (3, 6, 12)                 # la principal y las dos publicadas sin veredicto
MIN_TRATADOS_BALANCE = 200
COBERTURA_MIN_BALANCE = 0.7
FRACCION_MAXIMA = 1.0
FRACCION_CHICA = 0.05

V_SIN_MUESTRA = "sin muestra"
V_SIN_DATO = "sin dato"
V_SIN_AGUA = "sin agua de mas"
V_EXCEDE = "excede el fluido del hijo"
V_CABE = "cabe en el fluido del hijo"
V_NO_FIRME = "no firme"


def veredicto_balance(n_tratados: int, cobertura: float, att_bajo: float, f_bajo: float, f_alto: float) -> str:
    """Veredicto del balance con la ventana principal, en el orden de la regla."""
    if n_tratados < MIN_TRATADOS_BALANCE:
        return V_SIN_MUESTRA
    if not cobertura >= COBERTURA_MIN_BALANCE:
        return V_SIN_DATO
    if not att_bajo > 0:
        return V_SIN_AGUA
    if f_bajo > FRACCION_MAXIMA:
        return V_EXCEDE
    if f_alto <= FRACCION_MAXIMA:
        return V_CABE
    return V_NO_FIRME


# ---- calculo (commit posterior a la regla; ninguna constante de arriba cambia)

import argparse  # noqa: E402
from pathlib import Path  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402

from pipeline.causal import MIN_CONTROLES_CELDA, _att, _mes, _preparar, _valores_agua  # noqa: E402
from pipeline.ingest import DATA  # noqa: E402

PAGINA = Path("wiki/hallazgos/balance_agua.md")
SHA_REGLA = "1fa3b55"
COLS = [("k_meses", "integer"), ("n_tratados", "integer"), ("n_controles", "integer"), ("n_celdas", "integer"),
        ("cobertura", "double"), ("att_m3", "double"), ("att_bajo", "double"), ("att_alto", "double"),
        ("fluido_m3", "double"), ("fraccion", "double"), ("fraccion_bajo", "double"), ("fraccion_alto", "double"),
        ("media_tratados_m3", "double"), ("media_controles_m3", "double"), ("mediana_fraccion", "double")]
COLS_VEREDICTO = [("veredicto", "varchar"), ("fraccion", "double"), ("fraccion_bajo", "double"),
                  ("fraccion_alto", "double"), ("n_tratados", "integer"), ("chica", "boolean")]


def panel_dias(con, D: dict) -> np.ndarray:
    """dias_mes por pozo y mes (nan sin fila o sin dias)."""
    dias = np.full((D["n"], D["T"]), np.nan)
    pos = {int(p): i for i, p in enumerate(D["pozo_id"])}
    for pid, mes, dm in con.execute("select pozo_id, mes, dias_mes from fct_produccion").fetchall():
        i = pos.get(int(pid))
        j = _mes(mes) - D["t0"]
        if i is None or j < 0 or j >= D["T"] or dm is None or float(dm) <= 0:
            continue
        dias[i, j] = float(dm)
    return dias


def agua_de_mas(A: np.ndarray, base_A: np.ndarray, dias: np.ndarray, pozos: np.ndarray, g: int, t0: int,
                k: int) -> np.ndarray:
    """X_K de cada pozo en m3: suma de (A - base de A) x dias_mes en los meses g .. g + k - 1; nan si falta un mes o la base."""
    pozos = np.asarray(pozos, dtype=np.int64)
    out = np.full(len(pozos), np.nan)
    T = A.shape[1]
    col = g - t0
    if not len(pozos) or col < 0 or col + k > T:
        return out
    cols = np.arange(col, col + k)
    a = A[np.ix_(pozos, cols)]
    d = dias[np.ix_(pozos, cols)]
    b = base_A[pozos, col]
    ok = ~np.isnan(a).any(axis=1) & ~np.isnan(d).any(axis=1) & ~np.isnan(b)
    x = np.nansum((a - b[:, None]) * d, axis=1)
    return np.where(ok, x, np.nan)


def fluido_hijos(con) -> dict[int, float]:
    """agua_m3 de fractura por pozo, solo los mayores que cero."""
    return {int(p): float(a) for p, a in con.execute(
        "select pozo_id, agua_m3 from dim_fractura_pozo where agua_m3 > 0").fetchall()}


def valores(D: dict, cel: list[dict], A, base_A, dias, fluido: dict, k: int):
    """X_K de tratados (con dW de D2 y fluido del hijo) y de controles, el fluido del hijo de cada tratado y la cobertura."""
    dw_t, _ = _valores_agua(D, cel, 0)
    vt, vc, ft = [], [], []
    n_con_x, n_con_fluido = 0, 0
    for ce, dw in zip(cel, dw_t):
        g = ce["g"]
        xt = agua_de_mas(A, base_A, dias, ce["tratados"], g, D["t0"], k)
        xt = np.where(np.isnan(dw), np.nan, xt)
        hijos = D["hijo_min"][ce["tratados"], g - D["t0"]] if len(ce["tratados"]) else np.zeros(0, dtype=np.int64)
        f = np.array([fluido.get(int(h), np.nan) for h in hijos], dtype=float)
        xc = agua_de_mas(A, base_A, dias, ce["controles"], g, D["t0"], k)
        xf = np.where(np.isnan(f), np.nan, xt)
        if int((~np.isnan(xc)).sum()) >= MIN_CONTROLES_CELDA:
            # solo celdas con controles suficientes (el filtro de causal._preparar); la falta de fluido no saca la celda
            # del denominador, para no subir la cobertura
            n_con_x += int((~np.isnan(xt)).sum())
            n_con_fluido += int((~np.isnan(xf)).sum())
        vt.append(xf)
        ft.append(f)
        vc.append(xc)
    cobertura = n_con_fluido / n_con_x if n_con_x else float("nan")
    return vt, vc, ft, cobertura


def _media_fluido(prep: dict, f_plano: np.ndarray, pesos: np.ndarray | None) -> float:
    """F: media del fluido del hijo sobre los tratados que entran al ATT_X de este sorteo, con los mismos pesos por pozo.

    `_att` deja afuera las celdas sin peso de tratados o de controles (den_t = 0 o den_c = 0); F deja afuera las mismas."""
    if prep["n_celdas"] == 0:
        return float("nan")
    w = np.ones(int(max(prep["t_uni"].max(initial=-1), prep["c_uni"].max(initial=-1))) + 1) if pesos is None else pesos
    wt = w[prep["t_uni"]]
    nc = prep["n_celdas"]
    den_t = np.bincount(prep["t_cel"], weights=wt, minlength=nc)
    den_c = np.bincount(prep["c_cel"], weights=w[prep["c_uni"]], minlength=nc)
    ok = ((den_t > 0) & (den_c > 0))[prep["t_cel"]]
    tot = wt[ok].sum()
    return float((wt[ok] * f_plano[ok]).sum() / tot) if tot > 0 else float("nan")


def _ic(v) -> tuple[float, float]:
    v = np.asarray(v, dtype=float)
    v = v[~np.isnan(v)]
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) else (float("nan"), float("nan"))


def estimar(D: dict, cel: list[dict], W: np.ndarray, vt, vc, ft) -> dict:
    """ATT_X, F y f con sus IC por los sorteos W (las mismas celdas y los mismos filtros que `causal._preparar`)."""
    prep = _preparar(cel, vt, vc)
    partes = [f[~np.isnan(x)] for f, x, xc in zip(ft, vt, vc)
              if int((~np.isnan(x)).sum()) >= 1 and int((~np.isnan(xc)).sum()) >= MIN_CONTROLES_CELDA]
    f_plano = np.concatenate(partes) if partes else np.zeros(0)
    assert len(f_plano) == len(prep["t_val"])
    att = _att(prep, None, D["n"])
    F = _media_fluido(prep, f_plano, None)
    atts, fr = [], []
    for i in range(len(W)):
        a = _att(prep, W[i], D["n"])
        Fi = _media_fluido(prep, f_plano, W[i])
        atts.append(a)
        fr.append(a / Fi if Fi > 0 else np.nan)
    med = []
    for c in range(prep["n_celdas"]):
        mc = prep["c_val"][prep["c_cel"] == c].mean()
        sel = prep["t_cel"] == c
        med.extend(((prep["t_val"][sel] - mc) / f_plano[sel]).tolist())
    return {"att": att, "att_ic": _ic(atts), "F": F, "f": att / F if F > 0 else float("nan"), "f_ic": _ic(fr),
            "n_t": int(len(prep["t_val"])), "n_c": int(len(prep["c_val"])), "n_celdas": int(prep["n_celdas"]),
            "media_t": float(prep["t_val"].mean()) if len(prep["t_val"]) else float("nan"),
            "media_c": float(prep["c_val"].mean()) if len(prep["c_val"]) else float("nan"),
            "mediana_f": float(np.median(med)) if med else float("nan")}


def fila_ventana(k: int, r: dict, cobertura: float) -> tuple:
    return (k, r["n_t"], r["n_c"], r["n_celdas"], cobertura, r["att"], *r["att_ic"], r["F"], r["f"], *r["f_ic"],
            r["media_t"], r["media_c"], r["mediana_f"])


def fila_veredicto(r: dict, cobertura: float) -> tuple:
    v = veredicto_balance(r["n_t"], cobertura, r["att_ic"][0], r["f_ic"][0], r["f_ic"][1])
    return (v, r["f"], *r["f_ic"], r["n_t"], bool(r["f_ic"][1] < FRACCION_CHICA))


def calcular(con) -> tuple[list[tuple], tuple]:
    from pipeline.causal_exposicion import TOLERANCIA_CONTROL, TOLERANCIA_CONTROL_IC, _estimar, preparar
    from pipeline.causal_profundo import cargar_volumenes, preparar_bases
    D, cel, W, _wells, _coh = preparar(con)
    rr = _estimar(D, cel, W)
    d6 = con.execute("select valor, ic_bajo, ic_alto from mart_causal_profundo_d6 where corte = 'todos'").fetchone()
    print(f"control D2: {rr['est']:.4f} ({rr['ic_bajo']:.4f} a {rr['ic_alto']:.4f}), {rr['n_tratados']} tratados")
    if (abs(float(rr["est"]) - float(d6[0])) > TOLERANCIA_CONTROL
            or abs(float(rr["ic_bajo"]) - float(d6[1])) > TOLERANCIA_CONTROL_IC
            or abs(float(rr["ic_alto"]) - float(d6[2])) > TOLERANCIA_CONTROL_IC):
        raise RuntimeError("el D2 recalculado no coincide con mart_causal_profundo_d6: los sorteos o las celdas cambiaron")
    vol = cargar_volumenes(con, D)
    D.update(vol)
    base_A = preparar_bases(D)["A"]
    dias = panel_dias(con, D)
    fluido = fluido_hijos(con)
    filas, fila_v = [], None
    for k in VENTANAS:
        vt, vc, ft, cob = valores(D, cel, vol["A"], base_A, dias, fluido, k)
        r = estimar(D, cel, W, vt, vc, ft)
        filas.append(fila_ventana(k, r, cob))
        print(f"K={k}: {filas[-1]}")
        if k == K_PRINCIPAL:
            fila_v = fila_veredicto(r, cob)
    return filas, fila_v


def _n(x: float, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def _pct(x: float) -> str:
    return _n(100 * x, 1)


def pagina_balance_agua(con) -> str:
    filas = con.execute("select * from mart_balance_agua order by k_meses").fetchall()
    v = con.execute("select * from mart_balance_agua_veredicto").fetchone()
    p = next(f for f in filas if f[0] == K_PRINCIPAL)
    L = ["# Balance de agua de D2: ¿el agua de más del padre cabe en el fluido de fractura del hijo?", "",
         f"Regla fijada antes de calcular en el commit `{SHA_REGLA}` (`pipeline/balance_agua.py`, encabezado). "
         "Página escrita por `pipeline.balance_agua`; las cifras salen de `mart_balance_agua`.", "",
         "## Pregunta", "",
         "D2 dice que el corte de agua del padre sube cuando un hijo a menos de 1 km se fractura. Si esa agua es fluido "
         "de fractura del hijo que llega por las fracturas, su volumen en los primeros meses tiene que caber en lo que el "
         "hijo inyectó. Esta prueba compara el agua de más del padre (contra su propia base y contra los controles de D2) "
         "con el agua de fractura del hijo (`dim_fractura_pozo.agua_m3`). Solo puede descartar el origen por volumen: "
         "no hay trazadores ni química en el dato público.", "",
         "## Resultado", "",
         f"Veredicto con la ventana de {K_PRINCIPAL} meses (el mes del golpe y los dos siguientes): **{v[0]}**.", "",
         f"- Agua de más por padre (ATT): {_n(p[5])} m³ (IC 95% {_n(p[6])} a {_n(p[7])}), con {_n(p[1])} padres "
         f"tratados, {_n(p[2])} controles y {_n(p[3])} celdas.",
         f"- Agua de fractura media del hijo de esos padres: {_n(p[8])} m³.",
         f"- Fracción recuperada en el padre: {_pct(p[9])} % (IC 95% {_pct(p[10])} a {_pct(p[11])} %).",
         f"- Cobertura del agua de fractura del hijo entre los tratados de D2 con volumen: {_pct(p[4])} %.",
         ("- El extremo alto del IC queda debajo del 5 %: el padre recibe una parte chica del fluido del hijo."
          if v[5] else "- El extremo alto del IC no queda debajo del 5 %."), "",
         "## Todas las ventanas", "",
         "| Meses | Tratados | Controles | Agua de más (m³) | IC 95% | Fluido del hijo (m³) | Fracción (%) | IC 95% | "
         "Mediana por padre (%) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for f in filas:
        L.append(f"| {f[0]} | {_n(f[1])} | {_n(f[2])} | {_n(f[5])} | {_n(f[6])} a {_n(f[7])} | {_n(f[8])} | "
                 f"{_pct(f[9])} | {_pct(f[10])} a {_pct(f[11])} | {_pct(f[14])} |")
    L += ["", "Solo la ventana de 3 meses da veredicto; las de 6 y 12 se publican sin veredicto. La mediana por padre "
          "(su agua de más menos la media de los controles de su celda, sobre el fluido de su hijo) no tiene IC y no "
          "depende de los padres de mucha agua.", "",
          "## Cómo leerlo", "",
          "- \"Cabe en el fluido del hijo\" es compatible, no probado: el mismo volumen podría ser agua de la formación.",
          "- Un hijo puede golpear a varios padres; cada padre se compara con el fluido entero de su hijo, así que la "
          "fracción es por padre, no la parte del fluido del hijo que vuelve sumando todos sus padres.",
          "- El agua de más se mide por día calendario, con la base de los meses -6 a -4 de D3, y un mes sin fila deja "
          "al pozo afuera de la ventana.", ""]
    return "\n".join(L)


def main(path=DATA / "warehouse.duckdb") -> None:
    from pipeline.costo import _escribir
    con = duckdb.connect(str(path))
    filas, fila_v = calcular(con)
    _escribir(con, "mart_balance_agua", COLS, filas)
    _escribir(con, "mart_balance_agua_veredicto", COLS_VEREDICTO, [fila_v])
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(pagina_balance_agua(con), encoding="utf-8")
    print(f"escrito {PAGINA}")
    con.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(DATA / "warehouse.duckdb"))
    main(ap.parse_args().db)
