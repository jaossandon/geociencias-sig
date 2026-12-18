# Río San Francisco y Mapocho con Sentinel-2: ¿se ven las descargas de Los Bronces desde el espacio?

Análisis de contingencia con imágenes satelitales gratuitas para revisar si el río San Francisco, aguas abajo de la faena Los Bronces (Anglo American), y el río Mapocho cambiaron de color, turbidez o extensión de agua después del 25 de noviembre de 2026, fecha en que se informaron descargas desde la faena.

El trabajo se hace en Python (descarga, procesamiento, mapas, animación) y en R (estadística y visualización), y se resume en un video vertical hecho con Manim.

[Ver el video resumen (2:12)](video/promo_curso.mp4)

## Pregunta

¿Muestran las imágenes Sentinel-2 un cambio en el río San Francisco después del 25-11-2026 que no aparezca, en la misma fecha, en un río vecino que no recibe las descargas?

## Diseño

Se usa un diseño **afectado / control**, en la misma escena y el mismo día, para descontar lo que cambia en toda la cuenca (deshielo, caudal, luz, atmósfera):

| Tramo | Rol | Largo |
|---|---|---|
| Río San Francisco, desde Los Bronces hasta la junta con el Molina | afectado | 25.9 km |
| Estero Molina, aguas arriba de la junta | control | 15.1 km |
| Río Mapocho, primeros 10 km aguas abajo de la junta | aguas abajo | 10.0 km |

Los tramos salen de OpenStreetMap (junta en -70.3972, -33.3737) y se miden en una franja de 30 m a cada lado del eje, en UTM 19S (EPSG:32719).

- **Evento:** imágenes desde el 25-11-2026.
- **Referencia:** noviembre y diciembre de 2019 a 2025, más las imágenes de 2026 anteriores al 25-11.

## Datos

- **Sentinel-2 L2A** (reflectancia de superficie, 10 m), cuadro MGRS 19HCD, a través del catálogo STAC público de Microsoft Planetary Computer. No requiere cuenta.
- **Copernicus DEM GLO-30** para el relieve, también desde Planetary Computer.
- **OpenStreetMap** (Overpass) para el trazado de los ríos.

Solo la órbita relativa R096 cubre los tres tramos completos. La R053 cubre cerca del 20 % de la caja y queda fuera.

Se usa la capa de clasificación de escena (SCL) para descartar nubes, sombras y nieve. Una imagen cuenta para un tramo si al menos el 50 % de sus píxeles son válidos. En total se calcularon 591 mediciones (imagen y tramo), de las cuales 258 son válidas.

## Índices

Sea $\rho_k$ la reflectancia de superficie de la banda $k$ de Sentinel-2 ($k = 2$ azul, $3$ verde, $4$ rojo, $8$ infrarrojo cercano, $11$ infrarrojo de onda corta).

Índice de agua:

$$
\mathrm{NDWI} = \frac{\rho_3 - \rho_8}{\rho_3 + \rho_8}
$$

Índice de agua modificado, que separa mejor agua de suelo y construcciones. Se considera agua todo píxel con $\mathrm{MNDWI} > 0$:

$$
\mathrm{MNDWI} = \frac{\rho_3 - \rho_{11}}{\rho_3 + \rho_{11}}
$$

Índice de turbidez. Sube cuando el agua lleva sedimento en suspensión:

$$
\mathrm{NDTI} = \frac{\rho_4 - \rho_3}{\rho_4 + \rho_3}
$$

Razón rojo/azul, sensible a óxidos de hierro (aguas y suelos rojizos):

$$
F = \frac{\rho_4}{\rho_2}
$$

## Métodos

**Puntaje z robusto.** Para cada tramo e índice, sea $x$ el valor de una imagen del evento, $\tilde{x}$ la mediana de la referencia y $\mathrm{MAD}$ su desviación absoluta mediana:

$$
z = \frac{x - \tilde{x}}{1.4826\,\mathrm{MAD}}
$$

El factor $1.4826$ hace que el denominador sea comparable a una desviación estándar si los datos fueran normales, sin dejarse arrastrar por valores extremos.

**Contraste afectado menos control.** Para cada imagen $i$:

$$
D_i = x_i^{\mathrm{SF}} - x_i^{\mathrm{M}}
$$

donde $x_i^{\mathrm{SF}}$ y $x_i^{\mathrm{M}}$ son el valor del índice en el San Francisco y en el Molina.

**Prueba de permutación.** Sean $E$ y $R$ los conjuntos de imágenes del evento y de la referencia (2021 en adelante). El estadístico es

$$
T = \frac{1}{|E|} \sum_{i \in E} D_i \; - \; \frac{1}{|R|} \sum_{i \in R} D_i
$$

