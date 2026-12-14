---
name: googletest-conventions
description: 実行手段=googletest のテスト実装プロファイル（配置・命名・トレーサビリティ・偽の実装・時間の扱い・ビルドと実行・レポート・Tの症状カタログ・診断方法）。組み込みC++のロジックをPC上でテストする。test-to-code が googletest でコードを書くとき、test-runner が googletest で診断するときに必ず参照する。
---

# 実装プロファイル：googletest（PC上で実行）

ツール固有の作法だけをまとめる。ループ、T/I/E の分類、「期待値を緩めない」などの原則は `test-loop`、`test-to-code`、`test-runner` が持つ。

対象は **PC上で動くテスト**に限る。対象マイコン向けのビルドや実機での実行は、本スキルの範囲外とする。

## 配置

既存の配置があれば、それに合わせる。

| 種類 | 場所 |
| --- | --- |
| 単体テスト | `tests/unit/<対象>_test.cpp` |
| 結合テスト | `tests/integration/<フロー>_test.cpp` |
| 偽の実装 | `tests/fakes/fake_<名前>.h` |
| PC用のビルド設定 | `tests/CMakeLists.txt` |
| ビルド生成物 | `build/host-tests/` |
| レポート | `tests/reports/googletest.xml` |

PC用のビルドは、対象マイコン用のビルドと分ける。`.github/harness-config.yaml` の `build` は対象マイコン用なので、ここでは使わない。

## 命名・トレーサビリティ

- GoogleTest は、テストスイート名とテスト名に `_` を使わないよう求めている。ケースID の区切りを除き、`UT-QUEUE-001` を `UtQueue001` と書く
- 形式は `TEST(<対象>Test, <ケースID><内容>)`。例: `TEST(CommandQueueTest, UtQueue001RejectsPushWhenFull)`
- 直前の行に、元のケースID を `// UT-QUEUE-001` とコメントする
- 同じケースの入力違いは `TEST_P` にまとめる。入力ごとの名前も英数字だけにする

## 偽の実装と時間

- HAL・OS 抽象のインターフェースを、テスト用の実装に置き換える。**まず単純な Fake を使い**、呼び出しの回数や順序そのものが仕様の場合だけ GoogleMock を使う
- 本番コードに `#ifdef TEST` などの分岐を入れない。差し替える境界がない場合は、無理にテストせず、設計の問題として報告する
- 時刻は偽の時計を手動で進める。`sleep` で待たない
- 乱数の種、初期状態、入力は固定する。ケース間で状態を共有しない

## アサーション

- 続行すると危険な場合（ポインタ、配列の長さなど）は `ASSERT_*`、それ以外は `EXPECT_*` を使う
- 浮動小数は `EXPECT_NEAR` に、仕様で決まった許容差を渡す。許容差を実測に合わせて広げない
- `EXPECT_TRUE(true)` のような、何も検証しないアサーションを書かない

## ビルドと実行

GoogleTest のビルドには C++17 以上が必要になる。対象マイコン用のコードの規格が C++17 より古い場合、PC上のテストだけでは規格違反を検出できない。対象マイコン用のビルドでも確認する。

`tests/CMakeLists.txt` の例:

```cmake
cmake_minimum_required(VERSION 3.21)
project(host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

include(FetchContent)
FetchContent_Declare(
  googletest
  GIT_REPOSITORY https://github.com/google/googletest.git
  GIT_TAG v1.18.0
  FIND_PACKAGE_ARGS NAMES GTest)
FetchContent_MakeAvailable(googletest)

enable_testing()
include(GoogleTest)

add_executable(unit_tests
  unit/command_queue_test.cpp)
target_include_directories(unit_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../firmware)
target_compile_options(unit_tests PRIVATE
  -Wall -Wextra -fsanitize=address,undefined -fno-sanitize-recover=undefined)
target_link_options(unit_tests PRIVATE -fsanitize=address,undefined)
target_link_libraries(unit_tests PRIVATE GTest::gmock_main)
gtest_discover_tests(unit_tests)
```

- `FIND_PACKAGE_ARGS` は CMake 3.24 以上で使える。それより古い環境では、その行を消す
- インストール済みの GoogleTest があればそれを使い、なければ取得する。取得にはネットワークが必要になる
- ASan・UBSan に対応しないコンパイラでは、`-fsanitize` の行を外し、**外したことを報告する**

実行（リポジトリ直下から）:

```bash
cmake -S tests -B build/host-tests -DCMAKE_BUILD_TYPE=Debug
cmake --build build/host-tests
ctest --test-dir build/host-tests --output-on-failure --no-tests=error --output-junit "$PWD/tests/reports/googletest.xml"
```

一部だけ実行する場合は、`ctest` に `-R UtQueue001` のように指定する。JUnit 形式のレポートを結果の正本とし、仕様書には書き戻さない。

## 雛形

```cpp
#include "app/command_queue.h"

#include <gtest/gtest.h>

namespace {

// UT-QUEUE-001
TEST(CommandQueueTest, UtQueue001RejectsPushWhenFull) {
  CommandQueue<int, 4> queue;
  for (int value : {10, 20, 30, 40}) {
    ASSERT_TRUE(queue.push(value));
  }

  EXPECT_FALSE(queue.push(50));
  EXPECT_EQ(queue.size(), 4U);
}

}  // namespace
```

## test-runner 向け：Tの症状カタログと診断方法

コンパイル、リンク、テスト検出、実行のどこで失敗したかを先に確認する。次に、アサーションの差分、サニタイザーの報告、スタックトレースを読む。

| 症状 | 分類 | 対処 |
| --- | --- | --- |
| テストコードの構文・型の誤り、存在しない関数の呼び出し | **T** | 実装のシグネチャに合わせてテストを直す |
| テストファイルが `tests/CMakeLists.txt` に登録されていない | **T** | 登録を追加する |
| 偽の実装の初期状態や、時計の進め方の誤り | **T** | 前提条件を仕様書に合わせる |
| 単独では通るが、まとめて実行すると落ちる | **T** または **I** | 共有状態がテスト側なら T、本番コード側なら I |
| 浮動小数を `EXPECT_EQ` で比較して落ちる | **T** | 仕様の許容差で `EXPECT_NEAR` を使う。許容差が仕様にない場合は人間に確認する |
| 仕様書の期待値と実装の結果が異なる | **I** | テストは変更しない |
| ASan・UBSan が本番コードの問題を報告 | **I** | テストや検査を無効にしない |
| 本番コードだけの変更が原因のコンパイルエラー | **I** | 人間に報告する |
| コンパイラ、CMake、GoogleTest がない、取得できない | **E** | 不足しているものを報告する |
| テストが 0 件 | **T** または **E** | 登録漏れなら T、検出の失敗なら E。**合格として扱わない** |

原因をサニタイザーがテストコード内と示した場合は **T** とする。判断できない場合は T と決めつけず、観察した事実を添えて人間に報告する。

## 確認できないこと

PC とマイコンでは、整数の幅、バイト順、構造体の詰め方、境界の揃え方、浮動小数の扱いが異なることがある。タイミング、割り込み、スタック使用量、競合も確認できない。これらを確認済みとして報告しない。
