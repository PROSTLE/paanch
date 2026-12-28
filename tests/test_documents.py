"""The numbers in our documents must be the numbers in results/. Nobody retypes them by hand unnoticed."""
import json
import pathlib
from statistics import median

import pytest

HOME = pathlib.Path(__file__).parents[1]


def headline(name):
    """The three numbers people quote, written the way the documents write them."""
    s = json.loads((HOME / "results" / "locked.json").read_text())[name]
    return f"{s['return_per_year']:.1%}", f"{s['sharpe']:.2f}", f"{-s['max_drawdown']:.1%}"


@pytest.mark.parametrize("document", ["README.md", "ONE_PAGE.md"])
@pytest.mark.parametrize("name, label", [("paanch", "Paanch"), ("equal_weight", "All 200 stocks equally"), ("nifty_fund", "NIFTY 50 fund")])
def test_headline_numbers_match_the_results(document, name, label):
    rows = [r for r in (HOME / document).read_text(encoding="utf-8").splitlines() if r.startswith(f"| {label} |")]
    assert rows and all(number in rows[0] for number in headline(name))


@pytest.mark.parametrize("name, years", [("dev", "2016 to 2022"), ("final", "2023 to 2026")])
@pytest.mark.parametrize("who, label", [("paanch", "Paanch's rules"), ("brain", "the brain alone"), ("team", "both, by vote")])
def test_the_brains_numbers_match_its_results(name, years, who, label):
    runs = json.loads((HOME / "brain" / "results" / f"{name}.json").read_text())[who]["settings"].values()
    middle = [median(r[k] for r in runs) for k in ("return_per_year", "sharpe", "max_drawdown")]
    row = f"| {years}: {label} | {middle[0]:.1%} | {middle[1]:.2f} | {-middle[2]:.1%} |"
    assert row in (HOME / "brain" / "README.md").read_text(encoding="utf-8")


def test_every_picture_in_the_readme_exists():
    text = (HOME / "README.md").read_text(encoding="utf-8")
    pictures = [part.split(")")[0].split('"')[0] for part in text.replace('src="', "](").split("](") if part.startswith("docs/")]
    assert len(pictures) > 10 and all((HOME / p).exists() for p in pictures)
