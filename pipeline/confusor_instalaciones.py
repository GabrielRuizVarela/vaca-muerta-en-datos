"""Instalaciones compartidas (X2): explica la suba del corte de agua de D2 que padre e hijo compartan instalaciones de superficie?

Se corre despues de pipeline.causal (lee mart_causal_veredicto):  uv run python -m pipeline.confusor_instalaciones

REGLA FIJADA ANTES DE CALCULAR (2026-11-30, chequeo de robustez de D2 pedido por el owner en T72 y por el consejo de Fable
sobre confusores: un padre y un hijo del mismo operador pueden compartir bateria, separador, linea de conduccion o planta
de tratamiento de agua; si el agua del hijo, su flowback o un cambio de la instalacion se asigna al padre en la medicion
compartida, el corte de agua del padre sube sin que el hijo lo toque bajo tierra). Este commit trae solo la regla, las
constantes y el veredicto; no se conto ningun par por operador ni se estimo ningun efecto. Si algo resulta ambiguo al
construirlo, se corrige en un commit nuevo que lo diga (un parrafo "ACLARACION"), nunca despues de ver una cifra.

1. Lo que se conocia al fijarla. D2: ATT_W +13,8 puntos con 447 tratados (mart_causal_veredicto). Que D2 "sin cada operador
   grande" sigue sobre cero (causal_profundo). Nada de cuantos padres tienen hijos de otro operador.

2. Hipotesis. Dos operadores distintos no comparten instalaciones de superficie. Si la suba de D2 viene de la medicion o
   el manejo compartido en superficie, los padres cuyo hijo es de otro operador no tienen que mostrarla.

3. Operador. El de int_pozo_ubicacion (D["operador"] de pipeline.causal.cargar), comparado en mayusculas y sin espacios al
   borde. "Sin dato" o vacio es desconocido.

4. Clase de cada tratado de una celda de D2 con mes de golpe g. Sus hijos son todos los pozos de SQL_GOLPES (pipeline.causal)
   con golpe en g a menos de KM_TRATADO (1 km) del padre: los mismos que lo hacen tratado. Clase:
   * OTRO si el operador del padre se conoce y el de todos sus hijos se conoce y es distinto del suyo;
   * MISMO si el operador del padre se conoce y todos sus hijos son de ese operador;
   * MEZCLA si tiene hijos de los dos tipos; DESCONOCIDO si el padre o algun hijo no tiene operador.
   Los controles no tienen hijo en la ventana: se quedan todos los de la celda, como en los subgrupos de causal_profundo
   (celdas_por_mascara).

5. Cortes (todos con las celdas de D2 de causal_exposicion.preparar, los sorteos W de D3 y dW con k = 0, como D2):
   (a) ATT_W OTRO: D2 con solo los tratados OTRO. Es la cifra del veredicto.
   (b) ATT_W MISMO: D2 con solo los tratados MISMO (el complemento). Sin veredicto.
   Las celdas que quedan sin tratados o con menos de MIN_CONTROLES_CELDA controles salen, como en D2.

6. Veredicto (`veredicto_x2(n_otro, bajo, alto, att_d2, d2_bajo)`, en este orden):
   * V_SIN_MUESTRA si n_otro (tratados de (a) con dW en celdas con controles) < MIN_OTRO = 50 (el minimo de un subgrupo
     por operador, MIN_TRATADOS_OPERADOR);
   * V_NO_EXPLICA = "no lo explica" si el IC bajo de (a) > UMBRAL_AGUA_PP (2 puntos: excluye cero) y su IC alto >= el IC
     bajo de D2 (los intervalos se tocan);
   * V_EXPLICA = "lo explica" si el IC alto de (a) < FRACCION_CURA (0,5) x att_d2;
   * V_EN_PARTE = "lo explica en parte" si el IC bajo de (a) > UMBRAL_AGUA_PP pero su IC alto queda bajo el IC bajo de D2;
   * V_NO_FIRME en otro caso.
   att_d2 y su IC se leen de mart_causal_veredicto en la corrida, nunca escritos a mano.

7. Lo que se publica en cualquier caso. La pagina wiki/hallazgos/confusor_instalaciones.md, generada por el modulo, con el
   veredicto, (a), (b), el ATT_W de D2 con que se compara y las cuentas de tratados por clase. Una frase en el paper, en la
   robustez de D2, cita el veredicto. Marts: `mart_confusor_instalaciones` (parte, corte, n, est, ic) y
   `mart_confusor_instalaciones_veredicto` (columnas de causal_exposicion.COLS_VEREDICTO).

8. Pruebas multiples. X2 es un chequeo de robustez de D2, no una hipotesis nueva: no entra en
   pipeline.inferencia.FAMILIA_CONFIRMATORIA y no cambia el k de Holm.

9. Lo que no dice. El operador es el titular declarado hoy, no el de la fecha del golpe; dos operadores pueden compartir una
   planta de tratamiento por contrato, y eso no se ve. Los pares de otro operador estan casi siempre en el borde entre dos
   areas: si (a) difiere de D2, puede ser por la ubicacion y no por la instalacion.
"""
from __future__ import annotations

from pipeline.causal import MIN_TRATADOS_OPERADOR, UMBRAL_AGUA_PP, V_NO_FIRME, V_SIN_MUESTRA
from pipeline.causal_profundo import FRACCION_CURA

# ---- regla fijada (no cambiar despues de ver cifras)
MIN_OTRO = MIN_TRATADOS_OPERADOR
DISENO_X2 = "X2"
OTRO, MISMO, MEZCLA, DESCONOCIDO = "otro", "mismo", "mezcla", "desconocido"

V_EXPLICA = "lo explica"
V_NO_EXPLICA = "no lo explica"
V_EN_PARTE = "lo explica en parte"


def veredicto_x2(n_otro: int, bajo: float, alto: float, att_d2: float, d2_bajo: float) -> str:
    """Veredicto de X2 en el orden de la regla (punto 6)."""
    if n_otro < MIN_OTRO:
        return V_SIN_MUESTRA
    if bajo > UMBRAL_AGUA_PP and alto >= d2_bajo:
        return V_NO_EXPLICA
    if alto < FRACCION_CURA * att_d2:
        return V_EXPLICA
    if bajo > UMBRAL_AGUA_PP:
        return V_EN_PARTE
    return V_NO_FIRME
