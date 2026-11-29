"""Synthetic bulk density log, drawn the same way as the article's example."""

import numpy as np

from wellbore_stability.config import SyntheticLogConfig


def build_depth_grid(config: SyntheticLogConfig) -> np.ndarray:
    """Build the evenly spaced depth samples of the log.

    Args:
        config: Synthetic log settings.

    Returns:
        Depths in metres, shallow to deep.
    """
    return np.linspace(config.depth_top_m, config.depth_base_m, config.n_samples)


def simulate_density_log(depth_m: np.ndarray, config: SyntheticLogConfig) -> np.ndarray:
    """Simulate a bulk density (RHOB) log: a sinusoidal lithology signal plus Gaussian noise.

    ``RandomState`` gives the same stream as the article's ``np.random.normal`` after
    ``np.random.seed(config.seed)``, so the article's code can be checked against this function.

    Args:
        depth_m: Depth samples, metres.
        config: Synthetic log settings.

    Returns:
        Bulk density in g/cm³, clipped to the configured range.
    """
    rng = np.random.RandomState(config.seed)
    noise = rng.normal(0, config.rhob_noise_sd_g_cc, len(depth_m))
    rhob = (
        config.rhob_mean_g_cc
        + config.rhob_amplitude_g_cc * np.sin(depth_m / config.rhob_length_scale_m)
        + noise
    )
    return np.clip(rhob, config.rhob_min_g_cc, config.rhob_max_g_cc)
