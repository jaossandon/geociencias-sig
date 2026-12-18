"""
promo_curso.py
Short vertical de texto animado y gráficos que usa el análisis mapocho-satelital como
ejemplo para invitar a un curso de análisis de datos con R y Python.
Dura unos 2:12, bajo el límite de 2:20 de X, y se renderiza a 720x1280 y 30 fps
para que X, YouTube Shorts, Instagram y TikTok lo acepten sin problemas.

Render de prueba (rápido):
    manim -r 360,640 --fps 15 promo_curso.py PromoCurso
Render final (usa manim.cfg: 720x1280, 30 fps):
    manim promo_curso.py PromoCurso
"""

from pathlib import Path

from manim import *

# ══════════════════════════════════════════
# RUTAS
# ══════════════════════════════════════════
CARPETA = Path(__file__).resolve().parent
LOGO = CARPETA / "assets" / "logoprofejorge.png"
FIGURAS = CARPETA.parent / "figuras"      # los gráficos que generan los scripts

# ══════════════════════════════════════════
# LETRA: LaTeX sin serifas (texto y fórmulas)
# ══════════════════════════════════════════
PLANTILLA = TexTemplate()
PLANTILLA.add_to_preamble(
    r"\usepackage[T1]{fontenc}"
    r"\usepackage{lmodern}"
    r"\usepackage{sansmath}"
    r"\sansmath"
    r"\renewcommand{\familydefault}{\sfdefault}"
    r"\hyphenpenalty=10000 \exhyphenpenalty=10000"   # sin cortar palabras con guion
)

# ══════════════════════════════════════════
# PALETA
# ══════════════════════════════════════════
DORADO = "#FFD700"
CIAN = "#00FFFF"
AMARILLO = "#FFFF00"
BLANCO = "#FFFFFF"
GRIS = "#8A8A8A"
ROJO = "#FF3333"
VERDE = "#3DFF8F"
AZUL_PY = "#4FA8FF"       # Python
AZUL_R = "#7FB2FF"        # R
W_SAFE = 8.0

# ══════════════════════════════════════════
# CAPAS FIJAS DE LA PANTALLA
# ══════════════════════════════════════════
Y_TITLE = 7.0
Y_TEXT = 4.6
Y_LEYENDA = 5.6          # leyenda de los gráficos, abajo
ALTO_ZOOM = 6.2          # alto de un gráfico apaisado al acercarlo
WHATSAPP = r"+56\,9\,5643\,2430"


# ══════════════════════════════════════════
# AYUDAS DE TEXTO
# ══════════════════════════════════════════
def fit(m, ancho=W_SAFE):
    if m.width > ancho:
        m.scale_to_fit_width(ancho)
    return m


def T(cadena, s=40, c=CIAN):
    return fit(Tex(r"\textbf{" + cadena + "}", tex_template=PLANTILLA, font_size=s, color=c))


def X(cadena, s=34, c=BLANCO):
    return fit(Tex(cadena, tex_template=PLANTILLA, font_size=s, color=c))


def M(tex, s=60, c=BLANCO):
    return fit(MathTex(tex, tex_template=PLANTILLA, font_size=s, color=c))


def explica(cadena):
    parrafo = r"\begin{minipage}{5.8cm}\centering " + cadena + r"\end{minipage}"
    return X(parrafo, 46).move_to(UP * Y_TEXT)


def vineta(cadena, s=44, c=BLANCO):
    # Viñeta con sangría francesa: las líneas siguientes quedan alineadas al texto
    return X(r"\begin{minipage}{5.9cm}\raggedright\hangindent=1em\hangafter=1 $\bullet$\ " + cadena
             + r"\end{minipage}", s, c)


def lista(*items, s=44, buff=0.5):
    return VGroup(*[vineta(i, s) for i in items]).arrange(DOWN, buff=buff, aligned_edge=LEFT)


