# Replicación en Columbia Británica (Montney, BCER)

Página generada por `pipeline/replicacion.py` sobre el warehouse de Columbia Británica (`data/bc/warehouse.duckdb`). Corre, sin cambiarlos, los estimadores del estudio de eventos de Vaca Muerta (`pipeline/placebo.py` y la clave de bloque de `pipeline/bloques.py`) sobre las tablas que armó `pipeline/bc` ([datos y conteos](../../docs/bc-montney-fuentes.md)). La regla se fijó antes de correr, en el commit b13c00e (público e6cac0f), con la enmienda del hijo en 5cd04f7 (público 30bf7c1), antes de calcular ninguna cifra de Columbia Británica, y está en el libro de hallazgos como `replicacion_bc`. Complementa [Interferencia entre fracturas](interferencia.md) y [Bloques espaciales](bloques.md).

## Resumen

Veredicto contra la regla fijada antes de correr: **se replica**. El límite superior del IC por bloques de 5 km de la brecha del mes 1 queda por debajo de cero y la brecha previa a la fractura con base limpia es menor, en valor absoluto, que la del mes 1. La segunda condición es una barrera baja: pide una brecha previa menor que la del mes 1, no una brecha previa igual a cero. Con base limpia la brecha del mes -1 (-4,6, IC 95% por bloques de 5 km: -13,1 a 3,8) y la del mes -2 (-4,5, IC: -8,7 a 1,2) no excluyen ambas cero. Medida por día producido, la brecha del mes 1 es de -8,5 puntos (IC 95% por bloques de 5 km: -13,5 a -2,3), cerca de 40% menor en valor absoluto que los -14,2 de la medida principal, y con menos eventos cercanos (885 frente a 871). La regla se aplica a la medida principal (por día calendario): una parte grande de la brecha principal pasa entonces por meses o días sin producción, en línea con la descomposición en días y caudal por día de Vaca Muerta (`descomposicion.md`). Es la lectura de una cuenca, con las limitaciones de abajo, y no una afirmación causal.

- Brecha del mes 1 (padres horizontales a menos de 1 km frente a controles de 2 a 5 km, base de los meses -3 a -1): -14,2 puntos. IC 95% por pads hijo: -20,4 a -9,1; por bloques de 5 km: -20,1 a -7,3 (110 bloques).
- Brecha previa a la fractura con base limpia (mes -1, base de los meses -6 a -4): -4,6 puntos (IC 95% por bloques de 5 km: -13,1 a 3,8).
- Valor de la hipótesis: -0,073, el mayor entre el límite superior del IC por bloques, -0,073, y la diferencia de valores absolutos (previa menos mes 1), -0,096; se replica si es menor que cero.
- Eventos con dato al mes 1: 871 cercanos y 4.917 controles, de 180 pads hijo y 110 bloques de 5 km.
- Los resultados secundarios (pretendencia, mes 6, placebo con fechas corridas, robustez) se publican completos abajo; no son veredictos.

## Regla fijada antes de correr

Se replica si la brecha del mes 1 (mediana del índice de los padres cercanos menos la de los controles, base de los meses -3 a -1, padres a menos de 1 km y controles de 2 a 5 km, con los filtros de `pipeline/bc/__init__.py` (los de Colorado)) es negativa con un IC 95% que excluye cero, y si la brecha previa con base limpia (mes -1, base de los meses -6 a -4) es menor, en valor absoluto, que la del mes 1. Si no, no se replica. La lectura usa el IC por bloques espaciales de 5 km; el IC por pads hijo se publica al lado. El índice es el del líquido de hidrocarburo de los padres (petróleo más condensado, en m³), como dice la regla: Montney es una cuenca de gas y condensado. El corte con el gas que la regla pide al lado, sin veredicto, está al final de la página.

## Brecha por mes, con los dos intervalos

Índice = caudal de petróleo del mes sobre la media de la base; brecha = mediana de los cercanos menos mediana de los controles, en puntos de índice. k = 0 es el mes de la fractura del hijo.

