# Wellbore Stability Analysis with Python

*Computing stress profiles and mud weight windows from well log data*

---

Drilling a well is a battle against the subsurface stress field. The rock surrounding the wellbore is under three principal stresses — vertical, maximum horizontal, and minimum horizontal — and the borehole wall is only stable if the drilling fluid pressure falls within a safe window. Too low and the borehole caves in. Too high and you fracture the formation and lose circulation.

Wellbore stability analysis computes that safe window — the mud weight window — from well log data and rock mechanics principles. This article implements the core calculations in Python.

## The Stress Field

Three stresses act on a subsurface rock element:

**Vertical stress (Sv):** the weight of the overburden. Computed by integrating the density log:

```python
import numpy as np

G = 9.80665  # m/s²

def vertical_stress(rhob, depth):
    """Integrate bulk density log to get vertical stress (MPa)."""
    rho_kg_m3 = rhob * 1000
    weight_per_m = rho_kg_m3 * G
    sv = np.zeros(len(depth))
    for i in range(1, len(depth)):
        dz = depth[i] - depth[i - 1]
        sv[i] = sv[i - 1] + 0.5 * (weight_per_m[i] + weight_per_m[i - 1]) * dz
    return sv / 1e6  # convert Pa → MPa
```

**Horizontal stresses (Shmin, SHmax):** estimated from poroelastic relationships:

```python
def horizontal_stresses(sv_mpa, pp_mpa, nu=0.25):
    """
    Estimate min and max horizontal stress.
    nu = Poisson's ratio (typical: 0.20–0.30)
    """
    # Poroelastic equilibrium
    shmin = (nu / (1 - nu)) * (sv_mpa - pp_mpa) + pp_mpa
    # SHmax from tectonic ratio (site-specific)
    shmax = 0.9 * sv_mpa + 0.1 * pp_mpa  # example tectonic factor
    return shmin, shmax
```

**Pore pressure (Pp):** estimated from density log deviation relative to the normal compaction trend:

```python
def pore_pressure(rhob, depth, rho_normal=2.45):
    """
    Eaton's method: pore pressure from density deviation.
    """
    ph_mpa = (1.03 * 1000 * G * depth) / 1e6   # hydrostatic (seawater)
    phi = (2.65 - rhob) / (2.65 - 1.0)          # porosity from density
    phi_normal = 0.28 * np.exp(-0.00035 * depth) # normal compaction trend
    phi_ratio = np.clip(phi / phi_normal, 0.5, 2.0)
    sv_mpa = vertical_stress(rhob, depth)
    pp = ph_mpa + (sv_mpa - ph_mpa) * (phi_ratio ** 3)
    return np.clip(pp, ph_mpa * 0.95, sv_mpa - 1.0)
```

## The Mud Weight Window

The drilling fluid pressure must stay within bounds defined by two failure criteria:

**Lower bound — shear failure (collapse):** the mud pressure must exceed the minimum principal stress to prevent the borehole wall from caving in:

```
Pmud_min = Shmin × safety_factor  (typically 1.05)
```

**Upper bound — tensile failure (lost circulation):** the mud pressure must not exceed the fracture initiation pressure, which for a vertical well is approximately:

```
Pmud_max = 3·Shmin − SHmax  (Kirsch equation simplification)
```

```python
def mud_weight_window(shmin_mpa, shmax_mpa, depth, safety=1.05):
    """
    Convert stress bounds to mud weight (ppg).
    """
    def pressure_to_ppg(pressure_mpa, depth_m):
        pressure_pa = pressure_mpa * 1e6
        rho_kg_m3 = pressure_pa / (G * depth_m)
        rho_gcc = rho_kg_m3 / 1000
        return rho_gcc * 8.345404  # convert g/cc to ppg

    mw_min = np.array([pressure_to_ppg(shmin_mpa[i] * safety, depth[i])
                       for i in range(len(depth))])
    mw_max = np.array([pressure_to_ppg((3*shmin_mpa[i] - shmax_mpa[i]) / 2, depth[i])
                       for i in range(len(depth))])
    return mw_min, mw_max
```

