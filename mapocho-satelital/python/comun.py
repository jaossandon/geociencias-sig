"""
comun.py
Configuración común del proyecto mapocho-satelital:
zona de estudio, búsqueda de imágenes Sentinel-2 L2A y lectura de bandas.

Fuente de imágenes: Microsoft Planetary Computer (catálogo STAC público, sin cuenta).
"""

import os
from pathlib import Path

# PostgreSQL/PostGIS define PROJ_LIB apuntando a su propia base de proyecciones,
# que no es compatible con rasterio. Se quita solo para este programa.
os.environ.pop("PROJ_LIB", None)
os.environ.pop("PROJ_DATA", None)

import numpy as np
import planetary_computer
import pystac_client
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

# ---------------------------------------------------------------------------
# Rutas del proyecto
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
FIGURAS = RAIZ / "figuras"
DATOS.mkdir(exist_ok=True)
FIGURAS.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Zona de estudio (lon/lat WGS84: oeste, sur, este, norte)
# ---------------------------------------------------------------------------
CAJA = (-70.45, -33.40, -70.22, -33.10)          # cuenca alta del Mapocho
SECTOR_MINA = (-70.36, -33.25, -70.22, -33.10)   # sector de Los Bronces (aprox.)
CUADRO = "19HCD"                                 # cuadro MGRS de Sentinel-2

# Fecha de inicio de las descargas
FECHA_EVENTO = "2026-11-25"

# ---------------------------------------------------------------------------
# Catálogo de imágenes
# ---------------------------------------------------------------------------
URL_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLECCION = "sentinel-2-l2a"

# Clases de la capa SCL (Scene Classification):
# 0 sin datos, 1 saturado, 3 sombra de nube, 8 y 9 nubes, 10 cirros, 11 nieve
SCL_NUBES = [0, 1, 3, 8, 9, 10]
SCL_MALAS = SCL_NUBES + [11]   # para medir el agua también se descarta la nieve


def abrir_catalogo():
    """Abre el catálogo STAC firmando las URL automáticamente."""
    return pystac_client.Client.open(
        URL_STAC, modifier=planetary_computer.sign_inplace
    )


def buscar_imagenes(desde, hasta, max_nubes=60, caja=CAJA):
    """
    Busca imágenes Sentinel-2 L2A del cuadro 19HCD entre dos fechas.

    Parámetros
    ----------
    desde, hasta : str  fechas 'AAAA-MM-DD'
    max_nubes    : float  porcentaje máximo de nubes de la escena completa

    Devuelve una lista de items ordenada por fecha.
    """
    catalogo = abrir_catalogo()
    busqueda = catalogo.search(
        collections=[COLECCION],
        bbox=caja,
        datetime=f"{desde}/{hasta}",
        query={"eo:cloud_cover": {"lt": max_nubes}},
    )
    # Se filtra por el nombre de la escena porque algunas no traen el cuadro como propiedad
    items = [it for it in busqueda.items() if f"_T{CUADRO}_" in it.id]
    return sorted(items, key=lambda it: it.datetime)


def _desplazamiento(item):
    """
    Desde la línea base de procesamiento 04.00 (enero de 2022) los valores
    digitales traen un desplazamiento de +1000 que hay que restar.
    """
    linea_base = float(item.properties.get("s2:processing_baseline", "0"))
    return 1000 if linea_base >= 4.0 else 0


def leer_banda(item, banda, caja=CAJA):
    """
    Lee una banda recortada a la caja indicada.

    Devuelve
    --------
    datos     : np.ndarray  reflectancia (0 a 1) o clase SCL (enteros)
    transform : Affine      georreferencia del recorte
    crs       : CRS         sistema de coordenadas (UTM 19S)
    """
    href = item.assets[banda].href
    with rasterio.open(href) as src:
        limites = transform_bounds("EPSG:4326", src.crs, *caja)
        ventana = from_bounds(*limites, transform=src.transform).round_offsets().round_lengths()
        datos = src.read(1, window=ventana)
        transform = src.window_transform(ventana)
        crs = src.crs

    if banda == "SCL":
        return datos, transform, crs

    reflectancia = (datos.astype("float32") - _desplazamiento(item)) / 10000.0
    reflectancia[datos == 0] = np.nan
    return reflectancia, transform, crs


def mascara_valida(item, caja=CAJA):
    """
    Máscara booleana de píxeles válidos (sin nubes, sombras ni nieve),
    a 10 m, a partir de la capa SCL (20 m).
    """
    scl, _, _ = leer_banda(item, "SCL", caja)
    valida = ~np.isin(scl, SCL_MALAS)
    # SCL viene a 20 m: se repite cada píxel 2x2 para llevarla a 10 m
    return np.kron(valida, np.ones((2, 2), dtype=bool))


def cobertura_y_despeje(item, caja=CAJA):
    """
    Devuelve dos porcentajes dentro de la caja:
    - cobertura: píxeles con datos (una pasada puede cubrir solo parte de la caja)
    - despejado: píxeles sin nubes ni sombras, sobre los que tienen datos
      (la nieve cuenta como despejado)
    """
    scl, _, _ = leer_banda(item, "SCL", caja)
    con_datos = scl != 0
    cobertura = 100.0 * np.mean(con_datos)
    if not con_datos.any():
        return cobertura, 0.0
    despejado = 100.0 * np.mean(~np.isin(scl[con_datos], SCL_NUBES))
    return cobertura, despejado


if __name__ == "__main__":
    # Prueba rápida: imágenes desde el 20 de noviembre de 2026
    items = buscar_imagenes("2026-11-20", "2026-12-17")
    print(f"Imágenes encontradas: {len(items)}")
    for it in items:
        cobertura, despejado = cobertura_y_despeje(it)
        print(
            f"{it.datetime:%Y-%m-%d}  "
            f"cobertura de la caja: {cobertura:5.1f} %  "
            f"despejado: {despejado:5.1f} %"
        )