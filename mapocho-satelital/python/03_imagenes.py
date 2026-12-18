"""
03_imagenes.py
Figura antes / después del inicio de las descargas (25-11-2026):
color verdadero y mapa de turbidez (NDTI) con los tramos dibujados encima.

Elige sola las imágenes, usando datos/mediciones.csv:
- después: la imagen desde el 25-11-2026 con más píxeles válidos en el San Francisco
- antes  : la mejor imagen de 2026 anterior al evento; si no hay, la mejor de 2025

Salida: figuras/antes_despues.png
"""

import comun  # primero, para corregir PROJ_LIB

import importlib

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pystac_client
import planetary_computer

medir = importlib.import_module("02_medir")


def mejor_escena(tabla):
    """Escena con mayor porcentaje válido en el tramo afectado."""
    sf = tabla[(tabla["tramo"] == "san_francisco") & tabla["ndti"].notna()]
    if sf.empty:
        return None
    return sf.sort_values(["pct_valido", "fecha"], ascending=[False, False]).iloc[0]["escena"]


def elegir_escenas(tabla):
    evento = pd.Timestamp(comun.FECHA_EVENTO)
    despues = mejor_escena(tabla[tabla["fecha"] >= evento])
    antes = mejor_escena(tabla[(tabla["anio"] == 2026) & (tabla["fecha"] < evento)])
    if antes is None:
        antes = mejor_escena(tabla[tabla["anio"] == 2025])
    if despues is None or antes is None:
        raise RuntimeError("No hay imágenes válidas suficientes para la figura.")
    return antes, despues


def color_verdadero(datos, techo=0.25, gamma=1.6):
    """
    Composición RGB (B04, B03, B02). Se escala con un techo fijo de reflectancia
    para que la nieve (muy brillante) no oscurezca el resto, y se aclara con gamma.
    """
    rgb = np.dstack([datos["B04"], datos["B03"], datos["B02"]])
    rgb = np.clip(np.nan_to_num(rgb) / techo, 0, 1)
    return rgb ** (1 / gamma)


NOMBRES = {"san_francisco": "San Francisco", "molina": "Molina", "mapocho": "Mapocho"}


def rotular(ax, tramos_crs, color):
    """Escribe el nombre de cada río en un punto de su tramo."""
    for _, fila in tramos_crs.iterrows():
        p = fila.geometry.representative_point()
        ax.annotate(NOMBRES.get(fila["tramo"], fila["tramo"]), (p.x, p.y),
                    xytext=(6, 6), textcoords="offset points",
                    color=color, fontsize=10, fontweight="bold")


if __name__ == "__main__":
    tabla = pd.read_csv(comun.DATOS / "mediciones.csv", parse_dates=["fecha"])
    tramos = gpd.read_file(comun.DATOS / "tramos.geojson")
    oeste, sur, este, norte = tramos.total_bounds
    m = medir.MARGEN_GRADOS
    caja = (oeste - m, sur - m, este + m, norte + m)

    id_antes, id_despues = elegir_escenas(tabla)
    catalogo = pystac_client.Client.open(comun.URL_STAC, modifier=planetary_computer.sign_inplace)
    coleccion = catalogo.get_collection(comun.COLECCION)

    fig, ejes = plt.subplots(2, 2, figsize=(12, 11), constrained_layout=True)
    for col, id_escena in enumerate([id_antes, id_despues]):
        item = coleccion.get_item(id_escena)
        datos, transform, crs, forma = medir.leer_grilla(item, caja)
        extension = [transform.c, transform.c + transform.a * forma[1],
                     transform.f + transform.e * forma[0], transform.f]
        ndti = medir.indice(datos["B04"], datos["B03"])
        tramos_crs = tramos.to_crs(crs)
        bordes = tramos_crs.boundary
        titulo = "Antes" if col == 0 else "Después"

        ax = ejes[0, col]
        ax.imshow(color_verdadero(datos), extent=extension)
        bordes.plot(ax=ax, color="yellow", linewidth=0.8)
        rotular(ax, tramos_crs, "yellow")
        ax.set_title(f"{titulo}: {item.datetime:%d-%m-%Y} (color verdadero)")

        ax = ejes[1, col]
        im = ax.imshow(ndti, extent=extension, cmap="RdYlBu_r", vmin=-0.3, vmax=0.3)
        bordes.plot(ax=ax, color="black", linewidth=0.8)
        rotular(ax, tramos_crs, "black")
        ax.set_title(f"{titulo}: {item.datetime:%d-%m-%Y} (NDTI, turbidez)")

    for ax in ejes.flat:
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel("")
        ax.set_ylabel("")
    fig.colorbar(im, ax=ejes[1, :], shrink=0.8, label="NDTI = (B04 - B03) / (B04 + B03)")
    fig.suptitle("Río San Francisco, Molina y Mapocho: antes y después del 25-11-2026", fontsize=14)

    salida = comun.FIGURAS / "antes_despues.png"
    fig.savefig(salida, dpi=150)
    print(f"Antes  : {id_antes}")
    print(f"Después: {id_despues}")
    print(f"Guardado: {salida.relative_to(comun.RAIZ)}")