import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from leveldiagram import LD
from networkx import DiGraph

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "espectrocuantica"
OUTPUT_DIR = DATA_DIR / "resultados_p3"
SPECTRA = {
    "hidrogeno": ("Hidrogeno.csv", "hidrogeno_100ms.csv", "hidrogeno_2000ms.csv"),
    "helio": ("helio.csv", "helio_3000ms.csv"),
    "mercurio": ("mercurio.csv",),
}
MERCURY_REFERENCE_NM = np.array(
    [365.0579, 365.48429, 404.65643, 435.8335, 546.075, 576.961, 578.969, 579.067]
)
NIST_HYDROGEN = [
    ("2-3", 656.2852, "500000"),
    ("2-4", 486.1350, "180000"),
    ("2-5", 434.0472, "90000"),
    ("2-6", 410.1734, "70000"),
    ("2-7", 397.0075, "30000"),
    ("2-8", 388.9064, "70000"),
    ("2-9", 383.5397, "30000"),
    ("2-10", 379.7909, "17000"),
    ("2-11", 377.0633, "9000"),
    ("2-12", 375.0151, "8000"),
    ("2-13", 373.4369, "6000"),
    ("2-14", 372.1946, "5000"),
    ("2-15", 371.1978, "3300"),
]
NIST_HELIUM = [
    ("1s4p 3Po", "1s2s 3S", 318.639, "2*20"),
    ("1s3p 3Po", "1s2s 3S", 388.953, "2*500"),
    ("1s4p 1Po", "1s2s 1S", 396.588, "20"),
    ("1s5d 3D", "1s2p 3Po", 402.614, "4*50"),
    ("1s5s 3S", "1s2p 3Po", 412.258, "2*12"),
    ("1s4d 1D", "1s2p 1Po", 438.374, "10"),
    ("1s4d 3D", "1s2p 3Po", 447.214, "5*200,25"),
    ("1s4s 3S", "1s2p 3Po", 471.724, "2*30"),
    ("1s5d 1D", "1s2p 1Po", 492.215, "20"),
    ("1s3p 1Po", "1s2s 1S", 501.456, "100"),
    ("1s4s 1S", "1s2p 1Po", 504.671, "10"),
    ("1s3d 3D", "1s2p 3Po", 587.438, "4*500,100"),
    ("1s3d 1D", "1s2p 1Po", 668.214, "100"),
    ("1s3s 3S", "1s2p 3Po", 705.980, "2*200,30"),
    ("1s3s 1S", "1s2p 1Po", 728.009, "50"),
]


def read_spectrum(path):
    metadata = {}
    wavelengths = []
    values = []
    data_started = False
    with path.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.reader(source):
            if not row:
                continue
            if not data_started:
                if row[0].strip() == "End Header":
                    data_started = True
                elif len(row) >= 2:
                    metadata[row[0].strip()] = ",".join(
                        value.strip() for value in row[1:]
                    )
                continue
            if row[0].strip().lower() == "nm":
                continue
            if len(row) < 2:
                continue
            wavelengths.append(float(row[0]))
            values.append(float(row[1]))
    if not data_started or len(wavelengths) < 3:
        raise ValueError(f"No se encontraron datos nm,Value válidos en {path}.")
    wavelength = np.asarray(wavelengths, dtype=float)
    intensity = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(wavelength)) or not np.all(np.isfinite(intensity)):
        raise ValueError(f"Hay valores no finitos en {path}.")
    order = np.argsort(wavelength)
    return metadata, wavelength[order], intensity[order]


