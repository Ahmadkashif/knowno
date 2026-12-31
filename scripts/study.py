"""How many outside questions are caught? Usage: study.py practice|test

Big bot: all 150 topics. Small bots: ten draws of 15 topics each, where the other 135 are outside too.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from knowno.bot import Bot

ROOT = Path(__file__).parent.parent
KEEPS = [0.99, 0.95, 0.9, 0.8]


def measure(inside, outside, right, cut):
    """right: was the topic right, for each inside question"""
    return {"inside kept": np.mean(inside >= cut), "outside caught": np.mean(outside < cut), "right answers": np.mean(right & (inside >= cut))}


def ways(bot, qi, qo, yi):
    """Scores of every way for inside and outside questions, and which topics it gets right."""
    names, s = bot.sorter.names, bot.sorter
    (bi, si, ni), (bo, so, no) = s.signs(qi), s.signs(qo)
    ok, near_ok = names[bi] == yi, s.topics[ni] == yi
    return {"word similarity": (si[:, 3], so[:, 3], near_ok), "sorter alone": (si[:, 0], so[:, 0], ok), "sorter's lead": (si[:, 1], so[:, 1], ok), "knowno": (bot.score(qi)[1], bot.score(qo)[1], ok)}


def one(bot, qi, yi, groups):
    """Same share of inside questions kept for every way (cut set on them), and knowno's own cut from practice alone."""
    qo = [q for g in groups.values() for q in g]
    out = {}
    for w, (i, o, ok) in ways(bot, qi, qo, np.array(yi)).items():
        cut, at = np.quantile(i, 0.05), 0
        out[w] = {"auroc": roc_auc_score(np.r_[np.ones(len(i)), np.zeros(len(o))], np.r_[i, o]), "topic right": ok.mean(), **measure(i, o, ok, cut)}
        for g, qs in groups.items():
            out[w][f"caught: {g}"] = np.mean(o[at:at + len(qs)] < cut)
            at += len(qs)
        if w == "knowno":
            out["knowno, own cut"] = {}
            for k in KEEPS:
                c, at = bot.cut_for(k), 0
                m = measure(i, o, ok, c) | {"expected caught": np.mean(bot.outside < c)}
                for g, qs in groups.items():
                    m[f"caught: {g}"] = np.mean(o[at:at + len(qs)] < c)
                    at += len(qs)
                out["knowno, own cut"][str(k)] = m
    return out


def lead(bot, qi, yi, qo, other):
    """95% range of the extra share of outside questions knowno catches at the same share kept, from 2,000 redraws of the questions."""
    w, rng, got = ways(bot, qi, qo, np.array(yi)), np.random.default_rng(1), []
    for _ in range(2000):
        a, b = rng.integers(0, len(qi), len(qi)), rng.integers(0, len(qo), len(qo))
        got.append(np.subtract(*[np.mean(w[k][1][b] < np.quantile(w[k][0][a], 0.05)) for k in ("knowno", other)]))
    return [round(float(x), 4) for x in np.quantile(got, [0.025, 0.975])]


def mean(runs):
    return {k: mean([r[k] for r in runs]) if isinstance(v, dict) else round(float(np.mean([r[k] for r in runs])), 4) for k, v in runs[0].items()}


def main(part):
    d = json.loads((ROOT / "data/data_full.json").read_text())
    X, Y = map(list, zip(*d["train"]))
    Q, A = map(list, zip(*d["val" if part == "practice" else "test"]))
    O = [q for q, _ in (d["oos_train"] + d["oos_val"] if part == "practice" else d["oos_test"])]
    t = time.time()
    out = {"part": part, "inside": len(Q), "outside": len(O)}
    rng, names, runs = np.random.default_rng(15), np.unique(Y), []
    for _ in range(10):
        mine = set(rng.choice(names, 15, replace=False))
        tr = [i for i, y in enumerate(Y) if y in mine]
        qi = [i for i, y in enumerate(A) if y in mine]
        bot = Bot([X[i] for i in tr], [Y[i] for i in tr])
        runs.append(one(bot, [Q[i] for i in qi], [A[i] for i in qi], {"outside questions": O, "other topics": [q for q, y in zip(Q, A) if y not in mine]}))
    out["small bots"], out["small bots, each"] = mean(runs), [{w: round(float(r[w]["outside caught"]), 4) for w in r if "own cut" not in w} for r in runs]
    print("small", round(time.time() - t))
    bot = Bot(X, Y)
    out["big bot"] = mean([one(bot, Q, A, {"outside questions": O})])
    out["big bot, lead"] = {k: lead(bot, Q, A, O, k) for k in ("word similarity", "sorter alone")}
    print("all", round(time.time() - t))
    return out


if __name__ == "__main__":
    out = main(sys.argv[1])
    (ROOT / f"study/{sys.argv[1]}.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["big bot, lead"])
    for b in ("big bot", "small bots"):
        for w, v in out[b].items():
            for k, x in (v.items() if "own" in w else [("", v)]):
                print(b, w, k, x)
