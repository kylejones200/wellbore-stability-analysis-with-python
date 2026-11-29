"""The article's two-panel figure: stress profiles and mud weight window (shared style)."""

from pathlib import Path

import matplotlib.pyplot as plt

from wellbore_stability.analysis import WellboreProfiles
from wellbore_stability.config import WindowConfig

STYLE_PATH = Path(__file__).with_name("article.mplstyle")
FIGURE_SIZE_INCHES = (11.0, 8.0)  # the article's figsize
FIGURE_DPI = 300  # the article's savefig dpi
LEGEND_FONT_SIZE_POINTS = 9
SV_LINE_WIDTH_POINTS = 1.1
SHMAX_LINE_WIDTH_POINTS = 0.8
SHMAX_ALPHA = 0.55
SHMIN_LINE_WIDTH_POINTS = 1.0
PP_LINE_WIDTH_POINTS = 0.8
PP_ALPHA = 0.6
WINDOW_FILL_ALPHA = 0.13
WINDOW_FILL_COLOR = "black"
BOUND_LINE_WIDTH_POINTS = 1.1
PLANNED_LINE_WIDTH_POINTS = 0.9
PLANNED_COLOR = "0.45"


def plot_wellbore_stability(
    profiles: WellboreProfiles, window: WindowConfig, path: Path | str
) -> Path:
    """Plot stress profiles (left) and the mud weight window with the planned weight (right).

    Args:
        profiles: Output of :func:`wellbore_stability.analysis.compute_profiles`.
        window: Window settings (planned mud weight).
        path: Output image path; parent folders are created.

    Returns:
        The path written.
    """
    plt.style.use(STYLE_PATH)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    depth = profiles.depth_m
    fig, (stress_ax, mud_ax) = plt.subplots(1, 2, figsize=FIGURE_SIZE_INCHES, sharey=True)

    stress_ax.plot(profiles.sv_mpa, depth, "k-", linewidth=SV_LINE_WIDTH_POINTS, label="Sv")
    stress_ax.plot(
        profiles.shmax_mpa,
        depth,
        "k-",
        linewidth=SHMAX_LINE_WIDTH_POINTS,
        alpha=SHMAX_ALPHA,
        label="SHmax",
    )
    stress_ax.plot(
        profiles.shmin_mpa, depth, "k:", linewidth=SHMIN_LINE_WIDTH_POINTS, label="Shmin"
    )
    stress_ax.plot(
        profiles.pp_mpa, depth, "k--", linewidth=PP_LINE_WIDTH_POINTS, alpha=PP_ALPHA, label="Pp"
    )
    stress_ax.set_xlabel("Stress (MPa)")
    stress_ax.set_ylabel("Depth (m)")
    stress_ax.invert_yaxis()
    stress_ax.legend(fontsize=LEGEND_FONT_SIZE_POINTS)

    planned = window.planned_mud_weight_ppg
    mud_ax.fill_betweenx(
        depth,
        profiles.mw_min_ppg,
        profiles.mw_max_ppg,
        color=WINDOW_FILL_COLOR,
        alpha=WINDOW_FILL_ALPHA,
    )
    mud_ax.plot(
        profiles.mw_min_ppg,
        depth,
        "k-",
        linewidth=BOUND_LINE_WIDTH_POINTS,
        label="Min (collapse)",
    )
    mud_ax.plot(
        profiles.mw_max_ppg,
        depth,
        "k--",
        linewidth=BOUND_LINE_WIDTH_POINTS,
        label="Max (fracture)",
    )
    mud_ax.axvline(
        planned,
        color=PLANNED_COLOR,
        linewidth=PLANNED_LINE_WIDTH_POINTS,
        linestyle=":",
        label=f"Planned {planned:g} ppg",
    )
    mud_ax.set_xlabel("Mud weight (ppg)")
    mud_ax.legend(fontsize=LEGEND_FONT_SIZE_POINTS)

    fig.tight_layout()
    fig.savefig(path, dpi=FIGURE_DPI)
    plt.close(fig)
    return path
