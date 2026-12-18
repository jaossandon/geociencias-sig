"""
08_mapa_interactivo.py
Mapa web interactivo con dos vistas sincronizadas: a la izquierda la imagen
"antes" (13-11-2026) y a la derecha la imagen "después" (28-11-2026).
Al mover o hacer zoom en un lado, el otro sigue. Cada tramo es clickeable y
muestra sus resultados (valor del evento, mediana de referencia y z).

Entradas: datos/tramos.geojson, datos/mediciones.csv, datos/comparacion.csv
Salida  : figuras/mapa_interactivo.html (se abre en cualquier navegador)
"""

import comun  # primero, para corregir PROJ_LIB

import importlib

import folium
import geopandas as gpd
import numpy as np
import pandas as pd
import planetary_computer
import pystac_client
from folium import plugins
from rasterio.warp import Resampling, calculate_default_transform, reproject

medir = importlib.import_module("02_medir")
imagenes = importlib.import_module("03_imagenes")

REDUCCION = 3                   # 30 m por píxel en el mapa web, para que el HTML no pese tanto
COLORES = {"san_francisco": "#e74c3c", "molina": "#2ecc71", "mapocho": "#3498db"}
NOMBRES = imagenes.NOMBRES


def rgb_en_latlon(item, caja):
    """Color verdadero reproyectado a lon/lat (EPSG:4326), listo para superponer en el mapa."""
    datos, transform, crs, forma = medir.leer_grilla(item, caja)
    rgb = imagenes.color_verdadero(datos)
    rgb = rgb[::REDUCCION, ::REDUCCION]
    transform = transform * transform.scale(REDUCCION)
    alto, ancho = rgb.shape[:2]

    oeste, sur, este, norte = caja
    destino_t, ancho_d, alto_d = calculate_default_transform(
        crs, "EPSG:4326", ancho, alto, left=transform.c, bottom=transform.f + transform.e * alto,
        right=transform.c + transform.a * ancho, top=transform.f)
    salida = np.zeros((alto_d, ancho_d, 4), dtype="float32")
    for b in range(3):
        reproject(rgb[..., b], salida[..., b], src_transform=transform, src_crs=crs,
                  dst_transform=destino_t, dst_crs="EPSG:4326", resampling=Resampling.bilinear)
    salida[..., 3] = (salida[..., :3].sum(axis=2) > 0).astype("float32")
    salida = (salida * 255).astype("uint8")
    limites = [[destino_t.f + destino_t.e * alto_d, destino_t.c],
               [destino_t.f, destino_t.c + destino_t.a * ancho_d]]
    return salida, limites


def texto_emergente(tramo, comparacion):
    filas = comparacion[(comparacion["tramo"] == tramo["tramo"])
                        & comparacion["indice"].isin(["ndti", "fe"])]
    tabla = "".join(
        f"<tr><td>{r.fecha:%d-%m}</td><td>{r.indice.upper()}</td><td>{r.valor:.3f}</td>"
        f"<td>{r.mediana_ref:.3f}</td><td><b>{r.z:+.2f}</b></td></tr>"
        for r in filas.itertuples())
    return (f"<b>{NOMBRES[tramo['tramo']]}</b> ({tramo['rol']})<br>"
            f"Largo: {tramo['largo_km']:.1f} km<br><br>"
            "<table style='font-size:11px'><tr><th>Fecha</th><th>Índice</th><th>Evento</th>"
            f"<th>Referencia</th><th>z</th></tr>{tabla}</table>")


if __name__ == "__main__":
    tabla = pd.read_csv(comun.DATOS / "mediciones.csv", parse_dates=["fecha"])
    comparacion = pd.read_csv(comun.DATOS / "comparacion.csv", parse_dates=["fecha"])
    tramos = gpd.read_file(comun.DATOS / "tramos.geojson")
    oeste, sur, este, norte = tramos.total_bounds
    m = medir.MARGEN_GRADOS
    caja = (oeste - m, sur - m, este + m, norte + m)

    id_antes, id_despues = imagenes.elegir_escenas(tabla)
    catalogo = pystac_client.Client.open(comun.URL_STAC, modifier=planetary_computer.sign_inplace)
    coleccion = catalogo.get_collection(comun.COLECCION)

    centro = [(sur + norte) / 2, (oeste + este) / 2]
    mapa = plugins.DualMap(location=centro, zoom_start=12, tiles=None)
    for lado, id_escena in ((mapa.m1, id_antes), (mapa.m2, id_despues)):
        item = coleccion.get_item(id_escena)
        # Imagen Esri primero: es la capa base que se ve al abrir.
        # Mapa base topográfico de Esri: los mosaicos de OpenStreetMap se
        # bloquean (403) cuando el HTML se abre como archivo local, y los de
        # CARTO ahora piden clave. Esri no pide ninguna de las dos cosas.
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery", name="Imagen Esri").add_to(lado)
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Topo Map", name="Mapa topográfico").add_to(lado)
        rgb, limites = rgb_en_latlon(item, caja)
        folium.raster_layers.ImageOverlay(
            rgb, bounds=limites, name=f"Sentinel-2 {item.datetime:%d-%m-%Y}", opacity=1).add_to(lado)
        for _, tramo in tramos.iterrows():
            folium.GeoJson(
                tramo.geometry.__geo_interface__,
                name=f"Río {NOMBRES[tramo['tramo']]} ({tramo['rol']})",
                style_function=lambda _, c=COLORES[tramo["tramo"]]: {"color": c, "weight": 3, "fillOpacity": 0.3},
                tooltip=NOMBRES[tramo["tramo"]],
                popup=folium.Popup(texto_emergente(tramo, comparacion), max_width=380),
            ).add_to(lado)
        titulo = "Antes" if lado is mapa.m1 else "Después"
        folium.Marker(
            [norte + m * 0.6, oeste],
            icon=folium.DivIcon(html=f"<div style='font:bold 16px sans-serif;color:white;"
                                     f"text-shadow:0 0 4px black;white-space:nowrap'>"
                                     f"{titulo}: {item.datetime:%d-%m-%Y}</div>")).add_to(lado)

    folium.LayerControl(collapsed=False).add_to(mapa)
    salida = comun.FIGURAS / "mapa_interactivo.html"
    mapa.save(str(salida))
    print(f"Tamaño: {salida.stat().st_size / 1e6:.1f} MB")
    print(f"Guardado: {salida.relative_to(comun.RAIZ)}")