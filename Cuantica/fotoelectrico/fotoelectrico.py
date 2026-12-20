import numpy as np
import uncertainties as unc

# tabulados
e = 1.602176634e-19  # C
c = 299792458  # m/s
###
voltajes = np.array([2, 1.72, 1.48, 0.88, 0.72])  # V
u_voltajes = voltajes * 0.01 + 0.001  # V
array_lambdas = np.array([365.0153, 404.6563, 435.8328, 546.0735, 576.9598])
array_lambdas = array_lambdas * 1e-9  # m
array_frec = c / array_lambdas  # Hz


def linear_fit(x, a, b):
    y = a * x + b
    return y


popt, pcov = curve_fit(
    linear_fit, array_frec, voltajes, sigma=u_voltajes, absolute_sigma=True
)
a = unc.ufloat(popt[0], np.sqrt(pcov[0][0]))
b = unc.ufloat(popt[1], np.sqrt(pcov[1][1]))
print(f"Pendiente: {a}")
print(f"Ordenada: {b}")
h = a * e
W = b * e
print(f"Constante de Planck: {h}")
print(f"Trabajo de salida: {W}")
