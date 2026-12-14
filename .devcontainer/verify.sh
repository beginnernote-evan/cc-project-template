#!/bin/bash
# 開発コンテナが正しく使えるかを、コンテナ内で確認する。
# 使い方: bash .devcontainer/verify.sh
set -uo pipefail

cd "$(dirname "$0")/.." || exit 1
failed=0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

check() {
    local label=$1
    shift
    if "$@" >"$work/log" 2>&1; then
        echo "OK  $label"
    else
        echo "NG  $label"
        sed 's/^/      /' "$work/log" | tail -n 15
        failed=1
    fi
}

not() { ! "$@"; }

build_googletest() {
    cat >"$work/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.21)
project(verify LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
find_package(GTest REQUIRED)
enable_testing()
include(GoogleTest)
add_executable(verify verify_test.cpp)
target_compile_options(verify PRIVATE -fsanitize=address,undefined)
target_link_options(verify PRIVATE -fsanitize=address,undefined)
target_link_libraries(verify PRIVATE GTest::gmock_main)
gtest_discover_tests(verify)
CMAKE
    cat >"$work/verify_test.cpp" <<'CPP'
#include <gmock/gmock.h>

#include <vector>

TEST(VerifyTest, MatchesElements) {
    std::vector<int> values{1, 2};
    values.push_back(3);
    EXPECT_THAT(values, testing::ElementsAre(1, 2, 3));
}
CPP
    cmake -S "$work" -B "$work/build" &&
        cmake --build "$work/build" &&
        ctest --test-dir "$work/build" --output-on-failure --no-tests=error
}

check "コンテナ内で実行している" test -d /opt/venv
check "C++ のビルドと GoogleTest" build_googletest
check "clang-format" clang-format --version
check "clang-tidy" clang-tidy --version
check "フックのテスト（Python、pytest、ruff）" python3 -m pytest -q -p no:cacheprovider .github/hooks/tests
check "build/ に書き込める" test -w build
check ".venv/ に書き込める" test -w .venv
check "sudo で任意のコマンドを実行できない" not sudo -n true
check "許可していない通信先に接続できない" not curl -sS --connect-timeout 5 -o /dev/null https://example.com
check "GitHub に接続できる" curl -sS --connect-timeout 10 -o /dev/null https://api.github.com/zen
check "Copilot に接続できる" curl -sS --connect-timeout 10 -o /dev/null https://api.githubcopilot.com
check "Copilot（プロキシ）に接続できる" curl -sS --connect-timeout 10 -o /dev/null https://copilot-proxy.githubusercontent.com
check "PyPI に接続できる" curl -sS --connect-timeout 10 -o /dev/null https://pypi.org/simple/

if [ "$failed" -ne 0 ]; then
    echo "問題があります。NG の項目を確認してください。"
    exit 1
fi
echo "すべて確認できました。"
