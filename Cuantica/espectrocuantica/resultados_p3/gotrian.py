import os

import matplotlib.pyplot as plt


def dibujar_grotrian(
    titulo,
    niveles,
    transiciones,
    archivo_salida,
    figsize=(8, 10),
    ylim=None,
    xlim=None,
    bar_width=0.9,
):
    fig, ax = plt.subplots(figsize=figsize, facecolor="white")
    ax.set_facecolor("white")

    # Dibujar niveles horizontales (negro) y etiquetas a la izquierda
    for nombre, (xc, e) in niveles.items():
        x0, x1 = xc - bar_width / 2, xc + bar_width / 2
        ax.plot([x0, x1], [e, e], color="black", linewidth=1.8, zorder=3)
        ax.text(
            x0 - 0.08,
            e,
            nombre,
            ha="right",
            va="center",
            fontsize=9,
            color="black",
        )

    # Dibujar transiciones (rojo) y etiquetas de longitud de onda observada
    for sup, inf, etiqueta, dy, dx in transiciones:
        x_sup, y_sup = niveles[sup]
        x_inf, y_inf = niveles[inf]
        ax.plot(
            [x_sup, x_inf], [y_sup, y_inf], color="#d62728", linewidth=1.0, zorder=2
        )

        xm = (x_sup + x_inf) / 2 + dx
        ym = (y_sup + y_inf) / 2 + dy
        ax.text(
            xm,
            ym,
            etiqueta,
            ha="center",
            va="center",
            fontsize=8,
            color="black",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.8),
            zorder=4,
        )

    ax.set_title(titulo, fontsize=13, pad=18)
    ax.set_ylabel("Energia de excitacion relativa (cm-1)", fontsize=10, labelpad=12)

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    if ylim:
        ax.set_ylim(*ylim)
    if xlim:
        ax.set_xlim(*xlim)

    fig.text(
        0.5,
        0.03,
        "Longitudes observadas; * indica posible recorte. NIST se compara en la tabla.",
        ha="center",
        va="center",
        fontsize=10,
        color="black",
    )

    plt.subplots_adjust(left=0.14, right=0.96, top=0.91, bottom=0.08)

    # Guardar en la misma carpeta donde ejecutas el script
    ruta_completa = os.path.abspath(archivo_salida)
    plt.savefig(ruta_completa, dpi=300, facecolor="white")
    print(f"Guardado en: {ruta_completa}")


# ============================================================
# 1. HELIO (He I) — Separación amplia en 6 columnas
# ============================================================
e_2s_3S = 0.0
e_2s_1S = 6421.0
e_2p_3Po = 9231.0
e_2p_1Po = 11279.0

niveles_he = {
    # Tripletes (izquierda)
    "1s2s ³S": (0.8, e_2s_3S),
    "1s2p ³P°": (0.8, e_2p_3Po),
    "1s3s ³S": (0.8, e_2p_3Po + 1e7 / 705.9800),
    "1s3p ³P°": (2.5, e_2s_3S + 1e7 / 388.9530),
    "1s3d ³D": (2.5, e_2p_3Po + 1e7 / 587.4380),
    # Singletes (derecha, separados en 3 columnas para evitar apilamiento)
    "1s2s ¹S": (4.5, e_2s_1S),
    "1s2p ¹P°": (4.5, e_2p_1Po),
    "1s3s ¹S": (4.5, e_2p_1Po + 1e7 / 728.0090),
    "1s3d ¹D": (6.2, e_2p_1Po + 1e7 / 668.2140),
    "1s3p ¹P°": (7.9, e_2s_1S + 1e7 / 501.4560),
    "1s4s ¹S": (9.6, e_2p_1Po + 1e7 / 504.6710),
}

transiciones_he = [
    ("1s3p ³P°", "1s2s ³S", "390.1 nm", -3000, -0.40),
    ("1s3d ³D", "1s2p ³P°", "585.9 nm", 2000, 0.35),
    ("1s3s ³S", "1s2p ³P°", "706.9 nm*", 0, -0.60),
    ("1s3s ¹S", "1s2p ¹P°", "727.1 nm", 0, -0.60),
    ("1s3d ¹D", "1s2p ¹P°", "666.6 nm", -2500, 0.35),
    ("1s3p ¹P°", "1s2s ¹S", "505.4 nm", -1500, 0.45),
    ("1s4s ¹S", "1s2p ¹P°", "505.4 nm", 4800, 0.30),
]

dibujar_grotrian(
    titulo="He I: transiciones detectadas",
    niveles=niveles_he,
    transiciones=transiciones_he,
    archivo_salida="helio_grotrian.png",
    figsize=(15, 9.5),
    xlim=(-0.6, 10.6),
    ylim=(-2000, 34000),
    bar_width=0.65,
)
# ============================================================
# 2. MERCURIO (Hg I) — Etiquetas separadas
# ============================================================
e_6p_3Po0 = 0.0
e_6p_3Po1 = 1767.0
e_6p_3Po2 = 6397.0

e_7s_3S1 = e_6p_3Po0 + 1e7 / 404.6564  # ~24712 cm^-1
e_6d_3D2 = e_6p_3Po2 + 1e7 / 365.4843  # ~33758 cm^-1
e_6d_3D3 = e_6p_3Po1 + 1e7 / 365.0579  # ~29160 cm^-1

# Más separación horizontal (x) y barras un poco más cortas
niveles_hg = {
    "6p ³P°₀": (1.0, e_6p_3Po0),
    "6p ³P°₁": (2.8, e_6p_3Po1),
    "6p ³P°₂": (4.6, e_6p_3Po2),
    "7s ³S₁": (2.8, e_7s_3S1),
    "6d ³D₃ (Hg-1)": (1.4, e_6d_3D3),
    "6d ³D₂ (Hg-2)": (4.2, e_6d_3D2),
}

# Textos desplazados en (dy, dx) para que no se monten sobre las líneas ni entre sí
transiciones_hg = [
    ("7s ³S₁", "6p ³P°₀", "405.1 nm", -1800, -0.45),
    ("7s ³S₁", "6p ³P°₁", "435.1 nm", -400, 0.00),
    ("7s ³S₁", "6p ³P°₂", "545.6 nm*", -1600, 0.45),
    ("6d ³D₃ (Hg-1)", "6p ³P°₁", "365.1 nm", 4500, -0.38),
    ("6d ³D₂ (Hg-2)", "6p ³P°₂", "365.1 nm", 3500, 0.45),
]

dibujar_grotrian(
    titulo="Hg I: transiciones de calibración detectadas",
    niveles=niveles_hg,
    transiciones=transiciones_hg,
    archivo_salida="mercurio_grotrian.png",
    figsize=(11, 9),
    xlim=(-0.2, 5.6),
    ylim=(-2000, 36500),
    bar_width=0.65,
)
# Abrir ambas ventanas en pantalla
plt.show()
