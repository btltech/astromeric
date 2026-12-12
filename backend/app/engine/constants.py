"""
constants.py
Shared constants for numerology calculations.
Single source of truth for letter values, vowels, and reduction functions.
"""

import unicodedata
from typing import List, Set, Tuple

# Pythagorean numerology letter values (1-9 cycle)
LETTER_VALUES = {
    "a": 1,
    "b": 2,
    "c": 3,
    "d": 4,
    "e": 5,
    "f": 6,
    "g": 7,
    "h": 8,
    "i": 9,
    "j": 1,
    "k": 2,
    "l": 3,
    "m": 4,
    "n": 5,
    "o": 6,
    "p": 7,
    "q": 8,
    "r": 9,
    "s": 1,
    "t": 2,
    "u": 3,
    "v": 4,
    "w": 5,
    "x": 6,
    "y": 7,
    "z": 8,
}

# Chaldean numerology letter values (1-8 cycle; 9 is sacred and not assigned to letters)
# Grouped by value for auditability.
# 1: A I J Q Y
# 2: B K R
# 3: C G L S
# 4: D M T
# 5: E H N X
# 6: U V W
# 7: O Z
# 8: F P
CHALDEAN_LETTER_VALUES = {
    "a": 1,
    "i": 1,
    "j": 1,
    "q": 1,
    "y": 1,
    "b": 2,
    "k": 2,
    "r": 2,
    "c": 3,
    "g": 3,
    "l": 3,
    "s": 3,
    "d": 4,
    "m": 4,
    "t": 4,
    "e": 5,
    "h": 5,
    "n": 5,
    "x": 5,
    "u": 6,
    "v": 6,
    "w": 6,
    "o": 7,
    "z": 7,
    "f": 8,
    "p": 8,
}

# Standard vowels. Y is decided per position: see split_vowels_consonants.
VOWELS: Set[str] = {"a", "e", "i", "o", "u"}

# Master numbers that are not reduced
MASTER_NUMBERS = {11, 22, 33}


_SPECIAL_LETTERS = {
    "ß": "ss",
    "æ": "ae",
    "œ": "oe",
    "ø": "o",
    "đ": "d",
    "ð": "d",
    "ł": "l",
    "þ": "th",
    "ı": "i",
}


def plain_letters(text: str) -> str:
    """Lower-case the text with accents removed, so é counts as e and ọ as o.

    Letters with no plain form in the tables (é, ñ, ö, ọ, ẹ, ṣ...) used to count
    as zero, which changed the name numbers of anyone with an accented name.
    """
    lowered = unicodedata.normalize("NFKD", (text or "").lower())
    stripped = "".join(ch for ch in lowered if not unicodedata.combining(ch))
    return "".join(_SPECIAL_LETTERS.get(ch, ch) for ch in stripped)


def split_vowels_consonants(name: str) -> Tuple[List[str], List[str]]:
    """
    Split a name's letters into vowels (Soul Urge) and consonants (Personality).

    Y is a vowel where it is not next to a standard vowel ("Lynn") and a
    consonant where it is ("Maya", "Yolanda"). Each Y is judged on its own, so
    every letter lands in exactly one list.
    """
    lower = plain_letters(name)
    vowels: List[str] = []
    consonants: List[str] = []
    for i, ch in enumerate(lower):
        if not ch.isalpha():
            continue
        if ch == "y":
            left = lower[i - 1] if i > 0 else ""
            right = lower[i + 1] if i + 1 < len(lower) else ""
            is_vowel = left not in VOWELS and right not in VOWELS
        else:
            is_vowel = ch in VOWELS
        (vowels if is_vowel else consonants).append(ch)
    return vowels, consonants


def reduce_number(num: int, keep_master: bool = True) -> int:
    """
    Reduce a number to a single digit, optionally preserving master numbers.

    Args:
        num: The number to reduce
        keep_master: If True, preserves 11, 22, 33 as master numbers

    Returns:
        Reduced single digit or master number
    """
    master = MASTER_NUMBERS if keep_master else set()
    while num > 9 and num not in master:
        num = sum(int(d) for d in str(num))
    return num
