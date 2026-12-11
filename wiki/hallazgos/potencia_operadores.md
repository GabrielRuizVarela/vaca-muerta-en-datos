# Potencia del corte de agua sin YPF

En D6 ([causal_profundo.md](causal_profundo.md)) el corte de agua de D2 sin los pozos de YPF incluye el cero. Esta página pregunta si eso es un nulo o falta de potencia: el efecto mínimo detectable (MDE) del mismo estimador, con la misma muestra y los mismos sorteos.

## Cómo se lee

La regla se fijó en el commit `c62e359` (2026-11-30), antes de calcular el error estándar; el texto está en `pipeline/potencia_operadores.py`. El MDE al 80% de potencia con alfa 0,05 de dos colas es 2,80 veces el desvío estándar de los sorteos bootstrap. Hay falta de potencia si el MDE supera el corte de agua de D2 en la muestra completa; si no lo supera y el IC incluye el cero, es un nulo informativo.

## Resultado

**Sin YPF: 7,1 puntos (IC 95% -0,6 a 18,1, 129 tratados), MDE al 80% 13,5 puntos, contra 13,8 de D2. Veredicto: nulo informativo: un efecto del tamaño del de la cuenca se habría visto.**

| Corte | Tratados | Controles | Estimación (puntos) | IC 95% | Desvío bootstrap | MDE 80% | D2 | Potencia para D2 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| sin YPF | 129 | 449 | 7,1 | -0,6 a 18,1 | 4,8 | 13,5 | 13,8 | 82% |

## Qué no prueba

- El MDE supone un estimador cerca de normal; el bootstrap por bloques puede ser asimétrico, como su IC percentil.
- Es una lectura de potencia sobre un solo corte, después de conocer su IC, no una prueba nueva.
- El margen entre el MDE y D2 es chico: un efecto bastante menor que el de la cuenca no se habría visto.