def find_extrema(wavelength, intensity):
    smoothed = np.convolve(intensity, [0.25, 0.5, 0.25], mode="same")
    second_difference = np.diff(intensity, n=2)
    median_difference = np.median(second_difference)
    noise = np.median(np.abs(second_difference - median_difference)) / (
        0.6745 * np.sqrt(6)
    )
    minimum_prominence = max(2 * noise, 0.003)
    sample_step = float(np.median(np.diff(wavelength)))
    radius = max(1, round(30 / sample_step))
    extrema = []
    for index in range(1, len(smoothed) - 1):
        if (
            smoothed[index] > smoothed[index - 1]
            and smoothed[index] >= smoothed[index + 1]
        ):
            kind = "maximo"
        elif (
            smoothed[index] < smoothed[index - 1]
            and smoothed[index] <= smoothed[index + 1]
        ):
            kind = "minimo"
        else:
            continue
        left = smoothed[max(0, index - radius) : index]
        right = smoothed[index + 1 : min(len(smoothed), index + radius + 1)]
        if not len(left) or not len(right):
            continue
        if kind == "maximo":
            prominence = min(
                smoothed[index] - np.min(left),
                smoothed[index] - np.min(right),
            )
        else:
            prominence = min(
                np.max(left) - smoothed[index],
                np.max(right) - smoothed[index],
            )
        if prominence >= minimum_prominence:
            extrema.append(
                (kind, wavelength[index], intensity[index], float(prominence))
            )
    return extrema


def balmer_wavelength_nm(upper_n):
    wavelength_angstrom = 12401.456 * (4 * upper_n**2) / (13.605804 * (upper_n**2 - 4))
    return wavelength_angstrom / 10


def save_extrema(path, extrema):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["tipo", "nm", "Value_arbitrario", "prominencia"])
        writer.writerows(
            (kind, f"{wavelength:.2f}", f"{value:.7g}", f"{prominence:.7g}")
            for kind, wavelength, value, prominence in extrema
        )


def save_reference_comparison(path, reference_lines, wavelength, extrema):
    sample_step = float(np.median(np.diff(wavelength)))
    maxima = [
        (x, y, prominence) for kind, x, y, prominence in extrema if kind == "maximo"
    ]
    matched_indices = set()
    assignments = []
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(
            [
                "transicion",
                "lambda_NIST_nm",
                "intensidad_relativa_NIST_fuente",
                "lambda_pico_observado_nm",
                "diferencia_nm",
                "Value_arbitrario",
                "prominencia",
                "estado",
            ]
        )
        for transition, reference_nm, relative_intensity in reference_lines:
            if not wavelength[0] <= reference_nm <= wavelength[-1]:
                writer.writerow(
                    [
                        transition,
                        reference_nm,
                        relative_intensity,
                        "",
                        "",
                        "",
                        "",
                        "fuera del rango medido",
                    ]
                )
                continue
            neighbors = [
                other_nm
                for other_transition, other_nm, _ in reference_lines
                if other_transition != transition
                and abs(other_nm - reference_nm) < sample_step
            ]
            candidates = [
                (index, peak)
                for index, peak in enumerate(maxima)
                if index not in matched_indices
                and abs(peak[0] - reference_nm) <= sample_step * 1.1
            ]
            if not candidates:
                if neighbors:
                    blended_candidates = [
                        peak
                        for peak in maxima
                        if abs(peak[0] - reference_nm) <= sample_step * 1.1
                    ]
                    if blended_candidates:
                        observed_nm, value, prominence = min(
                            blended_candidates,
                            key=lambda peak: abs(peak[0] - reference_nm),
                        )
                        writer.writerow(
                            [
                                transition,
                                f"{reference_nm:.4f}",
                                relative_intensity,
                                f"{observed_nm:.2f}",
                                f"{observed_nm - reference_nm:.2f}",
                                f"{value:.7g}",
                                f"{prominence:.7g}",
                                "no separable por la resolucion",
                            ]
                        )
                        continue
                writer.writerow(
                    [
                        transition,
                        reference_nm,
                        relative_intensity,
                        "",
                        "",
                        "",
                        "",
                        "no separable por la resolucion"
                        if neighbors
                        else "sin maximo prominente",
                    ]
                )
                continue
            index, (observed_nm, value, prominence) = min(
                candidates, key=lambda item: abs(item[1][0] - reference_nm)
            )
            matched_indices.add(index)
            state = (
                "no separable por la resolucion"
                if neighbors
                else "asignacion tentativa"
            )
            if not neighbors and value >= 3:
                state = "posible recorte; posicion tentativa"
            writer.writerow(
                [
                    transition,
                    f"{reference_nm:.4f}",
                    relative_intensity,
                    f"{observed_nm:.2f}",
                    f"{observed_nm - reference_nm:.2f}",
                    f"{value:.7g}",
                    f"{prominence:.7g}",
                    state,
                ]
            )
            if not neighbors:
                assignments.append(
                    {
                        "transicion": transition,
                        "lambda_nist_nm": reference_nm,
                        "lambda_observada_nm": observed_nm,
                        "value": value,
                        "prominencia": prominence,
                        "estado": state,
                    }
                )
    return assignments


