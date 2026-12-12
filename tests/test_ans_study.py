import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ans_study"))
import ans_study as an  # noqa: E402


def _fake(n, seed):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        s1 = f"الحكومة تعلن خطة جديدة رقم {i} للاقتصاد"
        st = int(rng.choice([0, 1, 2], p=[0.3, 0.5, 0.2]))
        s2 = {0: f"الحكومة لا تعلن خطة رقم {i}", 1: f"اعلان خطة رقم {i} من الحكومة", 2: f"فريق كرة القدم يفوز {i}"}[st]
        rows.append({"s1": s1, "s2": s2, "stance": st})
    return pd.DataFrame(rows)


def test_norm():
    assert an.norm("إِسلام") == "اسلام"


def test_run(tmp_path):
    res = an.run({"train": _fake(300, 0), "test": _fake(120, 1)}, str(tmp_path))
    R = res["results"]
    assert R["claim"]["macro_f1"] > 0.9            # the fake cue ("لا") makes claim-only easy
    assert "لا" in [c["word"] for c in res["cues"]]
    assert R["majority"]["macro_f1"] < 0.4
    an.figure(res, str(tmp_path / "f.png"))
