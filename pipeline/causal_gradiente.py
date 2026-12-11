"""Gradiente de distancia del corte de agua de D2: la suba se apaga con la distancia y el control es un cero limpio?

Se corre despues de pipeline.causal:  uv run python -m pipeline.causal_gradiente

REGLA FIJADA ANTES DE CALCULAR (2026-11-30). Este archivo es el commit de la regla: bandas, estimando, controles, prueba de
"se apaga" y prueba de "cero limpio", con sus umbrales. Antes de fijarla se contaron tratados, controles, celdas y bloques por banda
(permitido: no lee ningun corte de agua); no se calculo ningun dW, ninguna media del agua ni ningun ATT con estas bandas. Si algo
resulta ambiguo al calcular, se corrige en un commit nuevo que lo diga, nunca despues de ver una cifra.
Regla informada en esto: al fijarla se conocian D2 (13,8 pp en el mayor de los meses 0 y 1, IC 9,5 a 19,9, 447 padres), la
descomposicion por distancia del indice de petroleo (pipeline.descomposicion) y el anillo de control de la brecha del mes 1
(pipeline.anillo, wiki/hallazgos/anillo.md): el anillo ya mira controles a 5 a 10 km, pero para el indice de petroleo del estudio
de eventos y con la mediana; aca se mira el corte de agua de D2, con su estimador escalonado, y la distancia del tratado, no solo
la del control. La limitacion que se prueba es la de la seccion 6 del paper, "Control que no es un cero limpio".

Por que (en el espiritu de Butts 2021, "Difference-in-differences estimation with spatial spillovers"): si la fractura de un hijo
mete agua en un padre a menos de 1 km, deberia meter menos a 1 a 2 km y casi nada a 5 a 10 km. Si no baja, D2 mide una zona y no
una comunicacion. Y si los padres a 2 a 5 km tambien reciben agua, los controles de D2 (limpios solo a 2 km) no son un cero y D2
queda corto.

Todo es D2 (pipeline.causal) salvo lo que se nombra: mismo universo, mismo W (agua / (agua + petroleo)), misma base de W
(media en g - 6 a g - 4 con al menos MIN_MESES_W_BASE meses), mismo dW = max(W(g), W(g + 1)) - base, mismas condiciones de
tratado (edad de EDAD_MIN meses o mas en g, base de petroleo valida), mismas celdas (g, grupo de edad, H = H_CORTO), mismo
minimo de MIN_CONTROLES_CELDA controles con dato por celda, mismo ATT_W (promedio de celdas pesado por tratados con dato, en pp)
y mismo bootstrap de bloques de TAM_BLOQUE_KM km (REPS repeticiones). Las distancias son de superficie, con la formula de
SQL_GOLPES de pipeline.causal, ahora hasta KM_MAX km (golpe: hijo distinto fracturado en el mes, despues del primer mes de
petroleo del pozo). km(i, m) es la distancia del golpe mas cercano al pozo i en el mes m.

Banda [a, c) km (BANDAS), como el placebo de distancia falsa de D2 pero por bandas (Butts 2021: exposicion por anillos contra un
control comun):
  * Cohorte g_b: el primer mes cuyo golpe mas cercano cae en [a, c) (para [0, 1) es el primer golpe a menos de 1 km de D2; un pozo
    que no cumple las condiciones en esa fecha sale, no se corre a una fecha posterior).
  * Tratado de la banda: condiciones de D2 en g_b, ningun golpe a menos de KM_LIMPIO km en [g_b - VENTANA_PREVIA, g_b - 1] (la
    ventana limpia de D2) y, si a > 0, ningun golpe a menos de a km en [g_b, g_b + H_CORTO] (que un golpe mas cercano no
    contamine la banda). La banda [0, 1) es exactamente la cohorte de D2.
  * Control de la celda (g, grupo): el de D2, sin cambios (aun no tratado a 1 km, sin golpe a menos de KM_LIMPIO km en
    [g - VENTANA_PREVIA, g + H_CORTO]). Todas las bandas se miden contra el mismo control.
  * Estimando: ATT_W(b), en pp.
  * Conteos vistos antes de fijar esta forma (tratados en celdas con control, sin leer el agua): 468, 491, 297, 177 y 61 en las
    cinco bandas. Una primera forma (primer golpe a menos de c km, ventanas y controles limpios a c km) dejaba 4 tratados en
    [5, 10) y 0 en [10, 20), y se descarto por eso antes de calcular nada.

Variantes del control de D2 (la prueba directa del cero limpio): los tratados de D2 (banda [0, 1)) contra controles con la
condicion de D2 pero limpios a LIMPIOS_CONTROL km (2, que es D2, 5, 10 y 20) en [g - VENTANA_PREVIA, g + H_CORTO]. Estimando:
ATT_W(C_x) y la diferencia ATT_W(C_x) - ATT_W(C_2), con IC por los mismos sorteos.

Muestra: una banda con menos de MIN_TRATADOS_BANDA tratados, o una variante con menos de MIN_TRATADOS_VARIANTE, con dW con dW en celdas con control queda "sin muestra" y no
entra en las pruebas (se publica su conteo). Conteos de las variantes vistos al fijar: C_2 468, C_5 90, C_10 19, C_20 9; el minimo de las
variantes (50) se fijo despues de ver esos conteos y antes de leer el agua: con 100 la prueba 2 quedaba sin variantes. Se publican todas las cifras, favorables o no.

Prueba 1, "se apaga" (banda lejana BANDA_LEJANA = [5, 10)):
  * dif = ATT_W([0, 1)) - ATT_W([5, 10)), con IC por los mismos sorteos.
  * "se apaga con la distancia": IC bajo de dif mayor que 0 y el IC de ATT_W([5, 10)) incluye cero.
  * "baja pero no llega a cero": IC bajo de dif mayor que 0 y el IC de ATT_W([5, 10)) excluye cero.
  * "no se apaga": el IC de dif incluye cero o es negativo.
  * "sin muestra": la banda lejana no tiene muestra.
  Informado, no decide: si las estimaciones puntuales de las bandas con muestra bajan en orden (monotonas), y la banda [10, 20).

Prueba 2, "cero limpio":
  * Variantes con muestra entre C_5, C_10 y C_20. Cada una se mueve si el IC de ATT_W(C_x) - ATT_W(C_2) excluye cero y su valor
    absoluto es UMBRAL_MOVIMIENTO_PP o mas (el UMBRAL_ROTURA_AGUA de D2).
  * "el control de D2 es un cero limpio": ninguna variante con muestra se mueve, y el IC de ATT_W([2, 5)) incluye cero.
  * "el control de D2 no es un cero limpio": alguna variante se mueve, o el IC de ATT_W([2, 5)) excluye cero con signo positivo.
    El texto nombra cuales y en cuanto, y la banda [2, 5) dice cuanto agua recibe un padre a esa distancia.
  * "no se puede decir": ninguna de C_5, C_10, C_20 tiene muestra y la banda [2, 5) tampoco.
  * Cualquier otro caso (ninguna se mueve y [2, 5) excluye cero con signo negativo) es "no firme".

Control de consistencia: ATT_W([0, 1)) y ATT_W(C_2) deben dar el ATT_W de D2 (mart_causal_veredicto) con diferencia de hasta
TOLERANCIA_D2_PP; si no, se imprime y la pagina lo dice como "no reproduce D2", y el resto se publica igual. El IC puede diferir
del de D2 porque los sorteos de bloques son otros (otra semilla, otro conjunto de pozos).

Lo que no prueba:
  * Las bandas lejanas comparan zonas distintas (geologia, operador, epoca); una suba distinta puede ser un gradiente entre zonas.
  * Un padre a 5 a 10 km de su primer golpe a menos de 10 km suele estar en la periferia del campo: la muestra no es la de D2.
  * Mide la proporcion de agua, no su volumen, como D2.
  * Los IC son por bloques de 5 km, sin ajuste por comparaciones multiples (cinco bandas, cuatro variantes, dos pruebas); queda
    fuera de la familia de Holm de los disenos causales.
"""
from __future__ import annotations