Mud weight is expressed in pounds per gallon (ppg) in US oilfield practice. Water is 8.33 ppg; a typical mud window might be 10–13 ppg.

## Putting It Together

```python
import matplotlib.pyplot as plt

# Synthetic well data: 2600–3400 m interval
depth = np.linspace(2600, 3400, 300)
rhob = 2.45 + 0.12 * np.sin(depth / 180) + np.random.normal(0, 0.04, len(depth))

sv_mpa = vertical_stress(rhob, depth)
pp_mpa = pore_pressure(rhob, depth)
shmin_mpa, shmax_mpa = horizontal_stresses(sv_mpa, pp_mpa)
mw_min, mw_max = mud_weight_window(shmin_mpa, shmax_mpa, depth)

fig, axes = plt.subplots(1, 2, figsize=(11, 8), sharey=True)

# Stress profile
axes[0].plot(sv_mpa, depth, 'k-', linewidth=1.2, label='Sv')
axes[0].plot(shmax_mpa, depth, 'k-', linewidth=1.2, alpha=0.7, label='SHmax')
axes[0].plot(shmin_mpa, depth, 'k:', linewidth=1.2, label='Shmin')
axes[0].plot(pp_mpa, depth, 'k--', linewidth=0.9, alpha=0.6, label='Pp')
axes[0].set_xlabel("Stress (MPa)")
axes[0].set_ylabel("Depth (m)")
axes[0].invert_yaxis()
axes[0].legend(frameon=False, fontsize=9)
axes[0].spines[['top', 'right']].set_visible(False)

# Mud weight window
axes[1].fill_betweenx(depth, mw_min, mw_max, alpha=0.15, color='black')
axes[1].plot(mw_min, depth, 'k-', linewidth=1.2, label='Min MW (collapse)')
axes[1].plot(mw_max, depth, 'k--', linewidth=1.2, label='Max MW (fracture)')
axes[1].axvline(10.5, color='gray', linestyle=':', linewidth=1, label='Planned 10.5 ppg')
axes[1].set_xlabel("Mud Weight (ppg)")
axes[1].set_xlim(8, 14)
axes[1].legend(frameon=False, fontsize=9)
axes[1].spines[['top', 'right']].set_visible(False)

plt.tight_layout()
plt.savefig("wellbore_stability.png", dpi=300, bbox_inches="tight")
```

## Interpreting the Results

**Wide mud weight window:** low risk, large operational margin. The driller has flexibility to adjust mud weight without risking collapse or lost returns.

**Narrow window (< 0.5 ppg):** high risk requiring precise mud weight control. Tight windows occur in overpressured formations, tectonically active areas, and transitions between very different lithologies.

**Window closure:** when Pmud_min > Pmud_max, the wellbore is mechanically unstable at any mud weight. This situation requires casing before drilling deeper, or a change in well trajectory.

**Effect of well inclination:** the Kirsch equations above assume a vertical well. For directional wells, the effective stresses on the borehole wall depend on azimuth and inclination. The most stable drilling direction is along SHmax for strike-slip or normal faulting stress regimes.

## Key Takeaways

The numbers this analysis produces — mud weight in ppg, stress in MPa — are estimates with real uncertainty. The density log has calibration error. Eaton's method for pore pressure is a regional approximation. The horizontal stress ratio is often the least constrained number in the model. Treat the mud weight window as a probability distribution, not a hard boundary.

What the model does well: it shows you the *structure* of the risk — which depth intervals are tight, where transitions between formations create sudden window narrowing, and whether the planned mud weight maintains safe margins throughout the interval. That directional insight is reliable even when the absolute numbers carry ±1 ppg uncertainty. Run sensitivity analysis on the key parameters (ν, Eaton's exponent, tectonic stress ratio) to understand which assumptions drive the window width most — those are the measurements worth spending money to improve before drilling.
