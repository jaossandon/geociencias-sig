"""
06_mapa_relieve.py
Mapa del cambio entre la imagen "antes" (13-11-2026) y "después" (28-11-2026),
pintado sobre el relieve del terreno.

Relieve: sombreado calculado aquí mismo a partir del modelo de elevación
Copernicus DEM GLO-30 (30 m). Para un sol con azimut phi y altura theta,
con pendiente s y orientación a de cada celda:

    sombreado = cos(theta) cos(s) + sin(theta) sin(s) cos(phi - a)

Cambio: Delta = indice_despues - indice_antes, solo en píxeles válidos de ambas fechas.
A Delta se le resta su mediana en toda la imagen: así un cambio general de la
escena (atmósfera, iluminación, vegetación) queda en cero y lo que se ve en
rojo o azul es un cambio LOCAL, mayor o menor que el del resto del paisaje.

Entradas: datos/tramos.geojson, datos/mediciones.csv
Salida  : figuras/mapa_relieve.png
"""

import comun  # primero, para corregir PROJ_LIB

import importlib

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import planetary_computer
import pystac_client
import rasterio
from matplotlib.colors import TwoSlopeNorm
from rasterio.warp import Resampling, reproject

medir = importlib.import_module("02_medir")
imagenes = importlib.import_module("03_imagenes")

AZIMUT_SOL = 315        # grados, desde el norte (luz desde el noroeste)
ALTURA_SOL = 40         # grados sobre el horizonte
EXAGERACION = 2.0       # exageración vertical del relieve


def sombreado(z, tam_celda, azimut=AZIMUT_SOL, altura=ALTURA_SOL, exag=EXAGERACION):
    """Sombreado del terreno (hillshade) con diferencias finitas centradas."""
    dz_dy, dz_dx = np.gradient(z * exag, tam_celda)
    pendiente = np.arctan(np.hypot(dz_dx, dz_dy))
    orientacion = np.arctan2(-dz_dx, dz_dy)
    phi = np.deg2rad(360 - azimut + 90)
    theta = np.deg2rad(altura)
    s = (np.sin(theta) * np.cos(pendiente)
         + np.cos(theta) * np.sin(pendiente) * np.cos(phi - orientacion))
    return np.clip(s, 0, 1)


def leer_dem(caja, transform, crs, forma):
    """Lee el DEM Copernicus y lo lleva a la misma grilla de 10 m de Sentinel-2."""
    catalogo = pystac_client.Client.open(comun.URL_STAC, modifier=planetary_computer.sign_inplace)
    items = list(catalogo.search(collections=["cop-dem-glo-30"], bbox=caja).items())
    destino = np.full(forma, np.nan, dtype="float32")
    for item in items:
        with rasterio.open(item.assets["data"].href) as src:
            parcial = np.full(forma, np.nan, dtype="float32")
            reproject(rasterio.band(src, 1), parcial, dst_transform=transform, dst_crs=crs,
                      dst_nodata=np.nan, resampling=Resampling.bilinear)
        destino = np.where(np.isnan(destino), parcial, destino)
    return destino


def calcular_indices(datos):
    valida = ~np.isin(datos["SCL"], comun.SCL_MALAS)
    ndti = medir.indice(datos["B04"], datos["B03"])
    with np.errstate(divide="ignore", invalid="ignore"):
        fe = datos["B04"] / datos["B02"]
    return {"ndti": np.where(valida, ndti, np.nan), "fe": np.where(valida, fe, np.nan)}


def barra_escala(ax, largo_m=5000):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x = x0 + 0.05 * (x1 - x0)
    y = y0 + 0.05 * (y1 - y0)
    ax.plot([x, x + largo_m], [y, y], color="black", lw=3, solid_capstyle="butt")
    ax.text(x + largo_m / 2, y + 0.015 * (y1 - y0), f"{largo_m // 1000} km",
            ha="center", va="bottom", fontsize=9)


def flecha_norte(ax):
    ax.annotate("N", xy=(0.95, 0.95), xytext=(0.95, 0.85), xycoords="axes fraction",
                ha="center", va="center", fontsize=11, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.5))


if __name__ == "__main__":
    tabla = pd.read_csv(comun.DATOS / "mediciones.csv", parse_dates=["fecha"])
    tramos = gpd.read_file(comun.DATOS / "tramos.geojson")
    oeste, sur, este, norte = tramos.total_bounds
    m = medir.MARGEN_GRADOS
    caja = (oeste - m, sur - m, este + m, norte + m)

    id_antes, id_despues = imagenes.elegir_escenas(tabla)
    catalogo = pystac_client.Client.open(comun.URL_STAC, modifier=planetary_computer.sign_inplace)
    coleccion = catalogo.get_collection(comun.COLECCION)

    datos_a, transform, crs, forma = medir.leer_grilla(coleccion.get_item(id_antes), caja)
    datos_d, _, _, _ = medir.leer_grilla(coleccion.get_item(id_despues), caja)
    ind_a, ind_d = calcular_indices(datos_a), calcular_indices(datos_d)

    dem = leer_dem(caja, transform, crs, forma)
    relieve = sombreado(np.nan_to_num(dem, nan=np.nanmean(dem)), transform.a)

    extension = [transform.c, transform.c + transform.a * forma[1],
                 transform.f + transform.e * forma[0], transform.f]
    tramos_crs = tramos.to_crs(crs)

    paneles = [("ndti", "Cambio local de turbidez (NDTI)", 0.15),
               ("fe", "Cambio local de color rojizo (B04/B02)", 0.5)]
    fig, ejes = plt.subplots(1, 2, figsize=(15, 8.5), constrained_layout=True)
    for ax, (k, titulo, lim) in zip(ejes, paneles):
        delta = ind_d[k] - ind_a[k]
        cambio_general = np.nanmedian(delta)
        delta = delta - cambio_general
        print(f"{k}: cambio general de la escena = {cambio_general:+.3f} (restado)")
        ax.imshow(relieve, extent=extension, cmap="gray", vmin=0, vmax=1)
        ax.contour(np.flipud(dem), levels=np.arange(1000, 5000, 250), colors="white",
                   linewidths=0.3, alpha=0.5, extent=extension)
        im = ax.imshow(delta, extent=extension, cmap="RdBu_r",
                       norm=TwoSlopeNorm(vcenter=0, vmin=-lim, vmax=lim), alpha=0.7)
        tramos_crs.boundary.plot(ax=ax, color="black", linewidth=0.7)
        imagenes.rotular(ax, tramos_crs, "black")
        ax.set_title(titulo, fontsize=12)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel("")
        ax.set_ylabel("")
        barra_escala(ax)
        flecha_norte(ax)
        fig.colorbar(im, ax=ax, orientation="horizontal", shrink=0.6, pad=0.02)

    fecha_a = coleccion.get_item(id_antes).datetime
    fecha_d = coleccion.get_item(id_despues).datetime
    fig.suptitle(f"Cambio entre el {fecha_a:%d-%m-%Y} y el {fecha_d:%d-%m-%Y} respecto del cambio general "
                 "de la escena, sobre el relieve (Copernicus DEM, curvas cada 250 m)", fontsize=14)

    salida = comun.FIGURAS / "mapa_relieve.png"
    fig.savefig(salida, dpi=150)
    print(f"Elevación: {np.nanmin(dem):.0f} a {np.nanmax(dem):.0f} m")
    print(f"Guardado: {salida.relative_to(comun.RAIZ)}")