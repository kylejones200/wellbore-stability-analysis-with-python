"""End-to-end pipeline: density log to stresses to mud weight window."""

from dataclasses import dataclass

import numpy as np

from wellbore_stability.config import AnalysisConfig
from wellbore_stability.data import build_depth_grid, simulate_density_log
from wellbore_stability.stress import (
    compute_horizontal_stresses,
    compute_pore_pressure,
    compute_vertical_stress,
)
from wellbore_stability.window import compute_mud_weight_window


@dataclass(frozen=True)
class WellboreProfiles:
    """Depth profiles produced by one run (all arrays share the depth grid).

    Attributes:
        depth_m: Depth samples, metres.
        rhob_g_cc: Bulk density log, g/cm³.
        sv_mpa: Vertical stress, MPa.
        pp_mpa: Pore pressure, MPa.
        shmin_mpa: Minimum horizontal stress, MPa.
        shmax_mpa: Maximum horizontal stress, MPa.
        mw_min_ppg: Collapse (lower) mud weight bound, ppg.
        mw_max_ppg: Fracture (upper) mud weight bound, ppg.
    """

    depth_m: np.ndarray
    rhob_g_cc: np.ndarray
    sv_mpa: np.ndarray
    pp_mpa: np.ndarray
    shmin_mpa: np.ndarray
    shmax_mpa: np.ndarray
    mw_min_ppg: np.ndarray
    mw_max_ppg: np.ndarray


def compute_profiles(
    depth_m: np.ndarray, rhob_g_cc: np.ndarray, config: AnalysisConfig
) -> WellboreProfiles:
    """Compute stress and mud weight profiles from a density log.

    Args:
        depth_m: Depth samples, metres, increasing.
        rhob_g_cc: Bulk density log, g/cm³.
        config: Run settings.

    Returns:
        All profiles on the input depth grid.
    """
    sv_mpa = compute_vertical_stress(rhob_g_cc, depth_m, config.stress)
    pp_mpa = compute_pore_pressure(rhob_g_cc, depth_m, sv_mpa, config.stress)
    shmin_mpa, shmax_mpa = compute_horizontal_stresses(sv_mpa, pp_mpa, config.stress)
    mw_min_ppg, mw_max_ppg = compute_mud_weight_window(
        sv_mpa, shmin_mpa, pp_mpa, depth_m, config.window
    )
    return WellboreProfiles(
        depth_m=depth_m,
        rhob_g_cc=rhob_g_cc,
        sv_mpa=sv_mpa,
        pp_mpa=pp_mpa,
        shmin_mpa=shmin_mpa,
        shmax_mpa=shmax_mpa,
        mw_min_ppg=mw_min_ppg,
        mw_max_ppg=mw_max_ppg,
    )


def run_synthetic_well(config: AnalysisConfig) -> WellboreProfiles:
    """Simulate the article's density log and compute every profile from it.

    Args:
        config: Run settings.

    Returns:
        All profiles for the synthetic well.
    """
    depth_m = build_depth_grid(config.log)
    return compute_profiles(depth_m, simulate_density_log(depth_m, config.log), config)
