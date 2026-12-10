"""Check a header-based import against an explicit UTF-8, comma-separated target."""
import codecs
import csv
import io
from collections import Counter
from itertools import zip_longest

from .references import citation

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 50000
MAX_COLUMNS = 256
csv.field_size_limit(MAX_BYTES)
DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t", "pipe": "|"}


def delimiter_options(text):
    """Read the first logical record, ignoring punctuation inside quoted fields."""
    seen = set()
    state = "start"
    for char in text:
        if state == "quoted":
            if char == '"':
                state = "after quote"
        elif char == '"' and state in {"start", "after quote"}:
            state = "quoted"
        elif char in "\r\n":
            break
        elif char in DELIMITERS.values():
            seen.add(char)
            state = "start"
        else:
            state = "value"
    return [key for key, char in DELIMITERS.items() if char in seen]


def misplaced_quote(text, sep):
    # csv.reader(strict=True) still accepts an unescaped quote inside an unquoted field.
    state = "start"
    line = 1
    previous = ""
    for ch in text:
        if state == "quoted":
            if ch == '"':
                state = "after quote"
        elif ch == '"':
            if state == "value":
                return line
            state = "quoted"
        elif ch in (sep, "\r", "\n"):
            state = "start"
        elif state == "after quote":
            return line
        else:
            state = "value"
        if ch == "\r" or (ch == "\n" and previous != "\r"):
            line += 1
        previous = ch
    return None


def rows(text, sep):
    return csv.reader(io.StringIO(text, newline=""), delimiter=sep, strict=True)


def inspect_bytes(data, dialect="auto", export=False):
    if len(data) > MAX_BYTES:
        raise ValueError("Choose a file of 2 MiB or less.")
    if dialect not in {"auto", *DELIMITERS}:
        raise ValueError("Choose a supported separator.")
    has_bom = data.startswith(codecs.BOM_UTF8)
    report = {"rows": None, "columns": None, "delimiter": None, "preview": [],
              "findings": [], "can_export": False, "complete": False}

    def issue(key, title, detail, action, ref, blocking=True, lines=()):
        report["findings"].append({"id": key, "title": title, "detail": detail, "action": action,
                                   "blocking": blocking, "lines": list(lines), "citation": citation(ref)})

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        issue("encoding", "File is not valid UTF-8", f"Decoding failed at byte {exc.start + 1 + (3 if has_bom else 0)}.",
              "Re-export the original file as UTF-8 CSV.", "encoding")
        return report
    if "\x00" in text:
        raise ValueError("The file contains a null byte. Export a text CSV in UTF-8 and try again.")
    if not text.strip():
        raise ValueError("This file has no header. Choose a CSV with a named first row.")
    if text.startswith("\ufeff"):
        raise ValueError("There are multiple leading byte-order marks. Re-export the original file as UTF-8.")
    options = delimiter_options(text) if dialect == "auto" else [dialect]
    if len(options) > 1:
        issue("ambiguous", "Confirm the separator", "The header contains more than one possible separator.",
              "Choose the separator used by the original file, then review the preview.", "delimiter")
        return report
    selected = options[0] if options else "comma"
    sep = DELIMITERS[selected]
    report["delimiter"] = selected
    if has_bom:
        issue("bom", "Hidden UTF-8 signature", "The file starts with bytes EF BB BF.",
              "The corrected copy removes the signature before the first column name.", "bom", False)
    if sep != ",":
        issue("delimiter", f"{selected.capitalize()} separator", f"The file uses a {selected} between columns.",
              "The corrected copy uses commas and quotes cell values where needed.", "delimiter", False)

    bad_line = misplaced_quote(text, sep)
    if bad_line:
        issue("quotes", "Misplaced double quote", f"An unexpected character breaks the quoting on line {bad_line}.",
              "Check the field boundaries and double any literal quote inside a quoted field.", "quotes", lines=[bad_line])
        return report

    reader = rows(text, sep)
    previous_line = 0
    count = 0
    width = None
    mismatches = 0
    examples = []
    try:
        for row in reader:
            start = previous_line + 1
            previous_line = reader.line_num
            if len(row) > MAX_COLUMNS or count > MAX_ROWS:
                raise ValueError("This checker supports up to 50,000 data rows and 256 columns.")
            if width is None:
                width = report["columns"] = len(row)
                if not row or any(not name.strip() for name in row):
                    issue("blank", "Missing column name", "The first record contains an unnamed column or is empty.",
                          "Give each column a name in the original header.", "header", lines=[start])
                duplicates = [name for name, n in Counter(row).items() if n > 1]
                if duplicates:
                    issue("duplicate", "Repeated column name", f"The header repeats {duplicates[0][:80]!r}.",
                          "Give each column a distinct name before importing by header.", "header", lines=[start])
            elif len(row) != width:
                mismatches += 1
                if len(examples) < 4:
                    examples.append((start, len(row)))
            if count < 7:
                report["preview"].append({"line": start, "cells": [s[:120] for s in row[:12]], "width": len(row)})
            count += 1
    except csv.Error as exc:
        issue("quotes", "Could not parse the record", f"Reading lines {previous_line + 1}–{reader.line_num} failed ({exc}).",
              "Check where the quoted field starts and ends.", "quotes", lines=[previous_line + 1])
        return report
    report.update(rows=count - 1, complete=True)
    if mismatches:
        line, actual = examples[0]
        issue("width", "Uneven row width",
              f"Line {line} has {actual} fields. The header has {width}. Affected records: {mismatches}.",
              "Check the extra or missing fields against the original data.", "width", lines=[line for line, _ in examples])

    report["can_export"] = bool(report["findings"]) and not any(f["blocking"] for f in report["findings"])
    if export and report["can_export"]:
        if sep == ",":
            return text.encode("utf-8")
        output = io.StringIO(newline="")
        csv.writer(output).writerows(rows(text, sep))
        normalized = output.getvalue()
        if any(a != b for a, b in zip_longest(rows(text, sep), rows(normalized, ","))):
            raise ValueError("The converted cells differ from the original. Review the source file.")
        return normalized.encode("utf-8")
    return report
