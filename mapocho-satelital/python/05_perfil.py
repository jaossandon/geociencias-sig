"""
05_perfil.py
Perfil longitudinal: el río San Francisco "desenrollado" desde su parte alta
(sector Los Bronces) hasta la junta con el Molina, y luego 10 km del Mapocho.
Al lado, el mismo perfil para el Molina (control, sin descargas).

Para cada punto del eje del río (cada 50 m) se mide el NDTI y la razón FE en:
- la envolvente de referencia: percentiles 10 y 90 de las mejores imágenes
  de noviembre y diciembre de 2021 a 2025
- la imagen "antes" (13-11-2026) y la imagen "después" (28-11-2026)

Si una descarga en el sector de la mina cambiara el agua, la curva "después"
del San Francisco debería salirse de la envolvente y la del Molina no.

Entradas: datos/rios.geojson, datos/mediciones.csv
Salidas : datos/perfil.csv, figuras/perfil_longitudinal.png
"""

import comun  # primero, para corregir PROJ_LIB

import importlib

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import planetary_computer
import pystac_client
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points, substring

medir = importlib.import_module("02_medir")
tramos_mod = importlib.import_module("01_tramos")

PASO_M = 50                  # distancia entre puntos del perfil
SUAVIZADO = 11               # ventana de la mediana móvil (11 x 50 m = 550 m)
ANIOS_REF = range(2021, 2026)
MIN_VALIDO_REF = 90          # % mínimo de píxeles válidos en el San Francisco
MAX_REF = 30                 # máximo de imágenes de referencia
FECHA_ANTES = "2026-11-13"
FECHA_DESPUES = "2026-11-28"


def ejes_de_rios():
    """
    Devuelve dos líneas en UTM:
    - San Francisco (de arriba hacia la junta) unido a 10 km del Mapocho
    - Molina (de arriba hacia la junta)
    y el km de la junta en cada una.
    """
    rios = gpd.read_file(comun.DATOS / "rios.geojson")
    lineas = tramos_mod.unir_por_rio(rios)
    sf, molina, mapocho = lineas["san_francisco"], lineas["molina"], lineas["mapocho"]
    junta, _ = nearest_points(sf, molina)

    # San Francisco: debe terminar en la junta
    if Point(sf.coords[0]).distance(junta) < Point(sf.coords[-1]).distance(junta):
        sf = LineString(list(sf.coords)[::-1])
    sf = substring(sf, 0, sf.project(junta))

    # Mapocho: debe partir en la junta
    if Point(mapocho.coords[0]).distance(junta) > Point(mapocho.coords[-1]).distance(junta):
        mapocho = LineString(list(mapocho.coords)[::-1])
    inicio = mapocho.project(junta)
    mapocho = substring(mapocho, inicio, inicio + tramos_mod.LARGO_MAPOCHO_M)

    # Molina: debe terminar en la junta
    if Point(molina.coords[0]).distance(junta) < Point(molina.coords[-1]).distance(junta):
        molina = LineString(list(molina.coords)[::-1])
    molina = substring(molina, 0, molina.project(junta))

    eje_sf = LineString(list(sf.coords) + list(mapocho.coords)[1:])
    return {"san_francisco": (eje_sf, sf.length / 1000),
            "molina": (molina, molina.length / 1000)}


def puntos_del_eje(eje):
    distancias = np.arange(0, eje.length, PASO_M)
    puntos = [eje.interpolate(d) for d in distancias]
    return distancias / 1000, puntos


