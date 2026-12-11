"""Columbia Britanica (Montney): la tercera cuenca de la replicacion fuera de Vaca Muerta, con la regla fijada antes de medir nada.

Fuente: BC Energy Regulator (BCER, antes BCOGC), archivos masivos sin cuenta en https://iris.bcogc.ca/download/: produccion mensual
por pozo, terminacion y pool (prod_csv.zip), resumen de fracturas por etapa (hydraulic_fracture_csv.zip), relevamientos
direccionales (dir_survey_csv.zip) y el archivo de pozos con la ubicacion de superficie (wells.csv dentro de drill_csv.zip).
Decision del dueno D161, respuesta "b" (2026-11-29): se arma la cuenca y se publican tablas y figuras derivadas, nunca los crudos.

    uv run python -m pipeline.bc.ingest    # baja a data/bc/raw (git-ignorado) con curl -C - y manifiesto de sha256 y terminos
    uv run python -m pipeline.bc.build     # data/bc/warehouse.duckdb (tablas del contrato de pipeline.replicacion)

Fase 1 (este tramo): ingesta, tablas base y esta regla. NO calcula brecha, indice ni rendimiento alguno de BC. La fase 2 aplica
esta regla sin cambiarla, despues de que el commit que la fija este en el repositorio publico.

REGLA FIJADA ANTES DE CORRER (2026-11-29, antes de calcular ninguna brecha, indice o caudal relativo de BC; no se cambia despues
de ver resultados; se publican todos los resultados, favorables o no). Es la regla de `replicacion_colorado` y
`replicacion_wyoming` (pipeline/replicacion.py, pipeline/colorado/__init__.py, pipeline/wyoming/__init__.py): este archivo solo
dice como se leen los campos de BCER dentro de ella. Filtros, bandas, lectura y semillas no se tocan: las constantes de abajo se
importan de Colorado y un test las compara. Lo que se sabia al fijarla: solo conteos de filas, pozos, etapas, relevamientos y pads
de la exploracion de las fuentes (docs/bc-montney-fuentes.md); ninguna serie de produccion de un pozo se miro.

Identidad del pozo:
  * pozo_id = WA num (numero de autorizacion del pozo de BCER) como entero. Es la clave comun de los cuatro archivos. Las filas de
    produccion de un pozo y mes (varias terminaciones y pools) se SUMAN; los dias efectivos son el maximo entre esas filas, topado
    en el largo del mes.

Pools: solo Montney y Doig. Se suman las filas de produccion con Formtn_code en FORMACIONES_MONTNEY_DOIG (los codigos cuya
descripcion en codes.csv dice MONTNEY o DOIG: 4900 DOIG, 4905 DOIG SAND, 4980 DOIG PHOSPHATE BEDS, 4990 BLUESKY-GETHING-MONTNEY,
4995 LOWER CHARLIE LAKE/MONTNEY, 4997 DOIG PHOSPHATE-MONTNEY, 5000 MONTNEY). Un pozo sin filas de esos codigos no esta en la
produccion del warehouse y no es hijo, padre ni control. La produccion se lee desde 2007-01 (miembros zone_prd_2007_to_2015,
2016_to_2024 y 2025_to_present); el primer mes de produccion esta censurado en 2007-01.

Unidades: el regulador publica en m3 y miles de m3 (e3m3), no hay conversion. El "petroleo" del warehouse de BC (columna
petroleo_m3, la que lee el estimador sin cambios) es el liquido de hidrocarburo: Oil_prod_vol + Cond_prod_vol. Montney es una
cuenca de gas y condensado (306 pozos Montney/Doig con petroleo y 5.516 con condensado en la exploracion): sin el condensado el
estimador no tendria padres. El gas (Gas_prod_vol, e3m3) va a gas_miles_m3 y el agua (Water_prod_vol) a agua_m3.

Ubicacion: latitud y longitud de superficie NAD83 de wells.csv (Surf Nad83 Lat como GGMMSSss, Surf Nad83 Long como GGGMMSSss,
longitud oeste negativa). Sin ese dato, el pozo no tiene ubicacion. Las distancias son entre ubicaciones de superficie, como en
las otras cuencas.

Pozo horizontal (relevamientos direccionales, una sola vez): por cada evento de perforacion del pozo, largo de rama = profundidad
medida maxima menos minima entre las estaciones con inclinacion de al menos 80 grados; el largo del pozo es el maximo entre sus
eventos. Horizontal si ese largo es de al menos 457,2 m (los 1.500 ft del proxy de Colorado). Sin relevamiento, no es horizontal.

Hijo (el pozo que se fractura):
  * Fecha de fractura = la COMPLTN DATE mas antigua del pozo en hydraulic_fracture.csv (una fila por etapa; fecha DD-MON-AA, siglo
    20AA porque el archivo empieza en 2013). Un refrac de un pozo con fractura anterior en el archivo no es un hijo nuevo.
  * Ventana: fractura en un mes entre 2018-07 y 2024-06 (inclusive), el pozo con ubicacion, horizontal y con produccion
    Montney/Doig (gas o liquido mayor que cero en algun mes; enmienda del 2026-11-29, ver abajo).
  * Fecha dudosa: si la fractura cae mas de 30 dias despues del primer mes con produccion (gas o liquido mayor que cero), el pozo se
    marca "fecha dudosa", se excluye de los hijos y se cuenta.

Enmienda del 2026-11-29 al hijo (antes de calcular: ninguna cifra de BC, ni brecha, ni hijo contado, ni evento, ni control se
calculo antes de esta enmienda; la fase 2 todavia no corrio). El texto de b13c00e pedia al hijo "liquido Montney/Doig"; queda asi:
  * El hijo pide produccion Montney/Doig de cualquier producto, no liquido. Motivo: el resumen de fracturas de BCER trae pozos de
    todas las formaciones, y la produccion Montney/Doig es la unica prueba de que el pozo es de esa formacion (en Colorado el
    archivo ya es de la cuenca y el hijo no pide produccion). Un hijo de gas seco fractura igual cerca de los padres: pedirle liquido
    lo sacaria sin razon, porque el indice que lee el estimador es el de los padres. Los hijos sin liquido se cuentan
    (hijos_sin_liquido), como Colorado cuenta hijos_sin_produccion.
  * La fecha dudosa se mide desde el primer mes con produccion de gas o liquido, no desde el primer mes con liquido como en
    Colorado. Motivo: en una cuenca de gas un pozo que ya produjo gas antes de la fractura registrada tiene la fecha tan dudosa como
    un pozo de petroleo de Colorado que ya produjo petroleo; medirla solo desde el liquido dejaria pasar esas fechas.
  * Fuera de estos dos puntos el hijo es el de Colorado.

Padre, bandas y controles: identicos a Colorado, Wyoming y Vaca Muerta. Padre con ubicacion, distinto del hijo, a menos de 5 km,
con primer liquido al menos 6 meses antes del mes de fractura y caudal medio de liquido por dia calendario en los meses -3 a -1
mayor que 1 m3/d. Corte principal con SOLO padres horizontales; el corte con todos los padres se publica al lado. Evento = (padre,
mes de fractura); el hijo mas cercano fija la banda: cercano a menos de 1 km, control de 2 a 5 km, intermedio de 1 a 2 km (fuera
de la brecha). Pads: ubicaciones a menos de 50 m (componentes conexos), como en Colorado.

Lectura (hipotesis `replicacion_bc`, identica a `replicacion_colorado` y `replicacion_wyoming`): se replica si la brecha del mes 1
(mediana del indice de liquido de los padres cercanos menos la de los controles, base de los meses -3 a -1) es negativa con un IC
95% por bloques espaciales de 5 km (limite superior menor que 0) Y la brecha previa con base limpia (mes -1, base de los meses -6 a
-4) es menor, en valor absoluto, que la del mes 1. Valor = max(limite superior del IC, |brecha previa limpia| - |brecha del mes 1|);
se replica si es < 0. Mismo estimador, mismos filtros, mismas semillas. Se publica la tabla `mart_replicacion_bc` (una fila con
k = 1) con brecha, ic_alto y brecha_previa_limpia.
  * Al lado, sin veredicto y sin cambiar la lectura: el mismo corte con el gas (e3m3 por dia calendario, base mayor que 1 e3m3/d)
    en lugar del liquido, porque el gas es el producto principal de Montney.
  * Si la cuenca no se puede medir (menos de 30 hijos o menos de 30 controles tras los filtros), entra en la lectura de la familia
    como "no se pudo medir" con el motivo escrito, y no se cambia ninguna regla para salvarla.
  * Familia: BC entra en la familia de replicaciones (pipeline/familia.py) por esta regla, antes de ver su resultado, por la
    decision D161 del dueno; la fase 2 la agrega a FAMILIA junto con su resultado y no la quita despues de verlo.

Se publica en cualquier caso: la pagina de la replicacion de BC con la lectura ("se replica", "no se replica" o "no se pudo
medir"), la tabla mart_replicacion_bc, los recuentos de hijos, eventos cercanos y controles, el corte de gas y la serie por mes,
con la cita de esta regla. Nada de BC se redistribuye crudo: los terminos de BCER (https://www.bc-er.ca/terms/) dicen que el
material "may not be reproduced or redistributed without the prior written permission of the Province"; raw queda afuera de git,
de las releases y de la copia publica, y solo se publican cifras y figuras derivadas.

Que NO es: BCER y Vaca Muerta difieren en producto (gas y condensado frente a petroleo), en la convencion de reporte (una fila por
terminacion, pool y mes), en la geometria (ramas largas: la distancia de superficie no es la del tramo fracturado) y en la fecha
(primera etapa del resumen de fracturas). Ninguna cifra de este tramo es una brecha, ni un rendimiento, ni una afirmacion causal.
"""
from __future__ import annotations

from pipeline import colorado as C

# Reglas numericas (las usa pipeline.bc.build; cambiarlas despues de ver resultados rompe la preregistracion).
FORMACIONES_MONTNEY_DOIG = ("4900", "4905", "4980", "4990", "4995", "4997", "5000")
INCLINACION_HORIZONTAL_GRADOS = 80.0
RAMA_MIN_M = 457.2                       # 1.500 ft, el proxy de Colorado
PRODUCCION_DESDE = "2007-01-01"
BASE_MIN_GAS_MILES_M3_D = 1.0            # corte de gas, sin veredicto
VENTANA_FRAC = C.VENTANA_FRAC
FECHA_DUDOSA_DIAS = C.FECHA_DUDOSA_DIAS
EDAD_MIN_MESES = C.EDAD_MIN_MESES
KM_CERCANO = C.KM_CERCANO
KM_CONTROL = C.KM_CONTROL
KM_MAX = C.KM_MAX
BASE_MIN_M3_D = C.BASE_MIN_M3_D
PAD_KM = C.PAD_KM
KM_POR_GRADO = C.KM_POR_GRADO
MIN_HIJOS = 30
MIN_CONTROLES = 30
