"""Reproduce teaching examples in temporary directories without contacting any remote host."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from resolveai.diagnose import diagnose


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
            guide = diagnose(output)["guide"]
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
    root, run = lab
    project = root / "project"
    project.mkdir()
    run("git", "init", cwd=project)
    run("git", "status", fails="repo")
    assert "branch" in run("git", "status", cwd=project).lower()


def test_duplicate_remote(lab):
    root, run = lab
    git_repo(root, run)
    run("git", "remote", "add", "origin", str(root / "mirror"))
    run("git", "remote", "add", "origin", str(root / "mirror"), fails="remote")
    assert "mirror" in run("git", "remote", "get-url", "origin")








def test_requirements_path(lab):
    root, run = lab
    project = root / "project"
    project.mkdir()
    (project / "requirements.txt").write_text("# lab\n")
    run(sys.executable, "-m", "pip", "install", "-r", "requirements.txt", fails="requirements")
    run(sys.executable, "-m", "pip", "install", "-r", "project/requirements.txt")


def test_import_name(lab):
    root, run = lab
    (root / "helper.py").write_text("answer = 42\n")
    run(sys.executable, "-c", "import lab_helper", fails="interpreter")
    assert run(sys.executable, "-c", "import helper; print(helper.answer)").strip() == "42"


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