def muestrear(item, puntos_utm, caja):
    """Mediana de 3 x 3 píxeles (30 m) alrededor de cada punto, sin nubes ni nieve."""
    datos, transform, crs, forma = medir.leer_grilla(item, caja)
    valida = ~np.isin(datos["SCL"], comun.SCL_MALAS)
    ndti = np.where(valida, medir.indice(datos["B04"], datos["B03"]), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        fe = np.where(valida, datos["B04"] / datos["B02"], np.nan)

    pts = gpd.GeoSeries(puntos_utm, crs="EPSG:32719").to_crs(crs)
    inversa = ~transform
    salida = {"ndti": [], "fe": []}
    for p in pts:
        col, fila = inversa * (p.x, p.y)
        f, c = int(fila), int(col)
        f0, f1, c0, c1 = max(f - 1, 0), min(f + 2, forma[0]), max(c - 1, 0), min(c + 2, forma[1])
        for nombre, arr in (("ndti", ndti), ("fe", fe)):
            ventana = arr[f0:f1, c0:c1]
            salida[nombre].append(np.nanmedian(ventana) if np.isfinite(ventana).any() else np.nan)
    return {k: np.array(v) for k, v in salida.items()}


def suavizar(x):
    return pd.Series(x).rolling(SUAVIZADO, center=True, min_periods=3).median().to_numpy()


def escenas_referencia(tabla):
    sf = tabla[(tabla["tramo"] == "san_francisco") & tabla["anio"].isin(ANIOS_REF)
               & (tabla["pct_valido"] >= MIN_VALIDO_REF) & tabla["ndti"].notna()]
    sf = sf.sort_values("pct_valido", ascending=False).drop_duplicates("fecha")
    return sf.head(MAX_REF)["escena"].tolist()


def escena_de(tabla, fecha):
    fila = tabla[(tabla["tramo"] == "san_francisco") & (tabla["fecha"] == fecha)]
    fila = fila.sort_values("pct_valido", ascending=False)
    return fila.iloc[0]["escena"]


TITULOS = {"san_francisco": "San Francisco y Mapocho (afectado)",
           "molina": "Molina (control)"}
ETIQUETAS = {"ndti": "NDTI (turbidez)", "fe": "B04 / B02 (hierro)"}


if __name__ == "__main__":
    tabla = pd.read_csv(comun.DATOS / "mediciones.csv", parse_dates=["fecha"])
    ejes_rios = ejes_de_rios()

    # Todos los puntos de los dos ríos se muestrean juntos (una lectura por imagen)
    km, puntos, rio_de = {}, [], []
    for rio, (eje, _) in ejes_rios.items():
        km[rio], pts = puntos_del_eje(eje)
        puntos += pts
        rio_de += [rio] * len(pts)
    rio_de = np.array(rio_de)

    lineas = gpd.GeoSeries([e for e, _ in ejes_rios.values()], crs="EPSG:32719")
    oeste, sur, este, norte = lineas.to_crs("EPSG:4326").total_bounds
    caja = (oeste - 0.005, sur - 0.005, este + 0.005, norte + 0.005)

    catalogo = pystac_client.Client.open(comun.URL_STAC, modifier=planetary_computer.sign_inplace)
    coleccion = catalogo.get_collection(comun.COLECCION)

    def perfil_por_rio(muestra):
        """Separa la muestra por río y la suaviza a lo largo del cauce."""
        return {rio: {k: suavizar(muestra[k][rio_de == rio]) for k in ("ndti", "fe")}
                for rio in ejes_rios}

    ids_ref = escenas_referencia(tabla)
    print(f"Imágenes de referencia: {len(ids_ref)}")
    ref = []
    for i, id_escena in enumerate(ids_ref, 1):
        ref.append(perfil_por_rio(muestrear(coleccion.get_item(id_escena), puntos, caja)))
        print(f"  {i}/{len(ids_ref)} {id_escena[11:19]}")

    antes = perfil_por_rio(muestrear(coleccion.get_item(escena_de(tabla, FECHA_ANTES)), puntos, caja))
    despues = perfil_por_rio(muestrear(coleccion.get_item(escena_de(tabla, FECHA_DESPUES)), puntos, caja))

    filas = []
    for rio in ejes_rios:
        df = pd.DataFrame({"rio": rio, "km": km[rio]})
        for k in ("ndti", "fe"):
            pila = np.vstack([r[rio][k] for r in ref])
            df[f"{k}_p10"] = np.nanpercentile(pila, 10, axis=0)
            df[f"{k}_p50"] = np.nanpercentile(pila, 50, axis=0)
            df[f"{k}_p90"] = np.nanpercentile(pila, 90, axis=0)
            df[f"{k}_antes"] = antes[rio][k]
            df[f"{k}_despues"] = despues[rio][k]
        filas.append(df)
    perfil = pd.concat(filas, ignore_index=True)
    perfil.to_csv(comun.DATOS / "perfil.csv", index=False)

    # --- Figura: filas = índice, columnas = río --------------------------------------
    fig, ejes = plt.subplots(2, 2, figsize=(15, 8), sharey="row",
                             gridspec_kw={"width_ratios": [ejes_rios["san_francisco"][0].length,
                                                           ejes_rios["molina"][0].length]},
                             constrained_layout=True)
    for col, rio in enumerate(ejes_rios):
        df = perfil[perfil["rio"] == rio]
        km_junta = ejes_rios[rio][1]
        for fila, k in enumerate(("ndti", "fe")):
            ax = ejes[fila, col]
            ax.fill_between(df["km"], df[f"{k}_p10"], df[f"{k}_p90"],
                            color="#d0d4d9", label="Referencia 2021-2025 (p10 a p90)")
            ax.plot(df["km"], df[f"{k}_p50"], color="#8a9099", lw=1, label="Mediana de referencia")
            ax.plot(df["km"], df[f"{k}_antes"], color="#2c3e50", lw=1.3,
                    label=f"Antes ({FECHA_ANTES[8:]}-11-2026)")
            ax.plot(df["km"], df[f"{k}_despues"], color="#c0392b", lw=1.7,
                    label=f"Después ({FECHA_DESPUES[8:]}-11-2026)")
            ax.axvline(km_junta, color="black", lw=0.8, ls="--")
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", color="#eeeeee")
            if col == 0:
                ax.set_ylabel(ETIQUETAS[k])
        ejes[0, col].set_title(TITULOS[rio], fontsize=12)
        ejes[1, col].set_xlabel("km desde la parte alta del río")
        ejes[0, col].text(km_junta, 1, "  junta", transform=ejes[0, col].get_xaxis_transform(),
                          va="top", fontsize=9)

    ejes[0, 0].text(0, 1, "Sector Los Bronces", transform=ejes[0, 0].get_xaxis_transform(),
                    va="top", fontsize=9)
    manijas, nombres = ejes[0, 0].get_legend_handles_labels()
    fig.legend(manijas, nombres, loc="lower center", ncol=4, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("Perfil longitudinal: río afectado frente a río de control", fontsize=14)

    salida = comun.FIGURAS / "perfil_longitudinal.png"
    fig.savefig(salida, dpi=150, bbox_inches="tight")
    for rio in ejes_rios:
        df = perfil[perfil["rio"] == rio]
        sobre = (df["fe_despues"] > df["fe_p90"]).mean() * 100
        print(f"{rio}: FE después sobre el p90 de referencia en el {sobre:.0f} % del río")
    print(f"Guardado: datos/perfil.csv y {salida.relative_to(comun.RAIZ)}")