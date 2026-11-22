import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "andres miguel angel"
OUTPUT_DIR = BASE_DIR / "graficas_TOTAL"


def load_data(path: Path) -> pd.DataFrame:
    """Lee los datos numéricos de los archivos tabulados con decimal europeo."""
    if path.suffix.lower() in {".xlsx", ".xls"}:
        frame = pd.read_excel(path, header=None)
    else:
        frame = pd.read_csv(
            path,
            sep="\t",
            header=None,
            decimal=",",
            encoding="utf-8-sig",
            skip_blank_lines=True,
            engine="python",
        )

    converted = pd.DataFrame()
    for column_index in range(min(2, frame.shape[1])):
        converted[f"columna_{column_index + 1}"] = pd.to_numeric(
            frame.iloc[:, column_index], errors="coerce"
        )

    return converted.dropna()


def read_summary(path: Path) -> pd.DataFrame:
    """Lee el archivo de máximos y mínimos sin 'TOTAL'."""
    frame = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            frame = pd.read_csv(
                path,
                sep="\t",
                decimal=",",
                encoding=encoding,
                engine="python",
            )
            break
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue

    if frame is None:
        raise RuntimeError(f"No se pudo decodificar {path.name}")

    return frame


def configuration_title(stem: str) -> str:
    """Extrae U-H, U2 y U3 del nombre del archivo, sin mostrar TOTAL."""
    stem = re.sub(r"TOTAL", "", stem, flags=re.IGNORECASE).rstrip("_- ")

    match = re.search(
        r"u_h_([^_]+)_u2_([^_]+)_u3_([^_]+)",
        stem,
        flags=re.IGNORECASE,
    )
    if not match:
        return stem

    def spanish_number(value: str) -> str:
        return value.replace("-", ",")

    u_h, u2, u3 = (spanish_number(value) for value in match.groups())
    return f"Configuración: Voltaje U-H = {u_h} V; U2 = {u2} V; U3 = {u3} V"


def maximum_distances(path: Path) -> tuple[list[float], list[float], float | None]:
    """Devuelve posiciones de máximos, distancias consecutivas y su media."""
    frame = read_summary(path)

    type_columns = [column for column in frame.columns if "tipo" in str(column).lower()]
    voltage_columns = [
        column
        for column in frame.columns
        if "v" in str(column).lower() or "u1" in str(column).lower()
    ]

    if not type_columns or not voltage_columns:
        return [], [], None

    type_column = type_columns[0]
    voltage_column = voltage_columns[0]

    # Busca filas cuyo texto contiene "máximo" o "maximo", también ante errores de codificación.
    is_maximum = (
        frame[type_column]
        .astype(str)
        .str.normalize("NFKD")
        .str.encode("ascii", "ignore")
        .str.decode("ascii")
        .str.lower()
        .str.contains("max", na=False)
    )
    maximum_voltages = (
        pd.to_numeric(frame.loc[is_maximum, voltage_column], errors="coerce")
        .dropna()
        .tolist()
    )

    distances = [
        round(maximum_voltages[index] - maximum_voltages[index - 1], 3)
        for index in range(1, len(maximum_voltages))
    ]
    mean_distance = round(sum(distances) / len(distances), 3) if distances else None

    return maximum_voltages, distances, mean_distance


def main() -> None:
    if not DATA_DIR.is_dir():
        raise FileNotFoundError(f"No existe la carpeta: {DATA_DIR}")

    files = sorted(
        path
        for path in DATA_DIR.iterdir()
        if "TOTAL" in path.name.upper()
        and path.is_file()
        and path.suffix.lower() in {".txt", ".dat", ".csv", ".tsv", ".xlsx", ".xls"}
    )

    if not files:
        raise FileNotFoundError(f"No se encontraron archivos con TOTAL en {DATA_DIR}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for path in files:
        try:
            data = load_data(path)
            if data.shape[1] < 2:
                print(f"Se omitió {path.name}: no tiene dos columnas")
                continue

            data = data.sort_values("columna_1")
            fig, ax = plt.subplots(figsize=(10, 6))

            ax.plot(
                data["columna_1"],
                data["columna_2"],
                marker="o",
                linewidth=1.3,
                markersize=3,
            )

            ax.set_xlabel("Voltaje U1 (V)")
            ax.set_ylabel("Corriente IA (nA)")
            ax.set_title(configuration_title(path.stem), fontsize=12)
            ax.grid(True, alpha=0.3)

            summary_path = DATA_DIR / f"{path.stem.replace('TOTAL', '')}.txt"
            # La versión sin TOTAL conserva el nombre; se elimina también un posible guion final.
            summary_path = (
                DATA_DIR / f"{path.stem.removesuffix('TOTAL').rstrip('_-')}.txt"
            )

            if summary_path.is_file():
                try:
                    maxima, distances, mean_distance = maximum_distances(summary_path)

                    for maximum in maxima:
                        ax.axvline(
                            maximum,
                            color="tab:red",
                            linestyle="--",
                            alpha=0.25,
                            linewidth=1,
                        )

                    if distances:
                        text = "Distancias entre máximos consecutivos:\n" + " · ".join(
                            f"{distance:.2f} V".replace(".", ",")
                            for distance in distances
                        )
                        if mean_distance is not None:
                            text += f"\nDistancia media: {mean_distance:.2f} V".replace(
                                ".", ","
                            )
                    else:
                        text = "No hay al menos dos máximos para calcular distancias"

                    ax.text(
                        0.98,
                        0.96,
                        text,
                        transform=ax.transAxes,
                        horizontalalignment="right",
                        verticalalignment="top",
                        fontsize=9,
                        bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.85},
                    )
                except Exception as exc:
                    print(f"No se pudieron adjuntar los máximos de {path.name}: {exc}")
            else:
                ax.text(
                    0.98,
                    0.96,
                    "No se encontró el archivo de máximos y mínimos",
                    transform=ax.transAxes,
                    horizontalalignment="right",
                    verticalalignment="top",
                    fontsize=9,
                    bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.85},
                )

            fig.tight_layout()

            output = OUTPUT_DIR / f"{path.stem}.png"
            fig.savefig(output, dpi=300)
            plt.close(fig)

            print(f"Gráfica guardada en: {output}")
        except Exception as exc:
            print(f"Error al leer {path.name}: {exc}")


if __name__ == "__main__":
    main()
