# pytest-embedded-arduino-cli

[English README](https://github.com/tanakamasayuki/pytest-embedded-arduino-cli/blob/main/README.md)

`pytest-embedded` と `arduino-cli` を使って Arduino プロジェクトをテストするための pytest plugin です。

## 概要

`pytest-embedded-arduino-cli` は、`pytest-embedded` の汎用的な DUT / serial / expect の流れを活かしつつ、Arduino 向けの build / upload を `arduino-cli` に置き換える小さな plugin です。

このパッケージは `pytest-embedded-arduino` には依存しません。ESP32 固有の前提に寄せず、より広い Arduino プロジェクトで使いやすい構成を目指しています。

## ガイド

- [最初のテスト](FIRST_TEST.ja.md): 実機1台で最初のtestを作り、各ファイル、pytestの合否、起動待ちとtimeoutまで理解する導入ガイド。
- [テストの基本](TESTING_BASICS.ja.md): テストとは何か、どういう仕組みで動くか、実機でないと分からないこと、何台のボードを使うか、テストを独立に保つ方法。pytest が初めてならここから。
- [テストの応用](TESTING_ADVANCED.ja.md): 収集規則、`expect` の落とし穴、ログとアーティファクトの置き場所、中断時の後片付け、`conftest.py` が正当化される場面、peer テストの原則。
- [ローカルサンプル一覧](examples/README.ja.md): このリポジトリで実行できるexampleを、必要な機材と目的から選ぶ索引。
- [実プロジェクト集](TESTING_EXAMPLES.ja.md): このpluginを実際に使っている外部プロジェクト。最小のhost core構成から大規模な複数台構成まで。
- [よくある質問](TESTING_FAQ.ja.md): 症状から引くための索引。何かが起きた後はここから。

## 設計方針

- build は `arduino-cli compile`
- upload は `arduino-cli upload`
- test runtime は `pytest-embedded` を土台にする
- `EspSerial` や ESP 固有の flashing service は使わない
- sketch 設定は `sketch.yaml` と `--profile` から解決する
- テストファイルのあるディレクトリを sketch ディレクトリとして扱う

## クイックスタート

Arduino projectでは、Python環境を分離するためproject rootの `tests/` をworkspaceにする構成を推奨します。

```bash
mkdir tests
cd tests
uv init
uv add pytest-embedded-arduino-cli
arduino-cli sketch new hello
cd hello
touch sketch.yaml test_hello.py

# sketch.yaml、hello.ino、test_hello.py を編集した後
cd ..
uv run pytest hello --profile=<PROFILE> --port=<PORT>
```

ファイルの内容と各行の意味は [最初のテスト](FIRST_TEST.ja.md) で説明しています。

通常依存として次を含みます。

- `pytest`
- `pytest-embedded`
- `pytest-embedded-serial`
- `PyYAML`

## 前提条件

- `arduino-cli` が `PATH` に入っていること
- `sketch.yaml` のplatformにcoreのversionを必ず指定し、Arduino CLIのindexから解決できること。versionを省略して環境へ事前導入されたcoreに依存する運用は前提にしない
- 実機テスト時にホストからアクセスできる serial port があること

`sketch.yaml` で platform や library の version を指定する場合、Arduino CLI はローカルの package index / library index からそれらを解決します。
platformのversionを省略すると環境に事前導入されたcoreが使われ、buildしたversionを設定から特定できません。coreが入っていない環境ではエラーになるため、versionは必ず固定してください。追加のBoard Manager URLが必要なplatformでは、profileに `platform_index_url` を指定することを推奨します。
毎回のテスト実行で index を更新する必要はありませんが、定期的に、または CI / release 確認の前に更新しておく運用を推奨します。
指定した platform や library の version が見つからず build に失敗する場合は、次のコマンドで index を更新してから再実行してください。

```bash
arduino-cli core update-index
arduino-cli lib update-index
```

## 想定レイアウト

基本は 1 つのテストアプリごとに 1 つの sketch ディレクトリを想定します。

```text
tests/
  my_app/
    sketch.yaml
    my_app.ino
    test_my_app.py
```

pytest が特定の `.py` を実行したとき、この plugin はそのファイルがあるディレクトリを sketch ディレクトリとして扱います。build 設定は最も近い `sketch.yaml` から解決します。

## 使い方

build・upload・test をまとめて実行する例:

```bash
uv run pytest tests/my_app --port=/dev/ttyACM0
```

`sketch.yaml` の profile を選ぶ例:

```bash
uv run pytest tests/my_app --profile esp32s3 --port=/dev/ttyACM0
```

build のみ:

```bash
uv run pytest tests/my_app --run-mode=build
```

Arduino CLI の clean compile を強制する例:

```bash
uv run pytest tests/my_app --clean
```

既存 build artifact を使って upload してから test:

```bash
uv run pytest tests/my_app --run-mode=test --port=/dev/ttyACM0
```

`--run-mode=test` は compile を行わず、既存 build 出力を使って upload してから test を実行します。

このパッケージ自身のテストを実行する例:

```bash
uv run pytest
```

## 主な option

- `--run-mode=all|build|test`
- `--profile`
- `--profiles=all|PROFILE,...`（明示指定した場合だけ複数構成を実行）
- `--peer-profiles=all|NAME:all|NAME:PROFILE,...`
- `--combo=primary=PROFILE,NAME=PROFILE|NAME|all`（結線で決まる組だけを列挙して実行）
- `--peer-profile=NAME:PROFILE`
- `--peer-port=NAME:PORT`
- `--clean`
- `--upload-stall-timeout=SECONDS`
- `--upload-timeout=SECONDS`
- `--device-lock=auto|off|required`
- `--device-lock-timeout=SECONDS`
- `--device-lock-dir=PATH`
- `--device-lock-key=KEY`
- `--save-state`
- `--save-state-dir=PATH`
- `--arduino-cli-no-log-summary`
- `--arduino-test-timeout=SECONDS`
- `--arduino-test-artifact-dir=PATH`
- `--arduino-test-missing-config=skip|error`

`tests/pyproject.toml` の `[tool.pytest.ini_options]` に書く設定:

- `arduino_combos`: `--combo` で名前を指定する組の一覧
- `arduino_reset_dirs`: 各テストの前に、テストと `peer_*` のディレクトリから削除するディレクトリ（例: `["output"]`）

`--clean` は `arduino-cli compile` に `--clean` を渡します。
Arduino CLI の incremental build cache を使わずに再 build したいときに使います。
library の版など、`sketch.yaml` の profile を変えたときは、指定しなくても plugin が build path を clean します。
ArduTest の artifact 保存先 directory も、実行前に directory ごと削除します。
Arduino CLI の共有 cache には触れません。[build 成果物と cache の掃除（Linux）](#build-成果物と-cache-の掃除linux) を参照してください。

`--save-state` を指定すると、ローカル開発用にテストの検証状態を `state.json` に記録します。
既定値は無効です。
有効化すると、profile ごとにテスト結果が `.pytest-results/state.json` に記録されます（`--save-state-dir` で別の directory に変更可能）。
この機能は開発中にテストの pass/fail を追跡する際に便利で、外部の CI システムに依存しません。

使用例:

```bash
uv run pytest tests/my_app --profile esp32 --port=/dev/ttyACM0 --save-state
```

状態ファイルの構造 (`.pytest-results/state.json`):

```json
{
  "schema_version": 1,
  "updated_at": "2026-05-11T12:00:00.123456+09:00",
  "profiles": {
    "esp32": {
      "tests": {
        "tests/my_app/test_my_app.py::test_something": {
          "last_result": "passed",
          "last_run_at": "2026-05-11T12:00:00.123456+09:00",
          "last_success_at": "2026-05-11T12:00:00.123456+09:00"
        }
      }
    }
  }
}
```

peer test（複数 DUT）の場合、primary DUT の状態のみ記録されます。

`--save-state-dir` は `state.json` の保存先 directory を指定します。
既定値は `.pytest-results` です（pytest rootdir からの相対 path。絶対 path の場合はそのまま使用）。

## build 成果物と cache の掃除（Linux）

`--clean` が対象にするのは、その実行の build path だけです。`~/.cache/arduino` や `~/.arduino15`
にある Arduino CLI の共有 cache は、`--clean` でも、この plugin でも、pytest でも触りません。
これらの掃除は pytest plugin の責務の外なので、以下は自分で `make clean` 相当の target や
保守用 script を書くときの参考コマンドとして記載します。

以下の path は Linux の既定値です。実際の値は次のコマンドで確認できます。

```bash
arduino-cli config get directories
```

### どこに何があるか

| path | 内容 | 消してよいか | 消した場合のコスト |
| --- | --- | --- | --- |
| `<sketch_dir>/build/<profile>` | この plugin の compile 出力（`arduino-cli compile --build-path` に渡す先） | はい | その sketch の full recompile |
| `~/.cache/arduino/cores` | 共有の `core.a` cache。board と build option をキーに保持 | はい | core の recompile |
| `~/.cache/arduino/sketches` | Arduino CLI 自身の sketch build cache。`--build-path` を**渡さない**実行（素の `arduino-cli compile`、Arduino IDE）で使われる | はい | 該当 sketch の recompile |
| `~/.arduino15/staging` | core や library の install 時に展開前の `.tar.bz2` / `.zip` を置くダウンロード cache | はい | 次回 install 時に再ダウンロード |
| `~/.arduino15/internal` | `sketch.yaml` の profile ごとに、依存の hash で隔離して install された core / tool / library | はい | 次回の profile build で再ダウンロード（数 GB になりうる） |
| `~/.arduino15/packages` | `arduino-cli core install` で install した core | **いいえ** | 手動で再 install が必要 |
| `~/Arduino/libraries` | `arduino-cli lib install` で install した library、および自作 library | **いいえ** | 手動で再 install が必要 |

この plugin 自身の出力はこれらとは別で、すべて pytest rootdir 配下にあります。ArduTest の artifact
directory（既定は `ardutest/`。`--clean` で削除済み）、`--save-state` による `.pytest-results/`、
`$TMPDIR` 配下の `pytest-embedded` log directory です。

### ケース 1: cache が悪さをしていそうなとき

狭い範囲から順に広げて、問題が消えた時点で止めるのが安全です。

```bash
# 1. この実行のみ。build path を作り直し、共有 cache はそのまま。
uv run pytest tests/my_app --clean

# 2. リポジトリ内の全 build directory。
#    build path は必ず <sketch_dir>/build/<profile> なので、sketch.yaml の位置から
#    正確に列挙できます。Python 側の build/ を巻き込む心配もありません。
find . -name sketch.yaml -not -path './.venv/*' -printf '%h/build\n' | xargs -r rm -rf

# 3. 共有の compile cache も含めて削除。ここは再生成されるだけで、再ダウンロードは発生しません。
rm -rf ~/.cache/arduino/cores ~/.cache/arduino/sketches
```

削除前に対象を確認したい場合は、`xargs` に繋がずに `find` だけを実行してください。

Windows の PowerShell では、2 の代わりに次を使います。

```powershell
Get-ChildItem -Recurse -Filter sketch.yaml | Where-Object FullName -notmatch '\\.venv\\' |
  ForEach-Object { Join-Path $_.DirectoryName build } | Where-Object { Test-Path $_ } |
  Remove-Item -Recurse -Force
```

`build/` は `.gitignore` に入れる対象ですが、`git clean -fdX` で消すのは避けてください。同じく ignore している `.env` も消えます。

### ケース 2: ディスク容量を空けたいとき

まず実際のサイズを確認します。directory ごとに桁が大きく違います。

```bash
du -sh ~/.arduino15/internal ~/.arduino15/staging ~/.arduino15/packages ~/.cache/arduino/*
```

```bash
# ダウンロード cache。純粋な cache なので、消しても再 install は不要です。
arduino-cli cache clean          # rm -rf ~/.arduino15/staging と同等

# build cache。
rm -rf ~/.cache/arduino/cores ~/.cache/arduino/sketches

# profile ごとの install。たいていここが圧倒的に大きくなります。
rm -rf ~/.arduino15/internal
```

この plugin のような profile ベースの運用では、`~/.arduino15/internal` が特に重要です。
`sketch.yaml` の profile 依存の組み合わせごとに隔離して install されるため、過去に profile から
参照した core version・toolchain version・library version がすべて並んで残ります。ESP32 の
toolchain は 1 つで約 2 GB あり、この directory が数十 GB に達するのは珍しくありません。
削除しても問題ありませんが、次回それぞれの profile を build する際に必要な分を再ダウンロードするので、
ダウンロード時間を許容できるタイミングで実行してください。

なお `arduino-cli cache clean` が消すのはダウンロードの staging directory だけです。
`~/.cache/arduino` 配下の build cache には効かないため、上記では別扱いにしています。

## log directory の結果 summary

`pytest-embedded` は serial log を `<tmpdir>/pytest-embedded/<UTC timestamp>/<テスト名>/dut.log` に出力します。
この plugin は同じ directory に結果ファイルを追加するため、`tree` や `ls` だけで結果が把握できます。

```text
/tmp/pytest-embedded/2026-07-30_08-03-16-959795/
├── ERROR-1_FAILED-1_PASSED-1_SKIPPED-1   # 中身は空。名前が件数を表す
├── SUMMARY.txt                           # 実行全体の summary（人が読む用）
├── summary.json                          # 同じ内容の機械可読版
├── test_diff/
│   ├── PASSED.txt                         # test id、所要時間、profile、log ファイル名
│   └── dut.log
└── test_memory/
    ├── FAILED.txt                         # 上記に加えて失敗内容
    └── dut.log
```

各テスト directory には `PASSED.txt`、`FAILED.txt`、`ERROR.txt`（setup/teardown 失敗。build や upload の失敗はここに出ます）、`SKIPPED.txt`、`XFAILED.txt`/`XPASSED.txt` のいずれか 1 つだけが置かれます。
失敗内容は末尾 32 KB で切り詰められます。完全な serial log は同じ directory の `dut.log` を参照してください。
DUT が生成されなかった実行では `pytest-embedded` が log directory を作らないため、これらのファイルも出力されません。

`--arduino-cli-no-log-summary` を指定すると、これらのファイルを出力しません。

`--arduino-test-artifact-dir` は ArduTest artifact の保存先 root を指定します。
既定値は `ardutest` で、pytest の `rootdir` からの相対 path として解決されます。
保存先 directory は artifact を保存する時点で自動生成され、artifact が発生しない実行では空 directory を作りません。

`--arduino-test-missing-config` は、ArduTest の必須 config が未指定だった場合の扱いを指定します。
既定値は `skip` です。未指定 config を pytest error にしたい場合は `error` を指定します。

`--upload-stall-timeout` は、指定した秒数（既定 300）のあいだ何も出力しない `arduino-cli upload` を、そこから起動したプロセスごと止めてテストを失敗にします。ESP32 の大きい sketch を 115200 baud で書き込むような何分もかかる upload は、進捗を出し続けるので止めません。書き込みの道具がこれより長く黙る場合は延ばしてください。
`--upload-timeout` は、出力の有無に関係なく upload 全体の時間を制限します（既定 1800 秒）。どちらも `0` で無効になります。
arduino-cli の一部の版（port が多い環境の 1.6.0 と 1.6.1 で確認）は、書き込みの道具を起動する前か終わった後に、port の discovery で永久に止まることがあります。
書き込みの道具がまだ起動しておらず、出力も 1 行もない場合だけ、1 回やり直し、止まったことを pytest の警告に出します。それ以外は、書き込みの途中かもしれないのでやり直しません。
制限時間は 1 回の upload ごとに数えます。hook `pytest_arduino_cli_upload` による書き込みには効きません。

`--device-lock` は、物理 DUT の process 間排他を制御します。
既定値は `auto` です。
`auto` では compile を先に完了させ、`/dev/ttyUSB0`、`/dev/ttyACM0`、`COM3` のような物理 serial port が解決できた場合に、upload 直前で device lock を待ちます。
lock は DUT を使い終わるまで保持されるため、テスト実行中の board に別 pytest process が新しい firmware を upload することを防ぎます。

device lock は profile ではなく、解決済みの物理 serial port を key にします。
port path は hash 化する前に symlink を解決するため、`/dev/serial/by-id/...` や `/dev/serial/by-path/...` を指定しても実体の `/dev/ttyUSB0` と同じ lock になります。
primary DUT の lock は primary upload の前に取得し、module teardown まで保持します。
peer DUT はそれぞれの解決済み port を使い、`peers` fixture が要求された時点で peer upload の前に決定的な順序で lock し、module teardown まで保持します。
`socket://...` target は通常 host process または TCP/IP DUT を表すため、既定では lock しません。
lock を無効化する場合は `--device-lock=off`、lock key が解決できない場合に失敗させたい場合は `--device-lock=required`、port 文字列が物理 device identity として安定しない特殊環境では `--device-lock-key=KEY` を使います。
どの port が 1 枚のボードに属するかを知っている plugin や `conftest.py` は、hook `pytest_arduino_cli_device_lock_key(config, port)` で、それらに同じ lock の名前を返します。同じ名前の port は、1 つのテストの中でも 1 つの lock を共有します（[SPEC.ja.md](SPEC.ja.md) 12.2）。
lock file は既定で user runtime/cache directory に置かれ、OS file lock を使う想定です。そのため、強制終了後に lock file が残っていても、それだけで device が lock され続けることはありません。
既定の lock directory は次の通りです。

- Windows: `%LOCALAPPDATA%\pytest-embedded-arduino-cli\locks`（fallback として `%APPDATA%`、さらに `~/AppData/Local`）
- Linux/macOS で `XDG_RUNTIME_DIR` がある場合: `$XDG_RUNTIME_DIR/pytest-embedded-arduino-cli/locks`
- Linux/macOS で `XDG_CACHE_HOME` がある場合: `$XDG_CACHE_HOME/pytest-embedded-arduino-cli/locks`
- Linux/macOS fallback: `~/.cache/pytest-embedded-arduino-cli/locks`

保存先を変更する場合は `--device-lock-dir=PATH` を使います。

実行時の制御には `pytest-embedded` 標準 option を使います。主なものは次です。

- `--port`
- `--flash-port`
- `--baud`
- `--embedded-services`

`pytest-embedded-serial` は通常依存に含めているため、実機テストで serial service を追加インストールなしで使えます。
`--embedded-services` を指定しない場合、この plugin は `serial` をデフォルトで有効化します。

uploadと実行時serial通信で同じportを使う場合は、`--port`だけを指定します。bootloaderとsketch実行時でportが異なるboardでは、upload先を`--flash-port`、実行時の接続先を`--port`として両方指定できます。

`arduino-cli upload`へ渡すportは次の順で解決します。

1. `--flash-port`
2. `--port`
3. `TEST_SERIAL_PORT_<PROFILE>`
4. `TEST_SERIAL_PORT`
5. `sketch.yaml` の `profiles.<PROFILE>.port`

実行時の接続先は、この並びから `--flash-port` を除いたものです。`--flash-port` は upload にしか使いません。`socket://...` の port は実行時の接続先で、`arduino-cli upload` には渡しません。

`<PROFILE>` は profile 名を大文字にし、`-` を `_` に置き換えたものです。`esp32-s3` と `esp32_s3` のように同じ変数になる profile 名や、`PEER_...` になる名前は設定エラーです。

`pytest` の引数解釈の都合で、`--port` や `--flash-port` のように path を受け取る option は、`--port=/dev/ttyUSB0` のように `=` 付きで書く方が安全です。
環境によっては `uv run pytest --port /dev/ttyUSB0` の形だと、その path を別の基準パスとして解釈してしまうことがあります。
必要なら `uv run pytest --rootdir . --port /dev/ttyUSB0` のように `--rootdir .` を明示しても構いません。

host 上で動く Arduino core など、TCP/IP 経由で DUT に接続する target では、`pytest-embedded-serial` / pyserial の URL 形式を使う方針です。
選択された `sketch.yaml` profile に `port: socket://localhost` が定義されている場合は、`--port=socket://localhost` を省略できます。

```bash
uv run pytest tests/my_app --profile host
```

`socket://localhost:56789` のように port 番号まで指定した場合は、その socket に直接接続します。
`socket://localhost` のように port 番号を省略した場合は、build 出力ディレクトリに生成される `*.host-arduino.json` から `port` を読み取り、`socket://localhost:<port>` として DUT に接続する想定です。
この解決では upload の標準出力ではなく、host-arduino の情報ファイルを優先して参照します。

```json
{
  "pid": 21228,
  "port": 56789
}
```

host 上の実行は、実機なしで純粋なロジックや serial protocol の簡易的な確認を行うための前段テストです。
実行結果は host machine の OS、gcc などの toolchain version、host Arduino core の `Serial` class 実装に影響されるため、実機上の動作を保証するものではありません。
実機依存の peripheral、timing、割り込み、メモリ配置、Flash/NVS、board 固有 API は実機で確認してください。
また、compile が通るかどうかも board core や platform ごとに差が出るため、本番で使う board profile での build test は別途実行することを推奨します。
`socket://...` port では、host Arduino core で 1 byte ずつ redirect されて極端に遅くなる挙動を避けるため、この plugin が serial read を chunk 化します。

platform によっては、runtime の console を素の serial port ではなく platform 自前の pluggable monitor で出します。その場合、この plugin は runtime の port を pyserial で開かず、`arduino-cli monitor -m <profile> -l <protocol> --quiet` 経由で読みます。切り替えは自動です。`arduino-cli compile --show-properties` に platform 自前の `pluggable_monitor.pattern.<protocol>` があるかで判定します（`builtin:serial-monitor` は数えません）。protocol は、素の path なら `serial`、platform の discovery が出す `wchlink://FBC18F0680B0` のような port なら scheme です。`socket://` は pyserial のままです。テストは `dut` と `peers` をそのまま使えます。monitor の設定は `--baud` ではなく、板の既定と `sketch.yaml` の profile の `port_config` から決まります。ESP32 や AVR のように builtin の serial monitor を使う板は、これまでどおり pyserial で開きます。詳しくは [SPEC.ja.md](SPEC.ja.md) の 13.9 を参照してください。

`arduino_cli_build_properties` fixture は、同じ展開済みの build properties を `dict` で返します。`runtime.tools.<tool>.path` などの値が要る conftest や plugin で使えます。

例:

```bash
export TEST_SERIAL_PORT_ESP32S3=/dev/ttyUSB1
uv run pytest tests/my_app --profile esp32s3
```

profile の解決順は次のとおりです。

1. `--profile` が指定されていればその profile を使う
2. そうでなければ、`sketch.yaml` に `default_profile` が定義されていればそれを使う
3. そうでなければ、`sketch.yaml` の profile が 1 つだけならそれを自動選択する
4. それ以外で profile が複数ある場合は、曖昧なためエラーになる

実運用では `--profile` を明示することを推奨します。
`--profile` を省略したい場合は、`sketch.yaml` に `default_profile` を定義してください。
profile が 1 つだけのときの自動選択は fallback としてサポートしていますが、通常の設定ではそれに依存しない方が明確です。

## peer DUT

primary / peer の複数 profile 実行と、build 前の適用条件判定は、[テストの応用: profile の組合せと適用条件](TESTING_ADVANCED.ja.md#profile-の組合せと適用条件)を参照してください。
新 option のない実行は、以下の単一 profile の解決規則を維持します。

追加 DUT が必要なテストでは、primary sketch と同じディレクトリ直下に `peer_<name>/` sketch ディレクトリを置きます。
primary sketch は従来通り `dut` として扱われ、peer sketch は `peers` fixture から参照できます。

```text
tests/
  my_app/
    sketch.yaml
    my_app.ino
    test_my_app.py
    peer_echo/
      sketch.yaml
      peer_echo.ino
```

```python
def test_with_peer(dut, peers):
    echo = peers["echo"]

    dut.expect_exact("MAIN_READY")
    echo.expect_exact("ECHO_READY")
```

peer DUT は `peers` fixture を要求したテストでだけ upload / connect されます。
`peer_*` ディレクトリが存在する場合、その sketch は primary upload より前に compile され、すべての compile が終わってから upload に進みます。
`peers` を要求すると、検出されたすべての peer DUT の upload / connect が有効化されます。
`peers["<name>"]` は、接続済み peer を参照するための mapping API です。

build と upload の順は固定です。

1. primary DUT を先に build する
2. peer DUT を peer 名順で build する
3. primary DUT を upload する

その後、`dut` と `peers` はテスト関数の引数に並べた順に用意されます。

- `dut` は primary DUT に接続する
- `peers` は peer DUT を peer 名順で upload し、接続する

`def test_x(dut, peers)` なら、primary に接続してから peer を upload します。`def test_x(peers, dut)` なら、peer の upload と接続が先です。

実機 serial では、reset や upload 直後に sketch が短時間だけ出力する起動メッセージを Python 側が取りこぼす可能性があります。
host Arduino core の socket 実行では問題になりにくいですが、実機テストでは起動時の出力に頼らず、sketch が応答するまで Python 側から問い合わせ直すことを推奨します。固定時間の待機は確実ではありません。port が開くまでの時間は PC の負荷で変わり、6 秒を超えた実測もあります。[テストの基本](TESTING_BASICS.ja.md#テストの最初は応答しない時間がある)を参照してください。

peer 設定のために `sketch.yaml` は拡張しません。
各 peer ディレクトリは、`.ino` と `sketch.yaml` を持つ通常の sketch ディレクトリです。

peer profile は次の順で解決します。

1. `--peer-profile <name>:<profile>`
2. `peer_<name>/sketch.yaml` の `default_profile`
3. 解決できなければ peer テストを skip

`--profile` は primary DUT 専用で、peer DUT には継承されません。
peer DUT では profile が 1 つだけでも自動選択しません。
`--peer-profile` なしで動かしたい peer では、その peer の `sketch.yaml` に `default_profile` を定義してください。

peer port は次の順で解決します。

1. `--peer-port <name>:<port>`
2. `TEST_SERIAL_PORT_PEER_<NAME>_<PROFILE>`
3. `TEST_SERIAL_PORT_PEER_<NAME>`
4. peer 側 `sketch.yaml` の `profiles.<PROFILE>.port`
5. 解決できなければ peer テストを skip

1 つのテストの 2 つの peer が同じ変数を読むこと（例えば profile `c` の `peer_a_b` と profile `b_c` の `peer_a`）は設定エラーです。

`--peer-profile` と `--peer-port` は複数回指定できます。
カンマ区切りではなく、peer ごとに option を 1 回ずつ指定します。

```bash
uv run pytest tests/my_app \
  --profile esp32 \
  --peer-profile echo:host \
  --peer-port echo:socket://localhost
```

compile-time define を渡したい場合は、sketch ディレクトリに `build_config.toml` を置きます。

```toml
[defines]
TEST_WIFI_SSID = "WIFI_SSID"
TEST_WIFI_PASSWORD = "WIFI_PASSWORD"

[flags]
PYTEST_BUILD = true
ENABLE_TEST_HOOKS = true
```

`[defines]` の左側は環境変数名、右側は C/C++ 側で使う define 名です。
例えば `TEST_WIFI_SSID` は compile 時に `-DWIFI_SSID="..."` に変換されます。
`[flags]` は値なし define 用です。
`true` の項目だけが `-DPYTEST_BUILD` のように渡され、`false` の項目は渡されません。

pytest を実行する前に値を設定します。

```bash
export TEST_WIFI_SSID=my-ssid
export TEST_WIFI_PASSWORD=my-password
uv run pytest tests/my_app --port=/dev/ttyACM0
```

これらの値は `uv run` の dotenv 読み込みでも渡せます。
`--env-file` は pytest ではなく `uv` の option なので、`pytest` より前に書きます。

```bash
uv run --env-file .env pytest tests/my_app --port=/dev/ttyACM0
```

環境変数が未設定でも、その define には空文字が渡されます。
未設定をどう扱うかは、テスト側または sketch 側で判断できます。
`PYTEST_BUILD` のようなテスト用 flag は plugin が自動では付与しません。
必要な project が `build_config.toml` の `[flags]` で明示してください。

**define で渡した値は秘密になりません。** `build/` の firmware と board の flash に残り、ビルドエラーに出るコマンドライン、シリアルのログ、テストの失敗メッセージ、レポートにも載ることがあります。完全には防げないので、次のようにしてください。

- 漏れても困らないテスト専用の値（テスト用の Wi-Fi など）を使う
- `build/` や実行結果のログ、レポートを、中身を確かめずに公開したり人に渡したりしない。GitHub Actions の Secrets はログ画面では伏せられますが、artifact としてアップロードしたファイルの中身は伏せられません
- 使い終わった board を手放すときは、flash を全消去する（[`06_erase_flash`](examples/06_erase_flash/README.ja.md)）

`dut` 経由で実行時に渡せば、define としては firmware に残りません。ただし、sketch が保存や表示をすれば、flash やログに残ります。

これらの defines/flags は `arduino-cli compile --build-property <property>=...` で渡され、plugin が空の投入先プロパティを自動選択します。まず `build.extra_flags`、次に `build.defines` を優先し、ESP32 の board option などで両方が埋まっている場合は `compiler.cpp.extra_flags` と `compiler.c.extra_flags` のような空の C/C++ compile flag property に fallback します。検出プローブを省いて約1秒速くしたい場合は、投入先を明示できます。

```toml
build_property = "build.defines"        # 全 profile 共通

[profiles.esp32]
build_property = "build.defines"        # profile 別の override
```

## verbosity とログ

コマンド表示には pytest 標準の verbosity を使います。

- `-v`
  - `arduino-cli compile` / `arduino-cli upload` の実行コマンドを表示
- `-vv`
  - 上記に加えて `cwd`、`sketch_dir`、`build_path`、`profile`、`port` なども表示

### シリアルログを最後まで残す

`dut.expect(...)` は pattern がマッチした時点で読み取りを終えるため、マッチした行の**後**にデバイスが送るバイトは `dut.log` に届く保証がなく、**行の途中で切れる**ことがあります。これはデバイス異常ではなく取り込みのタイミングの問題です。ログファイルとライブの `-s` コンソールは同じ流れから書かれており、close 時に流れ切らなかった末尾が落ちます。

plugin はシリアル close 時に受信バッファをベストエフォートでドレインするため、通常は `dut.log` が `-s` とほぼ同じところまで埋まります。ただし完全保証ではありません。末尾出力を確実に残したいときは:

- デバイスが最終行に終端マーカーを出し、それを `expect` する（読み取りが本当の終端まで伸びる）:

  ```python
  dut.expect_exact("=== END ===")
  ```

- もしくはテスト終了前に明示的にドレインする:

  ```python
  import pexpect

  dut.expect_exact("確認したい最後の行")
  dut.expect(pexpect.TIMEOUT, timeout=2)  # 残りを読み切る
  ```

なお `arduino_test.run()` は ArduTest の `RESULT` event で読み取りを止めるため、`RESULT` 後に出る `LOG` / tick 行は、あとからドレインしない限り収集されません。

## ArduTest fixture

この package には、別管理の Arduino 側 ArduTest ライブラリを使う sketch 向けの実験的な `arduino_test` fixture も含まれます。
ArduTest は sketch の `sketch.yaml` で宣言し、再現性のあるテストにするために library version もそこで固定する想定です。
細かい使い方は API と protocol が固まってから `examples/` に追加します。

```python
def test_board(arduino_test):
    arduino_test.run()
```

ArduTest 側が failed または error の結果を返した場合、`arduino_test.run()` が pytest の失敗として扱います。
収集した log、metric、artifact、metadata まで確認したい場合だけ、追加の assert を書きます。

現在の fixture は ArduTest protocol version `1` を使います。

固定値や test-local な ArduTest の値は fixture method で渡します。

```python
def test_sample_rate(arduino_test):
    arduino_test.set_capability("measurement.current")
    arduino_test.set_config("sample_rate", 1000)
    arduino_test.run("test_sample_rate")
```

実行する PC、接続先、実機環境、secret に依存する値は、環境変数、`.env`、CI variables で渡します。

## 例

最小のsketch、`sketch.yaml`、pytestファイルを自分のprojectに作る手順は [最初のテスト](FIRST_TEST.ja.md) にあります。このリポジトリでは同じhandshakeを使う `examples/01_basic` を実行できます。

```bash
uv run pytest examples/01_basic --profile=esp32 --port=/dev/ttyUSB0
```

目的別の一覧と必要な機材は [`examples/README.ja.md`](examples/README.ja.md) にあります。主なサンプル:

- `examples/01_basic`
  - 起動時の取りこぼしを避けるhandshakeを使った、最小のserial往復
  - `esp32` をデフォルト profile としつつ `uno` もサポートする
  - `TEST_SERIAL_PORT` と `TEST_SERIAL_PORT_<PROFILE>` による serial port 解決も含む
- `examples/02_env_define`
  - 環境変数から compile-time define を渡す例
  - ESP32 系 target 向けに、Wi-Fi を題材として `build_config.toml` を説明する
- `examples/03_dut_input`
  - `dut.write(...)` による serial 経由の実行時入力を示す
  - `esp32` と `uno` の両方で動く
- `examples/04_unity_basic`
  - ESP32 向けの最小 Unity テスト sketch を示す
- `examples/05_nvs_persistent`
  - ESP32 の `Preferences` / NVS が default では残ることを示す
  - ESP32 固有の永続領域を扱うため、非対応 profile は build 前に skip される
- `examples/06_erase_flash`
  - `EraseFlash=all` で ESP32 の永続データを upload 前に消去する例
  - `05_nvs_persistent` と対にして使う
- `examples/07_arduino_library_project`
  - `tests/` を `uv` ルートにした実プロジェクト向けの Arduino ライブラリ構成を示す
  - `run_wsl.sh` を含む実用的なテストワークスペース例
- `examples/08_arduino_ide_project`
  - `tests/` を `uv` ルートにした Arduino IDE 向け sketch プロジェクト構成を示す
  - ライブラリ分離できないコードを薄い wrapper `#include` で runner から参照する例
- `examples/09_host_arduino_core`
  - host machine 上で Arduino sketch をビルド・実行する board core の利用例
  - `sketch.yaml` の `port: socket://localhost` で、host 実行ファイルの TCP/IP 接続先へ接続する想定
  - 純粋なロジックや serial protocol の簡易確認向けで、実機テストや実 board profile の build test の代替ではない
- `examples/10_build_flags`
  - `build_config.toml` の `[flags]` で値なし compile-time define を渡す例
  - `PYTEST_BUILD` のようなテスト用 flag を project 側が明示する方法を示す
- `examples/11_ardutest`
  - ArduTest Arduino ライブラリと experimental な `arduino_test` fixture の最小例
  - protocol / API や artifact 保存の詳しい test は ArduTest 側の test suite を参照: https://github.com/tanakamasayuki/ArduTest/tree/main/tests

`examples/` 配下の実行方法は [examples/README.ja.md](https://github.com/tanakamasayuki/pytest-embedded-arduino-cli/blob/main/examples/README.ja.md) にまとめています。

## warning について

`PytestExperimentalApiWarning: record_xml_attribute is an experimental feature` が出ることがあります。

これはこの plugin ではなく `pytest-embedded` 由来の warning です。通常は無視して構いません。
気になる場合は `pyproject.toml` の `[tool.pytest.ini_options]` に warning filter を追加して抑制してください。書き方は [FAQ](TESTING_FAQ.ja.md#すべてのテストで-record_xml_attribute-の警告が出る) にあります。

## この plugin が目指していないもの

- `pytest-embedded-arduino` の drop-in replacement
- ESP 固有の flashing layer
- board 自動検出ツール

## 今後の拡張候補

- board family ごとの upload strategy
- artifact 探索の改善
- serial reset / monitor helper
- host Arduino core の TCP/IP 接続補助
- 同一 device 排他を超える device farm scheduling
- `fqbn` や sketch path の override

## リリース方法

このリポジトリは GitHub Actions ベースでリリースします。

リリース前に最低限やること:

- `CHANGELOG.md` の `## Unreleased` を更新する
- 必要ならローカルで `uv run pytest tests` を通しておく

リリース手順:

1. GitHub Actions を開く
2. `Release` workflow を手動実行する
3. version のどこを上げるかを `patch` / `minor` / `major` から選ぶ
4. PyPI に publish するかを選ぶ

workflow が行うこと:

- `pyproject.toml` と `src/pytest_embedded_arduino_cli/__init__.py` の version 更新
- `CHANGELOG.md` の `## Unreleased` を `## <version>` に反映
- テストとパッケージ build の実行
- release 用 commit と `v<version>` tag の作成
- GitHub Release の作成
- 必要に応じて PyPI への publish

PyPI publish は GitHub Actions の Trusted Publishing を前提にしています。
