from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from uncertainties import unumpy as unp


def measured(values, uncertainty):
    values = np.asarray(values, dtype=float)
    if values.size == 0 or not np.all(np.isfinite(values)):
        raise ValueError(
            "Los datos experimentales deben estar completos y ser finitos."
        )
    uncertainty = np.broadcast_to(np.asarray(uncertainty, dtype=float), values.shape)
    if not np.all(np.isfinite(uncertainty)) or np.any(uncertainty < 0):
        raise ValueError("Las incertidumbres deben ser finitas y no negativas.")
    return unp.uarray(values, uncertainty)


def show(name, result):
    nominal = np.asarray(unp.nominal_values(result), dtype=float)
    error = np.asarray(unp.std_devs(result), dtype=float)
    if not np.all(np.isfinite(nominal)) or not np.all(np.isfinite(error)):
        raise ValueError(f"Resultado no finito en {name}.")
    print(name, [f"{value:.3uS}" for value in np.atleast_1d(result)])


def linear_fit(x, y):
    x_mean = np.mean(x)
    y_mean = np.mean(y)
    slope = np.sum((x - x_mean) * (y - y_mean)) / np.sum((x - x_mean) ** 2)
    intercept = y_mean - slope * x_mean
    return slope, intercept


def regression_groups(fixed_nominal, x_values, y_values):
    groups = []
    x_nominal = unp.nominal_values(x_values)
    y_nominal = unp.nominal_values(y_values)
    for fixed_value in np.unique(fixed_nominal):
        indices = np.flatnonzero(fixed_nominal == fixed_value)
        if not 2 <= len(indices) <= 3:
            continue

        x = x_values[indices]
        y = y_values[indices]
        slope, intercept = linear_fit(x, y)
        groups.append(
            {
                "value": fixed_value,
                "indices": indices,
                "x": x_nominal[indices],
                "y": y_nominal[indices],
                "slope": slope,
                "slope_error": unp.std_devs(slope),
                "intercept": intercept,
            }
        )
    return groups


