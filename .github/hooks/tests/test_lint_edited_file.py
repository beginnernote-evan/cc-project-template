"""lint_edited_file.py を、実際の検査ツールで確認するテスト。"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
REPO = HOOKS.parents[1]


@pytest.fixture
def repo(tmp_path):
    """フックと書式設定だけを置いた、仮のリポジトリ。"""
    scripts = tmp_path / ".github" / "hooks" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy(HOOKS / "scripts" / "lint_edited_file.py", scripts)
    shutil.copy(REPO / ".clang-format", tmp_path)
    (tmp_path / "bad.py").write_text("import os\n")
    (tmp_path / "good.py").write_text("value = 1\n")
    (tmp_path / "bad.cpp").write_text("int   main( ){return 0;}\n")
    (tmp_path / "good.cpp").write_text("int value = 1;\n")
    return tmp_path


def run_hook(repo, payload, env=None):
    script = repo / ".github" / "hooks" / "scripts" / "lint_edited_file.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd="/",
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["additionalContext"] if result.stdout else None


@pytest.mark.parametrize(("name", "expected"), [("bad.py", "F401"), ("bad.cpp", "clang-format")])
def test_問題のあるファイルは検査結果を返す(repo, name, expected):
    context = run_hook(repo, {"toolName": "edit", "toolArgs": {"path": str(repo / name)}})
    assert name in context
    assert expected in context


@pytest.mark.parametrize("name", ["good.py", "good.cpp"])
def test_問題のないファイルは何も返さない(repo, name):
    assert run_hook(repo, {"toolName": "edit", "toolArgs": {"path": str(repo / name)}}) is None


def test_検査してもファイルを変更しない(repo):
    before = (repo / "bad.cpp").read_bytes()
    run_hook(repo, {"toolName": "edit", "toolArgs": {"path": str(repo / "bad.cpp")}})
    assert (repo / "bad.cpp").read_bytes() == before


@pytest.mark.parametrize(
    "payload",
    [
        {"toolArgs": json.dumps({"path": "bad.py"})},
        {"tool_input": {"file_path": "bad.py"}},
        {"toolArgs": "*** Begin Patch\n*** Update File: bad.py\n@@\n*** End Patch"},
        {"toolArgs": {"input": "*** Begin Patch\n*** Update File: bad.py\n*** End Patch"}},
    ],
    ids=["JSON文字列", "snake_case", "パッチ文字列", "引数内のパッチ"],
)
def test_入力形式が違っても対象を見つける(repo, payload):
    assert "F401" in run_hook(repo, payload)


@pytest.mark.parametrize(
    "tool_args",
    [None, [], {}, {"path": "missing.py"}, {"path": "/etc/hosts"}, {"command": "view", "path": "bad.py"}],
)
def test_対象外の入力では何も返さない(repo, tool_args):
    assert run_hook(repo, {"toolName": "edit", "toolArgs": tool_args}) is None


def test_リポジトリ外のファイルは検査しない(repo, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "bad.py"
    outside.write_text("import os\n")
    assert run_hook(repo, {"toolName": "edit", "toolArgs": {"path": str(outside)}}) is None


def test_ツールがなければ未検査と伝える(repo):
    context = run_hook(repo, {"toolArgs": {"path": "bad.py"}}, env={"PATH": "/nonexistent"})
    assert "未検査" in context


def test_実行できないvenvのツールは読み飛ばす(repo):
    broken = repo / ".venv" / "bin" / "ruff"
    broken.parent.mkdir(parents=True)
    broken.write_bytes(b"\x00not an executable for this OS")
    broken.chmod(0o755)
    assert "F401" in run_hook(repo, {"toolArgs": {"path": "bad.py"}})