from pipeline.causal import KM_LIMPIO, SEMILLA_CAUSAL, UMBRAL_ROTURA_AGUA

# ---- regla fijada (no cambiar despues de ver cifras) ----
KM_MAX = 20.0
BANDAS = ((0.0, 1.0), (1.0, 2.0), (2.0, 5.0), (5.0, 10.0), (10.0, 20.0))
BANDA_REFERENCIA = (0.0, 1.0)
BANDA_CERCANA_CONTROL = (2.0, 5.0)
BANDA_LEJANA = (5.0, 10.0)
LIMPIOS_CONTROL = (2.0, 5.0, 10.0, 20.0)   # el primero es el de D2
MIN_TRATADOS_BANDA = 100
MIN_TRATADOS_VARIANTE = 50
UMBRAL_MOVIMIENTO_PP = UMBRAL_ROTURA_AGUA  # 2 pp
TOLERANCIA_D2_PP = 0.05
SEMILLA_GRADIENTE = SEMILLA_CAUSAL + 900

V_SE_APAGA = "se apaga con la distancia"
V_BAJA_NO_CERO = "baja pero no llega a cero"
V_NO_SE_APAGA = "no se apaga"
V_SIN_MUESTRA = "sin muestra"
V_CERO_LIMPIO = "el control de D2 es un cero limpio"
V_NO_CERO_LIMPIO = "el control de D2 no es un cero limpio"
V_NO_SE_PUEDE = "no se puede decir"
V_NO_FIRME = "no firme"


