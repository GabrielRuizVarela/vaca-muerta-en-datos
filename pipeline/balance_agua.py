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
