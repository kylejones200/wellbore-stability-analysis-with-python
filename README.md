# Wellbore Stability Analysis with Python

Companion code for the Medium article
[Wellbore Stability Analysis with Python](https://medium.com/@kyle-t-jones/wellbore-stability-analysis-with-python-819e8f79dea5)
(published 2026-05-16). The post as published, with its code, is in [`article.md`](article.md).

## What the article shows

How to turn a bulk density log into a safe mud weight window:

- **Vertical stress (Sv)**: trapezoid integration of the density log, seeded from surface with a
  representative overburden density.
- **Pore pressure (Pp)**: density porosity compared with an exponential normal compaction trend,
  Eaton-style exponent, clipped between a fraction of hydrostatic and a margin below Sv.
- **Horizontal stresses**: Shmin from the poroelastic (uniaxial strain) relation with Poisson's
  ratio; SHmax as a weighted mix of Sv and Pp.
- **Mud weight window**: collapse bound 0.90 × Shmin and a fracture bound from Pp, Shmin and Sv,
  converted from MPa to ppg (1 ppg = 0.001176 MPa/m), compared with a planned 10.5 ppg mud.

## Quick start

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
uv run python -m wellbore_stability   # log the numbers, write figures/wellbore_stability.png
uv run pytest -q
```

Options (defaults are the article's values): `--seed`, `--poisson-ratio`, `--eaton-exponent`,
`--planned-mud-weight`, `--figure`, `--output-log`. Every setting, with its unit, lives in
`src/wellbore_stability/config.py`.

## Results

`uv run python -m wellbore_stability` prints:

```
Synthetic density log: 400 samples, seed 42
Stress profile, MPa (2600 m -> 3400 m)
  Sv    58.64 -> 77.46
  SHmax 55.27 -> 73.91
  Shmin 39.92 -> 57.74
  Pp    30.56 -> 47.89
Mud weight window, ppg
  Min (collapse) 11.70 -> 17.31
  Max (fracture) 13.06 -> 19.24
  Narrowest window 1.36 ppg at 2604 m
  Samples narrower than 0.5 ppg: 0
  Samples with window closure (min > max): 0
  Planned 10.5 ppg inside window: 0.0% of samples; below collapse: 100.0%
Figure: figures/wellbore_stability.png
```

The same lines are saved in [`output.log`](output.log). The figure is
[`figures/wellbore_stability.png`](figures/wellbore_stability.png).

With these inputs the density porosity exceeds the normal compaction trend over most of the
interval, so Pp sits at its ceiling (Sv - 0.8 MPa) at 338 of 400 samples, continuously from about
2766 m to 3322 m, where the window is about 1.9 ppg wide. The narrowest windows (down to 1.36 ppg)
are at the top of the interval, where Pp is below its ceiling. The planned 10.5 ppg mud is below
the collapse bound at every depth.

`tests/test_article_parity.py` runs the article's code fences (with `np.random.seed(42)`) and
checks that every profile matches the package.

### Published figure and code values

The figure published with the article is kept as
[`figures/wellbore-stability-published.png`](figures/wellbore-stability-published.png), the
archive copy. The article's listings, run here, give the values in the right-hand column;
the published figure's values (read from the plot) differ except for Sv.

| Quantity, 2600 m -> 3400 m | Published figure (read from the plot) | Code (`output.log`) |
|---|---|---|
| Sv, MPa | about 58.6 -> 77.5 | 58.64 -> 77.46 |
| SHmax, MPa | about 52.0 -> 68.8 | 55.27 -> 73.91 |
| Shmin, MPa | about 37.3 -> 49.7 | 39.92 -> 57.74 |
| Pp, MPa | about 25.6 -> 34.6 | 30.56 -> 47.89 |
| Collapse bound, ppg | about 10.9 -> 11.2 | 11.70 -> 17.31 |
| Fracture bound, ppg | about 12.1 -> 12.4 | 13.06 -> 19.24 |
| Planned 10.5 ppg | below the collapse bound at every depth | below the collapse bound at every depth |

The difference comes from the pore pressure step. The listing clips the measured/normal
porosity ratio to at least 0.5, and with the Eaton exponent of 3 that floors Pp at
Ph + 0.125 (Sv - Ph): 30.31 MPa at 2600 m and 39.73 MPa at 3400 m. The published Pp
(near hydrostatic, about 25.6 to 34.6 MPa) lies below that floor at every depth, so the
listing as published draws the code values. Shmin, SHmax and both mud weight bounds follow
from Pp, so they move with it.

A technical review of the equations, inputs and units is pending.

## Article section to code

| Article section | Code |
|---|---|
| The Stress Field: vertical stress | `stress.compute_vertical_stress` |
| The Stress Field: pore pressure | `stress.compute_hydrostatic_pressure`, `stress.compute_pore_pressure` |
| The Stress Field: horizontal stresses | `stress.compute_horizontal_stresses` |
| The Mud Weight Window | `window.convert_mpa_to_ppg`, `window.compute_mud_weight_window` |
| Putting It Together | `data.simulate_density_log`, `analysis.run_synthetic_well`, `plotting.plot_wellbore_stability` |
| Reading the Results (wide, narrow, closed windows) | `window.summarize_window` |
| All sections | `config.AnalysisConfig`, `cli.run_analysis` |

## Data

No external data. The density log is the article's synthetic one: a sinusoid around 2.44 g/cm³
plus Gaussian noise (sd 0.035 g/cm³), clipped to 2.1-2.75 g/cm³, on 400 samples from 2600 m to
3400 m. The noise is seeded (`--seed`, default 42) so runs are reproducible.

## Layout

```
article.md               the post as published
src/wellbore_stability/  config.py, data.py, stress.py, window.py, analysis.py, plotting.py, cli.py
tests/                   stress and window formulas, CLI, parity with the article's code fences
figures/                 generated by the CLI, plus the archive copy of the published figure
```

## Disclaimer

Educational/demo code only. Not financial, safety, or engineering advice. Verify results
independently before any production or operational use.

## License

MIT, see [LICENSE](LICENSE).
