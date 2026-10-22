import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.optimize import curve_fit

f = np.array([42, 47, 50, 43, 55, 71, 74, 86, 120, 195])*2*np.pi
t = np.array([0.35, 0.36, 0.37, 0.38, 0.39, 0.397, 0.4045, 0.41, 0.413, 0.422])

# Fit f**(-p) = K*(tc - t), allowing the time origin tc to vary.
# Minimize residuals in log(f), giving approximately relative-error weighting.
# Parameterize K via log_amplitude = -log(K)/p for numerical stability.
if f.shape != t.shape or np.any(f <= 0) or np.any(t <= 0):
    raise ValueError("f and t must be paired arrays of positive values.")


def log_frequency(time, log_amplitude, p, tc):
    return log_amplitude - np.log(tc - time) / p


params, covariance = curve_fit(
    log_frequency, t, np.log(f),
    p0=[2.0, 2.0, t.max() + 0.01],
    bounds=([-np.inf, 1e-6, t.max() + 1e-10], [np.inf, np.inf, np.inf]),
    maxfev=20000,
)
log_amplitude, p, tc = params
K = np.exp(-p * log_amplitude)
p_error = np.sqrt(covariance[1, 1])
print(f"p = {p:.6g} (approx. standard error {p_error:.3g})")
print(f"K = {K:.6g}, tc = {tc:.8g} s")
print(f"Model: f^(-{p:.6g}) = {K:.6g} * ({tc:.8g} - t)")

tt = np.linspace(t.min(), t.max(), 200)
fit = np.exp(log_frequency(tt, *params))

fig, (ax, transformed_ax) = plt.subplots(1, 2, figsize=(12, 5))
ax.plot(t, f, "o", label="data")
ax.plot(tt, fit, "-", label=fr"fit: $p={p:.4f}$, $K={K:.4f}$")
ax.set_xlabel("Time (s)")
ax.set_ylabel("Frequency (rad/s)")
ax.grid(True, which="both", alpha=0.3)

for side in ("left", "bottom"):
    ax.spines[side].set_visible(True)
    ax.spines[side].set_linewidth(1.5)
ax.tick_params(which="both", labelbottom=True, labelleft=True)
ax.xaxis.set_minor_formatter(plt.ScalarFormatter())
ax.yaxis.set_minor_formatter(plt.ScalarFormatter())
ax.legend()

transformed_ax.plot(t, f ** (-p), "o", label="transformed data")
transformed_ax.plot(tt, K * (tc - tt), "-", label="fitted line")
transformed_ax.set_xlabel("Time (s)")
transformed_ax.set_ylabel(fr"$f^{{-p}}$ ($p={p:.4f}$)")
transformed_ax.grid(True, alpha=0.3)
transformed_ax.legend()

fig.tight_layout()
fig.savefig(Path(__file__).with_name("data_powerlaw.png"), dpi=150)
