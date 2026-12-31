# knowno

A help bot that knows 15 topics will often answer a question about something else as if it were one of the 15. knowno sorts each question into one of your topics or says "I don't know", and it learns when to do that from your topics alone.

![The demo page](demo/screenshot.png)

## Quick start

```
uv run knowno demo          # a bank bot, offline, a few seconds
```

With your own topics, you need a CSV with the columns `topic` and `question`: at least 4 topics with at least 5 example questions each. The measured results had 100 examples for each topic.

```
uv run knowno ask topics.csv "can i get a mortgage" "when is my visa bill due"
uv run knowno trade topics.csv          # what a stricter or looser bot would catch
```

With the bank topics of the demo, the first command prints:

```
can i get a mortgage
  I do not know  (score 0.05, best guess was pay_bill)
  most like: i need to pay my mortgage
when is my visa bill due
  bill_due  (score 1.00)
  most like: when is my visa due
```

`--keep 0.95` sets the share of good questions that should get an answer. Each run learns the topics again. In a program, build `knowno.bot.Bot(questions, topics)` once and call `.ask([...])`.

## How it works

1. A plain topic sorter (a linear classifier on words and parts of words) picks the best topic.
2. You have no list of what people will ask outside your topics. So knowno hides some of your topics, trains a sorter that never saw them, and gives it their questions. In five rounds every topic is hidden once.
3. From those rounds it learns to weigh seven signs, such as how sure the sorter is, its lead over the second topic, the nearest example and the share of known words. That gives one score.
4. The line is put where the share of good questions you asked for gets through. Examples that are near copies of each other stay on one side, because they would make the practice too easy.

No language model is used, and nothing is sent anywhere.

## Measured results

On the test questions of CLINC150, kept aside until the code was frozen. The **big bot** has all 150 topics, 4,500 questions about them and 1,000 about other things. The **small bots** are ten draws of 15 topics, where questions about the other 135 topics also count as outside.

Outside questions caught, when each way gives an answer to 95% of good questions:

| Way | Big bot | Small bots |
|---|---|---|
| **knowno** | **79.3%** | **86.4%** |
| The topic sorter's own score | 77.3% | 83.7% |
| Similarity to the nearest example | 50.8% | 51.1% |

- **The lead over the sorter's own score is small.** For the big bot it is 2.0 points, with a 95% range from -0.6 to 4.8, so it may be chance. Of the ten small bots, nine did better with knowno and one did worse.
- Against word similarity the big bot's lead is 28.5 points (range 24.7 to 32.8).
- The topic was right for 92.2% of the big bot's good questions, against 80.8% for word similarity.

In the table the line was set on the test questions themselves, the same way for all three. In real use nobody can do that, so this is what knowno's own line did:

| Asked to keep | Big bot kept | caught | Small bots kept | caught |
|---|---|---|---|---|
| 99% | 98.7% | 52.2% | 98.3% | 67.1% |
| 95% | 93.5% | 83.2% | 92.5% | 91.6% |
| 90% | 87.3% | 92.6% | 86.9% | 95.8% |
| 80% | 76.1% | 95.9% | 78.3% | 97.8% |

So it is a little stricter than asked. The bank bot of the demo is further off: it kept 89% instead of 95%, and caught 968 of 1,000 outside questions.

How the test was kept fair: design choices used only the training and validation parts. Before the project started, a simple word similarity check had been run on the test part, so its rough difficulty was known. The test part was scored once after freezing. It was run a second time to add a list per small bot that was missing from the report, and every score was the same. The demo was made after that and uses test questions.

To repeat it (about two minutes for each part):

```
bash scripts/fetch.sh
uv run python scripts/study.py practice
uv run python scripts/study.py test
```

## Limits

- It looks at words, not meaning. "When do the kids get out of school today" was taken for a question about when a bill is due.
- The questions were written by crowd workers. Real customers write longer and messier ones.
- `trade` shows how many hidden topics are caught. For the big bot that was far lower than for real outside questions (58% against 83%), for small bots slightly higher (94% against 92%). Take it as a rough guide.
- It does not check whether an answer inside a topic is right.
- If you already have a few hundred real outside questions, training on those may work better. That was not tried.

## Data and licence

CLINC150 by Stefan Larson and others, CC BY 3.0. See [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.
