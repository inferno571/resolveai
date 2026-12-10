"""Reproduce teaching examples in temporary directories without contacting any remote host."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from api.lab_diagnosis import environment
from db.models import ResolveRequest


@pytest.fixture
def lab(tmp_path):
    env = os.environ.copy()
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", LC_ALL="C", PIP_NO_INDEX="1",
               PIP_DISABLE_PIP_VERSION_CHECK="1", GIT_CEILING_DIRECTORIES=str(tmp_path.parent))
    for name in ("EMAIL", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
        env.pop(name, None)

    def run(*args, cwd=tmp_path, fails=None):
        result = subprocess.run(args, cwd=cwd, env=env, text=True, encoding="utf8",
                                errors="replace", capture_output=True, timeout=25)
        output = result.stdout + result.stderr
        if fails:
            assert result.returncode != 0, output
            _, guide = environment(ResolveRequest(problem=output))
            assert guide and guide["id"] == fails, output
        else:
            assert result.returncode == 0, output
        return output

    return tmp_path, run


def git_repo(root, run):
    run("git", "init", "-b", "main")
    run("git", "config", "--local", "user.name", "Lab Example")
    run("git", "config", "--local", "user.email", "example@lab.invalid")
    (root / "work.txt").write_text("initial\n")
    run("git", "add", "work.txt")
    run("git", "commit", "-m", "Initial exercise")


def test_missing_repository(lab):
    _, run = lab
    run("git", "status", fails="repo")
    run("git", "init")
    assert "branch" in run("git", "status").lower()


def test_duplicate_remote(lab):
    root, run = lab
    git_repo(root, run)
    run("git", "remote", "add", "origin", str(root / "mirror"))
    run("git", "remote", "add", "origin", str(root / "mirror"), fails="remote")
    assert "mirror" in run("git", "remote", "get-url", "origin")


def test_git_identity(lab):
    _, run = lab
    run("git", "init")
    run("git", "-c", "user.useConfigOnly=true", "commit", "--allow-empty", "-m", "Lab", fails="git-identity")
    run("git", "config", "--local", "user.name", "Lab Example")
    run("git", "config", "--local", "user.email", "example@lab.invalid")
    assert "example@lab.invalid" in run("git", "var", "GIT_AUTHOR_IDENT")


def test_missing_upstream(lab):
    root, run = lab
    git_repo(root, run)
    remote = root / "mirror.git"
    run("git", "init", "--bare", str(remote))
    run("git", "remote", "add", "origin", str(remote))
    run("git", "-c", "push.default=simple", "push", fails="upstream")
    # Represent an already-fetched branch without requiring a transport or a hosting account.
    run("git", "update-ref", "refs/remotes/origin/main", "HEAD")
    run("git", "branch", "--set-upstream-to=origin/main")
    assert "origin/main" in run("git", "branch", "-vv")


def test_merge_conflict(lab):
    root, run = lab
    git_repo(root, run)
    run("git", "switch", "-c", "experiment")
    (root / "work.txt").write_text("experiment\n")
    run("git", "commit", "-am", "Experiment")
    run("git", "switch", "main")
    (root / "work.txt").write_text("main\n")
    run("git", "commit", "-am", "Main")
    run("git", "merge", "experiment", fails="merge")
    assert "work.txt" in run("git", "diff", "--name-only", "--diff-filter=U")
    (root / "work.txt").write_text("agreed version\n")
    run("git", "add", "work.txt")
    assert "agreed version" in run("git", "diff", "--cached")
    assert not run("git", "diff", "--name-only", "--diff-filter=U").strip()


def test_requirements_path(lab):
    root, run = lab
    run(sys.executable, "-m", "pip", "install", "-r", "requirements.txt", fails="requirements")
    (root / "requirements.txt").write_text("# lab\n")
    run(sys.executable, "-m", "pip", "install", "-r", "requirements.txt")


def test_missing_module(lab):
    root, run = lab
    run(sys.executable, "-I", "-c", "import resolveai_sample_course", fails="interpreter")
    run(sys.executable, "-m", "venv", "--without-pip", "course")
    executable = root / "course" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    site = Path(run(str(executable), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))").strip())
    (site / "resolveai_sample_course.py").write_text("answer = 42\n")
    assert str(executable) in run(str(executable), "-c", "import sys; print(sys.executable)")
    assert run(str(executable), "-I", "-c", "import resolveai_sample_course as m; print(m.answer)").strip() == "42"


def test_indentation(lab):
    root, run = lab
    (root / "exercise.py").write_text("if True:\nprint(42)\n")
    run(sys.executable, "exercise.py", fails="indent")
    (root / "exercise.py").write_text("if True:\n    print(42)\n")
    assert run(sys.executable, "exercise.py").strip() == "42"


def test_json_syntax(lab):
    root, run = lab
    (root / "data.json").write_text("{'answer': 42}")
    run(sys.executable, "-m", "json.tool", "data.json", fails="json")
    (root / "data.json").write_text('{"answer": 42}')
    assert '"answer": 42' in run(sys.executable, "-m", "json.tool", "data.json")


def test_managed_environment_marker(lab, monkeypatch):
    # Exercise pip's real marker check with temporary paths, including on Windows lab PCs.
    from pip._internal.exceptions import ExternallyManagedEnvironment
    from pip._internal.utils import misc
    root, _ = lab
    (root / "EXTERNALLY-MANAGED").write_text("[externally-managed]\nError=Use the course environment.\n")
    monkeypatch.setattr(misc, "running_under_virtualenv", lambda: False)
    monkeypatch.setattr(misc.sysconfig, "get_path", lambda _: str(root))
    with pytest.raises(ExternallyManagedEnvironment) as error:
        misc.check_externally_managed()
    _, guide = environment(ResolveRequest(problem=error.value.reference))
    assert guide["id"] == "venv"
    monkeypatch.setattr(misc, "running_under_virtualenv", lambda: True)
    misc.check_externally_managed()