def save_exposure_comparison(path, spectra):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(
            [
                "transicion",
                "lambda_NIST_nm",
                "archivo",
                "exposicion_ms",
                "lambda_pico_nm",
                "Value_arbitrario",
                "Value_por_ms",
            ]
        )
        for transition, reference_nm, _ in NIST_HYDROGEN:
            for filename in SPECTRA["hidrogeno"]:
                result = spectra.get(("hidrogeno", filename))
                if result is None:
                    continue
                metadata, _, _, extrema = result
                exposure = float(metadata.get("ExposureTime", 0))
                peaks = [
                    (x, y)
                    for kind, x, y, _ in extrema
                    if kind == "maximo" and abs(x - reference_nm) <= 5.5
                ]
                if not peaks:
                    writer.writerow(
                        [
                            transition,
                            f"{reference_nm:.4f}",
                            filename,
                            exposure,
                            "",
                            "",
                            "",
                        ]
                    )
                    continue
                observed_nm, value = min(
                    peaks, key=lambda peak: abs(peak[0] - reference_nm)
                )
                writer.writerow(
                    [
                        transition,
                        f"{reference_nm:.4f}",
                        filename,
                        exposure,
                        f"{observed_nm:.2f}",
                        f"{value:.7g}",
                        f"{value / exposure:.7g}" if exposure else "",
                    ]
                )


def plot_hydrogen_grotrian(assignments):
    graph = DiGraph()
    rydberg_cm = 13.605804 * 8065.543937
    lower_energy = rydberg_cm * (1 - 1 / 2**2)
    graph.add_node(
        "n=2",
        energy=lower_energy,
        xpos=0,
        left_text="n=2",
        width=0.7,
        text_kw={"fontsize": 8},
    )
    for column, assignment in enumerate(assignments, start=1):
        upper_n = int(assignment["transicion"].split("-")[1])
        observed_nm = assignment["lambda_observada_nm"]
        state = assignment["estado"]
        graph.add_node(
            f"n={upper_n}",
            energy=lower_energy + 1e7 / observed_nm,
            xpos=column,
            left_text=f"n={upper_n}",
            width=0.7,
            text_kw={"fontsize": 8},
        )
        graph.add_edge(
            f"n={upper_n}",
            "n=2",
            label=f"{observed_nm:.1f} nm{'*' if 'recorte' in state else ''}",
            color="tab:red",
            linewidth=0.8,
            arrowsize=0.12,
            label_kw={"fontsize": 7},
        )

    figure, axis = plt.subplots(figsize=(7, 9))
    LD(graph, ax=axis, default_label="none").draw()
    axis.set_title("H I: transiciones de Balmer detectadas")
    figure.text(
        0.04,
        0.5,
        "Energia de excitacion relativa (cm-1)",
        rotation=90,
        va="center",
    )
    figure.text(
        0.5,
        0.015,
        "Longitudes observadas; * indica posible recorte. NIST se compara en la tabla.",
        ha="center",
    )
    figure.tight_layout(rect=(0.08, 0.05, 0.98, 0.96))
    figure.savefig(OUTPUT_DIR / "hidrogeno_grotrian.png", dpi=180)
    plt.close(figure)