def nombre_banda(b) -> str:
    return f"{b[0]:g} a {b[1]:g} km"


def _excluye_cero(bajo: float, alto: float) -> bool:
    # un IC no computable (nan) cuenta como que no excluye cero
    return bool(bajo == bajo and alto == alto and (bajo > 0 or alto < 0))


def veredicto_apaga(con_muestra_lejana: bool, dif_bajo: float, lejana_bajo: float, lejana_alto: float) -> str:
    """Prueba 1. Funcion pura."""
    if not con_muestra_lejana:
        return V_SIN_MUESTRA
    if not (dif_bajo == dif_bajo and dif_bajo > 0):
        return V_NO_SE_APAGA
    return V_BAJA_NO_CERO if _excluye_cero(lejana_bajo, lejana_alto) else V_SE_APAGA


def se_mueve(dif: float, bajo: float, alto: float) -> bool:
    return _excluye_cero(bajo, alto) and abs(dif) >= UMBRAL_MOVIMIENTO_PP


def veredicto_cero(variantes: list[tuple[float, bool, float, float, float]],
                   banda25: tuple[bool, float, float, float]) -> tuple[str, list[float]]:
    """Prueba 2. `variantes`: (km limpio, con muestra, dif, bajo, alto) de C_5, C_10, C_20; `banda25`: (con muestra, att,
    bajo, alto) de [2, 5). Devuelve el veredicto y los km de las variantes que se mueven. Funcion pura."""
    con = [v for v in variantes if v[1]]
    movidas = [v[0] for v in con if se_mueve(v[2], v[3], v[4])]
    m25, _, b25, a25 = banda25
    if not con and not m25:
        return V_NO_SE_PUEDE, []
    positiva25 = m25 and _excluye_cero(b25, a25) and b25 > 0
    if movidas or positiva25:
        return V_NO_CERO_LIMPIO, movidas
    if m25 and _excluye_cero(b25, a25):
        return V_NO_FIRME, []
    return V_CERO_LIMPIO, []


# ================================================================== calculo
# Lo que sigue aplica el docstring. No cambia ninguna constante ni ninguna funcion de veredicto.

import duckdb  # noqa: E402
import numpy as np  # noqa: E402

from pipeline import causal  # noqa: E402
from pipeline.ingest import DATA  # noqa: E402

