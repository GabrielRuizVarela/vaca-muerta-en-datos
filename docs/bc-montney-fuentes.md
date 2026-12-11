# Columbia Británica (Montney): fuentes y preguntas abiertas de la fase 1

La tercera cuenca de la replicación, por la decisión D161 del dueño (respuesta "b", 2026-11-29): se arma la cuenca y se publican tablas y figuras derivadas, nunca los archivos crudos. La regla de la replicación se fijó en `b13c00e` (`pipeline/bc/__init__.py`, entrada en `docs/reglas-fijadas.md`) antes de calcular ninguna brecha, índice o caudal relativo de BC. Esta página solo cuenta filas, pozos, etapas, relevamientos y pads; la replicación es la fase 2.

## Fuentes y términos

BC Energy Regulator (BCER, antes BCOGC), archivos masivos sin cuenta en `https://iris.bcogc.ca/download/`, bajados con `curl -C -` por `pipeline/bc/ingest.py`:

| Archivo | Miembros que se usan | Tamaño del zip |
|---|---|---:|
| `prod_csv.zip` | `zone_prd_2007_to_2015.csv`, `zone_prd_2016_to_2024.csv`, `zone_prd_2025_to_present.csv` | 124 MB |
| `hydraulic_fracture_csv.zip` | `hydraulic_fracture.csv`, `readme.txt` | 14 MB |
| `dir_survey_csv.zip` | `dir_survey.csv` | 39 MB |
| `drill_csv.zip` | `wells.csv`, `codes.csv` | 46 MB |

Términos (`https://www.bc-er.ca/terms/`): el material es del Province of British Columbia y "may not be reproduced or redistributed without the prior written permission of the Province". Por eso `data/bc/` está en `.gitignore` y en `scripts/no_publicar.txt`, no va a ninguna release y cada corrida lo baja de la fuente; el manifiesto (`data/bc/raw/manifest.json`) guarda por archivo la URL, los bytes, el sha256, la fecha, el enlace a los términos y `redistribuible: false`. El zip de fracturas trae además logs de un servidor de BCER: la ingesta extrae solo los miembros de la tabla.

## Respuestas a las preguntas abiertas

Cifras del armado del 2026-11-29 (`uv run python -m pipeline.bc.build`, archivos de BCER con historia al 2026-11-10 y producción al 2026-11-01).

1. **Coordenadas.** Están en los archivos: `wells.csv` (dentro de `drill_csv.zip`) trae latitud y longitud de superficie NAD83 (`Surf Nad83 Lat` como GGMMSSss, `Surf Nad83 Long` como GGGMMSSss, oeste). 39.874 de 39.964 pozos tienen coordenadas, y 8.435 de los 8.437 pozos con producción Montney/Doig. No hace falta derivarlas del UWI. La clave común de los cuatro archivos es el WA num (autorización del pozo), no el UWI.
2. **Filas de etapas: 179 mil o 863 mil.** `hydraulic_fracture.csv` tiene 179.470 filas, una por etapa, igual que el `readme.txt` del zip. Las 862.786 de la nota de investigación son la suma de los tres CSV del zip: 179.470 de fracturas, 106.691 de `perf.csv` y 576.623 de `perf_net_interval.csv` (más los encabezados). Las 179.470 etapas tienen fecha; son de 5.911 pozos y van de 2013 a 2026.
3. **Horizontal y largo de rama.** Desde `dir_survey.csv` (2.039.621 estaciones, 8.638 pozos): por evento de perforación, profundidad medida máxima menos mínima entre las estaciones con inclinación de al menos 80 grados; el largo del pozo es el máximo entre sus eventos. Horizontal con 457,2 m o más (los 1.500 ft de Colorado): 8.191 pozos en total y 7.095 de los pozos con producción Montney/Doig. Largo de rama de esos 7.095: percentiles 10, 50 y 90 de 1.454, 2.117 y 3.437 m. La marca `Directional Flag` de `wells.csv` no se usa.
4. **Pools.** Se quedan los códigos de formación cuya descripción en `codes.csv` dice MONTNEY o DOIG: 4900 DOIG, 4905 DOIG SAND, 4980 DOIG PHOSPHATE BEDS, 4990 BLUESKY-GETHING-MONTNEY, 4995 LOWER CHARLIE LAKE/MONTNEY, 4997 DOIG PHOSPHATE-MONTNEY y 5000 MONTNEY. Desde 2007 son 779.465 de 2.092.072 filas de producción, 778.000 pozo-mes y 8.437 pozos (7.528 con filas MONTNEY). El "petróleo" del warehouse es el líquido, petróleo más condensado: 5.818 pozos tienen algún mes con líquido; en la exploración, 306 pozos tenían petróleo y 5.516 condensado.
5. **Horizontales en pads.** Pads = ubicaciones de superficie a menos de 50 m (la regla de Colorado). Los 7.095 horizontales con producción Montney/Doig están en 1.323 pads; 6.857 (97%) están en pads de 2 o más y 6.539 en pads de 3 o más.

## Hasta los hijos (solo conteos)

| Paso | Pozos |
|---|---:|
| Pozos con etapas de fractura | 5.911 |
| Primera etapa entre 2018-07 y 2024-06 | 2.495 |
| De esos, con coordenadas y horizontales | 2.480 |
| De esos, con fecha dudosa (más de 30 días después de la primera producción) | 2 |
| De esos, sin líquido Montney/Doig (solo gas: 580; sin producción Montney/Doig: 19) | 599 |
| Hijos (regla fijada) | 1.879 |

No se armaron eventos, padres ni controles, y no se calculó ninguna brecha.

## No verificado

- Si el Province da permiso para redistribuir: no se pidió. Sin permiso, nada crudo sale de esta máquina ni de la corrida de CI.
- Si los datos están bajo la Open Government Licence de BC: no se pudo ver (`www2.gov.bc.ca` no respondió).
- `well_index.csv` y `well_index_by_location.zip` (un PDF) no se usan: `wells.csv` ya trae las coordenadas.
- Las distancias son entre ubicaciones de superficie: con ramas de 2 km la distancia de superficie no es la del tramo fracturado. Los desplazamientos norte y este del relevamiento permitirían ubicar la rama; no se usan en la regla.
