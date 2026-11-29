"""Mud weight window (collapse and fracture bounds) and its summary."""

from dataclasses import dataclass

import numpy as np

from wellbore_stability.config import MPA_PER_M_PER_PPG, WindowConfig


def convert_mpa_to_ppg(pressure_mpa: np.ndarray, depth_m: np.ndarray) -> np.ndarray:
    """Convert a pressure at depth to an equivalent mud weight.

    Args:
        pressure_mpa: Pressure, MPa.
        depth_m: True vertical depth, metres.

    Returns:
        Equivalent mud weight, ppg.
    """
    return pressure_mpa / (depth_m * MPA_PER_M_PER_PPG)


def compute_mud_weight_window(
    sv_mpa: np.ndarray,
    shmin_mpa: np.ndarray,
    pp_mpa: np.ndarray,
    depth_m: np.ndarray,
    config: WindowConfig,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute the collapse (lower) and fracture (upper) mud weight bounds.

    Collapse = f * Shmin. Fracture = Pp + a (Shmin - Pp) + b (Sv - Shmin), clipped between the
    collapse bound plus a margin and Sv.

    Args:
        sv_mpa: Vertical stress, MPa.
        shmin_mpa: Minimum horizontal stress, MPa.
        pp_mpa: Pore pressure, MPa.
        depth_m: Depth samples, metres.
        config: Window settings.

    Returns:
        ``(mw_min_ppg, mw_max_ppg)``.
    """
    collapse_mpa = shmin_mpa * config.collapse_shmin_fraction
    frac_mpa = (
        pp_mpa
        + config.fracture_shmin_weight * (shmin_mpa - pp_mpa)
        + config.fracture_sv_weight * (sv_mpa - shmin_mpa)
    )
    frac_mpa = np.clip(frac_mpa, collapse_mpa + config.fracture_min_excess_mpa, sv_mpa)
    return convert_mpa_to_ppg(collapse_mpa, depth_m), convert_mpa_to_ppg(frac_mpa, depth_m)


@dataclass(frozen=True)
class WindowSummary:
    """Headline numbers of a mud weight window.

    Attributes:
        mw_min_range_ppg: (smallest, largest) collapse bound, ppg.
        mw_max_range_ppg: (smallest, largest) fracture bound, ppg.
        narrowest_width_ppg: Smallest window width, ppg.
        narrowest_depth_m: Depth of the smallest window width, metres.
        n_narrow: Samples with width below the narrow-window threshold.
        n_closed: Samples where the collapse bound exceeds the fracture bound.
        planned_inside_fraction: Fraction of samples where the planned mud weight lies inside
            the window.
        planned_below_collapse_fraction: Fraction of samples where the planned mud weight is
            below the collapse bound.
    """

    mw_min_range_ppg: tuple[float, float]
    mw_max_range_ppg: tuple[float, float]
    narrowest_width_ppg: float
    narrowest_depth_m: float
    n_narrow: int
    n_closed: int
    planned_inside_fraction: float
    planned_below_collapse_fraction: float


def summarize_window(
    mw_min_ppg: np.ndarray, mw_max_ppg: np.ndarray, depth_m: np.ndarray, config: WindowConfig
) -> WindowSummary:
    """Summarize where the window is tight or closed and how the planned mud weight sits in it.

    Args:
        mw_min_ppg: Collapse bound, ppg.
        mw_max_ppg: Fracture bound, ppg.
        depth_m: Depth samples, metres.
        config: Window settings (planned mud weight, narrow threshold).

    Returns:
        The summary.
    """
    width = mw_max_ppg - mw_min_ppg
    narrowest = int(np.argmin(width))
    planned = config.planned_mud_weight_ppg
    inside = (mw_min_ppg <= planned) & (planned <= mw_max_ppg)
    return WindowSummary(
        mw_min_range_ppg=(float(mw_min_ppg.min()), float(mw_min_ppg.max())),
        mw_max_range_ppg=(float(mw_max_ppg.min()), float(mw_max_ppg.max())),
        narrowest_width_ppg=float(width[narrowest]),
        narrowest_depth_m=float(depth_m[narrowest]),
        n_narrow=int(np.sum(width < config.narrow_window_ppg)),
        n_closed=int(np.sum(width < 0)),
        planned_inside_fraction=float(np.mean(inside)),
        planned_below_collapse_fraction=float(np.mean(planned < mw_min_ppg)),
    )