SQL_GOLPES_LEJOS = f"""
select w.pozo_id as pozo, (year(h.mes_frac) * 12 + month(h.mes_frac) - 1) as mes,
       min(111.32 * sqrt(power((w.lon - c.lon) * cos(radians(c.lat)), 2) + power(w.lat - c.lat, 2))) as km
from int_frac_hijo h
join int_pozo_ubicacion c on c.pozo_id = h.hijo
join int_pozo_ubicacion w
  on abs(c.lat - w.lat) < 0.2 and abs(c.lon - w.lon) < 0.26
where c.pozo_id <> w.pozo_id
  and h.mes_frac > w.primer_mes_petroleo
  and 111.32 * sqrt(power((w.lon - c.lon) * cos(radians(c.lat)), 2) + power(w.lat - c.lat, 2)) < {KM_MAX}
group by 1, 2
"""


def agregar_km(D: dict, filas) -> dict:
    """Agrega a D la matriz `km20` (golpe mas cercano por pozo y mes, hasta KM_MAX km) desde filas (pozo, mes, km)."""
    pos = {int(p): i for i, p in enumerate(D["pozo_id"])}
    km = np.full((D["n"], D["T"]), np.nan)
    for pozo, mes, d in filas:
        i = pos.get(int(pozo))
        j = int(mes) - D["t0"]
        if i is None or j < 0 or j >= D["T"]:
            continue
        if np.isnan(km[i, j]) or d < km[i, j]:
            km[i, j] = float(d)
    D["km20"] = km
    D["_cs"] = {}
    return D


def _cs(D: dict, x: float) -> np.ndarray:
    """Suma acumulada por pozo de los meses con golpe a menos de x km (cacheada)."""
    if x not in D["_cs"]:
        hit = np.nan_to_num(D["km20"], nan=np.inf) < x
        D["_cs"][x] = np.concatenate([np.zeros((D["n"], 1), dtype=np.int64),
                                      np.cumsum(hit, axis=1, dtype=np.int64)], axis=1)
    return D["_cs"][x]


def _golpes(D: dict, x: float, a, b, wells=None) -> np.ndarray:
    """Cantidad de meses con golpe a menos de x km en [a, b] por pozo."""
    cs = _cs(D, x)
    T = D["T"]
    wells = np.arange(D["n"]) if wells is None else np.asarray(wells, dtype=np.int64)
    a = np.broadcast_to(np.asarray(a, dtype=np.int64), wells.shape)
    b = np.broadcast_to(np.asarray(b, dtype=np.int64), wells.shape)
    lo = np.clip(a - D["t0"], 0, T)
    hi = np.clip(b - D["t0"] + 1, 0, T)
    return cs[wells, hi] - cs[wells, lo]


def cohorte_banda(D: dict, banda) -> tuple[np.ndarray, np.ndarray]:
    """Tratados de la banda [a, c) y su mes g_b."""
    a, c = banda
    H = causal.H_CORTO
    k20 = np.nan_to_num(D["km20"], nan=np.inf)
    g = causal._primera((k20 >= a) & (k20 < c), D["t0"])
    sel = np.flatnonzero(g >= 0)
    gs = g[sel]
    cols = np.clip(gs - D["t0"], 0, D["T"] - 1)
    media, valida = causal._bases(D)
    ok = (D["primer"][sel] >= 0) & (gs - D["primer"][sel] >= causal.EDAD_MIN) & valida[sel, cols]
    ok &= _golpes(D, KM_LIMPIO, gs - causal.VENTANA_PREVIA, gs - 1, sel) == 0
    if a > 0:
        ok &= _golpes(D, a, gs, gs + H, sel) == 0
    return sel[ok], gs[ok]


def controles_limpios(D: dict, g: int, limpio_km: float) -> np.ndarray:
    """Controles de D2 en el mes g, limpios a `limpio_km` km en [g - VENTANA_PREVIA, g + H_CORTO]."""
    H = causal.H_CORTO
    media, valida = causal._bases(D)
    col = g - D["t0"]
    if col < 0 or col >= D["T"]:
        return np.zeros(0, dtype=np.int64)
    edad = g - D["primer"]
    limpio = _golpes(D, limpio_km, g - causal.VENTANA_PREVIA, g + H) == 0
    ok = valida[:, col] & (D["primer"] >= 0) & (edad >= causal.EDAD_MIN) & limpio & (D["g1"] > g + H)
    return np.flatnonzero(ok)


