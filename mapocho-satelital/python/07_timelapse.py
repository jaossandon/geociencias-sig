"""
07_timelapse.py
Timelapse animado (GIF) del río San Francisco en color verdadero:
las mejores imágenes de noviembre y diciembre de cada año, 2019 a 2026.

Usa datos/mediciones.csv para elegir solo imágenes con al menos 90 % de
píxeles válidos en el San Francisco (máximo 3 por año, para que el GIF pese menos de 10 MB).

Salida: figuras/timelapse_san_francisco.gif
"""

import comun  # primero, para corregir PROJ_LIB

import importlib

import geopandas as gpd
import numpy as np
import pandas as pd
import planetary_computer
import pystac_client
from PIL import Image, ImageDraw, ImageFont
from rasterio.features import geometry_mask

medir = importlib.import_module("02_medir")
imagenes = importlib.import_module("03_imagenes")

MIN_VALIDO = 90
POR_ANIO = 3
REDUCCION = 3              # 1 píxel del GIF = 3 x 3 píxeles de 10 m (30 m)
MS_POR_CUADRO = 700
MARGEN = 0.01


def elegir(tabla):
    sf = tabla[(tabla["tramo"] == "san_francisco") & (tabla["pct_valido"] >= MIN_VALIDO)
               & tabla["ndti"].notna()]
    sf = sf.sort_values("pct_valido", ascending=False).drop_duplicates("fecha")
    sf = sf.groupby("anio", group_keys=False).apply(lambda g: g.head(POR_ANIO))
    return sf.sort_values("fecha")[["fecha", "escena"]].itertuples(index=False)


def fuente(tam):
    for nombre in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


if __name__ == "__main__":
    tabla = pd.read_csv(comun.DATOS / "mediciones.csv", parse_dates=["fecha"])
    tramos = gpd.read_file(comun.DATOS / "tramos.geojson")
    sf = tramos[tramos["tramo"] == "san_francisco"]
    oeste, sur, este, norte = sf.total_bounds
    caja = (oeste - MARGEN, sur - MARGEN, este + MARGEN, norte + MARGEN)

    catalogo = pystac_client.Client.open(comun.URL_STAC, modifier=planetary_computer.sign_inplace)
    coleccion = catalogo.get_collection(comun.COLECCION)
    letra_grande, letra_chica = fuente(34), fuente(18)

    cuadros = []
    for fecha, id_escena in elegir(tabla):
        datos, transform, crs, forma = medir.leer_grilla(coleccion.get_item(id_escena), caja)
        rgb = (imagenes.color_verdadero(datos) * 255).astype("uint8")

        # Contorno del tramo en amarillo
        borde = geometry_mask(sf.to_crs(crs).boundary.buffer(15), out_shape=forma,
                              transform=transform, invert=True)
        rgb[borde] = (255, 215, 0)

        img = Image.fromarray(rgb[::REDUCCION, ::REDUCCION])
        dibujo = ImageDraw.Draw(img)
        evento = fecha >= pd.Timestamp(comun.FECHA_EVENTO)
        dibujo.rectangle([0, 0, img.width, 56], fill=(192, 57, 43) if evento else (20, 20, 20))
        dibujo.text((14, 10), f"{fecha:%d-%m-%Y}", font=letra_grande, fill="white")
        if evento:
            dibujo.text((img.width - 230, 18), "después del 25-11", font=letra_chica, fill="white")
        dibujo.text((10, img.height - 28), "Sentinel-2 L2A · río San Francisco",
                    font=letra_chica, fill="white")
        # Paleta de 128 colores para que el GIF no pese demasiado
        cuadros.append(img.quantize(colors=128, method=Image.Quantize.MEDIANCUT))
        print(f"  {fecha:%Y-%m-%d}")

    # Los cuadros del evento se muestran el doble de tiempo
    duraciones = [MS_POR_CUADRO * (2 if f >= pd.Timestamp(comun.FECHA_EVENTO) else 1)
                  for f, _ in elegir(tabla)]
    salida = comun.FIGURAS / "timelapse_san_francisco.gif"
    cuadros[0].save(salida, save_all=True, append_images=cuadros[1:],
                    duration=duraciones, loop=0, optimize=False)
    print(f"Cuadros: {len(cuadros)}  |  tamaño: {salida.stat().st_size / 1e6:.1f} MB")
    print(f"Guardado: {salida.relative_to(comun.RAIZ)}")