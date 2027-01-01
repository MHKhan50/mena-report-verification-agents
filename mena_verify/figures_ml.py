"""Counts of people killed, injured and displaced in reports written in Arabic, Persian, Urdu, Turkish, Russian,
Ukrainian and French (English is read by the main rules).

Arabic-Indic and Persian digits are turned into 0-9, words for thousand and million are applied, and each number
is paired with the nearest casualty or displacement word in the same sentence (within 40 characters, either side,
since word order differs between languages). The sentence is kept in its original words next to the figure, so a
reader of the language can check it. Keyword lists are short and open to correction by native speakers.
"""

from __future__ import annotations

import re
from typing import Dict, List

DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬٫", "01234567890123456789,.")
WHAT = {
    "killed": r"قتيل|قتلى|مقتل|شهيد|شهداء|لقوا حتفهم|کشته|جاں بحق|جانبحق|ہلاک|öldü|hayatını kaybet|ölü|погиб|убит|"
              r"загинул|загибл|вбит|tué|mort|décè",
    "injured": r"جريح|جرحى|إصابة|اصابة|مصاب|زخمی|مجروح|yaralı|ранен|поранен|blessé",
    "displaced": r"نازح|نازحين|مشرد|آواره|بی‌خانمان|بے گھر|نقل مکانی|yerinden edil|переселен|беженц|біженц|"
                 r"déplacé|réfugié",
}
MULT = {r"ألف|آلاف|هزار|ہزار|bin|тысяч|тисяч|mille": 1_000, r"مليون|ملايين|میلیون|ملین|milyon|миллион|мільйон|million": 1_000_000}
NUM = re.compile(r"(?<![\d.,])(\d{1,3}(?:[ ,.]\d{3})+|\d+(?:\.\d+)?)(?![\d])")


def normal(text: str) -> str:
    return text.translate(DIGITS)


def _value(s: str, after: str) -> float:
    v = float(re.sub(r"[ ,]", "", s) if re.search(r"[ ,]\d{3}\b", s) else s.replace(",", "."))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        v = float(s.replace(".", ""))
    for rx, m in MULT.items():
        if re.match(rf"\s*(?:{rx})", after, re.I):
            return v * m
    return v


def figures(sentence: str) -> List[Dict]:
    s = normal(sentence)
    nums = [(m.start(), m.end(), m.group(1)) for m in NUM.finditer(s)
            if not re.fullmatch(r"(19|20)\d{2}", m.group(1))]          # years are not counts
    out = []
    for what, rx in WHAT.items():
        for k in re.finditer(rx, s, re.I):
            def gap(n, k=k):
                between = s[n[1]:k.start()] if n[1] <= k.start() else s[k.end():n[0]]
                return len(between) + (30 if re.search(r"(^|\s)(و|and|et|ve|и|і)(\s|$)|[,،;]", between) else 0)
            best = min(nums, key=gap, default=None)
            if best and gap(best) <= 40:
                out.append({"what": what, "value": _value(best[2], s[best[1]:best[1] + 12]), "sentence": sentence.strip()})
                break
    return out