def celdas_banda(D: dict, trat: np.ndarray, gs: np.ndarray, limpio_km: float) -> list[dict]:
    """Celdas (g, grupo de edad) como causal.celdas, con los controles limpios a `limpio_km` km."""
    if len(trat) == 0:
        return []
    gr = causal._grupo_edad(gs - D["primer"][trat])
    media, _ = causal._bases(D)
    out = []
    for g, grupo in dict.fromkeys(zip(gs.tolist(), gr.tolist())):
        sel = trat[(gs == g) & (gr == grupo)]
        con = controles_limpios(D, int(g), limpio_km)
        con = con[causal._grupo_edad(int(g) - D["primer"][con]) == grupo]
        col = int(g) - D["t0"]
        out.append({"g": int(g), "grupo": int(grupo), "tratados": sel, "controles": con,
                    "base_t": media[sel, col], "base_c": media[con, col] if len(con) else np.zeros(0)})
    return out


def disenos(D: dict) -> list[dict]:
    """Las bandas y las variantes del control, cada una con sus celdas. No lee el agua."""
    out = []
    for b in BANDAS:
        trat, gs = cohorte_banda(D, b)
        out.append({"tipo": "banda", "nombre": nombre_banda(b), "banda": b,
                    "celdas": celdas_banda(D, trat, gs, KM_LIMPIO)})
    trat0, gs0 = cohorte_banda(D, BANDA_REFERENCIA)
    for x in LIMPIOS_CONTROL:
        out.append({"tipo": "control", "nombre": f"C_{x:g}", "limpio": x, "celdas": celdas_banda(D, trat0, gs0, x)})
    return out


def conteo(D: dict, celdas_: list[dict]) -> dict:
    """Tratados, controles, celdas y bloques en celdas con MIN_CONTROLES_CELDA controles (sin leer el agua)."""
    ok = [ce for ce in celdas_ if len(ce["controles"]) >= causal.MIN_CONTROLES_CELDA and len(ce["tratados"])]
    t = np.concatenate([ce["tratados"] for ce in ok]) if ok else np.zeros(0, dtype=np.int64)
    c = np.unique(np.concatenate([ce["controles"] for ce in ok])) if ok else np.zeros(0, dtype=np.int64)
    return {"n_tratados": int(len(t)), "n_controles_unicos": int(len(c)), "n_celdas": len(ok),
            "n_bloques": causal._n_bloques(D, np.concatenate([t, c])) if len(t) else 0}


def cargar(con) -> dict:
    D = causal.cargar(con)
    return agregar_km(D, con.execute(SQL_GOLPES_LEJOS).fetchall())


def contar(path=DATA / "warehouse.duckdb") -> None:
    """Conteos por banda y variante, permitidos antes de la regla (no leen el agua)."""
    con = duckdb.connect(str(path), read_only=True)
    D = cargar(con)
    con.close()
    for d in disenos(D):
        print(f"[gradiente] {d['nombre']}: {conteo(D, d['celdas'])}")



COLS = [("tipo", "varchar"), ("nombre", "varchar"), ("n_tratados", "integer"), ("n_controles", "integer"),
        ("n_bloques", "integer"), ("con_muestra", "boolean"), ("att", "double"), ("ic_bajo", "double"),
        ("ic_alto", "double"), ("dif", "double"), ("dif_bajo", "double"), ("dif_alto", "double")]
COLS_VEREDICTO = [("prueba", "varchar"), ("veredicto", "varchar"), ("texto", "varchar")]


def _f(x: float, dec: int = 1) -> str:
    return "sin dato" if x != x else f"{x:.{dec}f}".replace(".", ",")


