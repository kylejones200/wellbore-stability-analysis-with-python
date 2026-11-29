"""Command line entry point: build the synthetic well, log its numbers, draw the figure."""

import argparse
import logging
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from wellbore_stability.analysis import WellboreProfiles, run_synthetic_well
from wellbore_stability.config import FIGURE_PATH, OUTPUT_LOG, REPO_ROOT, AnalysisConfig
from wellbore_stability.plotting import plot_wellbore_stability
from wellbore_stability.window import WindowSummary, summarize_window

LOG_FORMAT = "%(message)s"  # bare report lines, no timestamps, so output.log is reproducible
MPA_DECIMALS = 2  # stresses reported to 0.01 MPa
PPG_DECIMALS = 2  # mud weights reported to 0.01 ppg
PERCENT = 100.0  # fraction to percent

logger = logging.getLogger(__name__)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command line options; every default is the article's value.

    Args:
        argv: Arguments to parse; ``sys.argv[1:]`` when None.

    Returns:
        Parsed options.
    """
    defaults = AnalysisConfig()
    parser = argparse.ArgumentParser(prog="wellbore_stability", description=__doc__)
    parser.add_argument("--seed", type=int, default=defaults.log.seed, help="Log noise seed.")
    parser.add_argument(
        "--poisson-ratio",
        type=float,
        default=defaults.stress.poisson_ratio,
        help="Poisson's ratio for Shmin (dimensionless).",
    )
    parser.add_argument(
        "--eaton-exponent",
        type=float,
        default=defaults.stress.eaton_exponent,
        help="Exponent on the porosity ratio in the pore pressure estimate.",
    )
    parser.add_argument(
        "--planned-mud-weight",
        type=float,
        default=defaults.window.planned_mud_weight_ppg,
        help="Planned mud weight, ppg.",
    )
    parser.add_argument(
        "--figure",
        type=Path,
        default=FIGURE_PATH,
        help="Output figure path (default: figures/wellbore_stability.png).",
    )
    parser.add_argument(
        "--output-log",
        type=Path,
        default=OUTPUT_LOG,
        help=f"File that receives a copy of every reported line (default: {OUTPUT_LOG.name}).",
    )
    return parser.parse_args(argv)


def build_config(args: argparse.Namespace) -> AnalysisConfig:
    """Turn parsed options into an ``AnalysisConfig``.

    Args:
        args: Output of ``parse_args``.

    Returns:
        Configuration with command line overrides applied.
    """
    defaults = AnalysisConfig()
    return AnalysisConfig(
        log=replace(defaults.log, seed=args.seed),
        stress=replace(
            defaults.stress,
            poisson_ratio=args.poisson_ratio,
            eaton_exponent=args.eaton_exponent,
        ),
        window=replace(defaults.window, planned_mud_weight_ppg=args.planned_mud_weight),
    )


def display_path(path: Path) -> str:
    """Show a path relative to the repository root when it lies inside it.

    Args:
        path: Any path.

    Returns:
        A repo-relative path, or the path as given when it is outside the repository.
    """
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.name


def log_profiles(profiles: WellboreProfiles) -> None:
    """Log each stress at the top and base of the interval.

    Args:
        profiles: Computed profiles.
    """
    m = MPA_DECIMALS
    top, base = profiles.depth_m[0], profiles.depth_m[-1]
    logger.info("Stress profile, MPa (%.0f m -> %.0f m)", top, base)
    for name, values in (
        ("Sv", profiles.sv_mpa),
        ("SHmax", profiles.shmax_mpa),
        ("Shmin", profiles.shmin_mpa),
        ("Pp", profiles.pp_mpa),
    ):
        logger.info("  %-5s %.*f -> %.*f", name, m, values[0], m, values[-1])


def log_window(summary: WindowSummary, planned_ppg: float, narrow_ppg: float) -> None:
    """Log the mud weight window summary.

    Args:
        summary: Output of :func:`summarize_window`.
        planned_ppg: Planned mud weight, ppg.
        narrow_ppg: Narrow-window threshold, ppg.
    """
    p = PPG_DECIMALS
    lo_min, hi_min = summary.mw_min_range_ppg
    lo_max, hi_max = summary.mw_max_range_ppg
    logger.info("Mud weight window, ppg")
    logger.info("  Min (collapse) %.*f -> %.*f", p, lo_min, p, hi_min)
    logger.info("  Max (fracture) %.*f -> %.*f", p, lo_max, p, hi_max)
    logger.info(
        "  Narrowest window %.*f ppg at %.0f m",
        p,
        summary.narrowest_width_ppg,
        summary.narrowest_depth_m,
    )
    logger.info("  Samples narrower than %g ppg: %d", narrow_ppg, summary.n_narrow)
    logger.info("  Samples with window closure (min > max): %d", summary.n_closed)
    logger.info(
        "  Planned %g ppg inside window: %.1f%% of samples; below collapse: %.1f%%",
        planned_ppg,
        summary.planned_inside_fraction * PERCENT,
        summary.planned_below_collapse_fraction * PERCENT,
    )


def run_analysis(config: AnalysisConfig, figure_path: Path | None = None) -> WindowSummary:
    """Run the article's workflow, log the headline numbers, and optionally draw the figure.

    Args:
        config: Run settings.
        figure_path: Where to save the figure; skipped when None.

    Returns:
        The mud weight window summary.
    """
    profiles = run_synthetic_well(config)
    summary = summarize_window(
        profiles.mw_min_ppg, profiles.mw_max_ppg, profiles.depth_m, config.window
    )
    logger.info(
        "Synthetic density log: %d samples, seed %d", len(profiles.depth_m), config.log.seed
    )
    log_profiles(profiles)
    log_window(summary, config.window.planned_mud_weight_ppg, config.window.narrow_window_ppg)
    if figure_path is not None:
        written = plot_wellbore_stability(profiles, config.window, figure_path)
        logger.info("Figure: %s", display_path(written))
    return summary


def configure_logging(output_log: Path) -> logging.FileHandler:
    """Send report lines to stdout and to ``output_log`` (rewritten each run).

    Library warnings use the ``warnings`` module and go to stderr, so they stay out of the file.

    Args:
        output_log: File that receives a copy of every reported line.

    Returns:
        The file handler, for the caller to remove and close when the run ends.
    """
    output_log.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(output_log, mode="w", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout), file_handler],
    )
    root = logging.getLogger()
    if file_handler not in root.handlers:  # basicConfig is a no-op once root has handlers
        root.addHandler(file_handler)
    return file_handler


def main(argv: Sequence[str] | None = None) -> None:
    """Run the article's workflow from the command line.

    Args:
        argv: Arguments to parse; ``sys.argv[1:]`` when None.
    """
    args = parse_args(argv)
    file_handler = configure_logging(args.output_log)
    try:
        run_analysis(build_config(args), figure_path=args.figure)
    finally:
        logging.getLogger().removeHandler(file_handler)
        file_handler.close()


if __name__ == "__main__":
    main()
