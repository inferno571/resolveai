"""Rank a small, versioned corpus with BM25 and return attributable source notes."""
import json
import math
import re
from collections import Counter
from pathlib import Path

corpus = json.loads(Path(__file__).with_name("references.json").read_text(encoding="utf-8"))
SOURCES = {source["id"]: source for source in corpus["sources"]}
PASSAGES = {part["id"]: part for part in corpus["passages"]}
STOP = set("a an the of to my me for on in by from or at as can i it its is are do does why what how and with this that csv file python about should when has have which be".split())


def tokens(text):
    return [w.lower() for w in re.findall(r"[\w-]+", text) if w.lower() not in STOP]


INDEX = {key: Counter(tokens(p["section"] + " " + p["terms"] + " " + p["note"]))
         for key, p in PASSAGES.items()}
LENGTH = {key: sum(freq.values()) for key, freq in INDEX.items()}
AVG = sum(LENGTH.values()) / len(LENGTH)
DF = Counter(term for freq in INDEX.values() for term in freq)


def search(query, limit=3):
    words = set(tokens(query))
    scores = {}
    for key, freq in INDEX.items():
        score = 0.0
        for term in words.intersection(freq):
            idf = math.log1p((len(INDEX) - DF[term] + 0.5) / (DF[term] + 0.5))
            norm = 1.2 * (0.25 + 0.75 * LENGTH[key] / AVG)
            score += idf * freq[term] * 2.2 / (freq[term] + norm)
        if score >= 1.8:
            scores[key] = score
    return sorted(scores, key=scores.get, reverse=True)[:limit]


def citation(key):
    part = PASSAGES[key]
    source = SOURCES[part["source"]]
    url = source["url"]
    if part["anchor"]:
        url = url.split("#")[0] + part["anchor"]
    return {"id": key, "source": source["title"], "section": part["section"],
            "note": part["note"], "url": url}


def lookup(question, use_model=False):
    keys = search(question)
    mode = "Source search"
    if keys and use_model:
        from .model import select_notes
        selected = select_notes(question, [citation(k) for k in keys])
        if selected is None:
            mode = "Source search · model unavailable"
        else:
            keys = selected
            mode = "Model-selected source notes"
    return {"mode": mode, "citations": [citation(k) for k in keys]}