def correr(D: dict, att_d2: float) -> tuple[list[tuple], list[tuple]]:
    """Calcula bandas, variantes, diferencias y veredictos. Devuelve las filas de los dos marts."""
    ds = disenos(D)
    wells = [np.concatenate([ce["tratados"], ce["controles"]]) for d in ds for ce in d["celdas"]]
    wells = np.unique(np.concatenate(wells)) if wells else np.zeros(0, dtype=np.int64)
    W = causal._pesos_bloques(D, wells, causal.REPS, np.random.default_rng(SEMILLA_GRADIENTE))
    res = {}
    for d in ds:
        vt, vc = causal._valores_agua(D, d["celdas"], 0)
        r = causal._bootstrap_prep(D, causal._preparar(d["celdas"], vt, vc), W)
        minimo = MIN_TRATADOS_BANDA if d["tipo"] == "banda" else MIN_TRATADOS_VARIANTE
        r["con_muestra"] = r["n_tratados"] >= minimo
        r["n_bloques"] = conteo(D, d["celdas"])["n_bloques"]
        res[d["nombre"]] = (d, r)
    ref = res[nombre_banda(BANDA_REFERENCIA)][1]
    c2 = res["C_2"][1]
    filas = []
    for nombre, (d, r) in res.items():
        base = ref if d["tipo"] == "banda" else c2
        dv = base["vals"] - r["vals"] if d["tipo"] == "banda" else r["vals"] - c2["vals"]
        dif = (base["est"] - r["est"]) if d["tipo"] == "banda" else (r["est"] - c2["est"])
        lo, hi = causal._ic(dv)
        filas.append((d["tipo"], nombre, r["n_tratados"], r["n_controles"], r["n_bloques"], bool(r["con_muestra"]),
                      r["est"], r["ic_bajo"], r["ic_alto"], dif, lo, hi))
    por = {f[1]: f for f in filas}
    lej = por[nombre_banda(BANDA_LEJANA)]
    v1 = veredicto_apaga(lej[5], lej[10], lej[7], lej[8])
    orden = [por[nombre_banda(b)][6] for b in BANDAS if por[nombre_banda(b)][5]]
    monotona = all(x > y for x, y in zip(orden, orden[1:]))
    t1 = (f"la suba del corte de agua es {_f(por[nombre_banda(BANDA_REFERENCIA)][6])} pp a menos de 1 km y "
          f"{_f(lej[6])} pp a 5 a 10 km (IC {_f(lej[7])} a {_f(lej[8])}); la diferencia es {_f(lej[9])} pp "
          f"(IC {_f(lej[10])} a {_f(lej[11])}). Informado, no decide: las bandas con muestra "
          + ("bajan en orden" if monotona else "no bajan en orden"))
    var = [(x, por[f"C_{x:g}"][5], por[f"C_{x:g}"][9], por[f"C_{x:g}"][10], por[f"C_{x:g}"][11])
           for x in LIMPIOS_CONTROL[1:]]
    b25 = por[nombre_banda(BANDA_CERCANA_CONTROL)]
    v2, movidas = veredicto_cero(var, (b25[5], b25[6], b25[7], b25[8]))
    partes = [f"C_{x:g}: " + (f"{_f(dif)} pp (IC {_f(lo)} a {_f(hi)})" if m else "sin muestra")
              for x, m, dif, lo, hi in var]
    t2 = ("con los mismos tratados de D2 y controles limpios a más distancia, la suba cambia en " + "; ".join(partes)
          + f"; un padre a 2 a 5 km de su golpe recibe {_f(b25[6])} pp (IC {_f(b25[7])} a {_f(b25[8])})"
          + (f"; se mueven: {', '.join(f'C_{x:g}' for x in movidas)}" if movidas else "")
          + "".join(f". Ojo: el IC de C_{x:g} va de {_f(lo)} a {_f(hi)} pp, unas {round((hi - lo) / UMBRAL_MOVIMIENTO_PP):d} "
                    f"veces el umbral de {_f(UMBRAL_MOVIMIENTO_PP, 0)} pp; la prueba no ve un movimiento, no lo descarta"
                    for x, m, dif, lo, hi in var if m)
          + (f"; {' y '.join(f'C_{x:g}' for x, m, *_ in var if not m)} no tienen muestra"
             if any(not m for _, m, *_ in var) else ""))
    d0 = abs(ref["est"] - att_d2)
    t3 = (("reproduce D2" if d0 <= TOLERANCIA_D2_PP else "no reproduce D2")
          + f": banda 0 a 1 km {_f(ref['est'], 2)} pp contra D2 {_f(att_d2, 2)} pp")
    ver = [("se apaga", v1, t1), ("cero limpio", v2, t2), ("consistencia", "", t3)]
    return filas, ver