def figura(nombre, ancho=8.6, alto=7.0):
    # Gráfico del análisis (carpeta figuras/ del proyecto)
    img = ImageMobject(str(FIGURAS / nombre))
    img.scale_to_fit_width(ancho)
    if img.height > alto:
        img.scale_to_fit_height(alto)
    return img.move_to(DOWN * 1.0)


class PromoCurso(Scene):

    # ---------- piezas comunes ----------
    def logo(self):
        imagen = ImageMobject(str(LOGO)).scale_to_fit_height(5.0)
        self.play(FadeIn(imagen, scale=0.9), run_time=1.2)
        self.wait(1.0)
        self.play(FadeOut(imagen), run_time=0.8)

    def mostrar(self, anterior, nombre, texto, entrada=RIGHT, alto=7.0, espera=3.0):
        # Cambia el gráfico en pantalla y su leyenda; devuelve el gráfico nuevo.
        # Si el gráfico es apaisado, después de mostrarlo entero se acerca y
        # recorre de izquierda a derecha para que se lea en el celular.
        img = figura(nombre, alto=alto)
        leyenda = X(r"\begin{minipage}{6.2cm}\centering " + texto + r"\end{minipage}", 40, GRIS)
        leyenda.move_to(DOWN * Y_LEYENDA)
        salida = []
        if anterior is not None:
            salida = [FadeOut(anterior, shift=-entrada * 0.6), FadeOut(self.leyenda)]
        self.play(*salida, FadeIn(img, shift=entrada * 0.6), FadeIn(leyenda, shift=UP * 0.2),
                  run_time=1.4)
        self.leyenda = leyenda
        if img.width / img.height > 1.3:
            self.wait(1.0)
            k = ALTO_ZOOM / img.height
            borde = config.frame_width / 2 - 0.2
            self.play(img.animate.scale(k).move_to(DOWN * 1.0 + RIGHT * (img.width * k / 2 - borde)),
                      run_time=1.0)
            self.play(img.animate.shift(LEFT * (img.width - 2 * borde)), run_time=espera - 1.0,
                      rate_func=rate_functions.ease_in_out_sine)
            self.wait(0.6)
        else:
            self.wait(espera)
        return img

    def cambiar(self, viejo, nuevo, t=1.8):
        self.play(ReplacementTransform(viejo, nuevo), run_time=t)
        return nuevo

    def construct(self):

        self.logo()

        # ================================================
        # ACTO 1: EL GANCHO
        # ================================================
        h1 = X(r"Una minera, un río\\y una denuncia.", 50).move_to(UP * 2.6)
        h2 = T(r"¿Se puede comprobar\\desde el espacio?", 52, CIAN).next_to(h1, DOWN, buff=0.8)
        h3 = T(r"Con datos gratis\\y código propio.", 52, AMARILLO).next_to(h2, DOWN, buff=0.8)
        for h, espera in ((h1, 1.2), (h2, 1.2), (h3, 1.6)):
            self.play(FadeIn(h, shift=UP * 0.2), run_time=2.0)
            self.wait(espera)
        self.play(FadeOut(VGroup(h1, h2, h3), shift=UP * 0.4), run_time=1.2)

        titulo = T(r"Análisis de datos\\con R y Python", 50, DORADO).move_to(UP * Y_TITLE)
        self.play(Write(titulo), run_time=2.0)

        # ================================================
        # ACTO 2: EL CASO
        # ================================================
        explain = explica(r"El caso: desde el \textbf{25-11-2026} se informan descargas "
                          r"de la minera Los Bronces hacia el río San Francisco.")
        self.play(Write(explain), run_time=2.0)

        rio = VGroup(
            T("Río San Francisco", 46, CIAN),
            M(r"\downarrow", 60, GRIS),
            T("Río Mapocho", 46, CIAN),
            M(r"\downarrow", 60, GRIS),
            T("Santiago", 46, BLANCO),
        ).arrange(DOWN, buff=0.35).move_to(DOWN * 1.2)
        self.play(LaggedStart(*[FadeIn(m, shift=DOWN * 0.3) for m in rio], lag_ratio=0.35),
                  run_time=2.5)
        self.wait(1.5)

        explain = self.cambiar(explain, explica(
            r"Los datos: el satélite europeo \textbf{Sentinel-2}. Gratis, "
            r"una imagen cada $5$ días, $10$ m por píxel."))
        img = figura("antes_despues.png", alto=8.6)
        self.play(FadeOut(rio, shift=LEFT * 0.5), FadeIn(img, scale=0.9), run_time=2.0)
        self.wait(3.0)

        explain = self.cambiar(explain, explica(
            r"La idea: comparar el río \textbf{afectado} con un río \textbf{control} "
            r"vecino, en la misma imagen y el mismo día."))
        afectado = VGroup(T("San Francisco", 42, ROJO), X("afectado", 34, GRIS)).arrange(DOWN, buff=0.2)
        control = VGroup(T("Molina", 42, VERDE), X("control", 34, GRIS)).arrange(DOWN, buff=0.2)
        vs = T("vs", 46, BLANCO)
        diseno = VGroup(afectado, vs, control).arrange(RIGHT, buff=0.6).move_to(DOWN * 1.2)
        self.play(FadeOut(img, shift=DOWN * 0.4), FadeIn(afectado, shift=RIGHT * 0.4),
                  FadeIn(control, shift=LEFT * 0.4), run_time=1.8)
        self.play(GrowFromCenter(vs), run_time=1.0)
        self.wait(2.0)

        # ================================================
        # ACTO 3: PYTHON (cada gráfico con su leyenda)
        # ================================================
        cab_py = T("Lo que hicimos en Python", 50, AZUL_PY).move_to(UP * Y_TEXT)
        self.play(ReplacementTransform(explain, cab_py), FadeOut(diseno, shift=UP * 0.4),
                  run_time=1.6)
        img = self.mostrar(None, "perfil_longitudinal.png",
                           r"Turbidez y hierro a lo largo de cada río, km a km.", entrada=RIGHT)
        img = self.mostrar(img, "mapa_relieve.png",
                           r"El cambio entre fechas sobre el relieve de la cordillera.", entrada=UP)

        # ================================================
        # ACTO 4: R
        # ================================================
        cab_r = T("Lo que hicimos en R", 50, AZUL_R).move_to(UP * Y_TEXT)
        self.play(ReplacementTransform(cab_py, cab_r), run_time=1.4)
        img = self.mostrar(img, "comparacion_anual.png",
                           r"Cada temporada de $2019$ a $2026$; en rojo, después del 25-11.", entrada=DOWN)
        img = self.mostrar(img, "ridgeline_ndti.png",
                           r"La turbidez de cada año como una cordillera.", entrada=LEFT)
        img = self.mostrar(img, "calendario_ndti.png",
                           r"Cada casilla es una imagen: rojo, más turbio; azul, menos.", entrada=DOWN)
        img = self.mostrar(img, "permutacion.png",
                           r"Prueba de permutación: $10\,000$ repartos al azar.", entrada=RIGHT)
        img = self.mostrar(img, "mapa_tramos_r.png",
                           r"Cada tramo según cuánto se alejó de lo normal.", entrada=UP, alto=8.4)
        self.play(FadeOut(img), FadeOut(self.leyenda), run_time=1.0)

        # ================================================
        # ACTO 5: RESULTADOS
        # ================================================
        cab_res = T("Resultados", 52, DORADO).move_to(UP * Y_TEXT)
        self.play(ReplacementTransform(cab_r, cab_res), run_time=1.4)

        r1 = X(r"Después del 25-11 hubo solo\\$2$ imágenes sin nubes.", 42).move_to(UP * 2.2)
        self.play(FadeIn(r1, shift=UP * 0.3), run_time=1.2)
        self.wait(1.5)

        r2 = M(r"z = -2.48", 80, CIAN).move_to(UP * 0.2)
        r2n = X(r"Turbidez del San Francisco el 28-11,\\frente a su historia.", 36, GRIS
                ).next_to(r2, DOWN, buff=0.4)
        self.play(GrowFromCenter(r2), run_time=1.2)
        self.play(FadeIn(r2n), run_time=0.8)
        self.wait(1.5)

        r3 = M(r"p = 0.012", 80, AMARILLO).move_to(DOWN * 3.4)
        r3n = X(r"Pero \textbf{al revés}: el río quedó\\\textbf{menos} turbio que el control.", 40, ROJO
                ).next_to(r3, DOWN, buff=0.4)
        self.play(Write(r3), run_time=1.2)
        self.play(FadeIn(r3n, shift=UP * 0.2), run_time=1.0)
        self.play(Circumscribe(r3n, color=ROJO), run_time=1.2)
        self.wait(2.0)

        # ================================================
        # ACTO 6: CONCLUSIONES
        # ================================================
        cab_con = T("Conclusiones", 52, DORADO).move_to(UP * Y_TEXT)
        conclusiones = lista(
            r"No se ve más turbidez ni hierro propios del San Francisco.",
            r"Lo único significativo va en sentido contrario.",
            r"Lo disuelto (metales, pH) no se ve desde el espacio.",
            r"Para cauces tan angostos hacen falta imágenes de mayor resolución, "
            r"que son pagadas. Pero con las gratuitas ya se puede analizar y concluir.",
            s=40)
        caja = SurroundingRectangle(conclusiones, color=DORADO, buff=0.4, corner_radius=0.2)
        bloque = VGroup(caja, conclusiones).move_to(DOWN * 1.0)
        self.play(ReplacementTransform(cab_res, cab_con),
                  FadeOut(VGroup(r1, r2, r2n, r3, r3n), shift=DOWN * 0.4), run_time=1.5)
        self.play(Create(caja), run_time=1.0)
        for item, espera in zip(conclusiones, (1.8, 1.8, 1.8, 3.2)):
            self.play(FadeIn(item, shift=UP * 0.2), run_time=1.0)
            self.wait(espera)
        self.wait(0.5)

        leccion = VGroup(
            X(r"No encontrar la señal", 50),
            T(r"también es un resultado.", 52, CIAN),
        ).arrange(DOWN, buff=0.4).move_to(DOWN * 0.5)
        self.play(FadeOut(VGroup(bloque, cab_con), shift=UP * 0.4), run_time=1.2)
        self.play(Write(leccion[0]), run_time=1.5)
        self.play(FadeIn(leccion[1], scale=1.2), run_time=1.5)
        self.wait(2.5)

        # ================================================
        # ACTO 7: INVITACIÓN
        # ================================================
        inv1 = T(r"¿Quieres aprender\\a hacer esto?", 54, CIAN).move_to(UP * 3.2)
        inv2 = X(r"Curso de análisis de datos\\con R y Python", 46).next_to(inv1, DOWN, buff=0.9)
        self.play(FadeOut(leccion, shift=UP * 0.4), FadeOut(titulo), run_time=1.0)
        self.play(FadeIn(inv1, shift=DOWN * 0.3), run_time=1.5)
        self.play(FadeIn(inv2, shift=UP * 0.3), run_time=1.5)
        self.wait(1.5)

        wsp1 = T("Contáctame al WhatsApp", 48, VERDE).next_to(inv2, DOWN, buff=1.2)
        wsp2 = M(WHATSAPP, 84, BLANCO).next_to(wsp1, DOWN, buff=0.5)
        self.play(Write(wsp1), run_time=1.5)
        self.play(GrowFromCenter(wsp2), run_time=1.5)
        self.play(Indicate(wsp2, color=VERDE, scale_factor=1.1), run_time=1.5)
        self.wait(3.0)
        self.play(FadeOut(VGroup(inv1, inv2, wsp1, wsp2)), run_time=1.0)

        self.logo()