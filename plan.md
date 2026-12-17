# plan.md — Área 4: Geociencias y SIG

## Repo
- Nombre: geociencias-sig
- Carpeta local: C:\Users\jorge\Documents\geociencias-sig
- Objetivo: geofísica aplicada (magnetometría, gravimetría, radar de hielo, sismología, polarización inducida), teledetección y SIG profesional (QGIS, ArcGIS, PostGIS) con datos públicos.
- Un .venv y un requirements.txt con versiones exactas por subcarpeta (Python 3.12).
- Repo dinámico: se suman proyectos y contingencias en cualquier momento.

## Proyectos (subcarpetas)
| # | Subcarpeta | Datos públicos | Herramientas | Método propio |
|---|---|---|---|---|
| 1 | mapocho-satelital | Sentinel-2 L2A (Earth Search), ríos de OpenStreetMap | Python (pystac-client, rasterio, geopandas), R (dplyr, ggplot2) | Índices espectrales por tramo, 2026 contra 2019-2025 |
| 2 | anomalias-magneticas-gravimetricas-antartica | ADMAP-2, AntGG2021, BEDMAP3 | Python (xarray, verde, harmonica, PyGMT), R (terra, sf, tmap) | Continuación ascendente y derivada vertical por FFT en C++ |
| 3 | mapa-interactivo-antartica-qgis-arcgis | Salidas del proyecto 2 + Quantarctica | QGIS, ArcGIS Online Instant App | — |
| 4 | sismicidad-chile-gutenberg-richter | Catálogo USGS / CSN | Python, R | Valor b por máxima verosimilitud + bootstrap en C++ |
| 5 | espesor-hielo-radar-cresis | CReSIS / Operation IceBridge | Python, QGIS | Conversión tiempo-profundidad y picking del lecho |
| 6 | polarizacion-inducida-modelo-directo | Sintéticos (modelo Cole-Cole) | Python (SimPEG), R | Ajuste Cole-Cole con Levenberg-Marquardt en C++ |
| 7 | api-geoespacial-fastapi-postgis | Capas de los proyectos 1 a 4 | FastAPI, PostgreSQL + PostGIS, GDAL | — |

## Estructura de cada subcarpeta
- README.md, requirements.txt, .gitignore
- python/ o notebooks/
- R/
- cpp/ (cuando aplique)
- datos/ (los crudos pesados no se suben)
- figuras/

## Raíz
- README.md con una fila por proyecto
- plan.md
- .gitignore

## Reglas
- Toda la matemática en LaTeX formal, con ecuaciones en bloque.
- Mapas: archivo fuente + capturas + link en vivo.
- Cada proyecto se cierra con commit y su fila en el README raíz.