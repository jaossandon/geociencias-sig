# 06_calendario.R
# Calendario de calor: cada fila es un año y cada columna un día de la temporada
# (1 de noviembre al 31 de diciembre). El color es la anomalía del NDTI respecto
# de la mediana de referencia de ese tramo:
#
#   anomalía = NDTI - mediana_referencia(tramo)
#
# Rojo: más turbio de lo habitual. Azul: menos turbio. La línea punteada marca
# el 25 de noviembre. La mediana de referencia usa 2021 en adelante, porque
# 2019 y 2020 tienen un nivel distinto en los tres ríos (también en el control).
#
# Entrada : datos/mediciones.csv
# Salida  : figuras/calendario_ndti.png
#
# Se ejecuta desde la carpeta mapocho-satelital.

suppressPackageStartupMessages({
  library(dplyr)
  library(readr)
  library(ggplot2)
})

nombres <- c(san_francisco = "San Francisco (afectado)",
             molina = "Molina (control)",
             mapocho = "Mapocho (aguas abajo)")

med <- read_csv("datos/mediciones.csv", show_col_types = FALSE) |>
  filter(!is.na(ndti)) |>
  group_by(fecha, tramo) |>
  slice_max(pct_valido, n = 1, with_ties = FALSE) |>
  ungroup()

mediana_ref <- med |>
  filter(periodo == "referencia", fecha >= as.Date("2021-01-01")) |>
  group_by(tramo) |>
  summarise(mediana = median(ndti), .groups = "drop")

cal <- med |>
  left_join(mediana_ref, by = "tramo") |>
  mutate(anomalia = ndti - mediana,
         anio = factor(format(fecha, "%Y"), levels = rev(sort(unique(format(fecha, "%Y"))))),
         # día de la temporada: 1 = 1 de noviembre
         dia = as.integer(fecha - as.Date(paste0(format(fecha, "%Y"), "-11-01"))) + 1,
         tramo = factor(nombres[tramo], levels = nombres))

# Escala de color simétrica, cortada en el percentil 98 de |anomalía| para que
# un par de valores extremos no deje todo el resto en blanco
limite <- unname(quantile(abs(cal$anomalia), 0.98))
cal <- mutate(cal, anomalia_color = pmax(pmin(anomalia, limite), -limite))
dia_evento <- as.numeric(as.Date("2026-11-25") - as.Date("2026-11-01")) + 1

g <- ggplot(cal, aes(x = dia, y = anio, fill = anomalia_color)) +
  geom_tile(width = 4.6, height = 0.9, colour = "white", linewidth = 0.2) +
  annotate("segment", x = dia_evento, xend = dia_evento, y = 0.4, yend = nlevels(cal$anio) + 0.6,
           linetype = "dashed", linewidth = 0.4) +
  scale_fill_gradient2(low = "#2166ac", mid = "#f7f7f7", high = "#b2182b",
                       midpoint = 0, limits = c(-limite, limite),
                       name = "Anomalía\nde NDTI") +
  scale_x_continuous(breaks = c(1, 15, 30, 45, 61),
                     labels = c("1 nov", "15 nov", "30 nov", "15 dic", "31 dic"),
                     expand = c(0.01, 0)) +
  facet_wrap(~ tramo, nrow = 1) +
  labs(x = "", y = "",
       title = "Calendario de turbidez: cada casilla es una imagen Sentinel-2",
       subtitle = "Anomalía respecto de la mediana 2021-2026 (antes del evento) de cada tramo. Línea punteada: 25 de noviembre.") +
  theme_minimal(base_size = 11) +
  theme(panel.grid.major = element_blank(),
        panel.grid.minor = element_blank(),
        strip.text = element_text(face = "bold"))

ggsave("figuras/calendario_ndti.png", g, width = 13, height = 5, dpi = 150, bg = "white")
cat("Guardado: figuras/calendario_ndti.png\n")