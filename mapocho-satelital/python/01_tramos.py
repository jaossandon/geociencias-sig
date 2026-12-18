"""
01_tramos.py
Descarga los ríos de la zona desde OpenStreetMap (API Overpass) y arma
los tres tramos del estudio:

- san_francisco : tramo potencialmente afectado (aguas abajo de Los Bronces,
                  hasta la junta con el Molina)
- molina        : tramo de control (misma cuenca, sin descargas de la mina)
- mapocho       : primeros kilómetros del Mapocho, aguas abajo de la junta

Salidas
-------
datos/rios.geojson     líneas de los ríos
datos/tramos.geojson   tramos como polígonos (línea + franja de ancho fijo)
"""

import comun  # primero, para corregir PROJ_LIB

import time

import geopandas as gpd
import requests
from shapely.geometry import LineString, Point
from shapely.ops import linemerge, nearest_points, substring, unary_union

# Servidores públicos de Overpass: si uno está saturado se prueba el siguiente
SERVIDORES_OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
CRS_UTM = "EPSG:32719"      # UTM 19S, en metros
FRANJA_M = 30               # semiancho de la franja alrededor del eje del río
LARGO_MAPOCHO_M = 10_000    # largo del tramo del Mapocho aguas abajo de la junta

# Nombre en OpenStreetMap -> nombre corto del tramo
RIOS = {
    "San Francisco": "san_francisco",
    "Molina": "molina",
    "Mapocho": "mapocho",
}


def descargar_rios():
    """Pide a Overpass los cursos de agua con nombre dentro de la caja."""
    oeste, sur, este, norte = comun.CAJA
    consulta = f"""
    [out:json][timeout:60];
    way["waterway"~"river|stream"]["name"~"San Francisco|Molina|Mapocho"]
       ({sur},{oeste},{norte},{este});
    out geom;
    """
    elementos = None
    for intento in range(3):
        for url in SERVIDORES_OVERPASS:
            try:
                respuesta = requests.post(
                    url,
                    data={"data": consulta},
                    headers={"User-Agent": "mapocho-satelital/1.0"},
                    timeout=120,
                )
                respuesta.raise_for_status()
                elementos = respuesta.json()["elements"]
                print(f"Respuesta de {url}")
                break
            except (requests.RequestException, ValueError) as error:
                print(f"Falló {url}: {error}")
        if elementos is not None:
            break
        print("Todos los servidores fallaron, reintento en 20 s...")
        time.sleep(20)

    if elementos is None:
        raise RuntimeError("No se pudo descargar desde Overpass. Intenta más tarde.")

    filas = []
    for el in elementos:
        nombre_osm = el.get("tags", {}).get("name", "")
        rio = next((corto for clave, corto in RIOS.items() if clave in nombre_osm), None)
        if rio is None or "geometry" not in el:
            continue
        linea = LineString([(p["lon"], p["lat"]) for p in el["geometry"]])
        filas.append({"rio": rio, "nombre_osm": nombre_osm, "geometry": linea})

    if not filas:
        raise RuntimeError("Overpass no devolvió ríos para la caja de estudio.")
    return gpd.GeoDataFrame(filas, crs="EPSG:4326")


def unir_por_rio(rios):
    """Une los tramos de OpenStreetMap en una sola línea por río (en UTM)."""
    rios_utm = rios.to_crs(CRS_UTM)
    lineas = {}
    for rio, grupo in rios_utm.groupby("rio"):
        unida = unary_union(list(grupo.geometry))
        if unida.geom_type == "MultiLineString":
            unida = linemerge(unida)
        # Si quedan partes sueltas, se usa la más larga
        if unida.geom_type == "MultiLineString":
            unida = max(unida.geoms, key=lambda g: g.length)
        lineas[rio] = unida
    return lineas


def armar_tramos(lineas):
    """Corta los ríos en la junta San Francisco - Molina y arma los tramos."""
    faltan = [r for r in RIOS.values() if r not in lineas]
    if faltan:
        raise RuntimeError(f"Faltan ríos en OpenStreetMap: {faltan}")

    sf, molina, mapocho = lineas["san_francisco"], lineas["molina"], lineas["mapocho"]

    # Junta: el punto del San Francisco más cercano al Molina
    junta, _ = nearest_points(sf, molina)

    # Mapocho: desde la junta hacia aguas abajo, LARGO_MAPOCHO_M metros.
    # Se orienta la línea para que parta en el extremo más cercano a la junta.
    if Point(mapocho.coords[0]).distance(junta) > Point(mapocho.coords[-1]).distance(junta):
        mapocho = LineString(list(mapocho.coords)[::-1])
    inicio = mapocho.project(junta)
    mapocho_tramo = substring(mapocho, inicio, inicio + LARGO_MAPOCHO_M)

    tramos = gpd.GeoDataFrame(
        {
            "tramo": ["san_francisco", "molina", "mapocho"],
            "rol": ["afectado", "control", "aguas abajo"],
            "largo_km": [sf.length / 1000, molina.length / 1000, mapocho_tramo.length / 1000],
            "geometry": [
                sf.buffer(FRANJA_M),
                molina.buffer(FRANJA_M),
                mapocho_tramo.buffer(FRANJA_M),
            ],
        },
        crs=CRS_UTM,
    )
    return tramos, junta


if __name__ == "__main__":
    print("Descargando ríos desde OpenStreetMap...")
    rios = descargar_rios()
    print(rios.groupby(["rio", "nombre_osm"]).size().to_string())

    lineas = unir_por_rio(rios)
    tramos, junta = armar_tramos(lineas)

    rios.to_file(comun.DATOS / "rios.geojson", driver="GeoJSON")
    tramos.to_crs("EPSG:4326").to_file(comun.DATOS / "tramos.geojson", driver="GeoJSON")

    junta_geo = gpd.GeoSeries([junta], crs=CRS_UTM).to_crs("EPSG:4326").iloc[0]
    print(f"\nJunta San Francisco - Molina: lon {junta_geo.x:.4f}, lat {junta_geo.y:.4f}")
    print(tramos[["tramo", "rol", "largo_km"]].round(2).to_string(index=False))
    print("\nGuardado: datos/rios.geojson y datos/tramos.geojson")