"""Vertical stress, pore pressure and horizontal stresses from a density log."""

import numpy as np

from wellbore_stability.config import KG_M3_PER_G_CC, PA_PER_MPA, G, StressConfig


def compute_vertical_stress(
    rhob_g_cc: np.ndarray, depth_m: np.ndarray, config: StressConfig
) -> np.ndarray:
    """Integrate the density log (trapezoid rule) to get the overburden stress Sv.

    The first sample is seeded with a representative overburden density from surface to the
    top log depth, because the log does not start at surface.

    Args:
        rhob_g_cc: Bulk density, g/cm³.
        depth_m: Depth samples, metres, increasing.
        config: Stress model inputs.

    Returns:
        Sv in MPa.
    """
    weight_per_m = rhob_g_cc * KG_M3_PER_G_CC * G  # Pa per metre of overburden
    increments = 0.5 * (weight_per_m[1:] + weight_per_m[:-1]) * np.diff(depth_m)
    seed_pa = config.surface_density_kg_m3 * G * depth_m[0]
    # cumsum adds left to right, the same order as the article's loop.
    sv_pa = np.cumsum(np.concatenate(([seed_pa], increments)))
    return sv_pa / PA_PER_MPA


def compute_hydrostatic_pressure(depth_m: np.ndarray, config: StressConfig) -> np.ndarray:
    """Compute hydrostatic pore pressure of a brine column.

    Args:
        depth_m: Depth samples, metres.
        config: Stress model inputs.

    Returns:
        Hydrostatic pressure in MPa.
    """
    return (config.brine_density_g_cc * KG_M3_PER_G_CC * G * depth_m) / PA_PER_MPA


def compute_pore_pressure(
    rhob_g_cc: np.ndarray, depth_m: np.ndarray, sv_mpa: np.ndarray, config: StressConfig
) -> np.ndarray:
    """Estimate pore pressure from density-porosity deviation off a normal compaction trend.

    Eaton-style: Pp = Ph + (Sv - Ph) * (phi / phi_normal) ** n, clipped between a fraction of
    hydrostatic and a margin below Sv.

    Args:
        rhob_g_cc: Bulk density, g/cm³.
        depth_m: Depth samples, metres.
        sv_mpa: Vertical stress, MPa.
        config: Stress model inputs.

    Returns:
        Pp in MPa.
    """
    ph_mpa = compute_hydrostatic_pressure(depth_m, config)
    phi = np.clip(
        (config.grain_density_g_cc - rhob_g_cc)
        / (config.grain_density_g_cc - config.fluid_density_g_cc),
        config.porosity_min,
        config.porosity_max,
    )
    phi_normal = config.surface_porosity * np.exp(-config.compaction_per_m * depth_m)
    phi_ratio = np.clip(phi / phi_normal, config.porosity_ratio_min, config.porosity_ratio_max)
    pp_mpa = ph_mpa + (sv_mpa - ph_mpa) * phi_ratio**config.eaton_exponent
    return np.clip(
        pp_mpa,
        ph_mpa * config.pore_pressure_floor_fraction,
        sv_mpa - config.pore_pressure_ceiling_margin_mpa,
    )


def compute_horizontal_stresses(
    sv_mpa: np.ndarray, pp_mpa: np.ndarray, config: StressConfig
) -> tuple[np.ndarray, np.ndarray]:
    """Estimate Shmin (uniaxial-strain poroelastic) and SHmax (tectonic weighting).

    Args:
        sv_mpa: Vertical stress, MPa.
        pp_mpa: Pore pressure, MPa.
        config: Stress model inputs.

    Returns:
        ``(shmin_mpa, shmax_mpa)``; SHmax is clipped to lie between Shmin plus a margin and Sv.
    """
    nu = config.poisson_ratio
    shmin_mpa = (nu / (1 - nu)) * (sv_mpa - pp_mpa) + pp_mpa
    shmax_mpa = config.shmax_sv_weight * sv_mpa + config.shmax_pp_weight * pp_mpa
    return shmin_mpa, np.clip(shmax_mpa, shmin_mpa + config.shmax_min_excess_mpa, sv_mpa)