Si las descargas no cambian nada, las etiquetas de evento y referencia son intercambiables. Se reparten al azar $B = 10\,000$ veces, se calcula $T_b$ en cada reparto y el valor $p$ es

$$
p = \frac{1 + \sum_{b=1}^{B} \mathbf{1}\left( |T_b| \geq |T| \right)}{B + 1}
$$

La prueba no supone normalidad ni varianzas iguales.

## Resultados

Después del 25-11-2026 hay solo **dos imágenes útiles** de la órbita R096: el 28-11 (88 % de píxeles válidos en el San Francisco) y el 3-12 (60 %).

### 1. Antes y después en color verdadero

[Antes y después](figuras/antes_despues.png)

Imagen del 13-11-2026 frente a la del 28-11-2026. A 10 m por píxel no se ve un cambio de color en el cauce del San Francisco. El cauce es más angosto que un píxel en buena parte del tramo.

### 2. Comparación con años anteriores

[Comparación anual](figuras/comparacion_anual.png)

| Tramo | NDTI evento | NDTI referencia | $F$ evento | $F$ referencia |
|---|---|---|---|---|
| San Francisco | 0.054 | 0.081 | 1.516 | 1.569 |
| Molina | 0.029 | 0.041 | | |
| Mapocho | 0.051 | 0.037 | 1.653 | 1.545 |

En el San Francisco ambos índices **bajan** respecto de la referencia. Los tres ríos muestran un salto de nivel entre 2019-2020 y 2021 en adelante, también en el control, lo que apunta a un cambio de procesamiento o de clima y no a la faena. Por eso las pruebas posteriores usan la referencia desde 2021.

Contraste San Francisco menos Molina:

| Fecha | $z$ de NDTI | $z$ de $F$ |
|---|---|---|
| 28-11-2026 | -0.37 | -1.63 |
| 03-12-2026 | -3.10 | |

### 3. Perfil longitudinal

[Perfil longitudinal](figuras/perfil_longitudinal.png)

El NDTI no cambia a lo largo del San Francisco. La razón $F$ del 28-11 queda sobre el percentil 90 de la referencia entre los km 17 y 26 (máximo cercano a 2.0 en el km 25). El Molina sube menos (cerca de 1.7 en los km 10-12), pero ya estaba alto en la imagen anterior al evento.

### 4. Cambio sobre el relieve

[Mapa sobre relieve](figuras/mapa_relieve.png)

Cambio de NDTI y de $F$ entre el 13-11 y el 28-11, descontando el cambio medio de toda la escena, sobre un sombreado del Copernicus DEM. El enrojecimiento sigue a la topografía: aparece en laderas bajas y fondos de valle de toda la escena, mientras las cumbres nevadas pasan a azul por el deshielo. La señal de $F$ del perfil es un cambio del paisaje completo entre ambas fechas, no algo que lleve el San Francisco.

### 5. Animación 2019-2026

[Animación del San Francisco](figuras/timelapse_san_francisco.gif)

Tres imágenes despejadas por temporada, con las fechas posteriores al 25-11-2026 marcadas en rojo.

### 6. Mapa interactivo

[Mapa interactivo (descargar y abrir en el navegador)](figuras/mapa_interactivo.html)

Dos vistas sincronizadas, antes (13-11) y después (28-11), sobre imagen Esri o mapa topográfico. Cada tramo se puede pinchar para ver sus valores del evento, la mediana de referencia y $z$.

### 7. Distribución por temporada (R)

[Ridgeline de NDTI](figuras/ridgeline_ndti.png)

En el San Francisco y el Molina la turbidez baja año a año desde 2019, y 2026 es la temporada más baja de la serie en ambos, ya antes del 25-11. Las dos imágenes del evento quedan dentro de la distribución de 2026. El Mapocho es el único que sube en 2026.

### 8. Calendario de anomalías (R)

[Calendario de NDTI](figuras/calendario_ndti.png)

Cada casilla es una imagen y su color es la anomalía de NDTI respecto de la mediana 2021-2026 previa al evento. En el San Francisco las cuatro imágenes de 2026 son menos turbias que lo habitual, antes y después del 25-11, sin cambio de color en esa fecha. El Molina muestra lo mismo. El Mapocho se vuelve más turbio en las dos imágenes posteriores.

### 9. Prueba de permutación (R)

[Prueba de permutación](figuras/permutacion.png)

| Índice | $T$ | $p$ |
|---|---|---|
| NDTI | -0.021 | 0.012 |
| $F$ | -0.067 | 0.092 |

Después del 25-11 el San Francisco quedó **menos** turbio respecto del Molina de lo habitual, con $p = 0.012$. Una descarga con sedimento habría dado $T > 0$. En $F$ la diferencia también es negativa, pero no alcanza el 5 %. Con $|E| = 2$ hay pocas combinaciones posibles y buena parte de la señal viene del 3-12, la imagen con más nubes.

