import numpy as np

def fit_chirp_mass(t, f):
    """t in seconds, GW frequency f in Hz."""
    G = 6.67430e-11       # m^3 kg^-1 s^-2
    c = 299_792_458.0     # m/s (exact)
    M_sun = 1.98840987e30 # kg

    t = np.asarray(t, dtype=float)
    f = np.asarray(f, dtype=float)

    # Centre time for numerical stability.
    t_ref = np.mean(t)
    slope, intercept = np.polyfit(t - t_ref, f**(-8 / 3), 1)

    if slope >= 0:
        raise ValueError("Expected a negative slope for an inspiral.")

    chirp_mass_kg = (c**3 / G) * (
        -5 * slope / (8 * np.pi)**(8 / 3)
    )**(3 / 5)

    tc = t_ref - intercept / slope

    return chirp_mass_kg / M_sun, tc


f = np.array([42, 47, 50, 43, 55, 71, 74, 86, 120, 195])
t = np.array([0.35, 0.36, 0.37, 0.38, 0.39,
              0.397, 0.4045, 0.41, 0.413, 0.422])

M_chirp, tc = fit_chirp_mass(t, f)

M_total = 2**(6 / 5) * M_chirp
M_each = M_total / 2

print(f"Total mass: {M_total:.2f} solar masses")
print(f"Mass of each body: {M_each:.2f} solar masses")

print(f"Chirp mass: {M_chirp:.2f} solar masses")
print(f"Fitted coalescence time: {tc:.5f} s")

G = 6.67430e-11        # m^3 kg^-1 s^-2
M_sun = 1.98840987e30  # kg

omega = np.pi * f
r = (G * M_total * M_sun / omega**2)**(1 / 3)  # metres

for freq, separation in zip(f, r):
    print(f"f_GW = {freq:6.1f} Hz: r = {separation / 1e3:8.2f} km")