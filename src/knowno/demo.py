"""The bank bot: 15 topics, real questions inside and outside them, and a page with a slider."""
import json
from html import escape
from pathlib import Path

import numpy as np

from .cli import bot, read

DATA = Path(__file__).parent / "data"
CSS = """
:root{--ink:#2a1f3d;--bg:#fff5e9;--in:#2f5bd8;--out:#dd5a1e;--soft:#75687f;--line:#ecd9c3}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 'Trebuchet MS','Lucida Grande',Verdana,sans-serif}
main{max-width:860px;margin:0 auto;padding:40px 22px 60px}h1{font-size:42px;line-height:1.12;margin:0 0 12px;letter-spacing:-.5px}h2{font-size:24px;margin:44px 0 6px}p{margin:6px 0 14px;max-width:66ch}small,.soft{color:var(--soft);font-size:14px}
.panel{background:#fff;border-radius:20px;padding:20px 24px;box-shadow:0 2px 0 var(--line)}svg{display:block;width:100%;height:auto;overflow:visible}svg text{font:14px 'Trebuchet MS',Verdana,sans-serif;fill:var(--soft)}
input[type=range]{width:100%;margin:4px 0 0;accent-color:var(--ink);height:32px}.ends{display:flex;justify-content:space-between;color:var(--soft);font-size:14px}
.nums{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:16px}.nums b{display:block;font-size:30px;line-height:1.1}.nums div{border-top:4px solid;padding-top:8px;font-size:14px;line-height:1.35}.i{border-color:var(--in)!important}.o{border-color:var(--out)!important}
.chat{display:flex;flex-direction:column;gap:10px;margin-top:14px}.turn{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:center}.q{background:#fff;border-radius:18px 18px 18px 4px;padding:10px 16px;border-left:6px solid}.a{justify-self:end;border-radius:18px 18px 4px 18px;padding:10px 16px;background:#e3eafc}.a.no{background:var(--ink);color:#fff}.a.bad{background:#fbd9c8}
.bar{display:grid;grid-template-columns:210px 1fr 50px;gap:12px;align-items:center;margin:8px 0}.bar div{height:20px;border-radius:10px;background:#d9c6ae}.bar.me div{background:var(--out)}.bar.me{font-weight:bold}
@media(max-width:640px){main{padding:26px 14px 40px}h1{font-size:31px}.nums{grid-template-columns:1fr 1fr}.turn{gap:8px;font-size:15px}.q,.a{padding:8px 12px}.bar{grid-template-columns:112px 1fr 44px;font-size:14px}.panel{padding:16px 14px}svg text{font-size:24px}}
"""
JS = """
const D=JSON.parse(document.getElementById('d').textContent),$=i=>document.getElementById(i);
function draw(){const c=+$('s').value,x=20+c*8;$('cut').setAttribute('x1',x);$('cut').setAttribute('x2',x);
let r=0,w=0,h=0,k=0;for(const [s,ok] of D.i)s<c?h++:ok?r++:w++;for(const s of D.o)s<c?k++:0;
$('r').textContent=r;$('h').textContent=h;$('k').textContent=k;$('w').textContent=D.o.length-k+w;
document.querySelectorAll('.a').forEach(e=>{const no=+e.dataset.s<c;e.textContent=no?"I don’t know, let me pass you on.":e.dataset.t;e.className='a'+(no?' no':e.dataset.ok=='1'?'':' bad')})}
$('s').oninput=draw;draw();
"""


def place(p):
    """Spread the scores over 0 to 100, so that the crowded ends can be seen."""
    return np.round(np.clip((np.log(p / (1 - p)) + 8) / 16, 0, 1) * 100, 2)


def hills(inside, outside):
    out, edges = "", np.linspace(0, 100, 41)
    for x, sign, colour in ((inside, -1, "--in"), (outside, 1, "--out")):
        h = np.histogram(x, edges)[0] / len(x)
        for e, v in zip(edges, h * 600):
            v = min(v, 105)
            out += f'<rect x="{20 + e * 8 + 1:.0f}" y="{120 - v if sign < 0 else 124:.1f}" width="18" height="{v:.1f}" rx="3" fill="var({colour})"/>'
    return out


def page(b, qs, truth, best, p, results):
    x, cut = place(p), float(place(np.array([b.cut]))[0])
    names, inside = b.sorter.names, truth != ""
    ok = names[best] == truth
    data = {"i": [[float(s), int(k)] for s, k in zip(x[inside], ok[inside])], "o": [float(s) for s in x[~inside]]}
    # examples at even steps of the score, so that they are not hand-picked
    pick = [np.flatnonzero(m)[np.argsort(p[m])][(np.array(at) * (m.sum() - 1)).astype(int)] for m, at in ((~inside, [.1, .5, .8, .93, .99]), (inside, [.01, .04, .3, .7]))]
    say = lambda i: names[best[i]].replace("_", " ")
    chat = "".join(f'<div class="turn"><div class="q {"i" if inside[i] else "o"}">{escape(qs[i])}</div><div class="a" data-s="{x[i]}" data-ok="{int(ok[i])}" data-t="Topic: {escape(say(i))}">{"I don’t know, let me pass you on." if x[i] < cut else "Topic: " + escape(say(i))}</div></div>' for i in np.concatenate(pick))
    n = lambda m: int(m.sum())
    nums = {"r": n(inside & ok & (x >= cut)), "w": n(~ok & (x >= cut)), "k": n(~inside & (x < cut)), "h": n(inside & (x < cut))}
    big, small, own = results["big bot"], results["small bots"], results["big bot"]["knowno, own cut"]["0.95"]
    bars = lambda s: "".join(f'<div class="bar{" me" if w == "knowno" else ""}"><span>{t}</span><div style="width:{s[w]["outside caught"]:.1%}"></div><span>{s[w]["outside caught"]:.0%}</span></div>' for w, t in (("knowno", "knowno"), ("sorter alone", "Topic sorter’s own score"), ("word similarity", "Word similarity")))
    lo, hi = results["big bot, lead"]["sorter alone"]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>knowno</title><style>{CSS}</style><main>
