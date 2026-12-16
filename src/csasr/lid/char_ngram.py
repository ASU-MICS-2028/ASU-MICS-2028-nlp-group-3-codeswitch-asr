"""Word-level language tagging with character n-grams (course topic: n-gram models).

How it works:
1. For each language, count character n-grams (n = 1..3) in that language's text.
   Each word is padded with "<" and ">" so the model also learns how words start and end.
2. To tag a word, add up log P(n-gram | language) for each language; add-k smoothing
   gives unseen n-grams a small probability instead of zero.
3. Short words are ambiguous ("me" is Twi and English), so we use the neighbours too:
   a Viterbi search picks the best tag sequence, with a penalty for every language switch.

    tagger = CharNgramTagger.train({"en": en_lines, "tw": tw_lines, "ee": ee_lines, "gaa": ga_lines})
    tagger.tag("me tirim yɛ me ya since yesterday".split())
"""
import json
import math
from collections import Counter

from ..text import words as norm_words


def languages_for(label):
    """Languages to choose between for a clip label such as "en-tw", "en-ga" or "ee".

    A single-language clip also allows English, for borrowed English words.
    """
    parts = ["gaa" if p == "ga" else p for p in label.split("-")]
    return sorted(set(parts) | {"en"})


def char_ngrams(word, n_max=3):
    padded = f"<{word}>"
    grams = []
    for n in range(1, n_max + 1):
        for i in range(len(padded) - n + 1):
            grams.append(padded[i:i + n])
    return grams


class CharNgramTagger:
    def __init__(self, counts, totals, vocab_size, n_max=3, k=0.5, switch_penalty=2.0):
        self.counts = counts            # language -> Counter of n-grams
        self.totals = totals            # language -> total n-gram count
        self.vocab_size = vocab_size    # number of distinct n-grams seen in any language
        self.n_max = n_max
        self.k = k                      # add-k smoothing
        self.switch_penalty = switch_penalty  # cost (in log units) of changing language between words
        self.languages = sorted(counts)

    @classmethod
    def train(cls, texts_by_language, n_max=3, **kwargs):
        """texts_by_language: {"en": [sentence, ...], "tw": [...], ...}"""
        counts, totals, vocab = {}, {}, set()
        for lang, lines in texts_by_language.items():
            c = Counter()
            for line in lines:
                for w in norm_words(line):
                    c.update(char_ngrams(w, n_max))
            counts[lang] = c
            totals[lang] = sum(c.values())
            vocab.update(c)
        return cls(counts, totals, len(vocab), n_max=n_max, **kwargs)

    def word_score(self, word, lang):
        """log P(word | language) from its character n-grams, with add-k smoothing."""
        c, total = self.counts[lang], self.totals[lang]
        denom = total + self.k * (self.vocab_size + 1)
        return sum(math.log((c[g] + self.k) / denom) for g in char_ngrams(word, self.n_max))

    def tag_word(self, word):
        """Best language for one word, ignoring context."""
        return max(self.languages, key=lambda lang: self.word_score(word, lang))

    def tag(self, tokens, languages=None):
        """Best language for each word, using a Viterbi search with a switch penalty.

        languages limits the choice, e.g. ["en", "tw"] when the clip is known to be English-Twi.
        """
        if not tokens:
            return []
        langs = self.languages
        if languages is not None:
            langs = [lang for lang in langs if lang in languages]
            if not langs:
                raise ValueError(f"tagger knows none of {languages}")
        best = {lang: self.word_score(tokens[0], lang) for lang in langs}
        back = []
        for word in tokens[1:]:
            new, pointers = {}, {}
            for lang in langs:
                prev, score = max(
                    ((p, best[p] - (0 if p == lang else self.switch_penalty)) for p in langs),
                    key=lambda x: x[1])
                new[lang] = score + self.word_score(word, lang)
                pointers[lang] = prev
            back.append(pointers)
            best = new
        last = max(best, key=best.get)
        path = [last]
        for pointers in reversed(back):
            path.append(pointers[path[-1]])
        return list(reversed(path))

    def save(self, path):
        data = {"counts": {k: dict(v) for k, v in self.counts.items()}, "totals": self.totals,
                "vocab_size": self.vocab_size, "n_max": self.n_max, "k": self.k,
                "switch_penalty": self.switch_penalty}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        counts = {k: Counter(v) for k, v in d["counts"].items()}
        return cls(counts, d["totals"], d["vocab_size"], d["n_max"], d["k"], d["switch_penalty"])