def plot_regressions(groups, x_errors, y_errors, xlabel, ylabel, legend_title, path):
    fig, ax = plt.subplots(figsize=(8, 5.5))
    colors = plt.get_cmap("tab10").colors
    for index, group in enumerate(groups):
        color = colors[index]
        indices = group["indices"]
        x = group["x"]
        y = group["y"]
        ax.errorbar(
            x,
            y,
            xerr=x_errors[indices],
            yerr=y_errors[indices],
            fmt="o",
            capsize=3,
            color=color,
            label=f"{legend_title} = {group['value']:g}",
        )
        line_x = np.linspace(np.min(x), np.max(x), 100)
        slope = float(unp.nominal_values(group["slope"]))
        intercept = float(unp.nominal_values(group["intercept"]))
        ax.plot(line_x, slope * line_x + intercept, color=color)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.3)
    ax.legend(title=legend_title, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


# Datos de electron.ods (diametro convertido de cm a m).
U = np.array(
    [
        159,
        242,
        283,
        196,
        159,
        136,
        209,
        262,
        181,
        139,
        216,
        170,
        170,
        170,
        192,
        192,
        192,
        228,
        228,
        255,
        255,
        277,
        277,
    ],
    dtype=float,
)
I = np.array(
    [
        1.75,
        1.75,
        1.50,
        1.50,
        1.01,
        1.01,
        1.24,
        1.41,
        1.41,
        1.62,
        1.62,
        1.89,
        1.34,
        1.05,
        1.15,
        1.45,
        2.06,
        1.28,
        1.65,
        1.36,
        1.75,
        1.84,
        1.41,
    ],
    dtype=float,
)
diameter = (
    np.array(
        [6, 8, 10, 8, 10, 8, 10, 10, 8, 6, 8, 6, 8, 10, 10, 8, 6, 10, 8, 10, 8, 8, 10],
        dtype=float,
    )
    * 0.01
)

u_U = 0.007 * U + 8 * 1.0  # 0.7 % + 8 digitos de 1 V
u_I = 0.02 * I + 5 * 0.01  # 2 % + 5 digitos de 0.01 A
u_diameter = 0.001  # m

N = 124.0
coil_radius = 0.150  # m
u_coil_radius = 0.0  # m, no se especifico incertidumbre para las bobinas
coil_radius_u = measured([coil_radius], u_coil_radius)[0]
mu0 = 4 * np.pi * 1e-7  # N A^-2

if not len(U) == len(I) == len(diameter):
    raise ValueError("U, I y diameter deben tener la misma longitud.")
U_u = measured(U, u_U)
I_u = measured(I, u_I)
diameter_u = measured(diameter, u_diameter)
if np.any(unp.nominal_values(I_u) <= 0) or np.any(unp.nominal_values(diameter_u) <= 0):
    raise ValueError("La corriente y el diametro deben ser positivos.")

radius_u = diameter_u / 2
field_u = (4 / 5) ** 1.5 * N * mu0 * I_u / coil_radius_u
show("B (T):", field_u)
charge_to_mass = 2 * U_u / (field_u**2 * radius_u**2)
show("e/m individual (C kg^-1):", charge_to_mass)

U_nominal = unp.nominal_values(U_u)
I_nominal = unp.nominal_values(I_u)
radius_squared_u = radius_u**2
radius_squared = unp.nominal_values(radius_squared_u)
radius_squared_error = unp.std_devs(radius_squared_u)
inverse_I_squared_u = 1 / I_u**2
inverse_I_squared = unp.nominal_values(inverse_I_squared_u)
inverse_I_squared_error = unp.std_devs(inverse_I_squared_u)

current_groups = regression_groups(I_nominal, radius_squared_u, U_u)
voltage_groups = regression_groups(U_nominal, inverse_I_squared_u, radius_squared_u)
if not current_groups or not voltage_groups:
    raise ValueError("No hay grupos con 2 o 3 puntos para ajustar rectas.")
if len(current_groups) > 7 or len(voltage_groups) > 7:
    raise ValueError("Hay mas de siete rectas en una grafica; revisa la seleccion.")

coil_field_per_amp = (4 / 5) ** 1.5 * N * mu0 / coil_radius_u
estimates = []
for group in current_groups:
    indices = group["indices"]
    fixed_I = I_u[indices[0]]
    group["em"] = 2 * group["slope"] / (coil_field_per_amp**2 * fixed_I**2)
    group["em_error"] = unp.std_devs(group["em"])
    estimates.append(group)

for group in voltage_groups:
    indices = group["indices"]
    fixed_U = U_u[indices[0]]
    group["em"] = 2 * fixed_U / (group["slope"] * coil_field_per_amp**2)
    group["em_error"] = unp.std_devs(group["em"])
    estimates.append(group)

print("Ajustes con corriente fija: U = pendiente * r^2 + ordenada")
for group in current_groups:
    print(
        f"I={group['value']:g} A: pendiente={group['slope']:.3e} "
        f"e/m={group['em']:.3uS} C kg^-1"
    )
print("Ajustes con tension fija: r^2 = pendiente * (1/I^2) + ordenada")
for group in voltage_groups:
    print(
        f"U={group['value']:g} V: pendiente={group['slope']:.3e} "
        f"e/m={group['em']:.3uS} C kg^-1"
    )

current_mean = sum(group["em"] for group in current_groups) / len(current_groups)
current_mean_t = 2.776 * unp.std_devs(current_mean)
voltage_mean = sum(group["em"] for group in voltage_groups) / len(voltage_groups)
voltage_mean_t = 2.571 * unp.std_devs(voltage_mean)
print(
    f"Media corriente fija (95 %, t=2.776, nu=4): {current_mean:.3uS}; "
    f"U={current_mean_t:.2e} C kg^-1"
)
print(
    f"Media tension fija (95 %, t=2.571, nu=5): {voltage_mean:.3uS}; "
    f"U={voltage_mean_t:.2e} C kg^-1"
)

mean_em = sum(group["em"] for group in estimates) / len(estimates)
mean_em_error = unp.std_devs(mean_em)
student_t_95 = 2.228  # t(0.975, nu=10), para 11 resultados
expanded_uncertainty = student_t_95 * mean_em_error
print(f"Media aritmetica e/m (C kg^-1): {unp.nominal_values(mean_em):.3e}")
print(
    f"Incertidumbre expandida al 95 % (t={student_t_95}, nu=10): "
    f"{expanded_uncertainty:.2e} C kg^-1"
)

plot_dir = Path(__file__).resolve().parent / "regresiones_electron"
plot_dir.mkdir(exist_ok=True)
plot_regressions(
    current_groups,
    radius_squared_error,
    unp.std_devs(U_u),
    "$r^2$ (m$^2$)",
    "$U$ (V)",
    "$I$ (A)",
    plot_dir / "corriente_fija.png",
)
plot_regressions(
    voltage_groups,
    inverse_I_squared_error,
    radius_squared_error,
    "$1/I^2$ (A$^{-2}$)",
    "$r^2$ (m$^2$)",
    "$U$ (V)",
    plot_dir / "tension_fija.png",
)
print(f"Graficas de regresion guardadas en {plot_dir}")
