"""Tests for the command line entry point."""

import logging

from wellbore_stability.cli import build_config, main, parse_args


def test_cli_overrides_reach_config():
    cfg = build_config(
        parse_args(["--seed", "7", "--poisson-ratio", "0.3", "--planned-mud-weight", "11"])
    )
    assert cfg.log.seed == 7
    assert cfg.stress.poisson_ratio == 0.3
    assert cfg.window.planned_mud_weight_ppg == 11.0


def test_cli_writes_figure_and_output_log(caplog, tmp_path):
    caplog.set_level(logging.INFO)
    figure = tmp_path / "fig.png"
    output_log = tmp_path / "logs" / "output.log"
    main(["--figure", str(figure), "--output-log", str(output_log)])
    assert figure.stat().st_size > 0
    text = output_log.read_text(encoding="utf-8")
    assert "Mud weight window, ppg" in text
    assert "Samples with window closure (min > max): 0" in text
    assert text == "".join(f"{record.getMessage()}\n" for record in caplog.records)