<h1>When should a help bot say <span style="white-space:nowrap">“I don’t know”?</span></h1>
<p>This bot for a bank knows 15 topics, such as changing a PIN or paying a bill. It got {n(inside)} questions about them, and {n(~inside):,} about anything else. Move the slider to make it more careful.</p>
<div class="panel"><svg viewBox="0 0 840 250" role="img" aria-label="Scores of questions inside and outside the topics">{hills(x[inside], x[~inside])}<line x1="20" x2="820" y1="122" y2="122" stroke="#d9c6ae" stroke-width="2"/><line id="cut" x1="{20 + cut * 8:.0f}" x2="{20 + cut * 8:.0f}" y1="0" y2="244" stroke="#2a1f3d" stroke-width="4"/><text x="20" y="24">Blue: about its topics</text><text x="820" y="236" text-anchor="end">Orange: anything else</text></svg>
<input id="s" type="range" min="0" max="100" step="0.01" value="{cut:.2f}" aria-label="How careful the bot is"><div class="ends"><span>answers everything</span><span>answers almost nothing</span></div>
<div class="nums"><div class="i"><b id="r">{nums["r"]}</b>right topic</div><div class="i"><b id="h">{nums["h"]}</b>needless “I don’t know”</div><div class="o"><b id="k">{nums["k"]}</b>outside questions caught</div><div class="o"><b id="w">{nums["w"]}</b>wrong answers</div></div></div>
<p class="soft">The slider starts where knowno put it by itself, without ever seeing an outside question. It aimed to keep 95% of good questions, and kept {np.mean(x[inside] >= cut):.0%}: a bit too careful.</p>
<h2>What it says</h2><p>Orange edge: outside its topics. The examples sit at fixed steps of the score, not picked by hand. The last orange ones are among its worst.</p><div class="chat">{chat}</div>
<h2>How it learns without outside questions</h2><p>It hides some of its own topics, and lets a bot that never saw them read their questions. Those play the part of outside questions. From five such rounds it learns what a strange question looks like, and where to draw the line.</p>
<h2>How well does it work?</h2><p>Outside questions caught, when every way keeps 95% of good questions. Test questions that were kept aside.</p>
<p><b>A big bot, 150 topics</b></p>{bars(big)}<p><b>Small bots, 15 topics, average of ten</b></p>{bars(small)}
<p class="soft">For the big bot the lead over the topic sorter’s own score is small and may be chance (95% range {lo * 100:+.1f} to {hi * 100:+.1f} points). The line knowno draws by itself is a bit too strict: the big bot kept {own["inside kept"]:.1%} of good questions, not 95%.</p>
<p><small>No language model is used. Questions: CLINC150 by Larson and others, 2019, CC BY 3.0, written by crowd workers, not by bank customers.</small></p>
</main><script type="application/json" id="d">{json.dumps(data, separators=(",", ":"))}</script><script>{JS}</script></html>
"""


def run(out):
    results = json.loads((DATA / "results.json").read_text())
    b = bot(DATA / "bank.csv", 0.95)
    qs, truth = read(DATA / "bank_questions.csv")
    truth = np.array(truth)
    best, p, _ = b.score(qs)
    inside, known, ok = truth != "", p >= b.cut, b.sorter.names[best] == truth
    print(f"A bank bot with {len(b.sorter.names)} topics and {len(b.sorter.texts):,} examples. It never saw an outside question.\n")
    for r in b.ask(["what is my checking balance", "i forgot my pin", "how tall is the eiffel tower", "should i buy bitcoin"]):
        print(f"  {r.question:32} {r.topic if r.known else 'I do not know'}")
    print(f"\nQuestions about its topics   {inside.sum():5,}   right topic {np.sum(inside & known & ok)}, wrong topic {np.sum(inside & known & ~ok)}, needless 'I do not know' {np.sum(inside & ~known)}")
    print(f"  kept {np.mean(known[inside]):.0%} of them, aimed for {b.keep:.0%}")
    print(f"Questions about other things {np.sum(~inside):5,}   caught {np.sum(~inside & ~known)}, answered by mistake {np.sum(~inside & known)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(b, qs, truth, best, p, results), encoding="utf-8")
    print(f"\nPage written to {out}")
    return 0
