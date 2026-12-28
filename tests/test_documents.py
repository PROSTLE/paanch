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


@pytest.mark.parametrize("folder, who, label", [("again", "paanch", "Paanch"), ("again", "brain", "The brain alone"),
                                                ("again", "equal_weight", "All 200 stocks equally"), (".", "paanch", "Paanch, first run")])
def test_the_2008_numbers_match_their_results(folder, who, label):
    r = json.loads((HOME / "before2015" / "results" / folder / "result.json").read_text())
    middle = [median(run[k] for run in r["settings"][who].values()) for k in ("return_per_year", "sharpe", "max_drawdown")]
    row = f"| {label} | \u2212{-r['crash'][who]['change']:.1%} | {middle[0]:.1%} | {middle[1]:.2f} | {-middle[2]:.1%} |"
    for document in ("README.md", "before2015/README.md"):
        assert row in (HOME / document).read_text(encoding="utf-8")


def test_the_table_of_big_falls_matches_the_page():
    page = json.JSONDecoder().raw_decode((HOME / "site" / "index.html").read_text(encoding="utf-8").split('"events": ', 1)[1])[0]
    old = json.loads((HOME / "before2015" / "results" / "again" / "events.json").read_text())
    text = (HOME / "README.md").read_text(encoding="utf-8")
    for f in old["falls"] + page["falls"]:
        numbers = " | ".join("" if f[k] is None else f"\u2212{-f[k]:.0%}" for k in ("average", "paanch", "nifty_fund"))
        assert any(numbers in line and (f["what"] or "No clear") in line for line in text.splitlines()), f


def test_every_picture_in_the_readme_exists():
    text = (HOME / "README.md").read_text(encoding="utf-8")
    pictures = [part.split(")")[0].split('"')[0] for part in text.replace('src="', "](").split("](") if part.startswith("docs/")]
    assert len(pictures) > 10 and all((HOME / p).exists() for p in pictures)