def plot_helium_grotrian(assignments):
    grouped = {}
    for assignment in assignments:
        if " -> " not in assignment["transicion"]:
            continue
        upper_term, lower_term = assignment["transicion"].split(" -> ", 1)
        grouped.setdefault(lower_term, []).append((upper_term, assignment))
    lower_terms = list(grouped)
    panel_count = max(1, len(lower_terms))
    rows = (panel_count + 1) // 2
    figure, axes = plt.subplots(rows, 2, figsize=(12, 5 * rows), squeeze=False)
    orbital_positions = {"s": 0, "p": 1, "d": 2}
    for axis, lower_term in zip(axes.flat, lower_terms):
        transitions = grouped[lower_term]
        graph = DiGraph()
        graph.add_node(
            lower_term,
            energy=0,
            xpos=orbital_positions[lower_term.split()[0][-1]],
            left_text=lower_term,
            width=0.8,
            text_kw={"fontsize": 7},
        )
        for upper_term, assignment in transitions:
            orbital = upper_term.split()[0][-1]
            observed_nm = assignment["lambda_observada_nm"]
            state = assignment["estado"]
            graph.add_node(
                upper_term,
                energy=1e7 / observed_nm,
                xpos=orbital_positions[orbital],
                left_text=upper_term,
                width=0.8,
                text_kw={"fontsize": 7},
            )
            graph.add_edge(
                upper_term,
                lower_term,
                label=f"{observed_nm:.1f} nm{'*' if 'recorte' in state else ''}",
                color="tab:blue" if "3" in lower_term else "tab:orange",
                linewidth=0.8,
                arrowsize=0.12,
                label_kw={"fontsize": 7},
            )
        LD(graph, ax=axis, default_label="none").draw()
        axis.set_title(f"He I: transiciones detectadas hacia {lower_term}")

    for axis in list(axes.flat)[len(lower_terms) :]:
        axis.set_visible(False)
    if not lower_terms:
        axes.flat[0].text(0.5, 0.5, "Sin transiciones asignadas", ha="center")

    figure.suptitle("He I: transiciones de la tabla NIST aportada")
    figure.text(
        0.5,
        0.015,
        "Energias relativas por panel; * indica posible recorte. No se comparan origenes entre paneles.",
        ha="center",
        fontsize=9,
    )
    figure.tight_layout(rect=(0.02, 0.05, 0.98, 0.94))
    figure.savefig(OUTPUT_DIR / "helio_grotrian.png", dpi=180)
    plt.close(figure)


def write_method_notes():
    notes = [
        "Comparacion espectral: datos locales frente a las tablas NIST aportadas.",
        "Las intensidades NIST son relativas a fuentes publicadas; no existe una escala comun entre fuentes y, en general, no estan corregidas por sensibilidad espectral.",
        "Los CSV declaran Y-Label=Arbitrary, NoiseFilter=True y AmplCorrection=True. No contienen cuentas brutas calibradas; Value/ms solo es un diagnostico, no flujo de fotones.",
        "La comparacion entre exposiciones no muestra escalado lineal de Value con el tiempo de integracion. El intervalo de espera entre medidas no aumenta las cuentas acumuladas de una exposicion.",
        "El encargo especifica 5000 V, pero esa tension no aparece en los metadatos de los CSV; se toma como condicion experimental comunicada, no como ajuste verificado desde el archivo.",
        "El muestreo nominal de 5 nm limita la asignacion de lineas cercanas y el chequeo de mercurio; picos saturados o mezclas se marcan como no concluyentes.",
    ]
    (OUTPUT_DIR / "notas_metodologia.txt").write_text(
        "\n".join(notes) + "\n", encoding="utf-8"
    )


def tex_escape(value):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(character, character) for character in str(value))


def write_longtable(output, title, headers, rows, columns):
    output.write(f"\\subsection{{{tex_escape(title)}}}\n")
    output.write("\\scriptsize\n")
    output.write("\\setlength{\\tabcolsep}{3pt}\n")
    output.write(f"\\begin{{longtable}}{{{columns}}}\n\\toprule\n")
    output.write(" & ".join(headers) + " \\\\\n\\midrule\n\\endhead\n")
    for row in rows:
        output.write(" & ".join(tex_escape(value) for value in row) + " \\\\\n")
    output.write(
        "\\bottomrule\n\\end{longtable}\n\\setlength{\\tabcolsep}{6pt}\n\\normalsize\n"
    )


