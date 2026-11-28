# Golpes repetidos (R1)

No es la «R1» de la regla de cruce de `pipeline.bloques` (`CRUCE_R1`, en `docs/reglas-fijadas.md`): son dos reglas distintas con el mismo nombre. Aquí R1 es solo la de los golpes repetidos.

Un padre ya golpeado puede recibir otro hijo a menos de 1 km meses después. D2 mide solo el primer golpe de cada padre; D10 saca el segundo para ver si el primero persiste. R1 mide el efecto **del** golpe posterior: cada uno es un evento propio, y se lo compara con padres de la misma historia (ya golpeados antes, con su último golpe la misma cantidad de meses atrás). La regla se fijó en 0670d9c antes de calcular ninguna cifra ("regla fijada en 0670d9c antes de calcular").

**Veredicto: se repite en cada golpe.**

- ATT de R1 (suba del corte de agua de un golpe posterior, en puntos porcentuales): +9,6 (IC 95 %: +3,7 a +15,0), 408 golpes.
- El ATT de D2 con el que se compara (primer golpe): +13,8 (IC 95 %: +9,5 a +19,9), 447 tratados.
- Qué mide el ATT de R1: lo mismo que D2, el mayor de los meses 0 y 1 después del golpe menos la media de la base, con 6 meses previos limpios (D2 pide 12). No es un promedio de meses: el mes a mes está abajo.
- Por orden del golpe (sin veredicto): k = 2 da +12,3 (IC 95 %: +6,1 a +20,1; 260 golpes); k >= 3 da +4,8 (IC 95 %: -1,2 a +11,6; 148 golpes). El rótulo del veredicto se aplica al conjunto: dice que un golpe posterior, en promedio, repite la suba, no que cada golpe la repita.
- Placebo (meses −3 a −1 antes del golpe): +0,1 (IC 95 %: -2,3 a +2,7).

## Mes a mes desde el golpe posterior

| Mes (e) | dW (puntos porcentuales) | IC 95 % | Golpes que quedan |
|---|---|---|---|
| -6 | +1,0 | -0,6 a +2,4 | 411 |
| -5 | -0,5 | -1,8 a +1,0 | 419 |
| -4 | -0,5 | -2,4 a +1,2 | 418 |
| -3 | +0,5 | -1,7 a +3,0 | 401 |
| -2 | +1,0 | -1,9 a +3,8 | 393 |
| -1 | -1,1 | -4,2 a +1,8 | 387 |
| 0 | +1,2 | -2,4 a +5,1 | 361 |
| 1 | +12,3 | +6,9 a +18,7 | 373 |
| 2 | +15,1 | +8,4 a +23,1 | 376 |
| 3 | +14,1 | +8,8 a +21,2 | 369 |
| 4 | +13,0 | +7,9 a +19,9 | 345 |
| 5 | +13,1 | +7,9 a +19,9 | 338 |
| 6 | +12,4 | +6,9 a +20,2 | 319 |
| 7 | +9,3 | +3,9 a +17,3 | 281 |
| 8 | +8,2 | +3,2 a +14,8 | 258 |
| 9 | +6,5 | +1,0 a +13,6 | 242 |
| 10 | +6,5 | +1,5 a +13,6 | 234 |
| 11 | +6,1 | +0,7 a +14,0 | 229 |
| 12 | +7,7 | +2,1 a +15,4 | 208 |

Cada golpe sale de la serie desde su evento siguiente. Se publica sin veredicto.

## Por orden y por tiempo desde el golpe anterior

| Corte | ATT (puntos porcentuales) | IC 95 % | Golpes |
|---|---|---|---|
| orden k=2 | +12,3 | +6,1 a +20,1 | 260 |
| orden k>=3 | +4,8 | -1,2 a +11,6 | 148 |
| meses desde el anterior: 8-12 | +7,1 | -1,1 a +15,7 | 123 |
| meses desde el anterior: 13-24 | +12,9 | +3,0 a +22,2 | 138 |
| meses desde el anterior: 25+ | +8,6 | +3,4 a +16,9 | 147 |

Sin veredicto.

## Cuentas

- Golpes posteriores (orden 2 o más): 1137.
- Con menos de 8 meses desde el anterior (se cuentan, no se estiman): 409.
- Elegibles: 476; en celdas con controles: 433.
- Pozos sin bloque de 5 km que salen del bootstrap: 5.

Por qué las cuentas no se restan a simple vista. Si de los golpes posteriores se sacan los de menos de 8 meses desde el anterior, quedan más que los elegibles: la regla pide además edad mínima (6 meses de petróleo), base de W válida y ningún golpe a menos de 2 km en los 6 meses previos. Los elegibles que entran en celdas con controles son menos que los elegibles (una celda sin controles suficientes sale entera, y los pozos sin bloque salen), y los tratados del ATT son menos que los de las celdas porque solo cuentan los que tienen dW medido en el mes del golpe y el siguiente, en celdas con al menos 5 controles con dW. El mart guarda las cuentas de arriba, no cuánto saca cada filtro.

**Lo que no dice:** las tendencias paralelas valen condicionadas al tiempo desde el golpe anterior y no se pueden probar después de g; los golpes posteriores caen donde el relleno es denso, así que los tratados están seleccionados; los eventos con menos de 8 meses desde el anterior no se estiman; el golpe es por distancia de boca de pozo, no por distancia lateral.
