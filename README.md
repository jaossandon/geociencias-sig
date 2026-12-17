# Geociencias y SIG

Repositorio de geofísica aplicada, teledetección y sistemas de información geográfica con datos públicos. Cada proyecto vive en su propia subcarpeta, con su entorno, sus datos y su documentación.

**Lenguajes y herramientas:** Python, R, C++, SQL, QGIS, ArcGIS Online, PostgreSQL + PostGIS, GDAL.

## Proyectos

| Proyecto | Tema | Datos | Herramientas |
|---|---|---|---|
| [mapocho-satelital](mapocho-satelital/) | Cambios en el río San Francisco y el Mapocho asociados a descargas mineras (nov-dic 2026) | Sentinel-2 L2A, OpenStreetMap | Python, R |

## Próximos proyectos

- Anomalías magnéticas y gravimétricas de la Antártica (ADMAP-2, AntGG2021, BEDMAP3)
- Mapa interactivo de la Antártica en QGIS y ArcGIS Online
- Sismicidad de Chile y ley de Gutenberg-Richter
- Espesor de hielo con radar aerotransportado (CReSIS / IceBridge)
- Polarización inducida: modelo directo Cole-Cole
- API geoespacial con FastAPI y PostGIS

## Organización de cada proyecto

```
<proyecto>/
├── README.md
├── requirements.txt
├── python/ o notebooks/
├── R/
├── cpp/
├── datos/
└── figuras/
```

## Autor

Jorge Álvarez Ossandón · [github.com/jaossandon](https://github.com/jaossandon)