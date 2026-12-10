"""Small fixed documentation lookup benchmark; run from any working directory."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from resolveai.evidence import retrieve

# Each query has one target manual and a section substring, chosen from the manifest.
QUERIES = [
    ("How can I print the executable that runs my script?", "py-library-sys", "sys.executable"),
    ("Why does my module search path include my script directory?", "py-tutorial-modules", "Module Search Path"),
    ("Where do I see the environment prefix for the base interpreter?", "py-library-sys", "sys.base_prefix"),
    ("Path.is_file regular file", "py-library-pathlib", "Path.is_file"),
    ("Which line and column caused JSONDecodeError?", "py-library-json", "JSONDecodeError"),
    ("Python tabs indentation inconsistent spaces", "py-reference-lexical_analysis", "Indentation"),
    ("Which git command shows the root directory of my working tree?", "git-rev-parse", "--show-toplevel"),
    ("git remote get-url origin", "git-remote", "get-url"),
    ("git status --branch", "git-status", "--branch"),
    ("How do I install from a requirements file with -r?", "pip-install", "--requirement"),
    ("pip show files installed package", "pip-show", "--files"),
    ("pip list packages in editable mode", "pip-list", "--editable"),
]


def main():
    first = top_three = 0
    for query, document, section in QUERIES:
        hits = retrieve(query)
        rank = next((i for i, p in enumerate(hits, 1) if p["document"] == document
                     and section.casefold() in p["section"].casefold()), None)
        first += rank == 1
        top_three += rank is not None
        print(f"{rank if rank else 'miss':>4}  {query}")
    print(f"Top 1: {first}/{len(QUERIES)}; top 3: {top_three}/{len(QUERIES)}")


if __name__ == "__main__":
    main()
