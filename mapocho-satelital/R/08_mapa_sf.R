# 08_mapa_sf.R
# Mapa hecho en R con sf y ggplot2: los tres tramos coloreados según su
# puntaje z de turbidez en la imagen más limpia del evento, con la red de ríos
# de OpenStreetMap de fondo, grilla en coordenadas UTM 19S, escala y norte.
#
# Entradas: datos/tramos.geojson, datos/rios.geojson, datos/comparacion.csv
# Salida  : figuras/mapa_tramos_r.png
#
# Se ejecuta desde la carpeta mapocho-satelital.

suppressPackageStartupMessages({
  library(dplyr)
  library(readr)
  library(ggplot2)
  library(sf)
})

nombres <- c(san_francisco = "San Francisco", molina = "Molina", mapocho = "Mapocho")
utm <- 32719

tramos <- st_read("datos/tramos.geojson", quiet = TRUE) |> st_transform(utm)
rios <- st_read("datos/rios.geojson", quiet = TRUE) |> st_transform(utm)
comparacion <- read_csv("datos/comparacion.csv", show_col_types = FALSE)

# Imagen del evento con más datos: la primera fecha del evento con los tres tramos
fecha_mapa <- comparacion |>
  filter(indice == "ndti") |>
  count(fecha) |>
  filter(n == max(n)) |>
  slice_min(fecha) |>
  pull(fecha)

z <- comparacion |>
  filter(indice == "ndti", fecha == fecha_mapa) |>
  select(tramo, z)

mapa <- tramos |>
  left_join(z, by = "tramo") |>
  mutate(nombre = nombres[tramo])

# Etiquetas en un punto interior de cada tramo
etiquetas <- mapa |>
  st_set_agr("constant") |>
  st_point_on_surface() |>
  mutate(texto = sprintf("%s\nz = %+.2f", nombre, z))

# Barra de escala de 5 km en la esquina inferior izquierda
caja <- st_bbox(st_buffer(tramos, 1500))
x0 <- caja[["xmin"]] + 1500
y0 <- caja[["ymin"]] + 1200

lim <- max(2, ceiling(max(abs(mapa$z), na.rm = TRUE)))

g <- ggplot() +
  geom_sf(data = rios, colour = "#9fb3c8", linewidth = 0.5) +
  geom_sf(data = st_buffer(mapa, 120), aes(fill = z), colour = "grey20", linewidth = 0.2) +
  geom_sf_label(data = etiquetas, aes(label = texto), size = 3.2,
                fill = "white", nudge_x = 1800) +
  scale_fill_gradient2(low = "#2166ac", mid = "#f7f7f7", high = "#b2182b",
                       midpoint = 0, limits = c(-lim, lim), name = "z de NDTI") +
  annotate("segment", x = x0, xend = x0 + 5000, y = y0, yend = y0, linewidth = 1.5) +
  annotate("text", x = x0 + 2500, y = y0 + 700, label = "5 km", size = 3.2) +
  annotate("text", x = caja[["xmax"]] - 1200, y = caja[["ymax"]] - 600,
           label = "N\n\u2191", size = 5, fontface = "bold", lineheight = 0.8) +
  coord_sf(crs = utm, datum = utm,
           xlim = c(caja[["xmin"]], caja[["xmax"]]),
           ylim = c(caja[["ymin"]], caja[["ymax"]])) +
  labs(x = "Este UTM 19S (m)", y = "Norte UTM 19S (m)",
       title = sprintf("Turbidez de cada tramo el %s frente a su referencia",
                       format(as.Date(fecha_mapa), "%d-%m-%Y")),
       subtitle = "z = (NDTI - mediana de referencia) / (1.4826 MAD). Tramos engrosados para que se vean a esta escala.") +
  theme_minimal(base_size = 10) +
  theme(panel.grid = element_line(colour = "grey92"),
        axis.text = element_text(size = 7))

ggsave("figuras/mapa_tramos_r.png", g, width = 8, height = 9, dpi = 150, bg = "white")
cat("Guardado: figuras/mapa_tramos_r.png\n")