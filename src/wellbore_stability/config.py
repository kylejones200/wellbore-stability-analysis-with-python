"""Physical constants and run settings for the wellbore stability workflow.

Every default is the value used in the article's code, so ``python -m wellbore_stability``
reproduces the article. Units: depth in metres, density in g/cm³ unless named ``_kg_m3``,
stress and pressure in MPa, mud weight in pounds per gallon (ppg).
"""

from dataclasses import dataclass, field
from pathlib import Path

# Repository layout: this file is src/wellbore_stability/config.py, so the root is two up.
REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_LOG = REPO_ROOT / "output.log"  # copy of every reported line, rewritten each run
FIGURE_PATH = REPO_ROOT / "figures" / "wellbore_stability.png"  # the article's two-panel figure

G = 9.80665  # standard gravity, m/s²
KG_M3_PER_G_CC = 1000.0  # 1 g/cm³ = 1000 kg/m³
PA_PER_MPA = 1e6  # pascals in one megapascal
MPA_PER_M_PER_PPG = 0.001176  # 1 ppg mud gradient = 0.052 psi/ft = 0.001176 MPa/m


@dataclass(frozen=True)
class SyntheticLogConfig:
    """Synthetic bulk density (RHOB) log used in the article.

    Attributes:
        depth_top_m: Shallowest sample, metres true vertical depth.
        depth_base_m: Deepest sample, metres true vertical depth.
        n_samples: Number of evenly spaced depth samples.
        rhob_mean_g_cc: Mean bulk density, g/cm³.
        rhob_amplitude_g_cc: Amplitude of the sinusoidal lithology signal, g/cm³.
        rhob_length_scale_m: Depth divisor inside the sine (period is 2π times this), metres.
        rhob_noise_sd_g_cc: Standard deviation of Gaussian log noise, g/cm³.
        rhob_min_g_cc: Lower clip on the density log, g/cm³.
        rhob_max_g_cc: Upper clip on the density log, g/cm³.
        seed: Seed for the noise draw. The article draws unseeded from ``np.random``; this seed
            makes the run reproducible with the same draw method.
    """

    depth_top_m: float = 2600.0
    depth_base_m: float = 3400.0
    n_samples: int = 400
    rhob_mean_g_cc: float = 2.44
    rhob_amplitude_g_cc: float = 0.13
    rhob_length_scale_m: float = 175.0
    rhob_noise_sd_g_cc: float = 0.035
    rhob_min_g_cc: float = 2.1
    rhob_max_g_cc: float = 2.75
    seed: int = 42


@dataclass(frozen=True)
class StressConfig:
    """Inputs for the vertical, pore and horizontal stress estimates.

    Attributes:
        surface_density_kg_m3: Representative overburden density used to seed Sv at the top
            sample (integration from surface to the first log depth), kg/m³.
        brine_density_g_cc: Formation brine density for hydrostatic pressure, g/cm³.
        grain_density_g_cc: Matrix (grain) density for density porosity, g/cm³.
        fluid_density_g_cc: Pore fluid density for density porosity, g/cm³.
        porosity_min: Lower clip on density porosity, fraction.
        porosity_max: Upper clip on density porosity, fraction.
        surface_porosity: Normal compaction trend porosity at zero depth, fraction.
        compaction_per_m: Exponential compaction coefficient of the normal trend, 1/m.
        porosity_ratio_min: Lower clip on measured/normal porosity, dimensionless.
        porosity_ratio_max: Upper clip on measured/normal porosity, dimensionless.
        eaton_exponent: Exponent applied to the porosity ratio (Eaton), dimensionless.
        pore_pressure_floor_fraction: Pp is at least this fraction of hydrostatic, fraction.
        pore_pressure_ceiling_margin_mpa: Pp stays at least this far below Sv, MPa.
        poisson_ratio: Poisson's ratio ν of the rock, dimensionless.
        shmax_sv_weight: Weight of Sv in SHmax (tectonic factor), dimensionless.
        shmax_pp_weight: Weight of Pp in SHmax, dimensionless.
        shmax_min_excess_mpa: SHmax is at least Shmin plus this, MPa.
    """

    surface_density_kg_m3: float = 2300.0
    brine_density_g_cc: float = 1.03
    grain_density_g_cc: float = 2.65
    fluid_density_g_cc: float = 1.0
    porosity_min: float = 0.01
    porosity_max: float = 0.45
    surface_porosity: float = 0.28
    compaction_per_m: float = 0.00035
    porosity_ratio_min: float = 0.5
    porosity_ratio_max: float = 2.0
    eaton_exponent: float = 3.0
    pore_pressure_floor_fraction: float = 0.93
    pore_pressure_ceiling_margin_mpa: float = 0.8
    poisson_ratio: float = 0.25
    shmax_sv_weight: float = 0.88
    shmax_pp_weight: float = 0.12
    shmax_min_excess_mpa: float = 1.0


@dataclass(frozen=True)
class WindowConfig:
    """Mud weight window bounds and the planned mud weight.

    Attributes:
        collapse_shmin_fraction: Collapse (lower) bound as a fraction of Shmin, fraction.
        fracture_shmin_weight: Weight of (Shmin - Pp) in the fracture (upper) bound.
        fracture_sv_weight: Weight of (Sv - Shmin) in the fracture (upper) bound.
        fracture_min_excess_mpa: Fracture bound is at least the collapse bound plus this, MPa.
        planned_mud_weight_ppg: Planned mud weight drawn on the figure, ppg.
        narrow_window_ppg: Windows narrower than this need precise control, ppg.
    """

    collapse_shmin_fraction: float = 0.90
    fracture_shmin_weight: float = 0.72
    fracture_sv_weight: float = 0.15
    fracture_min_excess_mpa: float = 1.0
    planned_mud_weight_ppg: float = 10.5
    narrow_window_ppg: float = 0.5


@dataclass(frozen=True)
class AnalysisConfig:
    """All settings for one end-to-end run.

    Attributes:
        log: Synthetic density log settings.
        stress: Stress model inputs.
        window: Mud weight window settings.
    """

    log: SyntheticLogConfig = field(default_factory=SyntheticLogConfig)
    stress: StressConfig = field(default_factory=StressConfig)
    window: WindowConfig = field(default_factory=WindowConfig)
