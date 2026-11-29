"""Tests for the stress and mud weight calculations."""

import numpy as np
import pytest

from wellbore_stability.config import G, StressConfig, WindowConfig
from wellbore_stability.stress import (
    compute_horizontal_stresses,
    compute_hydrostatic_pressure,
    compute_pore_pressure,
    compute_vertical_stress,
)
from wellbore_stability.window import (
    compute_mud_weight_window,
    convert_mpa_to_ppg,
    summarize_window,
)

STRESS = StressConfig()
WINDOW = WindowConfig()


def test_vertical_stress_of_uniform_column_is_linear():
    depth = np.array([1000.0, 1500.0, 2000.0])
    rhob = np.full(3, 2.3)  # equals the 2300 kg/m³ seed density, so Sv = rho g z everywhere
    sv = compute_vertical_stress(rhob, depth, STRESS)
    np.testing.assert_allclose(sv, 2300 * G * depth / 1e6, rtol=1e-12)


def test_vertical_stress_increases_with_depth():
    depth = np.linspace(2600, 3400, 50)
    rhob = np.linspace(2.2, 2.6, 50)
    assert np.all(np.diff(compute_vertical_stress(rhob, depth, STRESS)) > 0)


def test_hydrostatic_gradient_is_brine_weight():
    # 1.03 g/cm³ brine: 1030 * 9.80665 Pa/m = 0.0101 MPa/m
    assert compute_hydrostatic_pressure(np.array([1000.0]), STRESS)[0] == pytest.approx(10.10085)


def test_pore_pressure_stays_between_floor_and_ceiling():
    depth = np.linspace(2600, 3400, 100)
    rhob = np.linspace(2.1, 2.75, 100)
    sv = compute_vertical_stress(rhob, depth, STRESS)
    pp = compute_pore_pressure(rhob, depth, sv, STRESS)
    floor = compute_hydrostatic_pressure(depth, STRESS) * STRESS.pore_pressure_floor_fraction
    assert np.all(pp >= floor - 1e-12)
    assert np.all(pp <= sv - STRESS.pore_pressure_ceiling_margin_mpa + 1e-12)


def test_shmin_uses_poisson_ratio():
    sv, pp = np.array([60.0]), np.array([30.0])
    shmin, shmax = compute_horizontal_stresses(sv, pp, STRESS)
    # nu = 0.25 -> nu / (1 - nu) = 1/3: 30 + (60 - 30) / 3 = 40 MPa
    assert shmin[0] == pytest.approx(40.0)
    # 0.88 * 60 + 0.12 * 30 = 56.4 MPa, inside [Shmin + 1, Sv]
    assert shmax[0] == pytest.approx(56.4)


def test_mpa_to_ppg_round_trip():
    # 0.001176 MPa/m per ppg: 11.76 MPa at 1000 m is 10 ppg
    assert convert_mpa_to_ppg(np.array([11.76]), np.array([1000.0]))[0] == pytest.approx(10.0)


def test_window_bounds_follow_formulas():
    depth = np.array([3000.0])
    sv, shmin, pp = np.array([70.0]), np.array([45.0]), np.array([30.0])
    mw_min, mw_max = compute_mud_weight_window(sv, shmin, pp, depth, WINDOW)
    collapse = 0.9 * 45.0
    frac = 30.0 + 0.72 * 15.0 + 0.15 * 25.0
    assert mw_min[0] == pytest.approx(collapse / (3000 * 0.001176))
    assert mw_max[0] == pytest.approx(frac / (3000 * 0.001176))


def test_summary_counts_narrow_and_closed_windows():
    depth = np.array([1.0, 2.0, 3.0])
    mw_min = np.array([10.0, 11.0, 12.0])
    mw_max = np.array([12.0, 11.2, 11.5])  # widths 2.0, 0.2, -0.5
    summary = summarize_window(mw_min, mw_max, depth, WINDOW)
    assert summary.n_narrow == 2
    assert summary.n_closed == 1
    assert summary.narrowest_depth_m == 3.0
    assert summary.planned_inside_fraction == pytest.approx(1 / 3)  # 10.5 ppg inside [10, 12] only
    assert summary.planned_below_collapse_fraction == pytest.approx(2 / 3)
