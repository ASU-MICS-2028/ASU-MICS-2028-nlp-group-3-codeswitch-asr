"""Word n-gram language model and n-best rescoring (course topic: n-gram models).

A plain-Python trigram model with interpolated add-k smoothing, so it works even if
KenLM will not install (it failed on Colab in Prosit 3). If KenLM is available,
scripts/build_lm.py can build an ARPA model instead; both expose logprob(sentence).

Rescoring: Whisper returns its top N guesses with a score each. We pick
    best = argmax  acoustic_score + alpha * lm_logprob + beta * number_of_words
alpha (how much the language model counts) and beta (a bonus that stops the LM
favouring short outputs) are tuned on the dev set.
"""
import json
import math
from collections import Counter

from ..text import words as norm_words

BOS, EOS = "<s>", "</s>"


class TrigramLM:
    def __init__(self, uni, bi, tri, k=0.1, weights=(0.1, 0.3, 0.6)):
        self.uni, self.bi, self.tri = uni, bi, tri
        self.k = k
        self.weights = weights  # interpolation weights for unigram, bigram, trigram
        self.total = sum(uni.values())
        self.vocab = len(uni) + 1

    @classmethod
    def train(cls, lines, **kwargs):
        uni, bi, tri = Counter(), Counter(), Counter()
        for line in lines:
            toks = [BOS, BOS] + norm_words(line) + [EOS]
            for i in range(2, len(toks)):
                uni[toks[i]] += 1
                bi[(toks[i - 1], toks[i])] += 1
                tri[(toks[i - 2], toks[i - 1], toks[i])] += 1
        # context counts for the denominators
        return cls(uni, bi, tri, **kwargs)

    def _p(self, w2, w1, w):
        k, V = self.k, self.vocab
        p1 = (self.uni[w] + k) / (self.total + k * V)
        c1 = self._ctx1(w1)
        p2 = (self.bi[(w1, w)] + k) / (c1 + k * V)
        c2 = self._ctx2(w2, w1)
        p3 = (self.tri[(w2, w1, w)] + k) / (c2 + k * V)
        a, b, c = self.weights
        return a * p1 + b * p2 + c * p3

    def _ctx1(self, w1):
        if not hasattr(self, "_c1"):
            self._c1 = Counter()
            for (a, _), n in self.bi.items():
                self._c1[a] += n
        return self._c1[w1]

    def _ctx2(self, w2, w1):
        if not hasattr(self, "_c2"):
            self._c2 = Counter()
            for (a, b, _), n in self.tri.items():
                self._c2[(a, b)] += n
        return self._c2[(w2, w1)]

    def logprob(self, sentence):
        """Natural-log probability of a whole sentence."""
        toks = [BOS, BOS] + norm_words(sentence) + [EOS]
        return sum(math.log(self._p(toks[i - 2], toks[i - 1], toks[i])) for i in range(2, len(toks)))

    def save(self, path):
        data = {"uni": dict(self.uni), "bi": [[a, b, n] for (a, b), n in self.bi.items()],
                "tri": [[a, b, c, n] for (a, b, c), n in self.tri.items()],
                "k": self.k, "weights": list(self.weights)}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        bi = Counter({(a, b): n for a, b, n in d["bi"]})
        tri = Counter({(a, b, c): n for a, b, c, n in d["tri"]})
        return cls(Counter(d["uni"]), bi, tri, d["k"], tuple(d["weights"]))


def rescore(nbest, lm, alpha=0.5, beta=0.0):
    """nbest: list of (text, acoustic_score). Returns the text with the best combined score."""
    def combined(item):
        text, acoustic = item
        return acoustic + alpha * lm.logprob(text) + beta * len(norm_words(text))
    return max(nbest, key=combined)[0]
