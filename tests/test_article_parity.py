"""Parity: the article's published code fences and the package give the same profiles."""

import re
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pytest

from wellbore_stability.analysis import run_synthetic_well
from wellbore_stability.config import AnalysisConfig

matplotlib.use("Agg")

ARTICLE = Path(__file__).resolve().parents[1] / "article.md"


@pytest.fixture(scope="module")
def article_namespace(tmp_path_factory) -> dict:
    """Run every python fence of article.md in one namespace, seeding np.random first."""
    blocks = re.findall(r"```python\n(.*?)```", ARTICLE.read_text(encoding="utf-8"), re.S)
    # The last fence saves the figure to the working directory; point it at a temp file.
    out = tmp_path_factory.mktemp("article") / "wellbore_stability.png"
    blocks[-1] = blocks[-1].replace('"wellbore_stability.png"', repr(str(out)))
    np.random.seed(AnalysisConfig().log.seed)
    namespace: dict = {}
    for block in blocks:
        exec(block, namespace)  # noqa: S102 - trusted, repo-local article code
    plt.close("all")
    return namespace


def test_article_has_five_python_fences():
    assert len(re.findall(r"```python\n", ARTICLE.read_text(encoding="utf-8"))) == 5


@pytest.mark.parametrize(
    ("article_name", "package_attr"),
    [
        ("depth", "depth_m"),
        ("rhob", "rhob_g_cc"),
        ("sv_mpa", "sv_mpa"),
        ("pp_mpa", "pp_mpa"),
        ("shmin_mpa", "shmin_mpa"),
        ("shmax_mpa", "shmax_mpa"),
        ("mw_min", "mw_min_ppg"),
        ("mw_max", "mw_max_ppg"),
    ],
)
def test_profiles_match_article(article_namespace, article_name, package_attr):
    profiles = run_synthetic_well(AnalysisConfig())
    np.testing.assert_allclose(
        getattr(profiles, package_attr), article_namespace[article_name], rtol=1e-12
    )