def generate_latex_data_tables(spectra):
    output_path = OUTPUT_DIR / "tablas_numericas.tex"
    with output_path.open("w", encoding="utf-8") as output:
        output.write("\\section{Tablas numéricas}\n")

        extrema_rows = []
        raw_rows = []
        for species, filenames in SPECTRA.items():
            for filename in filenames:
                _, wavelength, intensity, extrema = spectra[(species, filename)]
                extrema_rows.extend(
                    [filename, kind, f"{x:.2f}", f"{value:.7g}", f"{prominence:.7g}"]
                    for kind, x, value, prominence in extrema
                )
                raw_rows.extend(
                    [filename, f"{x:.2f}", f"{value:.7g}"]
                    for x, value in zip(wavelength, intensity)
                )

        write_longtable(
            output,
            "Extremos detectados por prominencia",
            ["Archivo", "Tipo", r"\(\lambda\) (nm)", "Value", "Prominencia"],
            extrema_rows,
            "p{4.0cm}lrrr",
        )

        for species, filenames in SPECTRA.items():
            for filename in filenames:
                comparison_path = (
                    OUTPUT_DIR / f"{Path(filename).stem}_comparacion_nist.csv"
                )
                if not comparison_path.exists():
                    continue
                with comparison_path.open(newline="", encoding="utf-8") as source:
                    rows = list(csv.DictReader(source))
                table_rows = [
                    [
                        row["transicion"],
                        row["lambda_NIST_nm"],
                        row["intensidad_relativa_NIST_fuente"],
                        row["lambda_pico_observado_nm"],
                        row["diferencia_nm"],
                        row["Value_arbitrario"],
                        row["estado"],
                    ]
                    for row in rows
                ]
                write_longtable(
                    output,
                    f"Comparación NIST: {filename}",
                    [
                        "Transición",
                        r"\(\lambda_{\rm NIST}\) (nm)",
                        "Intensidad relativa NIST",
                        r"\(\lambda_{\rm exp}\) (nm)",
                        r"\(\Delta\lambda\) (nm)",
                        "Value",
                        "Estado",
                    ],
                    table_rows,
                    "p{3.0cm}rlrrrp{3.2cm}",
                )

        exposure_path = OUTPUT_DIR / "hidrogeno_comparacion_exposicion.csv"
        with exposure_path.open(newline="", encoding="utf-8") as source:
            exposure_rows = [
                [
                    row["transicion"],
                    row["archivo"],
                    row["exposicion_ms"],
                    row["lambda_pico_nm"],
                    row["Value_arbitrario"],
                    row["Value_por_ms"],
                ]
                for row in csv.DictReader(source)
            ]
        write_longtable(
            output,
            "Hidrógeno: comparación entre tiempos de integración",
            [
                "Transición",
                "Archivo",
                "Exposición (ms)",
                r"\(\lambda_{\rm pico}\) (nm)",
                "Value",
                "Value/ms",
            ],
            exposure_rows,
            "l p{4.0cm}rrrr",
        )

        calibration_path = OUTPUT_DIR / "mercurio_comprobacion_calibracion.csv"
        with calibration_path.open(newline="", encoding="utf-8") as source:
            calibration_rows = [
                [
                    row["transicion"],
                    row["lambda_NIST_nm"],
                    row["lambda_pico_observado_nm"],
                    row["diferencia_nm"],
                    row["Value_arbitrario"],
                    row["estado"],
                ]
                for row in csv.DictReader(source)
            ]
        write_longtable(
            output,
            "Mercurio: comprobación de calibración",
            [
                "Línea",
                r"\(\lambda_{\rm ref}\) (nm)",
                r"\(\lambda_{\rm exp}\) (nm)",
                r"\(\Delta\lambda\) (nm)",
                "Value",
                "Estado",
            ],
            calibration_rows,
            "l rrrr p{3.2cm}",
        )

        balmer_rows = [
            [str(int(n)), "2", f"{wavelength:.4f}"]
            for n, wavelength in zip(
                np.arange(3, 16), balmer_wavelength_nm(np.arange(3, 16))
            )
        ]
        write_longtable(
            output,
            "Longitudes teóricas de la serie de Balmer",
            [r"\(n_{\rm sup}\)", r"\(n_{\rm inf}\)", r"\(\lambda_{\rm teorica}\) (nm)"],
            balmer_rows,
            "rrr",
        )

        write_longtable(
            output,
            "Datos crudos completos",
            ["Archivo", r"\(\lambda\) (nm)", "Value"],
            raw_rows,
            "p{5.0cm}rr",
        )


