"""Retrieve a lab guide from its signatures and source notes; render only curated steps."""
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path, PurePosixPath, PureWindowsPath

from . import model
from .evidence import retrieve, step_evidence

corpus = json.loads(Path(__file__).with_name("guides.json").read_text(encoding="utf-8"))
REFERENCES = corpus["references"]
GUIDES = {g["id"]: g for g in corpus["guides"]}
CASES = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
STOP = set("a an the is are in it i my to from can cannot with this when but not of on after already git python pip error and for file".split())


def tokens(text):
    return set(re.findall(r"[\w.]+", text.casefold())) - STOP


def document(g):
    return " ".join([g["title"], *g["patterns"], *g["aliases"], g["diagnosis"],
                     *(step["evidence"] for step in g["steps"])])


INDEX = {k: Counter(w for w in re.findall(r"[\w.]+", document(g).casefold()) if w not in STOP)
         for k, g in GUIDES.items()}
DF = Counter(w for freq in INDEX.values() for w in freq)
MEAN_LENGTH = sum(f.total() for f in INDEX.values()) / len(INDEX)


def score(key, terms):
    freq = INDEX[key]
    norm = 1.2 * (0.25 + 0.75 * freq.total() / MEAN_LENGTH)
    return sum(math.log1p((len(INDEX) - DF[w] + 0.5) / (DF[w] + 0.5))
               * freq[w] * 2.2 / (freq[w] + norm) for w in terms.intersection(freq))


def related_case(guide_id, terms):
    candidates = []
    for case in CASES:
        if case["guide"] == guide_id:
            context = tokens(case["context"])
            shared = terms & context
            if shared:
                candidates.append((len(shared) / math.sqrt(len(context)), case))
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    if not candidates or (len(candidates) > 1 and candidates[0][0] == candidates[1][0]):
        return None
    return candidates[0][1]


def investigate(problem, use_model, lab, route=None):
    reason = ""
    passages = retrieve(problem, limit=4, lab=lab)
    if use_model:
        try:
            guide = model.troubleshoot(problem, passages, lab, route=route)
            mode = "AI-generated diagnosis"
        except model.DiagnosisUnavailable as exc:
            reason = str(exc)
            if not lab:
                return {"guide": None, "title": "AI diagnosis unavailable", "message": reason}
    if not use_model or reason:
        if not lab:
            return {"guide": None, "title": "Outside the local guides",
                    "message": "Enable AI diagnosis for this issue, or choose a college lab for offline checks."}
        lab_checks = {
            "Programming lab": ("Build the instructor's starter project using the same IDE configuration.",
                                "Record whether the first failure occurs during compilation, linking or execution."),
            "Database lab": ("Open the exercise connection and run the instructor's read-only sample query.",
                             "Record whether the connection fails or the database rejects the query after connecting."),
            "Networks lab": ("Compare the assigned IP address, subnet and gateway with the lab worksheet.",
                             "Record any missing address or setting that differs from the worksheet."),
            "Digital electronics lab": ("Apply one known input from the exercise truth table and observe the output.",
                                        "Record the input, expected output and observed output for the instructor."),
        }
        steps = [
            lab_checks.get(lab, ("Repeat the smallest failing part of the exercise.",
                                 "Write down the expected result and what you actually see.")),
            ("Repeat the failing step on your PC with the smallest input that triggers it.",
             "Record the first error and whether it also occurs with the sample input."),
        ]
        guide = {"id": "lab", "title": "Narrow down the lab failure", "tool": lab,
                 "diagnosis": (reason + " " if reason else "") + "Use these local checks to isolate the problem.",
                 "steps": [{"instruction": i, "expected": e, "evidence": "General lab troubleshooting check.",
                            "code": "", "reference": "", "url": "", "passages": []} for i, e in steps]}
        mode = "Offline lab checklist"
    fingerprint = hashlib.sha256((lab + "\n" + problem).encode()).hexdigest()
    return {"guide": guide, "mode": mode, "case_key": fingerprint, "related_case": None, "matched_line": "",
            "lab_passages": passages if lab else None}


def diagnose(problem, use_model=False, lab="", route=None):
    # In chained tracebacks, diagnose the final exception rather than an earlier cause.
    sections = re.split(r"(?:During handling of the above exception, another exception occurred|"
                        r"The above exception was the direct cause of the following exception):", problem)
    current = sections[-1].strip()
    text = " ".join(current.casefold().split())
    terms = tokens(text)
    exact = [k for k, g in GUIDES.items() if any(p in text for p in g["patterns"])]
    related = [k for k, g in GUIDES.items() if any(
        len(tokens(alias)) >= 2 and tokens(alias) <= terms for alias in g["aliases"])]
    mode = "Error signature" if exact else "Related wording"
    ranked = sorted(exact or related, key=lambda k: score(k, terms), reverse=True)
    if lab or not ranked or (use_model and len(exact) > 1):
        return investigate(problem, use_model, lab, route)
    if len(exact) > 1:
        return {"guide": None, "message": "This log contains multiple supported errors. Paste one failing command and its output at a time."}
    context = {k: retrieve(current + " " + GUIDES[k]["title"], guide=k, limit=2) for k in ranked}
    if use_model:
        choices = [{"id": k, "title": GUIDES[k]["title"], "passages": context[k]} for k in ranked]
        selected = model.select_notes(current, choices, route=route)
        if selected is None:
            mode += " · local fallback"
            if len(ranked) > 1:
                return {"guide": None, "message": "Multiple guides fit. Paste the exact error message."}
        elif not selected:
            return investigate(problem, True, "", route)
        else:
            ranked = selected
            mode = "AI-selected guide"
    elif len(ranked) > 1:
        return {"guide": None, "message": "More than one guide fits this description. Include the exact error message."}
    g = GUIDES[ranked[0]]
    evidence_line = next((line.strip() for line in reversed(current.splitlines())
                          if any(p in line.casefold() for p in g["patterns"])), "")
    signature = evidence_line or current
    fingerprint = hashlib.sha256((g["id"] + "\n" + signature).encode()).hexdigest()
    return {"mode": mode, "matched_line": evidence_line[:500], "case_key": fingerprint,
            "passages": context[g["id"]],
            "related_case": related_case(g["id"], terms),
            "guide": {"id": g["id"], "tool": g["tool"], "title": g["title"], "diagnosis": g["diagnosis"],
                      "steps": [{**s, "url": REFERENCES[s["reference"]], "passages": step_evidence(g["id"], s, current)}
                                for s in g["steps"]]}}


def compare_paths(ide, terminal):
    def parse(value):
        value = value.strip().strip('"')
        path = PureWindowsPath(value)
        if path.is_absolute():
            return path
        path = PurePosixPath(value)
        if path.is_absolute():
            return path
        raise ValueError("Paste the full executable path printed by each command.")
    same = parse(ide) == parse(terminal)
    return {"same": same, "message": (
        "The paths match. Check that the intended package is installed for this interpreter and that the import name is correct."
        if same else "The paths differ. Select the terminal interpreter in your IDE if it is the project environment, then retry the import.")}