### 10. Mapa de tramos (R, sf)

[Mapa de tramos](figuras/mapa_tramos_r.png)

Puntaje $z$ de NDTI de cada tramo el 28-11-2026: San Francisco $-2.48$, Molina $-0.76$ y Mapocho $+0.52$.

### 11. Video resumen (Manim)

[Video resumen](video/promo_curso.mp4)

Short vertical de 2:12 (720×1280, 30 fps) que cuenta el caso, muestra los gráficos y mapas anteriores y resume resultados y conclusiones. El formato cumple los requisitos de YouTube Shorts, Instagram, TikTok y X.

## Conclusiones

1. Con las imágenes Sentinel-2 disponibles hasta el 3-12-2026, **no aparece un aumento de turbidez ni de la razón rojo/azul propio del río San Francisco** después del 25-11-2026.
2. Lo único estadísticamente notable va en **sentido contrario**: el San Francisco quedó menos turbio que el Molina respecto de lo habitual ($p = 0.012$).
3. El aumento de $F$ en la parte alta del San Francisco el 28-11 se explica por un cambio de todo el paisaje entre fechas (deshielo y suelo), visible también fuera del río.
4. El Mapocho sí se vuelve más turbio después del 25-11, pero recibe aguas de ambos ríos, de modo que este análisis no permite atribuir ese cambio al San Francisco.
5. Para cauces tan angostos como el del San Francisco hacen falta imágenes de mayor resolución, que son pagadas. Aun así, con imágenes gratuitas ya se puede plantear la pregunta, medir, contrastar y llegar a conclusiones.

## Limitaciones

- Solo dos imágenes después del evento, una de ellas con 40 % de píxeles cubiertos.
- En buena parte del tramo el cauce del San Francisco es más angosto que un píxel de 10 m, por lo que la medición mezcla agua, ribera y sombra.
- Contaminantes disueltos (metales, sulfatos, cambios de pH) no tienen firma óptica visible. Su ausencia en las imágenes no descarta que existan en el agua.
- Los $z$ de la tabla de comparación anual y del mapa de tramos usan la referencia 2019-2025, que incluye el nivel más alto de 2019-2020. La prueba de permutación y el calendario usan la referencia desde 2021.
- Sentinel-2 pasa por la órbita R096 cada 5 días: los resultados se pueden actualizar volviendo a correr los scripts a medida que llegan imágenes nuevas.

## Estructura

```
mapocho-satelital/
├── python/
│   ├── comun.py                  configuración, catálogo STAC y máscaras
│   ├── 01_tramos.py              ríos desde OpenStreetMap y tramos
│   ├── 02_medir.py               índices por imagen y tramo
│   ├── 03_imagenes.py            antes y después en color verdadero
│   ├── 05_perfil.py              perfil longitudinal
│   ├── 06_mapa_relieve.py        cambio sobre relieve Copernicus DEM
│   ├── 07_timelapse.py           animación GIF
│   └── 08_mapa_interactivo.py    mapa web con folium
├── R/
│   ├── 04_comparar.R             z robusto y contraste afectado/control
│   ├── 05_ridgeline.R            distribución por temporada
│   ├── 06_calendario.R           calendario de anomalías
│   ├── 07_permutacion.R          prueba de permutación
│   └── 08_mapa_sf.R              mapa de tramos con sf
├── video/
│   ├── manim.cfg                 formato vertical 720x1280 a 30 fps
│   ├── promo_curso.py            escena de Manim
│   ├── assets/                   logo
│   └── promo_curso.mp4           video final
├── datos/                        tramos, mediciones y resultados (CSV y GeoJSON)
├── figuras/
└── requirements.txt
```

## Cómo reproducirlo

Requisitos: Python 3.12 y R 4.5 con `dplyr`, `tidyr`, `readr`, `ggplot2`, `ggridges` y `sf`.

Desde la carpeta `mapocho-satelital`:

```
python3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Orden de ejecución:

```
python python\01_tramos.py
python python\02_medir.py
python python\03_imagenes.py
Rscript R\04_comparar.R
python python\05_perfil.py
python python\06_mapa_relieve.py
python python\07_timelapse.py
python python\08_mapa_interactivo.py
Rscript R\05_ridgeline.R
Rscript R\06_calendario.R
Rscript R\07_permutacion.R
Rscript R\08_mapa_sf.R
```

Video (necesita LaTeX con el paquete `sansmath`), desde la carpeta `video`:

```
manim promo_curso.py PromoCurso
```

## Herramientas

**Python:** pystac-client, requests, planetary-computer, rasterio, geopandas, shapely, numpy, pandas, matplotlib, Pillow, folium, Manim.

**R:** dplyr, tidyr, readr, ggplot2, ggridges, sf.