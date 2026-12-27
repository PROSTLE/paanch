import json
import pathlib
import shutil
import subprocess

import numpy as np
import pytest

from paanch.config import Config
from paanch.decision import decide

SITE = pathlib.Path(__file__).parents[1] / "site"


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_the_page_and_the_engine_agree():
    cfg, rng = Config(), np.random.default_rng(1)
    rows = [[None if rng.random() < .02 else int(x) for x in rng.integers(0, 101, 4)] for _ in range(4000)]
    health = [int(x) for x in rng.integers(0, 101, 4000)]
    code = ("const {decide}=require('./decide.js');const [r,h,k]=JSON.parse(require('fs').readFileSync(0));"
            "console.log(JSON.stringify(r.map((x,i)=>decide(x,h[i],k).action)))")
    rules = {"buy": cfg.buy_score, "agree": cfg.min_agree, "stop": cfg.health_stop}
    page = json.loads(subprocess.run(["node", "-e", code], cwd=SITE, input=json.dumps([rows, health, rules]),
                                     capture_output=True, text=True, check=True).stdout)
    engine = [decide({f: float("nan") if v is None else v for f, v in zip(cfg.factors, r)}, h, False, cfg).action
              for r, h in zip(rows, health)]
    assert page == engine