| Base | k | Eventos cercanos | Eventos de control | Brecha (puntos) | IC 95% por pads | IC 95% por bloques de 5 km | Bloques |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: |
| Meses -3 a -1 | 1 | 871 | 4.917 | -14,2 | -20,4 a -9,1 | -20,1 a -7,3 | 110 |
| Meses -3 a -1 | 6 | 919 | 4.879 | -1,7 | -8,7 a 3,9 | -10,9 a 8,3 | 109 |
| Meses -6 a -4 | -3 | 934 | 4.769 | -0,8 | -3,3 a 2,6 | -4,0 a 3,5 | 110 |
| Meses -6 a -4 | -2 | 933 | 4.764 | -4,5 | -8,4 a 0,5 | -8,7 a 1,2 | 110 |
| Meses -6 a -4 | -1 | 926 | 4.764 | -4,6 | -11,4 a 1,7 | -13,1 a 3,8 | 110 |
| Meses -6 a -4 | 0 | 891 | 4.737 | -15,0 | -20,6 a -8,3 | -19,9 a -5,6 | 108 |
| Meses -6 a -4 | 1 | 851 | 4.683 | -17,7 | -23,8 a -10,2 | -23,7 a -7,5 | 107 |
| Meses -6 a -4 | 2 | 872 | 4.682 | -13,2 | -19,6 a -4,0 | -20,6 a -2,1 | 106 |
| Meses -6 a -4 | 3 | 887 | 4.640 | -11,9 | -18,8 a -5,0 | -19,3 a -0,1 | 107 |

Con la base de los meses -6 a -4 los meses -3 a -1 son la pretendencia (la brecha previa a la fractura); con la base de los meses -3 a -1 el mes 1 es el resultado del veredicto y el mes 6 mide cuánto queda de la brecha. Al mes 6 la brecha es de -1,7 puntos; su IC por bloques incluye cero.

## Placebo con la fecha de fractura corrida

Se corre la fecha de fractura de todos los hijos 12 meses (hacia atrás y hacia adelante), se conservan los pares padre e hijo y se exige que el padre cumpla las mismas reglas en la fecha falsa (la misma máquina de `pipeline/placebo.py`, IC por pads). Con -12 meses la fecha falsa cae antes de la fractura real y es el placebo limpio; con +12 el mes falso puede caer sobre meses ya afectados, así que no refuta nada por sí solo.

| Desplazamiento (meses) | Eventos cercanos | Brecha del mes 1 (puntos) | IC 95% por pads | Brecha real en los mismos eventos (puntos) |
| ---: | ---: | ---: | --- | ---: |
| -12 | 676 | -1,9 | -6,4 a 1,3 | -9,3 |
| 12 | 783 | -0,4 | -4,2 a 3,2 | -14,9 |

## Robustez a los dos riesgos de la memoria de factibilidad

Un solo corte, sin veredicto adicional: padres horizontales (el corte principal) frente a todos los padres, y caudal por día calendario (el principal) frente a caudal por día producido (petróleo del mes sobre sus días efectivos; un mes sin días efectivos queda sin dato). Cada fila recalcula el mes 1 y la brecha previa del mes -1 con su propia regla.

| Corte | Eventos cercanos | Eventos de control | Brecha del mes 1 (puntos) | IC 95% por pads | IC 95% por bloques de 5 km | Brecha previa del mes -1 (puntos) |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| Principal (padres horizontales, caudal por día calendario) | 871 | 4.917 | -14,2 | -20,4 a -9,1 | -20,1 a -7,3 | -4,6 |
| Todos los padres (horizontales, verticales y sin dato) | 872 | 4.931 | -14,2 | -20,4 a -9,1 | -20,2 a -7,2 | -4,6 |
| Caudal por día producido (petróleo sobre días efectivos) | 885 | 5.091 | -8,5 | -13,0 a -4,0 | -13,5 a -2,3 | -3,3 |