def analyze_file(species, filename):
    path = DATA_DIR / filename
    metadata, wavelength, intensity = read_spectrum(path)
    extrema = find_extrema(wavelength, intensity)
    exposure = metadata.get("ExposureTime", "desconocido")
    stem = Path(filename).stem
    save_extrema(OUTPUT_DIR / f"{stem}_extremos.csv", extrema)

    figure, axis = plt.subplots(figsize=(10, 5.5))
    axis.plot(
        wavelength, intensity, color="#176b87", marker="o", markersize=3, linewidth=1.2
    )
    for kind, marker, color in (("maximo", "^", "#c34440"), ("minimo", "v", "#709f58")):
        selected = [(x, y) for name, x, y, _ in extrema if name == kind]
        if selected:
            xs, ys = zip(*selected)
            axis.scatter(
                xs, ys, marker=marker, color=color, s=28, label=f"{kind}s locales"
            )
    axis.set(
        title=f"{species.capitalize()} ({exposure} ms)",
        xlabel="Longitud de onda (nm)",
        ylabel="Intensidad (arbitraria)",
    )
    axis.grid(alpha=0.25)
    axis.legend()
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / f"{stem}_espectro.png", dpi=180)
    plt.close(figure)

    print(f"\n{filename}: {len(wavelength)} puntos, exposición {exposure} ms")
    print(
        f"  Extremos locales: {sum(kind == 'maximo' for kind, *_ in extrema)} máximos, "
        f"{sum(kind == 'minimo' for kind, *_ in extrema)} mínimos"
    )
    for kind, position, value, prominence in extrema:
        print(f"  {kind:7s} {position:7.2f} nm  Value={value:.6g}")
        print(f"           prominencia={prominence:.6g}")
    return metadata, wavelength, intensity, extrema


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    spectra = {}
    assignments_by_file = {}
    for species, filenames in SPECTRA.items():
        for filename in filenames:
            spectra[(species, filename)] = analyze_file(species, filename)

    for species, references in (
        ("hidrogeno", NIST_HYDROGEN),
        (
            "helio",
            [
                (f"{upper} -> {lower}", wavelength, intensity)
                for upper, lower, wavelength, intensity in NIST_HELIUM
            ],
        ),
    ):
        for filename in SPECTRA[species]:
            _, wavelength, _, extrema = spectra[(species, filename)]
            assignments_by_file[(species, filename)] = save_reference_comparison(
                OUTPUT_DIR / f"{Path(filename).stem}_comparacion_nist.csv",
                references,
                wavelength,
                extrema,
            )

    save_exposure_comparison(
        OUTPUT_DIR / "hidrogeno_comparacion_exposicion.csv", spectra
    )

    mercury_references = [
        (f"Hg-{index}", float(wavelength), "")
        for index, wavelength in enumerate(MERCURY_REFERENCE_NM, start=1)
    ]
    _, mercury_wavelength, _, mercury_extrema = spectra[("mercurio", "mercurio.csv")]
    save_reference_comparison(
        OUTPUT_DIR / "mercurio_comprobacion_calibracion.csv",
        mercury_references,
        mercury_wavelength,
        mercury_extrema,
    )
    plot_hydrogen_grotrian(assignments_by_file.get(("hidrogeno", "Hidrogeno.csv"), []))
    plot_helium_grotrian(assignments_by_file.get(("helio", "helio.csv"), []))
    write_method_notes()
    generate_latex_data_tables(spectra)

    upper_levels = np.arange(3, 16)
    wavelengths = balmer_wavelength_nm(upper_levels)
    with (OUTPUT_DIR / "balmer_teorico.csv").open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.writer(output)
        writer.writerow(["n_superior", "n_inferior", "lambda_teorica_nm"])
        writer.writerows(
            (int(n), 2, f"{wavelength:.4f}")
            for n, wavelength in zip(upper_levels, wavelengths)
        )

    print("\nLongitudes teóricas de Balmer (fórmula adjunta):")
    for upper_n, wavelength in zip(upper_levels, wavelengths):
        print(f"  {upper_n:2d} -> 2: {wavelength:8.4f} nm")
    print(f"\nResultados guardados en: {OUTPUT_DIR}")
    print("Nota: Value es intensidad arbitraria, no cuentas absolutas de fotones.")
    print("La malla de 5 nm limita la precisión de picos y calibración.")


if __name__ == "__main__":
    main()
