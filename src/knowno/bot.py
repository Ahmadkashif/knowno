"""Decide whether a question belongs to one of a bot's topics, or to none of them.

The bot's owner has example questions for each topic, but no list of what people will ask outside them.
So some topics are hidden in turn. A bot that has never seen them gets their questions, and those play
the part of outside questions. From that it learns what "I don't know this" looks like.
"""
import re
from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix, hstack
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC

WORD = r"[\w']+"
SIGNS = ["how sure the sorter is", "lead over the second topic", "all topics together", "nearest example", "nearest examples in that topic", "middle of that topic", "share of known words"]


class TopicError(ValueError):
    pass


@dataclass
class Reply:
    question: str
    topic: str  # the best topic, also when the answer is "I don't know"
    known: bool
    score: float  # 0 to 1, the higher the more it looks like one of the topics
    nearest: str  # the most similar example
    new_words: list


class Sorter:
    """Picks the topic of a question, and measures seven signs of being at home in it."""

    def __init__(self, texts, topics):
        self.texts, self.topics = list(texts), np.array(topics)
        self.words = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=WORD, dtype=np.float32).fit(texts)
        self.parts = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, max_features=60000, dtype=np.float32).fit(texts)
        self.X = self.turn(texts)
        self.names = np.unique(self.topics)
        self.rows = [np.flatnonzero(self.topics == n) for n in self.names]
        middle = np.stack([np.asarray(self.X[r].mean(0)).ravel() for r in self.rows]).astype(np.float32)
        self.middle = middle / (np.linalg.norm(middle, axis=1, keepdims=True) + 1e-9)
        self.svm = LinearSVC(C=0.5, random_state=0).fit(self.X, self.topics)

    def turn(self, texts):
        return hstack([self.words.transform(texts), self.parts.transform(texts)]).tocsr() / np.sqrt(2)

    def margins(self, Q):
        f = self.svm.decision_function(Q)
        return np.stack([-f, f], 1) if f.ndim == 1 else f

    def signs(self, texts):
        """Topic number, signs, and the row of the nearest example, for each text."""
        out = [self._signs(texts[i:i + 500]) for i in range(0, len(texts), 500)]
        return tuple(np.concatenate(x) for x in zip(*out))

    def _signs(self, texts):
        Q = self.turn(texts)
        f = self.margins(Q)
        best, order = f.argmax(1), np.sort(f, 1)
        near = (Q @ self.X.T).toarray()
        home = np.array([np.sort(near[i, self.rows[b]])[-3:].mean() for i, b in enumerate(best)])
        signs = np.stack([order[:, -1], order[:, -1] - order[:, -2], np.log(np.exp(6 * f).sum(1)), near.max(1), home, (Q @ self.middle.T)[np.arange(len(best)), best], [self.familiar(t) for t in texts]], 1)
        return best, signs, near.argmax(1)

    def new_words(self, text):
        return [w for w in dict.fromkeys(re.findall(WORD, text.lower())) if w not in self.words.vocabulary_]

    def familiar(self, text):
        """Share of the words seen before, where rare words weigh more."""
        idf, place = self.words.idf_, self.words.vocabulary_
        w = [(idf[place[x]], 1) if x in place else (idf.max() + 1, 0) for x in re.findall(WORD, text.lower())]
        return sum(a * b for a, b in w) / sum(a for a, _ in w) if w else 0.0


def near_copies(texts, alike=0.7):
    """A group number for each text. Texts that share most of their words get the same one."""
    try:
        V = TfidfVectorizer(sublinear_tf=True, token_pattern=WORD).fit_transform(texts)
    except ValueError:  # no words at all
        return np.arange(len(texts))
    return connected_components(csr_matrix((V @ V.T).toarray() > alike))[1]


def spread(groups, rounds, rng):
    """Put each group into one round, and keep the rounds equally full. Near copies on both sides would make practice too easy."""
    size = np.bincount(groups)
    if size.max() > len(groups) / 2:  # one big group: the topic would vanish from a round
        groups, size = np.arange(len(groups)), np.ones(len(groups), int)
    full, out = rng.random(rounds), np.empty(len(groups), int)
    for g in sorted(rng.permutation(len(size)), key=lambda g: -size[g]):
        k = full.argmin()
        full[k] += size[g]
        out[groups == g] = k
    return out


class Bot:
    def __init__(self, texts, topics, keep=0.95, rounds=5, seed=0):
        texts, topics = [str(t) for t in texts], np.array([str(t) for t in topics])
        names, counts = np.unique(topics, return_counts=True)
        if len(names) < 4:
            raise TopicError(f"needs at least 4 topics to practise on, got {len(names)}")
        if counts.min() < 5:
            raise TopicError(f"needs at least 5 examples of every topic, {names[counts.argmin()]!r} has {counts.min()}")
        rounds = min(rounds, len(names) // 2)
        rng = np.random.default_rng(seed)
        hidden = rng.permutation(len(names)) % rounds  # the round in which a topic is hidden
        fold = np.empty(len(texts), int)
        for n in names:
            at = np.flatnonzero(topics == n)
            fold[at] = spread(near_copies([texts[i] for i in at]), rounds, rng)
        away = hidden[np.searchsorted(names, topics)]
        inside, outside = [], []
        for k in range(rounds):
            learn, home, out = (away != k) & (fold != k), (away != k) & (fold == k), away == k
            s = Sorter([texts[i] for i in np.flatnonzero(learn)], topics[learn])
            inside.append(s.signs([texts[i] for i in np.flatnonzero(home)])[1])
            outside.append(s.signs([texts[i] for i in np.flatnonzero(out)])[1])
        A = np.vstack(inside + outside)
        n = sum(map(len, inside))
        self.middle, self.scale = A.mean(0), A.std(0) + 1e-9
        self.judge = LogisticRegression(class_weight="balanced", max_iter=2000).fit((A - self.middle) / self.scale, np.arange(len(A)) < n)
        practice = self.judge.predict_proba((A - self.middle) / self.scale)[:, 1]
        self.inside, self.outside = practice[:n], practice[n:]
        self.sorter = Sorter(texts, topics)
        self.keep = keep

    @property
    def cut(self):
        return self.cut_for(self.keep)

    def cut_for(self, keep):
        """The score that lets this share of good questions through, judged on the practice rounds."""
        if not 0 < keep < 1:
            raise TopicError("the share to keep must be between 0 and 1")
        return float(np.quantile(self.inside, 1 - keep))

    def score(self, texts):
        best, signs, near = self.sorter.signs([str(t) for t in texts])
        return best, self.judge.predict_proba((signs - self.middle) / self.scale)[:, 1], near

    def ask(self, texts):
        if not len(texts):
            return []
        cut, s = self.cut, self.sorter
        return [Reply(t, str(s.names[b]), bool(p >= cut) and bool(re.search(WORD, t)), float(p), s.texts[n], s.new_words(t)) for t, b, p, n in zip(texts, *self.score(texts))]
