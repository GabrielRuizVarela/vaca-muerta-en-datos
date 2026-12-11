# Cambio de extracción alrededor del golpe (X1)

La primera pregunta de un operador ante la suba del corte de agua de D2 es si al padre no le cambiaron el sistema de extracción justo en esos meses (de surgencia natural a una bomba, por ejemplo). X1 lo prueba con la etiqueta mensual de extracción que declara el operador (`tipoextraccion`): marca los pozos cuya etiqueta cambia en los meses −6 a +1 alrededor del golpe (de la base a los meses de resultado) y vuelve a estimar D2 sin ellos. La regla se fijó en 24ecc27 antes de leer ningún valor de la columna ("regla fijada en 24ecc27 antes de calcular").

**Veredicto: no lo explica.**

- D2 sin los pozos que cambian de extracción (tratados y controles): +13,6 puntos porcentuales (IC 95 %: +8,9 a +20,0), 416 tratados.
- D2 completo, con el que se compara: +13,8 (IC 95 %: +9,5 a +19,9), 447 tratados.
- D2 solo con los pozos que tienen la etiqueta (cambien o no): +13,8 (IC 95 %: +9,5 a +19,9), 447 tratados.
- Cobertura: 658 de 658 tratados de las celdas de D2 (100 %) y 2094 de 2094 controles tienen la etiqueta en la base y en el resultado. Los tratados se cuentan antes de los filtros del diseño (dW válido y controles suficientes por celda), así que solo una parte entra: su cantidad está en la línea de la comparación, arriba.
- Cambian de etiqueta: 45 tratados y 222 controles. Tasa de cambio, tratados menos controles: -3,9 puntos (IC 95 %: -11,3 a +3,2).

## Cambios más frecuentes entre los tratados

| De → a | Tratados |
|---|---|
| surgencia natural → bombeo mecánico | 14 |
| surgencia natural → gas lift | 11 |
| surgencia natural → plunger lift | 11 |
| bombeo mecánico → surgencia natural | 3 |
| surgencia natural → surgencia natural | 3 |

Cada par es la primera y la última etiqueta de los meses −6 a +1; un par con la misma etiqueta a los dos lados es un cambio de ida y vuelta dentro de la ventana.

**Lo que no dice:** la etiqueta es la que declara el operador mes a mes, y un cambio de equipo sin cambio de etiqueta no se ve. Sacar a los que cambian condiciona en algo que el golpe podría causar (un operador pone una bomba porque el hijo ahogó al padre): una caída de la cifra no separaría «la bomba trae el agua» de «el hijo trae el agua y después viene la bomba». Es un chequeo de robustez de D2 y no entra en la familia de pruebas múltiples.
