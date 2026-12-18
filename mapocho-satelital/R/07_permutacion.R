# 07_permutacion.R
# Prueba de permutación para el diseño afectado / control.
#
# Para cada imagen se calcula la diferencia entre el río afectado y el control:
#
#   D_i = x_i(San Francisco) - x_i(Molina)
#
# El estadístico es la diferencia de medias entre el evento y la referencia:
#
#   T = media(D | evento) - media(D | referencia)
#
# Si las descargas no cambian nada, las etiquetas "evento" y "referencia" son
# intercambiables. Se reparten al azar 10 000 veces y se cuenta qué fracción de
# esas permutaciones da un |T| tan grande como el observado: ese es el valor p.
# No supone normalidad ni varianzas iguales.
#
# Referencia: 2021 en adelante (2019 y 2020 tienen otro nivel en los tres ríos).
#
# Entrada : datos/mediciones.csv
# Salidas : datos/permutacion.csv, figuras/permutacion.png
#
# Se ejecuta desde la carpeta mapocho-satelital.

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(readr)
  library(ggplot2)
})

set.seed(2026)
N_PERM <- 10000
indices <- c(ndti = "NDTI (turbidez)", fe = "B04 / B02 (hierro)")

dif <- read_csv("datos/mediciones.csv", show_col_types = FALSE) |>
  filter(!is.na(ndti), fecha >= as.Date("2021-01-01"),
         tramo %in% c("san_francisco", "molina")) |>
  group_by(fecha, tramo) |>
  slice_max(pct_valido, n = 1, with_ties = FALSE) |>
  ungroup() |>
  select(fecha, periodo, tramo, all_of(names(indices))) |>
  pivot_longer(all_of(names(indices)), names_to = "indice", values_to = "valor") |>
  pivot_wider(names_from = tramo, values_from = valor) |>
  filter(!is.na(san_francisco), !is.na(molina)) |>
  mutate(D = san_francisco - molina)

permutar <- function(D, es_evento, n = N_PERM) {
  T_obs <- mean(D[es_evento]) - mean(D[!es_evento])
  k <- sum(es_evento)
  T_perm <- replicate(n, {
    idx <- sample(length(D), k)
    mean(D[idx]) - mean(D[-idx])
  })
  # Se suma 1 arriba y abajo para no reportar nunca p = 0 (Phipson y Smyth, 2010)
  p <- (sum(abs(T_perm) >= abs(T_obs)) + 1) / (n + 1)
  list(T_obs = T_obs, T_perm = T_perm, p = p)
}

resultados <- list()
distribuciones <- list()
for (k in names(indices)) {
  d <- filter(dif, indice == k)
  r <- permutar(d$D, d$periodo == "evento")
  resultados[[k]] <- tibble(indice = k,
                            n_evento = sum(d$periodo == "evento"),
                            n_referencia = sum(d$periodo == "referencia"),
                            T_observado = r$T_obs,
                            p_valor = r$p)
  distribuciones[[k]] <- tibble(indice = indices[[k]], T = r$T_perm, T_obs = r$T_obs, p = r$p)
}

tabla <- bind_rows(resultados)
write_csv(tabla, "datos/permutacion.csv")
cat("\n=== Prueba de permutación (San Francisco - Molina), 10 000 permutaciones ===\n")
print(tabla |> mutate(across(where(is.double), \(v) signif(v, 3))))

dist <- bind_rows(distribuciones)
etiquetas <- dist |>
  distinct(indice, T_obs, p) |>
  mutate(texto = sprintf("T observado = %+.3f\np = %.3f", T_obs, p))

g <- ggplot(dist, aes(x = T)) +
  geom_histogram(bins = 60, fill = "#aab4bf", colour = "white", linewidth = 0.2) +
  geom_vline(data = etiquetas, aes(xintercept = T_obs), colour = "#c0392b", linewidth = 1) +
  geom_text(data = etiquetas, aes(x = T_obs, y = Inf, label = texto),
            vjust = 1.3, hjust = -0.08, size = 3.4, lineheight = 0.95) +
  facet_wrap(~ indice, scales = "free") +
  labs(x = "T = media(D | evento) - media(D | referencia)", y = "Permutaciones",
       title = "¿Cambió el San Francisco respecto del Molina después del 25-11-2026?",
       subtitle = "Gris: lo que se esperaría solo por azar (10 000 permutaciones). Rojo: lo observado.") +
  theme_minimal(base_size = 11) +
  theme(panel.grid.minor = element_blank(), strip.text = element_text(face = "bold"))

ggsave("figuras/permutacion.png", g, width = 11, height = 4.8, dpi = 150, bg = "white")
cat("\nGuardado: datos/permutacion.csv y figuras/permutacion.png\n")