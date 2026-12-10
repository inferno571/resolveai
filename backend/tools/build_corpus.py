"""Build the offline excerpts from installed upstream manuals. Run with --help."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path

from bs4 import BeautifulSoup
from pip._internal.commands import create_command

OUT = Path(__file__).resolve().parents[1] / "resolveai" / "corpus"
# Only sections relevant to the supported troubleshooting workflows are included.
PYTHON = {
    "library/sys": {"interpreter": "sys.executable sys.path sys.prefix sys.base_prefix sys.exec_prefix sys.base_exec_prefix sys.modules"},
    "library/sys_path_init": {"interpreter": "the-initialization-of-the-sys-path-module-search-path"},
    "library/venv": {"interpreter": "creating-virtual-environments how-venvs-work"},
    "tutorial/venv": {"interpreter": "virtual-environments-and-packages"},
    "tutorial/modules": {"interpreter": "the-module-search-path packages"},
    "reference/import": {"interpreter": "searching the-path-based-finder package-relative-imports"},
    "library/importlib": {"interpreter": "checking-if-a-module-can-be-imported importing-programmatically"},
    "library/exceptions": {"interpreter": "ImportError ModuleNotFoundError", "indent": "IndentationError TabError SyntaxError", "requirements": "FileNotFoundError"},
    "reference/lexical_analysis": {"indent": "logical-lines physical-lines implicit-line-joining indentation whitespace-between-tokens"},
    "tutorial/errors": {"indent": "syntax-errors"},
    "library/tabnanny": {"indent": "module-tabnanny"},
    "library/py_compile": {"indent": "command-line-interface"},
    "library/json": {"json": "json.load json.loads json.JSONDecodeError exceptions character-encodings module-json.tool basic-usage"},
    "library/pathlib": {"requirements": "pathlib.Path.cwd pathlib.Path.is_file pathlib.Path.exists pathlib.Path.resolve pathlib.Path.absolute operators basic-use"},
    "library/os.path": {"requirements": "os.path.abspath os.path.isabs os.path.isfile os.path.join os.path.realpath"},
}
GIT = {
    "git-rev-parse": {"repo": ["--show-toplevel", "--show-prefix", "--git-dir", "--absolute-git-dir",
                              "--is-inside-work-tree", "--is-inside-git-dir", "--is-bare-repository", "--show-cdup"]},
    "git-status": {"repo": ["#_description", "--branch", "--short", "--show-stash"]},
    "git-worktree": {"repo": ["#_description", "list"]},
    "git-remote": {"remote": ["#_description", "--verbose", "get-url", "add", "show", "set-url", "#_exit_status"]},
    "git-clone": {"repo": ["#_description"], "remote": ["--origin"]},
}
PIP = {
    "install": {"requirements": ["--requirement", "--constraint", "--editable", "--no-deps", "--dry-run",
                                  "--find-links", "--no-index", "--require-hashes"],
                "interpreter": ["--user", "--target", "--prefix", "--python-version"]},
    "show": {"interpreter": ["description", "--files"]},
    "list": {"interpreter": ["description", "--local", "--user", "--path", "--editable"]},
}


def clean(text):
    return " ".join(text.split())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def split_blocks(blocks, maximum=110):
    # Keep adjacent paragraphs together where possible; cap every passage.
    pending = []
    for block in blocks:
        words = clean(block).split()
        if pending and len(words) + len(pending) > maximum:
            yield " ".join(pending)
            pending = []
        while len(words) > maximum:
            yield " ".join(words[:maximum])
            words = words[maximum:]
        pending.extend(words)
    if pending:
        yield " ".join(pending)


def paragraphs(node):
    return [p.get_text() for p in node.select("p") if not p.find_parent("pre")]


class Snapshot:
    def __init__(self):
        self.documents = {}
        self.passages = {}

    def add(self, doc, topic, section, url, blocks):
        for body in split_blocks(blocks):
            key = doc["id"] + "-" + digest((url + "\n" + body).encode())[:12]
            self.documents[doc["id"]] = doc
            record = self.passages.setdefault(key, dict(id=key, document=doc["id"], section=section,
                                                         url=url, text=body, guides=[]))
            if topic not in record["guides"]:
                record["guides"].append(topic)


def html_doc(path, id_, publisher, version, link):
    raw = path.read_bytes()
    soup = BeautifulSoup(raw, "html.parser")
    for a in soup.select(".headerlink, a.footnote-reference"):
        a.decompose()
    doc = dict(id=id_, publisher=publisher, version=version, title=clean(soup.title.get_text()).split(" — ")[0],
               url=link, input_sha256=digest(raw))
    return doc, soup


def read_python(snap, root):
    for page, topics in PYTHON.items():
        link = "https://docs.python.org/3.12/" + page + ".html"
        doc, soup = html_doc(root / (page + ".html"), "py-" + page.replace("/", "-"), "Python", "3.12.10", link)
        if "3.12.10" not in soup.title.get_text():
            raise ValueError(f"Expected Python 3.12.10 documentation at {page}")
        for topic, anchors in topics.items():
            for anchor in anchors.split():
                node = soup.find(id=anchor)
                if node is None:
                    raise ValueError(f"Missing Python anchor {page}#{anchor}")
                if node.name == "dt":
                    body = node.find_next_sibling("dd")
                    title = clean(node.get_text())
                else:
                    body = node if node.name == "section" else node.find_parent("section")
                    title = clean(body.find(re.compile("^h[1-6]$")).get_text())
                snap.add(doc, topic, title, link + "#" + anchor, paragraphs(body))


def read_git(snap, root, version):
    for name, topics in GIT.items():
        link = "https://git-scm.com/docs/" + name
        doc, soup = html_doc(root / (name + ".html"), name, "Git", version, link)
        doc["title"] = name
        for topic, entries in topics.items():
            for entry in entries:
                if entry.startswith("#"):
                    section = soup.find("h2", id=entry[1:])
                    if section is None:
                        raise ValueError(f"Missing Git heading {name} {entry}")
                    content = paragraphs(section.parent)
                    title = name + " · " + section.get_text().title()
                else:
                    term = next((n for n in soup.select("dt") if n.get_text(" ", strip=True).split()[0].split("=")[0] == entry), None)
                    if term is None:
                        raise ValueError(f"Missing Git option {name} {entry}")
                    content = paragraphs(term.find_next_sibling("dd"))
                    title = name + " " + entry
                # Git's packaged HTML and the public site use different option anchors.
                snap.add(doc, topic, title, link, content)


def read_pip(snap):
    dist = distribution("pip")
    if dist.version != "25.0.1":
        raise ValueError("Use pip 25.0.1 to regenerate the shipped CLI snapshot.")
    for name, topics in PIP.items():
        cmd = create_command(name)
        link = "https://pip.pypa.io/en/stable/cli/pip_" + name + "/"
        options = {o.get_opt_string(): o for group in cmd.parser.option_groups for o in group.option_list}
        selected = [(topic, entry, clean(cmd.parser.description if entry == "description" else options[entry].help))
                    for topic, entries in topics.items() for entry in entries]
        doc = dict(id="pip-" + name, publisher="pip", version=dist.version, title="pip " + name,
                   url=link, input_sha256=digest(json.dumps(selected).encode()))
        for topic, entry, help_text in selected:
            flags = entry if entry == "description" else ", ".join(options[entry]._short_opts + options[entry]._long_opts)
            snap.add(doc, topic, "pip " + name + " " + flags, link, [help_text])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-html", required=True, type=Path)
    parser.add_argument("--git-html", required=True, type=Path)
    parser.add_argument("--git-license", required=True, type=Path)
    args = parser.parse_args()
    snap = Snapshot()
    read_python(snap, args.python_html)
    version = subprocess.check_output(["git", "--version"], text=True).strip().removeprefix("git version ")
    read_git(snap, args.git_html, version)
    read_pip(snap)
    licenses = OUT / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", licenses / "Python.txt")
    shutil.copyfile(args.git_license, licenses / "Git.txt")
    dist = distribution("pip")
    pip_license = next(p for p in dist.files if p.name == "LICENSE.txt" and ".dist-info/" in str(p))
    shutil.copyfile(dist.locate_file(pip_license), licenses / "pip.txt")
    data = {"documents": list(snap.documents.values()), "passages": list(snap.passages.values())}
    (OUT / "snapshot.json").write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
    print(len(data["documents"]), "documents;", len(data["passages"]), "passages")


if __name__ == "__main__":
    main()
