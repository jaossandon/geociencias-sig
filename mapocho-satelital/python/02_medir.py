"""
02_medir.py
Mide, en cada imagen Sentinel-2 de noviembre y diciembre (2019 a 2026),
índices espectrales dentro de cada tramo de río.

Índices (con las reflectancias de superficie rho_banda)
-------------------------------------------------------
NDWI   = (B03 - B08) / (B03 + B08)   agua abierta (McFeeters)
MNDWI  = (B03 - B11) / (B03 + B11)   agua, menos sensible a suelo y sombra (Xu)
NDTI   = (B04 - B03) / (B04 + B03)   turbidez: sube con sedimento en suspensión
FE     =  B04 / B02                  razón rojo/azul: sube con óxidos de hierro

Área de agua = número de píxeles con MNDWI > 0 x 100 m2 (píxel de 10 m).

Entrada : datos/tramos.geojson (de 01_tramos.py)
Salida  : datos/mediciones.csv
"""

import comun  # primero, para corregir PROJ_LIB

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

ANIOS = range(2019, 2027)
MESES = ("11-01", "12-31")       # noviembre y diciembre de cada año
MAX_NUBES_ESCENA = 80            # filtro grueso por escena
MIN_VALIDO = 50                  # % mínimo de píxeles válidos en el tramo
MARGEN_GRADOS = 0.01             # margen alrededor de los tramos
BANDAS = ["B02", "B03", "B04", "B08", "B11", "SCL"]


def leer_grilla(item, caja):
    """
    Lee todas las bandas en una misma grilla de 10 m.
    Las bandas de 20 m (B11 y SCL) se remuestrean por vecino más cercano.
    """
    datos = {}
    with rasterio.open(item.assets["B03"].href) as ref:
        limites = transform_bounds("EPSG:4326", ref.crs, *caja)
        ventana = from_bounds(*limites, transform=ref.transform).round_offsets().round_lengths()
        transform = ref.window_transform(ventana)
        forma = (int(ventana.height), int(ventana.width))
        crs = ref.crs
        limites_10m = rasterio.windows.bounds(ventana, ref.transform)

    for banda in BANDAS:
        with rasterio.open(item.assets[banda].href) as src:
            v = from_bounds(*limites_10m, transform=src.transform)
            arr = src.read(1, window=v, out_shape=forma, resampling=Resampling.nearest)
        if banda == "SCL":
            datos[banda] = arr
        else:
            r = (arr.astype("float32") - comun._desplazamiento(item)) / 10000.0
            r[arr == 0] = np.nan
            datos[banda] = r
    return datos, transform, crs, forma


def indice(a, b):
    """Índice normalizado (a - b) / (a + b), sin dividir por cero."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return (a - b) / (a + b)


def medir_escena(item, tramos_utm, caja):
    datos, transform, crs, forma = leer_grilla(item, caja)

    valida = ~np.isin(datos["SCL"], comun.SCL_MALAS)
    ndwi = indice(datos["B03"], datos["B08"])
    mndwi = indice(datos["B03"], datos["B11"])
    ndti = indice(datos["B04"], datos["B03"])
    with np.errstate(divide="ignore", invalid="ignore"):
        fe = datos["B04"] / datos["B02"]

    filas = []
    for _, tramo in tramos_utm.to_crs(crs).iterrows():
        dentro = geometry_mask([tramo.geometry], out_shape=forma, transform=transform, invert=True)
        n_total = int(dentro.sum())
        usar = dentro & valida
        n_validos = int(usar.sum())
        pct = 100.0 * n_validos / n_total if n_total else 0.0
        fila = {
            "fecha": item.datetime.date().isoformat(),
            "escena": item.id,
            "tramo": tramo["tramo"],
            "rol": tramo["rol"],
            "pct_valido": round(pct, 1),
            "n_pixeles": n_validos,
        }
        if pct >= MIN_VALIDO:
            fila.update(
                ndwi=float(np.nanmedian(ndwi[usar])),
                mndwi=float(np.nanmedian(mndwi[usar])),
                ndti=float(np.nanmedian(ndti[usar])),
                fe=float(np.nanmedian(fe[usar])),
                area_agua_ha=float(np.sum(mndwi[usar] > 0) * 100 / 10_000),
            )
        filas.append(fila)
    return filas


if __name__ == "__main__":
    tramos = gpd.read_file(comun.DATOS / "tramos.geojson")
    oeste, sur, este, norte = tramos.total_bounds
    caja = (oeste - MARGEN_GRADOS, sur - MARGEN_GRADOS, este + MARGEN_GRADOS, norte + MARGEN_GRADOS)
    tramos_utm = tramos.to_crs("EPSG:32719")

    filas = []
    for anio in ANIOS:
        items = comun.buscar_imagenes(f"{anio}-{MESES[0]}", f"{anio}-{MESES[1]}",
                                      max_nubes=MAX_NUBES_ESCENA, caja=caja)
        print(f"{anio}: {len(items)} imágenes")
        for item in items:
            try:
                nuevas = medir_escena(item, tramos_utm, caja)
            except Exception as error:   # una escena dañada no detiene el proceso
                print(f"  {item.id}: error {error}")
                continue
            filas.extend(nuevas)
            resumen = "  ".join(f"{f['tramo']} {f['pct_valido']:5.1f}%" for f in nuevas)
            print(f"  {item.datetime:%Y-%m-%d}  {resumen}")

    tabla = pd.DataFrame(filas)
    tabla["fecha"] = pd.to_datetime(tabla["fecha"])
    tabla["anio"] = tabla["fecha"].dt.year
    tabla["periodo"] = np.where(tabla["fecha"] >= comun.FECHA_EVENTO, "evento", "referencia")
    tabla.to_csv(comun.DATOS / "mediciones.csv", index=False)

    utiles = tabla.dropna(subset=["ndti"])
    print(f"\nMediciones totales: {len(tabla)}  |  con datos válidos: {len(utiles)}")
    print(utiles.groupby(["periodo", "tramo"])[["ndwi", "mndwi", "ndti", "fe"]].median().round(3))
    print("\nGuardado: datos/mediciones.csv")