Medida por día producido la brecha del mes 1 es menor en valor absoluto que por día calendario. En la medida principal un mes cerrado entra con caudal cero; por día producido queda sin dato. La brecha por día producido es de -8,5 puntos, cerca de 40% menor que la principal, con 885 eventos cercanos frente a 871; la regla se aplica a la medida principal, así que una parte grande de la brecha pasa por meses o días sin producir, en línea con la descomposición en días y caudal por día de Vaca Muerta (`descomposicion.md`).

## Recuentos

| Concepto | Cantidad |
| --- | ---: |
| Hijos (regla fijada de Columbia Británica) | 2.457 |
| Pads hijo | 371 |
| Bloques de 5 km con algún hijo | 210 |
| Eventos cercanos (a menos de 1 km) | 958 |
| Eventos intermedios (de 1 a 2 km, fuera de la brecha) | 904 |
| Eventos de control (de 2 a 5 km) | 5.065 |
| Padres distintos entre los eventos cercanos | 559 |
| Padres distintos entre los eventos de control | 1.200 |
| Eventos cercanos con dato al mes 1 | 871 |
| Eventos de control con dato al mes 1 | 4.917 |
| Pads hijo en la brecha del mes 1 | 180 |
| Bloques de 5 km en la brecha del mes 1 | 110 |

## Qué Columbia Británica no puede mostrar

- Es una cuenca de gas y condensado: el índice que lee la regla es el del líquido (petróleo más condensado) de los padres, no el del gas, que es el producto principal. El corte con el gas va al lado, sin veredicto; la regla no decía si su padre se filtra por el primer líquido o por el primer gas, y la lectura (el gas en todo el filtro) se eligió después del veredicto de líquido y antes de calcular el gas.
- La fecha del hijo es la de la primera etapa del resumen de fracturas de BCER; un refrac no es un hijo nuevo.
- Las ramas son largas: la distancia entre ubicaciones de superficie no es la del tramo fracturado.
- La convención de reporte difiere: una fila por terminación, pool y mes, que se suman por pozo y mes; los días son el máximo entre filas.
- Los datos crudos de BCER no se redistribuyen (términos del regulador): solo se publican cifras derivadas.
- Es una huella medida contra un control, sin ajuste por comparaciones múltiples; no se afirma causalidad.

## Qué significa para el resultado de Vaca Muerta

La brecha del mes 1 y la regla fijada de antemano se sostienen también en una cuarta cuenca con los mismos estimadores: es una validación externa de eso, no una estimación conjunta ni una cifra que se pueda trasladar de una cuenca a otra. Al mes 6 la brecha de Columbia Británica es de -1,7 puntos y su IC por bloques incluye cero: la caída no se cierra del todo al mes 6, a diferencia de la lectura de recuperación de Vaca Muerta. La forma más allá del mes 1 no formó parte de la regla.

## Corte de gas (sin veredicto)

Lectura del corte de gas elegida por el chief después del veredicto de líquido y antes de calcular el gas: se reemplaza el líquido por el gas en todo el filtro de padres (lectura literal de la regla). Decisión D-pendiente del dueño, revisable.

La regla pide, al lado del veredicto y sin veredicto, el mismo corte con el gas (e3m3 por día calendario, base mayor que 1 e3m3/d) en lugar del líquido, porque el gas es el producto principal de Montney. El padre entra si su primer mes con gas cae al menos 6 meses antes del mes de fractura, aunque no tenga líquido; solo padres horizontales, mismo estimador, semillas y bandas.

- Brecha del mes 1 del índice de gas: -9,7 puntos. IC 95% por pads hijo: -12,5 a -7,0; por bloques de 5 km: -12,5 a -6,9.
- Eventos con dato al mes 1: 2.355 cercanos y 18.916 controles.
- Brecha previa con base limpia (mes -1): -3,8 puntos (IC 95% por bloques de 5 km: -5,4 a -2,4; 2.689 eventos cercanos).

No es un veredicto y no cambia la lectura de la familia, que usa el índice de líquido.
