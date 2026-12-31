"""Command line: knowno ask, knowno trade, knowno demo."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from .bot import Bot, TopicError


def read(path):
    """Questions and topics from a CSV with the columns topic and question."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        if not {"topic", "question"} <= set(rows.fieldnames or []):
            raise TopicError(f"{path} needs the columns topic and question")
        got = [((r["question"] or "").strip(), (r["topic"] or "").strip()) for r in rows]
    got = [(q, t) for q, t in got if q]
    return [q for q, _ in got], [t for _, t in got]


def bot(path, keep):
    texts, topics = read(path)
    if "" in topics:
        raise TopicError(f"{path} has a question without a topic: {texts[topics.index('')]!r}")
    return Bot(texts, topics, keep)


def trade(b, keeps=(0.99, 0.95, 0.9, 0.8)):
    return [(k, float(np.mean(b.outside < b.cut_for(k)))) for k in keeps]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="knowno", description="Teach a help bot to say I don't know.")
    sub = ap.add_subparsers(dest="do", required=True)
    a = sub.add_parser("ask", help="sort questions into your topics, or say I don't know")
    a.add_argument("topics", help="CSV with the columns topic and question: your example questions")
    a.add_argument("question", nargs="*", help="questions, or none to read them from standard input, one per line")
    a.add_argument("--keep", type=float, default=0.95, help="share of good questions that should get an answer (0.95)")
    a.add_argument("--json", action="store_true")
    t = sub.add_parser("trade", help="show what a stricter or looser bot would catch")
    t.add_argument("topics")
    d = sub.add_parser("demo", help="run the bank bot and write demo/index.html")
    d.add_argument("--out", default="demo/index.html")
    o = ap.parse_args(argv)
    if o.do == "demo":
        from .demo import run
        return run(Path(o.out))
    try:
        if o.do == "trade":
            b = bot(o.topics, 0.95)
            print(f"{len(b.sorter.names)} topics, {len(b.sorter.texts)} examples. Hidden topics play the outside questions.\n")
            print("Good questions kept   Hidden topics caught")
            for k, caught in trade(b):
                print(f"{k:>19.0%}   {caught:>20.0%}")
            return 0
        if not 0 < o.keep < 1:
            raise TopicError("--keep must be between 0 and 1")
        asked = o.question or [x.strip() for x in sys.stdin if x.strip()]
        replies = bot(o.topics, o.keep).ask(asked)
    except (OSError, UnicodeDecodeError, csv.Error, TopicError) as e:
        print(f"knowno: {e}", file=sys.stderr)
        return 2
    if o.json:
        print(json.dumps([vars(r) for r in replies], indent=1))
        return 0
    for r in replies:
        print(r.question)
        print(f"  {r.topic if r.known else 'I do not know'}  (score {r.score:.2f}{'' if r.known else ', best guess was ' + r.topic})")
        print(f"  most like: {r.nearest}" + (f"; never seen: {', '.join(r.new_words)}" if r.new_words else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
