# 05_ridgeline.R
# Distribución del NDTI de cada temporada (noviembre y diciembre) apilada por año,
# como una cordillera de densidades. 2026 se destaca y las imágenes del evento
# (desde el 25-11-2026) se marcan como trazos rojos bajo su curva.
#
# Entrada : datos/mediciones.csv
# Salida  : figuras/ridgeline_ndti.png
#
# Se ejecuta desde la carpeta mapocho-satelital.

suppressPackageStartupMessages({
  library(dplyr)
  library(readr)
  library(ggplot2)
  library(ggridges)
})

nombres <- c(san_francisco = "San Francisco (afectado)",
             molina = "Molina (control)",
             mapocho = "Mapocho (aguas abajo)")

med <- read_csv("datos/mediciones.csv", show_col_types = FALSE) |>
  filter(!is.na(ndti)) |>
  group_by(fecha, tramo) |>
  slice_max(pct_valido, n = 1, with_ties = FALSE) |>
  ungroup() |>
  mutate(anio = factor(format(fecha, "%Y")),
         tramo = factor(nombres[tramo], levels = nombres),
         es_2026 = anio == "2026")

evento <- filter(med, periodo == "evento")

g <- ggplot(med, aes(x = ndti, y = anio, fill = es_2026)) +
  geom_density_ridges(scale = 1.8, rel_min_height = 0.01, colour = "white",
                      linewidth = 0.4, alpha = 0.9,
                      quantile_lines = TRUE, quantiles = 2) +
  geom_segment(data = evento,
               aes(x = ndti, xend = ndti, y = as.numeric(anio) - 0.05,
                   yend = as.numeric(anio) + 0.6),
               colour = "#c0392b", linewidth = 1.1, inherit.aes = FALSE) +
  scale_fill_manual(values = c(`FALSE` = "#7f8c9a", `TRUE` = "#e8a598"), guide = "none") +
  facet_wrap(~ tramo, nrow = 1) +
  labs(x = "NDTI (turbidez)", y = NULL,
       title = "Turbidez del agua por temporada, noviembre y diciembre",
       subtitle = "Cada curva es la distribución de un año (la línea blanca es la mediana). Trazos rojos: imágenes desde el 25-11-2026.") +
  theme_minimal(base_size = 11) +
  theme(panel.grid.minor = element_blank(),
        panel.grid.major.y = element_blank(),
        strip.text = element_text(face = "bold"))

ggsave("figuras/ridgeline_ndti.png", g, width = 12, height = 6.5, dpi = 150, bg = "white")
cat("Guardado: figuras/ridgeline_ndti.png\n")