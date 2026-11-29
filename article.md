# Wellbore Stability Analysis with Python

*Stress profiles and mud weight windows from well log data*

Oil wells contend with a lot of subsurface stress. The rock surrounding the wellbore sits under three principal stresses: vertical, maximum horizontal, and minimum horizontal. The borehole wall stays stable only if the drilling fluid pressure falls within a safe window. Too low and the borehole caves in. Too high and you fracture the formation and lose circulation.

Wellbore stability analysis defines that window from well log data and rock mechanics.

# The Stress Field

Three stresses act on a subsurface rock element.

Vertical stress (Sv) is the weight of the overburden. Integrate the density log from the surface:

```python
import numpy as np
G = 9.80665  # m/s²
def vertical_stress(rhob, depth):
    rho_kg_m3 = rhob * 1000
    weight_per_m = rho_kg_m3 * G
    sv = np.zeros(len(depth))
    sv[0] = 2300 * G * depth[0]  # seed from surface using representative density
    for i in range(1, len(depth)):
        dz = depth[i] - depth[i - 1]
        sv[i] = sv[i - 1] + 0.5 * (weight_per_m[i] + weight_per_m[i - 1]) * dz
    return sv / 1e6  # Pa to MPa
```

Pore pressure (Pp) is estimated from the density log deviation relative to a normal compaction trend (Eaton’s method):

```python
def pore_pressure(rhob, depth):
    ph_mpa = (1.03 * 1000 * G * depth) / 1e6   # hydrostatic
    phi = np.clip((2.65 - rhob) / (2.65 - 1.0), 0.01, 0.45)
    phi_normal = 0.28 * np.exp(-0.00035 * depth)
    phi_ratio = np.clip(phi / phi_normal, 0.5, 2.0)
    sv_mpa = vertical_stress(rhob, depth)
    pp = ph_mpa + (sv_mpa - ph_mpa) * phi_ratio ** 3
    return np.clip(pp, ph_mpa * 0.93, sv_mpa - 0.8)
```

Horizontal stresses (Shmin, SHmax) are estimated from poroelastic relationships. Poisson’s ratio (ν) and a tectonic factor are site-specific inputs:

```python
def horizontal_stresses(sv_mpa, pp_mpa, nu=0.25):
    shmin = (nu / (1 - nu)) * (sv_mpa - pp_mpa) + pp_mpa
    shmax = 0.88 * sv_mpa + 0.12 * pp_mpa
    return shmin, np.clip(shmax, shmin + 1, sv_mpa)
```

# The Mud Weight Window

The drilling fluid pressure must stay within two bounds.

The lower bound (collapse): mud pressure must stay above the minimum horizontal stress to prevent the borehole wall from shearing in:

```ini
MW_min = 0.90 × Shmin  (expressed in ppg)
```

The upper bound (fracture initiation): mud pressure must stay below the point at which tensile cracks open at the borehole wall:

```scss
MW_max ≈ Pp + 0.72 × (Shmin - Pp) + 0.15 × (Sv - Shmin)
```

Converting MPa to ppg (US oilfield units, where 1 ppg = 0.001176 MPa/m):

```python
def mpa_to_ppg(p_mpa, d_m):
    return p_mpa / (d_m * 0.001176)

def mud_weight_window(sv_mpa, shmin_mpa, shmax_mpa, pp_mpa, depth):
    collapse_mpa = shmin_mpa * 0.90
    frac_mpa = pp_mpa + 0.72 * (shmin_mpa - pp_mpa) + 0.15 * (sv_mpa - shmin_mpa)
    frac_mpa = np.clip(frac_mpa, collapse_mpa + 1.0, sv_mpa)
    mw_min = np.array([mpa_to_ppg(collapse_mpa[i], depth[i]) for i in range(len(depth))])
    mw_max = np.array([mpa_to_ppg(frac_mpa[i], depth[i]) for i in range(len(depth))])
    return mw_min, mw_max
```

# Putting It Together

```python
import matplotlib.pyplot as plt

depth = np.linspace(2600, 3400, 400)
rhob = 2.44 + 0.13 * np.sin(depth / 175) + np.random.normal(0, 0.035, len(depth))
rhob = np.clip(rhob, 2.1, 2.75)
sv_mpa = vertical_stress(rhob, depth)
pp_mpa = pore_pressure(rhob, depth)
shmin_mpa, shmax_mpa = horizontal_stresses(sv_mpa, pp_mpa)
mw_min, mw_max = mud_weight_window(sv_mpa, shmin_mpa, shmax_mpa, pp_mpa, depth)
fig, axes = plt.subplots(1, 2, figsize=(11, 8), sharey=True)
axes[0].plot(sv_mpa,    depth, 'k-',  linewidth=1.1, label='Sv')
axes[0].plot(shmax_mpa, depth, 'k-',  linewidth=0.8, alpha=0.55, label='SHmax')
axes[0].plot(shmin_mpa, depth, 'k:',  linewidth=1.0, label='Shmin')
axes[0].plot(pp_mpa,    depth, 'k--', linewidth=0.8, alpha=0.6, label='Pp')
axes[0].set_xlabel("Stress (MPa)")
axes[0].set_ylabel("Depth (m)")
axes[0].invert_yaxis()
axes[0].legend(frameon=False, fontsize=9)
axes[1].fill_betweenx(depth, mw_min, mw_max, alpha=0.13)
axes[1].plot(mw_min, depth, 'k-',  linewidth=1.1, label='Min (collapse)')
axes[1].plot(mw_max, depth, 'k--', linewidth=1.1, label='Max (fracture)')
axes[1].axvline(10.5, linewidth=0.9, linestyle=':', label='Planned 10.5 ppg')
axes[1].set_xlabel("Mud weight (ppg)")
axes[1].legend(frameon=False, fontsize=9)
plt.tight_layout()
plt.savefig("wellbore_stability.png", dpi=300, bbox_inches="tight")
```

![](https://cdn-images-1.medium.com/max/800/1*hFvamH3ASaXQFhqnMIid3A.png)

# Reading the Results

Wide window: large operational margin. The driller can adjust mud weight without risking collapse or fracture.

Narrow window (under 0.5 ppg): precise mud weight control required. Tight windows occur in overpressured formations, tectonically active areas, and at lithology transitions.

Window closure (min > max): no safe mud weight exists at that depth. Set casing before drilling further, or change trajectory.

Directional wells: the Kirsch equations above assume a vertical well. For deviated wells, the effective stresses on the borehole wall depend on azimuth and inclination. The most stable drilling azimuth runs along SHmax in strike-slip and normal faulting regimes.

---

The numbers this analysis produces are estimates, not facts. The density log carries calibration error. Eaton’s method for pore pressure is a regional approximation. The horizontal stress ratio is often the least constrained input. Treat the mud weight window as an indication of the risk structure, not a hard boundary.

What the model reliably shows which depth intervals have tight windows, where lithology transitions narrow the margin, and whether the planned mud weight maintains safe margins throughout. That structure is informative even when the absolute values carry plus or minus 1 ppg uncertainty. You can run sensitivity analysis on Poisson’s ratio, Eaton’s exponent, and the tectonic stress ratio to find which assumptions drive the window width. Those are the measurements worth improving before the well is drilled.
