# Gradiente de distancia del corte de agua (D2)

Página generada por `pipeline/causal_gradiente.py`. Pregunta si la suba del corte de agua de D2 se apaga con la distancia al hijo y si el control de D2 es un cero limpio (la limitación de la sección 6 del paper). Regla fijada antes de calcular en el commit `94daa66`, después de ver D2 y el [anillo de control](anillo.md), que mira la brecha del petróleo y no el agua.

## Veredictos

- **Se apaga: se apaga con la distancia.** la suba del corte de agua es 13,8 pp a menos de 1 km y -3,7 pp a 5 a 10 km (IC -7,9 a 1,2); la diferencia es 17,4 pp (IC 9,5 a 25,5). Informado, no decide: las bandas con muestra bajan en orden.
- **Cero limpio: el control de D2 es un cero limpio.** con los mismos tratados de D2 y controles limpios a más distancia, la suba cambia en C_5: -2,9 pp (IC -14,6 a 11,3); C_10: sin muestra; C_20: sin muestra; un padre a 2 a 5 km de su golpe recibe -0,4 pp (IC -3,3 a 2,7). Ojo: el IC de C_5 va de -14,6 a 11,3 pp, unas 13 veces el umbral de 2 pp; la prueba no ve un movimiento, no lo descarta; C_10 y C_20 no tienen muestra.
- Control de consistencia: reproduce D2: banda 0 a 1 km 13,76 pp contra D2 13,76 pp.

## Bandas y variantes

Bandas: el golpe que define la cohorte cae en esa banda, contra los controles de D2. Variantes: los tratados de D2 contra controles limpios a más distancia. Diferencia: banda a menos de 1 km menos la banda; variante menos C_2.

| Diseño | Tratados | Controles | Bloques | Muestra | ATT_W (pp) | IC 95% | Diferencia | IC 95% |
| --- | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |
| 0 a 1 km | 447 | 1915 | 91 | sí | 13,8 | 8,9 a 19,5 | 0,0 | 0,0 a 0,0 |
| 1 a 2 km | 470 | 1929 | 91 | sí | 6,2 | 2,1 a 11,9 | 7,5 | 0,5 a 14,7 |
| 2 a 5 km | 279 | 1483 | 114 | sí | -0,4 | -3,3 a 2,7 | 14,1 | 8,4 a 20,4 |
| 5 a 10 km | 156 | 1000 | 113 | sí | -3,7 | -7,9 a 1,2 | 17,4 | 9,5 a 25,5 |
| 10 a 20 km | 53 | 509 | 88 | no | -2,3 | -9,9 a 4,5 | 16,1 | 7,9 a 25,8 |
| C_2 | 447 | 1915 | 91 | sí | 13,8 | 8,9 a 19,5 | 0,0 | 0,0 a 0,0 |
| C_5 | 72 | 172 | 53 | sí | 10,9 | -0,5 a 24,4 | -2,9 | -14,6 a 11,3 |
| C_10 | 19 | 28 | 13 | no | 0,3 | -19,4 a 40,4 | -13,5 | -33,0 a 25,4 |
| C_20 | 9 | 5 | 2 | no | -28,6 | -28,6 a -28,6 | -42,3 | -46,6 a -37,5 |

## Qué no prueba

- Las bandas lejanas comparan zonas distintas (geología, operador, época); una suba distinta puede ser un gradiente entre zonas.
- Un padre cuyo primer golpe cercano está a 5 a 10 km suele estar en la periferia del campo: la muestra no es la de D2.
- Mide la proporción de agua, no su volumen, como D2.
- ACLARACION (2026-12-11, revisión del PR #264): el mínimo de 100 tratados por banda (MIN_TRATADOS_BANDA) se fijó después de contar los tratados por banda (468, 491, 297, 177 y 61, de la cuenta previa a la regla), sin ninguna suba calculada. Ese valor es el que deja sin muestra la banda de 10 a 20 km.
- Los IC son por bloques de 5 km, sin ajuste por comparaciones múltiples; queda fuera de la familia de Holm.
