"""The dashboard has its own copy of the decision rule. It must never disagree with the engine."""
import json
import pathlib
import shutil
import subprocess

import pytest

from paanch import data, factors
from paanch.config import Config
from paanch.decision import decide
from paanch.report import weekly_scores

HOME = pathlib.Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def count_disagreements(market, scores, cfg, weeks):
    """Judge every stock in every week twice: with the page's code and data, and with the engine's."""
    rules = {"buy": cfg.buy_score, "sell": cfg.sell_score, "stop": cfg.health_stop}
    code = ("const {weekStocks}=require('./decide.js');const [D,rules]=JSON.parse(require('fs').readFileSync(0));"
            "console.log(JSON.stringify(D.weeks.map((_,w)=>[false,true].map(own=>"
            "Object.fromEntries(weekStocks(D,w,rules,own).map(s=>[s.name,s.d.action]))))))")
    page = json.loads(subprocess.run(["node", "-e", code], cwd=HOME / "site", capture_output=True, text=True, check=True,
                                     input=json.dumps([weekly_scores(market, scores, cfg, weeks), rules])).stdout)
    checked = wrong = 0
    for day, answers in zip(weeks, page):
        table = {f: scores[f].loc[day] for f in cfg.factors}
        health = scores["health"].at[day, "health"]
        for held, answer in zip((False, True), answers):
            for name, action in answer.items():
                checked += 1
                wrong += action != decide({f: t[name] for f, t in table.items()}, health, held, cfg).action
    return checked, wrong


def test_the_page_and_the_engine_agree(market, scores, cfg):
    checked, wrong = count_disagreements(market, scores, cfg, market.close.index[600::5])
    assert checked > 5000 and wrong == 0


@pytest.mark.skipif(not (HOME / "data" / "prices.parquet").exists(), reason="needs the real prices")
def test_the_page_and_the_engine_agree_on_every_real_week():
    cfg = Config()
    market = data.load(HOME / "data" / "prices.parquet", cfg)
    days = market.close.loc[cfg.dev_start:cfg.locked_end].index
    week = days.to_period("W")
    checked, wrong = count_disagreements(market, factors.compute_all(market, cfg), cfg, days[:-1][week[1:] != week[:-1]])
    assert checked > 200_000 and wrong == 0