def pagina(con) -> str:
    filas = con.execute("select * from mart_causal_gradiente").fetchall()
    ver = {p: (v, t) for p, v, t in con.execute("select * from mart_causal_gradiente_veredicto").fetchall()}
    L = ["# Gradiente de distancia del corte de agua (D2)", "",
         "Página generada por `pipeline/causal_gradiente.py`. Pregunta si la suba del corte de agua de D2 se apaga con la "
         "distancia al hijo y si el control de D2 es un cero limpio (la limitación de la sección 6 del paper). Regla "
         "fijada antes de calcular en el commit `94daa66`, después de ver D2 y el [anillo de control](anillo.md), que "
         "mira la brecha del petróleo y no el agua.", "",
         "## Veredictos", "",
         f"- **Se apaga: {ver['se apaga'][0]}.** {ver['se apaga'][1]}.",
         f"- **Cero limpio: {ver['cero limpio'][0]}.** {ver['cero limpio'][1]}.",
         f"- Control de consistencia: {ver['consistencia'][1]}.", "",
         "## Bandas y variantes", "",
         "Bandas: el golpe que define la cohorte cae en esa banda, contra los controles de D2. Variantes: los tratados de "
         "D2 contra controles limpios a más distancia. Diferencia: banda a menos de 1 km menos la banda; variante menos C_2.",
         "",
         "| Diseño | Tratados | Controles | Bloques | Muestra | ATT_W (pp) | IC 95% | Diferencia | IC 95% |",
         "| --- | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |"]
    for tipo, nombre, nt, nc, nb, m, att, lo, hi, dif, dlo, dhi in filas:
        L.append(f"| {nombre} | {nt} | {nc} | {nb} | {'sí' if m else 'no'} | {_f(att)} | {_f(lo)} a {_f(hi)} | "
                 f"{_f(dif)} | {_f(dlo)} a {_f(dhi)} |")
    L += ["", "## Qué no prueba", "",
          "- Las bandas lejanas comparan zonas distintas (geología, operador, época); una suba distinta puede ser un "
          "gradiente entre zonas.",
          "- Un padre cuyo primer golpe cercano está a 5 a 10 km suele estar en la periferia del campo: la muestra no es "
          "la de D2.",
          "- Mide la proporción de agua, no su volumen, como D2.",
          "- ACLARACION (2026-12-11, revisión del PR #264): el mínimo de 100 tratados por banda (MIN_TRATADOS_BANDA) se "
          "fijó después de contar los tratados por banda (468, 491, 297, 177 y 61, de la cuenta previa a la regla), sin "
          "ninguna suba calculada. Ese valor es el que deja sin muestra la banda de 10 a 20 km.",
          "- Los IC son por bloques de 5 km, sin ajuste por comparaciones múltiples; queda fuera de la familia de Holm.", ""]
    return "\n".join(L)


def main(path=DATA / "warehouse.duckdb") -> None:
    from pipeline.costo import _escribir
    con = duckdb.connect(str(path))
    D = cargar(con)
    att_d2 = con.execute("select valor from mart_causal_veredicto where diseno = 'D2'").fetchone()[0]
    filas, ver = correr(D, float(att_d2))
    _escribir(con, "mart_causal_gradiente", COLS, filas)
    _escribir(con, "mart_causal_gradiente_veredicto", COLS_VEREDICTO, ver)
    for f in filas:
        print("[gradiente]", f)
    for v in ver:
        print("[gradiente]", v)
    (DATA.parent / "wiki" / "hallazgos" / "gradiente.md").write_text(pagina(con), encoding="utf-8")
    con.close()

if __name__ == "__main__":
    import sys
    if "--contar" in sys.argv:
        contar()
    else:
        main()
