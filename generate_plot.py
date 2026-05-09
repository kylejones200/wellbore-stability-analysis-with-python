#!/usr/bin/env python3
"""
Generate visualization for Wellbore Stability blog post.
Creates a two-panel figure showing stress profiles and mud weight window.
"""

import logging
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import yaml


from pathlib import Path


def load_config(config_path=None):
    """Load configuration from YAML file."""
    if config_path is None:
        config_path = Path(__file__).parent / 'config.yaml'
    if not config_path.exists():
        return {}
    with open(config_path) as _f:
        import yaml as _yaml
        return _yaml.safe_load(_f) or {}

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(message)s')

# Set publication-quality defaults
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9
plt.rcParams['axes.grid'] = False

logger.info("Generating wellbore stability plot...")
logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Generate synthetic well data
depth = np.linspace(2600, 3400, 300)
rhob = 2.45 + 0.12 * np.sin(depth / 180) + np.random.normal(0, 0.04, len(depth))

# Calculate stresses using proper physics
G = 9.80665

# Vertical stress integration
rho_kg_m3 = rhob * 1000
weight_per_m = rho_kg_m3 * G
sv = np.zeros(len(depth))
for i in range(1, len(depth)):
    dz = depth[i] - depth[i-1]
    sv[i] = sv[i-1] + 0.5 * (weight_per_m[i] + weight_per_m[i-1]) * dz
sv_mpa = sv / 1e6

# Pore pressure
ph_mpa = (1.03 * 1000 * G * depth) / 1e6
porosity = (2.65 - rhob) / (2.65 - 1.0)
phi_normal = 0.28 * np.exp(-0.00035 * depth)
phi_ratio = np.clip(porosity / phi_normal, 0.5, 2.0)
pp_mpa = ph_mpa + (sv_mpa - ph_mpa) * (phi_ratio ** 3)
pp_mpa = np.clip(pp_mpa, ph_mpa * 0.95, sv_mpa - 1.0)

# Horizontal stresses
shmin_mpa = 0.70 * sv_mpa + 0.30 * pp_mpa
shmax_mpa = 0.85 * sv_mpa + 0.15 * pp_mpa

# Convert to mud weight using proper formula
def pressure_to_ppg(pressure_mpa, depth_m):
    pressure_pa = pressure_mpa * 1e6
    rho_kg_m3 = pressure_pa / (G * depth_m)
    rho_gcc = rho_kg_m3 / 1000
    return rho_gcc * 8.345404

mud_min_ppg = np.array([pressure_to_ppg(shmin_mpa[i] * 1.05, depth[i]) for i in range(len(depth))])
mud_max_ppg = np.array([pressure_to_ppg((3 * shmin_mpa[i] - shmax_mpa[i]) / 2, depth[i]) for i in range(len(depth))])

# Create figure with 2 panels
fig, axes = plt.subplots(1, 2, figsize=tuple(config.get('output', {}).get('figsize', [11, 8])), sharey=True)

# Stress profile - balanced line weights, no colors
axes[0].plot(sv_mpa, depth, 'k-', label='Sv', linewidth=1.2)
axes[0].plot(shmax_mpa, depth, 'k-', label='SHmax', linewidth=1.2, alpha=0.7)
axes[0].plot(shmin_mpa, depth, 'k:', label='Shmin', linewidth=1.2)
axes[0].plot(pp_mpa, depth, 'k--', label='Pp', linewidth=0.9, alpha=0.6)
axes[0].set_xlabel('Stress (MPa)')
axes[0].set_ylabel('Depth (m)')
axes[0].invert_yaxis()
axes[0].spines['top'].set_visible(False)
axes[0].spines['right'].set_visible(False)
axes[0].legend(loc='upper right', frameon=False, fontsize=9)

# Mud weight window - light fill, realistic scale, distinct line styles
axes[1].fill_betweenx(depth, mud_min_ppg, mud_max_ppg, 
                      alpha=0.08, color='black')
axes[1].plot(mud_min_ppg, depth, 'k-', label='Min', linewidth=1.2)
axes[1].plot(mud_max_ppg, depth, 'k--', label='Max', linewidth=1.2)

# Planned mud weight
planned_mw = 10.5
axes[1].axvline(planned_mw, color='gray', linestyle='--', linewidth=1, 
               alpha=0.7, label='Planned')

axes[1].set_xlabel('Mud Weight (ppg)')
axes[1].set_xlim(8, 13)
axes[1].spines['top'].set_visible(False)
axes[1].spines['right'].set_visible(False)
axes[1].legend(loc='upper right', frameon=False, fontsize=9)

axes[1].set_xlabel('Mud Weight (ppg)')
axes[1].set_xlim(8, 13)  # Realistic operational range

plt.tight_layout()
plt.savefig('wellbore_stability.png', dpi=300, bbox_inches='tight')
plt.close()

logger.info("Generated: wellbore_stability.png")
logger.info("Plot uses synthetic data for demonstration.\n")


