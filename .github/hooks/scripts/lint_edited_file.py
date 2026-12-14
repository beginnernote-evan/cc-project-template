"""編集された C++ / Python ファイルを検査し、結果を Copilot に返すフック。

ファイルは変更しない。編集も止めない。問題は additionalContext で AI に伝える。
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CPP_SUFFIXES = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
PATH_KEYS = ("path", "file_path", "filePath")
PATCH_FILE = re.compile(r"^\*\*\* (?:Add File|Update File|Move to): (.+)$", re.MULTILINE)
MAX_OUTPUT = 4000
LINT_TIMEOUT_SEC = 20


def edited_paths(tool_args):
    """ツールの引数から、編集されたファイルのパスを取り出す。"""
    if isinstance(tool_args, str):
        try:
            tool_args = json.loads(tool_args)
        except json.JSONDecodeError:
            return PATCH_FILE.findall(tool_args)
    if not isinstance(tool_args, dict):
        return []
    if tool_args.get("command") == "view":
        return []
    paths = [tool_args[key] for key in PATH_KEYS if isinstance(tool_args.get(key), str)]
    for value in tool_args.values():
        if isinstance(value, str) and value.startswith("*** Begin Patch"):
            paths += PATCH_FILE.findall(value)
    return paths


def resolve_in_repo(raw_path):
    """リポジトリ内に実在するファイルなら絶対パスを返す。"""
    path = (REPO_ROOT / raw_path.strip()).resolve()
    if path.is_file() and REPO_ROOT in path.parents:
        return path
    return None


def find_tool(name):
    """実行できるツールを探す。別の OS で作られた .venv は読み飛ばす。"""
    for candidate in (str(REPO_ROOT / ".venv" / "bin" / name), shutil.which(name)):
        if candidate is None:
            continue
        try:
            subprocess.run([candidate, "--version"], capture_output=True, check=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            continue
        return candidate
    return None


def lint_command(path):
    """(ツール名, 引数) を返す。検査の対象外なら None。"""
    if path.suffix == ".py":
        return "ruff", ["check", "--no-fix", "--output-format=concise", str(path)]
    if path.suffix in CPP_SUFFIXES:
        return "clang-format", ["--dry-run", "--Werror", "--style=file", str(path)]
    return None


def lint(path):
    """問題があれば説明を、なければ None を返す。"""
    command = lint_command(path)
    if command is None:
        return None
    name, args = command
    label = path.relative_to(REPO_ROOT)
    tool = find_tool(name)
    if tool is None:
        return f"{label}: {name} が見つからないため未検査です。検査済みとして扱わないでください。"
    try:
        result = subprocess.run(
            [tool, *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=LINT_TIMEOUT_SEC,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"{label}: {name} が時間内に終わらず、未検査です。"
    if result.returncode == 0:
        return None
    output = (result.stdout + result.stderr).strip()[:MAX_OUTPUT]
    return f"{label}: {name} の検査で問題が見つかりました。\n{output}"


def main():
    payload = json.load(sys.stdin)
    tool_args = payload.get("toolArgs", payload.get("tool_input"))
    paths = {resolve_in_repo(raw) for raw in edited_paths(tool_args)} - {None}
    messages = [message for message in map(lint, sorted(paths)) if message]
    if messages:
        print(json.dumps({"additionalContext": "\n\n".join(messages)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
