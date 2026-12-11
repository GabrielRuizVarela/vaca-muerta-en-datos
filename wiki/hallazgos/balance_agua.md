# Balance de agua de D2: ¿el agua de más del padre cabe en el fluido de fractura del hijo?

Regla fijada antes de calcular en el commit `1fa3b55` (`pipeline/balance_agua.py`, encabezado). Página escrita por `pipeline.balance_agua`; las cifras salen de `mart_balance_agua`.

## Pregunta

D2 dice que el corte de agua del padre sube cuando un hijo a menos de 1 km se fractura. Si esa agua es fluido de fractura del hijo que llega por las fracturas, su volumen en los primeros meses tiene que caber en lo que el hijo inyectó. Esta prueba compara el agua de más del padre (contra su propia base y contra los controles de D2) con el agua de fractura del hijo (`dim_fractura_pozo.agua_m3`). Solo puede descartar el origen por volumen: no hay trazadores ni química en el dato público.

## Resultado

Veredicto con la ventana de 3 meses (el mes del golpe y los dos siguientes): **cabe en el fluido del hijo**.

- Agua de más por padre (ATT): 1.040 m³ (IC 95% 376 a 1.867), con 443 padres tratados, 1.960 controles y 113 celdas.
- Agua de fractura media del hijo de esos padres: 59.790 m³.
- Fracción recuperada en el padre: 1,7 % (IC 95% 0,6 a 3,1 %).
- Cobertura del agua de fractura del hijo entre los tratados de D2 con volumen: 100,0 %.
- El extremo alto del IC queda debajo del 5 %: el padre recibe una parte chica del fluido del hijo.

## Todas las ventanas

| Meses | Tratados | Controles | Agua de más (m³) | IC 95% | Fluido del hijo (m³) | Fracción (%) | IC 95% | Mediana por padre (%) |
|---|---|---|---|---|---|---|---|---|
| 3 | 443 | 1.960 | 1.040 | 376 a 1.867 | 59.790 | 1,7 | 0,6 a 3,1 | 0,7 |
| 6 | 442 | 1.926 | 2.606 | 1.451 a 4.295 | 59.842 | 4,4 | 2,4 a 7,1 | 2,3 |
| 12 | 434 | 1.880 | 4.571 | 2.023 a 7.895 | 59.631 | 7,7 | 3,5 a 13,4 | 4,8 |

Solo la ventana de 3 meses da veredicto; las de 6 y 12 se publican sin veredicto. La mediana por padre (su agua de más menos la media de los controles de su celda, sobre el fluido de su hijo) no tiene IC y no depende de los padres de mucha agua.

## Cómo leerlo

- "Cabe en el fluido del hijo" es compatible, no probado: el mismo volumen podría ser agua de la formación.
- Un hijo puede golpear a varios padres; cada padre se compara con el fluido entero de su hijo, así que la fracción es por padre, no la parte del fluido del hijo que vuelve sumando todos sus padres.
- El agua de más se mide por día calendario, con la base de los meses -6 a -4 de D3, y un mes sin fila deja al pozo afuera de la ventana.
