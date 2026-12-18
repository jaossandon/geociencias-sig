# 04_comparar.R
# Compara las mediciones del evento (desde el 25-11-2026) con la referencia
# de noviembre y diciembre (2019-2025 y 2026 antes del 25-11), por tramo e índice.
#
# 1. Puntaje z robusto de cada imagen del evento:
#      z = (x - mediana_ref) / (1.4826 * MAD_ref)   (mad() de R ya incluye 1.4826)
#    |z| > 2 indica un valor fuera de lo habitual para esa época del año.
# 2. Percentil del valor del evento dentro de la referencia.
# 3. Contraste con el control: diferencia San Francisco - Molina en la misma
#    imagen. Si el cambio viene de la mina, la diferencia debería salirse de
#    su rango histórico; si viene del clima, ambos ríos cambian juntos.
#
# Entrada : datos/mediciones.csv
# Salidas : datos/comparacion.csv, datos/contraste_control.csv,
#           figuras/comparacion_anual.png
#
# Se ejecuta desde la carpeta mapocho-satelital.

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(readr)
  library(ggplot2)
})

indices <- c("ndwi", "mndwi", "ndti", "fe")

# --- Lectura y limpieza --------------------------------------------------------
# Algunas fechas aparecen dos veces porque la escena se reprocesó:
# se deja la versión con más píxeles válidos.
med <- read_csv("datos/mediciones.csv", show_col_types = FALSE) |>
  filter(!is.na(ndti)) |>
  group_by(fecha, tramo) |>
  slice_max(pct_valido, n = 1, with_ties = FALSE) |>
  ungroup() |>
  mutate(anio = as.integer(format(fecha, "%Y")))

largo <- med |>
  pivot_longer(all_of(indices), names_to = "indice", values_to = "valor")

# --- 1 y 2: evento contra referencia, por tramo ---------------------------------
referencia <- largo |>
  filter(periodo == "referencia") |>
  group_by(tramo, indice) |>
  summarise(n_ref = n(),
            mediana_ref = median(valor),
            mad_ref = mad(valor),
            p05_ref = quantile(valor, 0.05),
            p95_ref = quantile(valor, 0.95),
            .groups = "drop")

percentil <- function(x, ref) round(100 * mean(ref <= x), 1)

comparacion <- largo |>
  filter(periodo == "evento") |>
  left_join(referencia, by = c("tramo", "indice")) |>
  rowwise() |>
  mutate(z = (valor - mediana_ref) / mad_ref,
         percentil = percentil(valor,
                               largo$valor[largo$periodo == "referencia" &
                                           largo$tramo == tramo &
                                           largo$indice == indice])) |>
  ungroup() |>
  select(fecha, tramo, indice, valor, mediana_ref, p05_ref, p95_ref, z, percentil) |>
  arrange(indice, tramo, fecha)

write_csv(comparacion, "datos/comparacion.csv")

cat("\n=== Evento frente a la referencia ===\n")
print(comparacion |> mutate(across(where(is.double), \(v) round(v, 3))), n = Inf)

# --- 3: contraste con el tramo de control (San Francisco - Molina) --------------
contraste <- largo |>
  filter(tramo %in% c("san_francisco", "molina")) |>
  select(fecha, periodo, tramo, indice, valor) |>
  pivot_wider(names_from = tramo, values_from = valor) |>
  filter(!is.na(san_francisco), !is.na(molina)) |>
  mutate(diferencia = san_francisco - molina)

ref_dif <- contraste |>
  filter(periodo == "referencia") |>
  group_by(indice) |>
  summarise(mediana_ref = median(diferencia), mad_ref = mad(diferencia),
            n_ref = n(), .groups = "drop")

contraste_evento <- contraste |>
  filter(periodo == "evento") |>
  left_join(ref_dif, by = "indice") |>
  mutate(z = (diferencia - mediana_ref) / mad_ref) |>
  select(fecha, indice, san_francisco, molina, diferencia, mediana_ref, z, n_ref)

write_csv(contraste_evento, "datos/contraste_control.csv")

cat("\n=== Contraste San Francisco - Molina (misma imagen) ===\n")
print(contraste_evento |> mutate(across(where(is.double), \(v) round(v, 3))), n = Inf)

# --- Figura: distribución anual y valores del evento ---------------------------
nombres <- c(san_francisco = "San Francisco (afectado)",
             molina = "Molina (control)",
             mapocho = "Mapocho (aguas abajo)")
etiquetas <- c(ndti = "NDTI (turbidez)", fe = "B04 / B02 (hierro)")

datos_fig <- largo |>
  filter(indice %in% names(etiquetas)) |>
  mutate(tramo = factor(nombres[tramo], levels = nombres),
         indice = factor(etiquetas[indice], levels = etiquetas))

g <- ggplot(datos_fig, aes(x = factor(anio), y = valor)) +
  geom_boxplot(data = filter(datos_fig, periodo == "referencia"),
               fill = "grey85", colour = "grey40", outlier.size = 0.8) +
  geom_point(data = filter(datos_fig, periodo == "evento"),
             colour = "#c0392b", size = 2.8) +
  facet_grid(indice ~ tramo, scales = "free_y") +
  labs(x = NULL, y = NULL,
       title = "Noviembre y diciembre, 2019-2026",
       subtitle = "Cajas: imágenes de cada año antes del evento. Puntos rojos: imágenes desde el 25-11-2026.") +
  theme_minimal(base_size = 11) +
  theme(panel.grid.minor = element_blank(),
        axis.text.x = element_text(angle = 45, hjust = 1))

ggsave("figuras/comparacion_anual.png", g, width = 11, height = 6.5, dpi = 150, bg = "white")
cat("\nGuardado: datos/comparacion.csv, datos/contraste_control.csv, figuras/comparacion_anual.png\n")