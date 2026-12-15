"""Text clean-up shared by every part of the project (SHARED CONTRACT).

Every reference and every model output goes through normalize() before scoring,
so all systems are compared on the same footing. Change it only after telling the group.

We keep the Ghanaian letters (ɛ ɔ ɖ ƒ ŋ ʋ ɣ) because they carry meaning.
fold_letters() maps them to plain Latin letters for the "loose" score only,
because many people type e for ɛ and o for ɔ (see the ethics section on spelling).
"""
import re
import unicodedata

# Letters used in Twi, Ewe and Ga that are not in plain English.
GHANAIAN_LETTERS = "ɛɔɖƒŋʋɣ"

# Map each special letter to the plain letter people often type instead.
FOLD = {"ɛ": "e", "ɔ": "o", "ɖ": "d", "ƒ": "f", "ŋ": "n", "ʋ": "v", "ɣ": "g"}

_KEEP = re.compile(rf"[^a-z0-9{GHANAIAN_LETTERS}' ]")
_SPACES = re.compile(r"\s+")


def normalize(text):
    """Lowercase, drop tone marks and punctuation, keep Ghanaian letters, collapse spaces."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", text).lower()
    # Remove tone marks (accents) but keep the base letter: "à" -> "a", "ɛ́" -> "ɛ".
    decomposed = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    text = unicodedata.normalize("NFC", text)
    text = text.replace("’", "'").replace("‘", "'")
    text = _KEEP.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def fold_letters(text):
    """Map ɛ->e, ɔ->o and the other special letters, for the loose score."""
    return "".join(FOLD.get(ch, ch) for ch in text)


def words(text):
    """Normalize, then split into words."""
    return normalize(text).split()
