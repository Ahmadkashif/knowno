import csv
import json
import re
from pathlib import Path

import numpy as np
import pytest

from knowno.bot import Bot, TopicError, near_copies, spread
from knowno.cli import main, read, trade
from knowno.demo import place

ROOT = Path(__file__).parent.parent
DATA = ROOT / "src/knowno/data"


@pytest.fixture(scope="module")
def bank():
    return Bot(*read(DATA / "bank.csv"))


@pytest.fixture(scope="module")
def asked(bank):
    qs, truth = read(DATA / "bank_questions.csv")
    best, p, _ = bank.score(qs)
    return np.array(truth), bank.sorter.names[best], p


# 1 and 2. A topic or "I don't know", from topics alone

def test_real_questions(bank, asked):
    truth, topic, p = asked
    inside, known = truth != "", p >= bank.cut
    assert np.mean(topic[inside] == truth[inside]) > 0.95
    assert np.mean(~known[~inside]) > 0.9
    assert np.mean(known[inside]) > 0.85


def test_bank_words_alone_do_not_fool_it(bank):
    for q in ("which bank has the most branches in canada", "how do i open a lemonade stand"):
        assert not bank.ask([q])[0].known


def test_the_answers_do_not_depend_on_the_order_of_questions(bank):
    qs = ["pay my electric bill", "who won the world cup", "freeze my account"]
    a = {r.question: r.score for r in bank.ask(qs)}
    b = {r.question: r.score for r in bank.ask(qs[::-1])}
    assert all(abs(a[q] - b[q]) < 1e-9 for q in qs)


# 3 and 4. The line and the trade

def test_keeping_more_catches_less(bank, asked):
    truth, _, p = asked
    cuts = [bank.cut_for(k) for k in (0.99, 0.95, 0.9, 0.8)]
    assert cuts == sorted(cuts)
    caught = [c for _, c in trade(bank)]
    assert caught == sorted(caught)
    kept = [np.mean(p[truth != ""] >= c) for c in cuts]
    assert kept == sorted(kept, reverse=True)
    for bad in (0, 1, -1, 2):
        with pytest.raises(TopicError):
            bank.cut_for(bad)


def test_near_copies_stay_on_one_side():
    g = near_copies(["please pay my gas bill", "please pay my gas bill now", "what is a routing number"])
    assert g[0] == g[1] != g[2]
    fold = spread(np.array([0, 0, 1, 1, 2, 3, 4, 5]), 4, np.random.default_rng(0))
    assert fold[0] == fold[1] and fold[2] == fold[3] and len(set(fold)) == 4


def test_a_topic_of_copies_does_not_vanish_from_a_round():
    fold = spread(np.zeros(10, int), 5, np.random.default_rng(0))
    assert sorted(np.bincount(fold)) == [2] * 5
    texts = [f"{w} please" for w in "red blue green pink".split() for _ in range(6)]
    assert Bot(texts, [t.split()[0] for t in texts]).ask(["blue please"])[0].topic == "blue"


# 5. Reasons

def test_each_reply_has_its_reason(bank):
    r = bank.ask(["what is the zorbo balance on my account"])[0]
    assert r.new_words == ["zorbo"] and 0 <= r.score <= 1 and r.nearest in bank.sorter.texts


# 6. Bad input

@pytest.mark.parametrize("q", ["", " ", "?!", "\x00", "a", "9" * 5000, "\u0645\u0631\u062d\u0628\u0627", "\U0001f600", "bill " * 3000])
def test_strange_questions_get_an_answer(bank, q):
    r = bank.ask([q])[0]
    assert 0 <= r.score <= 1
    if not re.search(r"\w", q):
        assert not r.known


def test_no_questions(bank):
    assert bank.ask([]) == []


def test_bad_lists(tmp_path, capsys):
    def write(rows, head=("topic", "question")):
        p = tmp_path / "t.csv"
        with open(p, "w", newline="") as f:
            csv.writer(f).writerows([head, *rows])
        return str(p)
    many = [(t, f"{t} question {i}") for t in "abcd" for i in range(5)]
    for rows, head, words in (([], None, "4 topics"), (many[:15], None, "4 topics"), (many[:-1], None, "5 examples"), (many, ("a", "b"), "columns")):
        assert main(["ask", write(rows, head or ("topic", "question")), "hello"]) == 2
        assert words in capsys.readouterr().err
    assert main(["ask", str(tmp_path / "none.csv"), "hello"]) == 2
    assert capsys.readouterr().err.startswith("knowno:")
    assert main(["ask", write(many + [("", "lost question")]), "hello"]) == 2
    assert "without a topic" in capsys.readouterr().err
    assert main(["ask", write(many), "hello", "--keep", "95"]) == 2


def test_command_line(capsys):
    assert main(["ask", str(DATA / "bank.csv"), "i forgot my pin", "how tall is mount everest", "--json"]) == 0
    a, b = json.loads(capsys.readouterr().out)
    assert a["known"] and a["topic"] == "pin_change" and not b["known"]


# 7. The measured result

def test_shipped_result_is_the_study_result():
    r = json.loads((ROOT / "study/test.json").read_text())
    assert r == json.loads((DATA / "results.json").read_text())
    for b in ("big bot", "small bots"):
        assert r[b]["knowno"]["outside caught"] > r[b]["sorter alone"]["outside caught"] > r[b]["word similarity"]["outside caught"]


def test_the_page_stands_alone_and_agrees_with_the_bot(tmp_path, capsys, bank, asked):
    out = tmp_path / "index.html"
    assert main(["demo", "--out", str(out)]) == 0
    page = out.read_text()
    assert not re.search(r"<link|src=|@import|url\(", page)
    truth, _, p = asked
    caught = int(np.sum(p[truth == ""] < bank.cut))
    assert f'<b id="k">{caught}</b>' in page and f"caught {caught}," in capsys.readouterr().out
    d = json.loads(re.search(r'id="d">(.*?)</script>', page)[1])
    cut = float(re.search(r'step="0.01" value="([\d.]+)"', page)[1])
    assert sum(s < cut for s in d["o"]) == caught and len(d["i"]) == 450
    assert list(place(np.array([1e-9, 1 - 1e-12]))) == [0, 100]
