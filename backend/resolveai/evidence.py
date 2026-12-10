"""In-memory BM25 over the frozen, attributed manual passages."""
import json
import math
import re
from collections import Counter
from pathlib import Path

SNAPSHOT = json.loads((Path(__file__).parent / "corpus" / "snapshot.json").read_text(encoding="utf8"))
DOCUMENTS = {d["id"]: d for d in SNAPSHOT["documents"]}
PASSAGES = {p["id"]: p for p in SNAPSHOT["passages"]}
LAB_NOTES = json.loads((Path(__file__).parent / "corpus" / "lab_notes.json").read_text(encoding="utf8"))
for note in LAB_NOTES:
    document = note["id"]
    DOCUMENTS[document] = {"id": document, "workspace": note["workspace"], "title": note["title"],
                           "publisher": note["publisher"], "version": "source note", "summary": note["section"],
                           "url": note["url"].split("#")[0]}
    passage_id = document + "-note"
    PASSAGES[passage_id] = {"id": passage_id, "document": document, "guides": [], "section": note["section"],
                            "text": note["text"], "url": note["url"]}
STOP = set("a an the to of is in at are from by into with this my how why and or for on do does as be it i when will would should can could what was which".split())


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.casefold()) if w not in STOP]


TERMS = {k: Counter(words(p["section"] + " " + p["section"] + " " + p["text"])) for k, p in PASSAGES.items()}
LENGTH = {k: f.total() for k, f in TERMS.items()}
MEAN = sum(LENGTH.values()) / len(LENGTH)
DF = Counter(w for f in TERMS.values() for w in f)


def retrieve(query, guide=None, document=None, limit=3, sections=None, lab=None):
    terms = set(words(query))
    scores = []
    for key, p in PASSAGES.items():
        if lab and DOCUMENTS[p["document"]].get("workspace", "Programming lab") != lab:
            continue
        if guide and guide not in p["guides"] or document and p["document"] != document:
            continue
        if sections and p["section"] not in sections:
            continue
        f = TERMS[key]
        common = terms.intersection(f)
        normalizer = 1.2 * (0.25 + 0.75 * LENGTH[key] / MEAN)
        value = sum(math.log1p((len(PASSAGES) - DF[t] + 0.5) / (DF[t] + 0.5))
                    * f[t] * 2.2 / (f[t] + normalizer) for t in sorted(common))
        if value >= 2:
            scores.append((value, key))
    scores.sort(key=lambda item: (-item[0], item[1]))
    results = []
    for _, key in scores[:limit]:
        p = PASSAGES[key]
        d = DOCUMENTS[p["document"]]
        results.append({**p, "publisher": d["publisher"], "version": d["version"], "title": d["title"]})
    return results


def catalog():
    counts = Counter(p["document"] for p in PASSAGES.values())
    return [{"title": d["title"], "publisher": d["publisher"], "version": d["version"],
             "url": d["url"], "passages": counts[d["id"]], "workspace": d.get("workspace", "Programming lab"),
             "summary": d.get("summary", "")} for d in DOCUMENTS.values()]


def step_evidence(guide, step, error):
    query = " ".join((step["code"], step["reference"], step["evidence"], error[-500:]))
    return retrieve(query, guide, step["document"], limit=1, sections=step["sections"])
