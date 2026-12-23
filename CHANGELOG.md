# Changelog / 変更履歴

## Unreleased
- (EN) Examples: update `esp32:esp32` to 4.0.0.
- (JA) Examples: `esp32:esp32` を 4.0.0 に更新。
- (EN) Examples: follow the guides. Tests now ask until the sketch answers instead of relying on output printed once after boot, which was missed when the port was opened late or when opening it reset the board; values are read up to the end of the line, so `BOOT_COUNT 1` no longer accepts 12. `02_env_define` gains the `esp32s3` profile its README described, and its sketch starts over when joining the access point stalls.
- (JA) Examples: ガイドに沿うように見直し。起動後に 1 回だけ出す文字列に頼るのをやめ、sketch が応答するまでテストから問い合わせるようにした。これまでは、port を開くのが遅いときや、開くとリセットされる board で取りこぼしていた。値は行末まで読むようにし、`BOOT_COUNT 1` が 12 でも通る問題をなくした。`02_env_define` に、README で説明していた `esp32s3` profile を追加し、Wi-Fi の接続が進まないときは sketch が接続をやり直すようにした。
- (EN) Docs: recommend asking from pytest on real hardware; repeating `READY` in the sketch is not enough on boards that reset when the port is opened.
- (JA) Docs: 実機では pytest から問い合わせる方法を推奨。port を開くとリセットされる board では、sketch が `READY` を繰り返すだけでは足りない。
- (EN) Docs: explain where values passed as defines can leak (`build/`, flash, logs, reports), and to use test-only values.
- (JA) Docs: define で渡した値が漏れうる場所（`build/`、flash、ログ、レポート）と、テスト専用の値を使うことを説明。
- (EN) Docs: update the GitHub Actions versions in the workflow samples to those running on Node.js 24.
- (JA) Docs: ワークフローの例の GitHub Actions を、Node.js 24 で動く版に更新。

## 1.14.0
- (EN) Stop an `arduino-cli upload` that hangs, with all its child processes, and fail the test instead of blocking pytest and the device lock forever; arduino-cli 1.6.0 and 1.6.1 can hang in port discovery. `--upload-stall-timeout=SECONDS` (default 300) limits the time without output, so a slow upload that keeps printing its progress is not stopped, and `--upload-timeout=SECONDS` (default 1800) limits the whole upload; `0` disables either. If the upload tool had not started, the upload is retried once with a pytest warning. Adds a dependency on `psutil`.
- (JA) 固まった `arduino-cli upload` を子プロセスごと止めてテストを失敗にし、pytest と device lock が永久に止まらないようにした。arduino-cli 1.6.0 と 1.6.1 は port の discovery で固まることがある。`--upload-stall-timeout=SECONDS`（既定 300）は出力のない時間を制限し、遅くても進捗を出し続ける upload は止めない。`--upload-timeout=SECONDS`（既定 1800）は upload 全体の時間を制限する。どちらも `0` で無効。書き込みの道具が起動していなかった場合は、pytest の警告を出して 1 回やり直す。依存に `psutil` を追加。

## 1.13.0
- (EN) Docs: show how to check from `summary.json` that required combinations passed (an all-skipped run exits with 0), and how to rerun the `unfinished` items after a stop.
- (JA) Docs: 必須の組が通ったかを `summary.json` で確かめる方法（全件 skip でも終了値は 0）と、中断後に `unfinished` の item を流し直す方法を追加。
- (EN) Fix `pytest -n` (pytest-xdist) stopping with an INTERNALERROR: the plugin put the `pytest.Config` on every test report, which a worker cannot send to the controller. Nothing read it; it is no longer set.
- (JA) `pytest -n`（pytest-xdist）が INTERNALERROR で止まるのを直した。plugin がテストの報告ごとに `pytest.Config` を付けていて、worker から controller へ送れなかった。読む所はなかったので、付けないようにした。

## 1.12.0
- (EN) Add the `pytest_arduino_cli_upload(config, role, port, profile, fqbn, sketch_dir, build_path)` hook. A plugin that writes the build itself, through a route the platform's upload tool does not reach, returns `True` and the plugin skips `arduino-cli upload`; `None` keeps `arduino-cli upload`. Called for the primary and each peer, inside the device lock, only when the run mode uploads; the upload log names the implementation that took it.
- (JA) hook `pytest_arduino_cli_upload(config, role, port, profile, fqbn, sketch_dir, build_path)` を追加。platform の書き込みの道具が届かない経路で plugin が自分で書き込んだら `True` を返し、`arduino-cli upload` を実行しない。`None` なら `arduino-cli upload` のまま。primary と各 peer について、device lock の中で、upload する run mode のときだけ呼ぶ。upload のログに、引き受けた実装を出す。
- (EN) Add the `arduino_combination` fixture: the test's `ArduinoCombination` (the same value `pytest_arduino_cli_skip_reason` receives), or `None` without an Arduino sketch.
- (JA) fixture `arduino_combination` を追加。そのテストの `ArduinoCombination`（`pytest_arduino_cli_skip_reason` が受け取るのと同じ値）を返し、Arduino sketch がなければ `None`。
- (EN) `pytest_arduino_cli_device_lock_key` now names the lock to take when using a port, and ports that return the same name share one lock, also within one test (two ports of one board, or a peer on the primary's board, or the primary's `--device-lock-key`). One port in two roles is still refused, now judged by the port itself rather than the lock name, also outside combination runs (usage error).
- (JA) `pytest_arduino_cli_device_lock_key` は、その port を使うときに取る lock の名前を返すものとし、同じ名前を返す port は 1 つのテストの中でも 1 つの lock を共有するようにした（1 枚のボードの 2 つの口、primary のボードに載る peer、primary の `--device-lock-key`）。1 つの port を 2 つの役に使う設定は、lock の名前ではなく port 自体で判定し、組合せ実行以外でも引き続き断る（usage error）。
- (EN) Fix stale builds after a `sketch.yaml` profile change: when the build path was last compiled from a different profile entry (such as a library version), compile with `--clean`. arduino-cli otherwise kept sketch objects built against the old library's headers and failed to link them with the new one. The profile is recorded in `.arduino-cli-profile.json` in the build path; existing build paths are cleaned once.
- (JA) `sketch.yaml` の profile を変えた後に古い build が残る不具合を修正。build path を前に compile したときと profile の内容（library の版など）が違えば、`--clean` を付けて compile する。これまでは、古い library の header で作った sketch の object を arduino-cli が使い回し、新しい library との link に失敗していた。profile の内容は build path の `.arduino-cli-profile.json` に記録する。既存の build path は 1 回だけ clean される。
- (EN) Fix `pytest --fixtures` stopping with INTERNALERROR (`'<' not supported between instances of 'FixtureDef'`) on pytest 9.2. `app_path`, `build_dir`, `skip_autoflash`, and `test_case_name` were registered twice from the same module; each is now registered once.
- (JA) pytest 9.2 で `pytest --fixtures` が INTERNALERROR（`'<' not supported between instances of 'FixtureDef'`）で止まる不具合を修正。`app_path`、`build_dir`、`skip_autoflash`、`test_case_name` が同じモジュールから 2 回ずつ登録されていたのを、1 回にした。
- (EN) Examples: update `lang-ship:host` to 1.8.0.
- (JA) Examples: `lang-ship:host` を 1.8.0 に更新。

## 1.11.1
- (EN) Fix the pytest 9.2 `PytestWarning` "fixture ... is wrapped by @staticmethod above @pytest.fixture" for `app_path`, `build_dir`, `skip_autoflash`, and `test_case_name`. The overrides of the pytest-embedded fixtures are still registered after pytest-embedded.
- (JA) pytest 9.2 で `app_path`、`build_dir`、`skip_autoflash`、`test_case_name` に出ていた `PytestWarning`「fixture ... is wrapped by @staticmethod above @pytest.fixture」を修正。pytest-embedded の fixture を上書きする登録は、引き続き pytest-embedded の後に行う。

## 1.11.0
- (EN) Add the `pytest_arduino_cli_device_lock_key(config, port)` hook. A plugin returns the device identity of a primary or peer port, such as one key for every slot and route of a probe, and the device lock and duplicate-device check use it. `None` keeps the port-string key; `--device-lock-key` still overrides the primary.
- (JA) hook `pytest_arduino_cli_device_lock_key(config, port)` を追加。plugin が primary / peer の port の device の同一性（probe の口や経路によらず 1 つの key など）を返し、device lock と device 重複の検査がそれを使う。`None` なら port の文字列の key のまま。primary は引き続き `--device-lock-key` が優先する。

## 1.10.0
- (EN) Add `--combo primary=PROFILE,PEER=PROFILE` to run only listed primary/peer pairs, for setups where wiring fixes the partner. Repeat it to list more pairs, or name pairs in the `arduino_combos` ini setting and select them with `--combo NAME` / `--combo all`. A pair that does not fit a sketch generates no item; a test no pair fits keeps one `combo=none` skip. `--profiles` / `--peer-profiles` stay for products.
- (JA) 結線で相手が決まる構成向けに、列挙した primary / peer の組だけを実行する `--combo primary=PROFILE,PEER=PROFILE` を追加。繰り返し指定でき、ini 設定 `arduino_combos` に名前付きで書いて `--combo NAME` / `--combo all` で選べる。sketch に当てはまらない組は item を作らず、どの組も当てはまらないテストは `combo=none` の skip を 1 件残す。直積には引き続き `--profiles` / `--peer-profiles` を使う。
- (EN) Add the `arduino_reset_dirs` ini setting: the listed directories are removed from each test directory and its `peer_*` directories before every test, before any sketch starts. It replaces the common `output/`-wiping `conftest.py`. Paths must be relative; symlinks are refused.
- (JA) ini 設定 `arduino_reset_dirs` を追加。指定したディレクトリを、各テストの前（sketch の起動前）にテストディレクトリと `peer_*` ディレクトリから削除する。よくある `output/` 削除の `conftest.py` を置き換える。相対パスのみで、symlink は削除しない。
- (EN) Docs: recommend uv with `tests/pyproject.toml` and no `pytest.ini`; add a PowerShell command for removing build directories; fix the stale `examples/pytest.ini` reference and the FAQ claim that the plugin adds no hooks.
- (JA) Docs: uv と `tests/pyproject.toml` を推奨し、`pytest.ini` は置かないことを明記。build ディレクトリ削除の PowerShell 版を追加。存在しない `examples/pytest.ini` への言及と、plugin が hook を追加していないという FAQ の古い記述を修正。

## 1.9.0
- (EN) Add opt-in `--profiles` / `--peer-profiles` list and `all` execution, with separate item IDs, DUT lifecycles, logs, artifacts, and verification state. Missing ports and duplicate physical devices skip before compilation; hardware execution remains sequential.
- (JA) `--profiles` / `--peer-profiles` の list・`all` による明示的な組合せ実行を追加。item ID、DUT lifecycle、log、artifact、検証状態を分離。port 未設定・物理 device 重複は compile 前に skip し、実機は逐次実行する。
- (EN) Add the collection-time `arduino_skip_if(predicate, reason=...)` marker and scoped `pytest_arduino_cli_skip_reason(item, combination)` hook. Invalid predicates are errors, restrictions accumulate, and collect-only shows applicability skips without building or deleting artifacts.
- (JA) 収集時に評価する `arduino_skip_if(predicate, reason=...)` マーカーと、適用範囲に従う `pytest_arduino_cli_skip_reason(item, combination)` フックを追加。判定の記述ミスは error、制限は加算とし、collect-only では build・artifact 削除をせず適用条件による skip を表示する。
- (EN) Docs: add EMULATOR.md, an evaluation of Espressif's esp-emu as a stand-in for hardware tests. It is not adopted, `pytest-embedded-espemu` does not work with Arduino builds, and an unsupported `conftest.py` recipe is included for trying it. Linked from the FAQ.
- (JA) Docs: Espressif の esp-emu を実機テストの代わりに使えるか評価した EMULATOR.md を追加。採用は見送り、`pytest-embedded-espemu` は Arduino のビルドでは使えないこと、試すためのサポート対象外の `conftest.py` のレシピを記載。FAQ からリンク。

## 1.8.0
- (EN) Use `profiles.<profile>.port` from `sketch.yaml` as the last fallback for the runtime and upload port of the primary and peer DUTs, not only `socket://` URLs. A peer whose `sketch.yaml` names a port is now uploaded instead of skipped.
- (JA) `sketch.yaml` の `profiles.<profile>.port` を、`socket://` の URL に限らず、primary と peer の runtime / upload の port の最後の候補として使うように変更。`sketch.yaml` に port を書いた peer は、skip ではなく upload されるようになる。
- (EN) Reject ambiguous port variables as configuration errors: profiles whose names normalize to the same variable (`esp32-s3` and `esp32_s3`), profile names that normalize to `PEER_...`, and peers of one test that would read the same `TEST_SERIAL_PORT_PEER_...` variable.
- (JA) port 変数が曖昧になる構成を設定エラーにする。正規化すると同じ変数になる profile 名（`esp32-s3` と `esp32_s3`）、`PEER_...` になる profile 名、1 つのテストで同じ `TEST_SERIAL_PORT_PEER_...` を読む peer。
- (EN) `--flash-port` is no longer used as the runtime port. With `--flash-port` alone, the runtime port is resolved from the environment variables and `sketch.yaml`.
- (JA) `--flash-port` を runtime の port として使わないように変更。`--flash-port` だけを指定したとき、runtime の port は環境変数と `sketch.yaml` から解決する。
- (EN) Export `MonitorTarget` and `is_monitor_url` from `pytest_embedded_arduino_cli` as public API; parse `arduinomonitor://` ports with `MonitorTarget.from_url` instead of slicing the string.
- (JA) `MonitorTarget` と `is_monitor_url` を `pytest_embedded_arduino_cli` の公開 API にする。`arduinomonitor://` の port は、文字列を切り出さず `MonitorTarget.from_url` で解く。
- (EN) Require `pytest-embedded` and `pytest-embedded-serial` 2.8 or later.
- (JA) `pytest-embedded` と `pytest-embedded-serial` の 2.8 以降を必須にする。
- (EN) SPEC: document what the plugin promises about `sketch.yaml`, the public API, the device lock key for URL ports, the `--clean` roles, and the `*.host-arduino.json` contract.
- (JA) SPEC: `sketch.yaml` について約束すること、公開 API、URL の port の device lock key、`--clean` の役割、`*.host-arduino.json` の契約を明文化。

## 1.7.1
- (EN) Route runtime ports written as `<scheme>://...`, such as `wchlink://...` or `oep://...` from a platform's pluggable discovery, through `arduino-cli monitor -l <scheme>` when the platform has its own monitor for that protocol. They were handed to pyserial and failed with `invalid URL, protocol 'wchlink' not known`. `socket://` and other URLs without such a monitor stay with pyserial.
- (JA) platform の pluggable discovery が出す `wchlink://...` や `oep://...` のような `<scheme>://...` の runtime port を、platform がその protocol の自前の monitor を持つとき `arduino-cli monitor -l <scheme>` 経由にするよう修正。これまでは pyserial に渡され、`invalid URL, protocol 'wchlink' not known` で失敗していた。`socket://` と、そうした monitor の無い URL は pyserial のまま。

## 1.7.0
- (EN) Read the runtime port through `arduino-cli monitor` when the profile's platform brings its own pluggable monitor for `serial`, so `dut` and `peers` see what that monitor delivers. The switch is automatic; boards on the built-in serial monitor are unchanged. Add the `arduino_cli_build_properties` fixture, which returns the expanded `--show-properties` result.
- (JA) profile の platform が `serial` 用の自前の pluggable monitor を持つとき、runtime の port を `arduino-cli monitor` 経由で読むように変更。`dut` と `peers` は、その monitor が出すものを受ける。切り替えは自動で、builtin の serial monitor を使う板は変わらない。展開済みの `--show-properties` の結果を返す `arduino_cli_build_properties` fixture を追加。
- (EN) Correct the documented startup order of peer DUTs: after the primary upload, `dut` and `peers` are set up in the order the test function lists them, not peers first.
- (JA) peer DUT の起動順の記述を訂正。primary の upload の後、`dut` と `peers` はテスト関数の引数に並べた順に用意される（peers が先とは限らない）。
- (EN) Add a concise README Quick Start and a detailed physical-board first-test guide, add a no-hardware host-core path, connect the guides to purpose-based local examples, and expand the symptom-first FAQ.
- (JA) READMEの簡潔なQuick Startと、実機で詳しく学ぶ最初のtestガイドを追加。実機なしのhost core経路、ガイドと目的別exampleの相互リンク、症状から引くFAQも整備。
- (EN) Docs: maintain the versions pinned in `sketch.yaml` with Arduino Sketch Tool, with `validate` in per-push CI and a scheduled, never-committing workflow that builds on the latest versions and opens an issue on failure.
- (JA) ドキュメント: Arduino Sketch Tool で `sketch.yaml` の固定版を保守する手順を追加。毎 push の CI での `validate` と、コミットせずに最新版でビルドし、失敗時に issue を作る定期 workflow を説明。

## 1.6.0
- (EN) Add testing guides: Testing Basics, Advanced Testing, and Example Projects, all linked from the README.
- (JA) テストガイドを追加。テストの基本、テストの応用、実例集。いずれも README からリンク。

## 1.5.1 (withdrawn / 取り消し)
## 1.5.0 (withdrawn / 取り消し)
> (EN) Removed from PyPI and not installable. A project pinning `>=1.5.0` or `>=1.5.1` cannot resolve it and should move to `>=1.6.0`; leftover `arduino_cli_dut_*` ini keys now only produce an `Unknown config option` warning. The reserved DUT lifecycle commands these versions introduced were reverted; clean devices up with a fixture in a test file or a `conftest.py` instead, as described in the testing guides.
>
> (JA) PyPI から削除済みで、インストールできません。`>=1.5.0` や `>=1.5.1` を pin しているプロジェクトは解決できないため、`>=1.6.0` へ上げてください。残った `arduino_cli_dut_*` の ini キーは `Unknown config option` の warning が出るだけになります。これらが追加した DUT ライフサイクル予約コマンドは撤回しました。device の掃除はテストファイルか `conftest.py` の fixture で行ってください。詳細はテストガイドにあります。

## 1.4.1
- (EN) Resolve device lock keys through symlinks, so `/dev/serial/by-id/...` and `/dev/serial/by-path/...` aliases lock the same physical device as the underlying `/dev/ttyUSB*` node. Non-path keys (`COM3`, `--device-lock-key` labels) are unchanged.
- (JA) device lock key の symlink を解決するように変更。`/dev/serial/by-id/...` や `/dev/serial/by-path/...` を指定しても実体の `/dev/ttyUSB*` と同じ device として排他制御される。path でない key（`COM3` や `--device-lock-key` の label）は従来どおり。

## 1.4.0
- (EN) Write result files into the `pytest-embedded` log directory: one `PASSED.txt`/`FAILED.txt`/`ERROR.txt`/`SKIPPED.txt`/`XFAILED.txt`/`XPASSED.txt` per test directory, a zero-byte root marker whose name carries the counts (e.g. `FAILED-2_PASSED-7`), plus `SUMMARY.txt` and `summary.json`. Disable with `--arduino-cli-no-log-summary`.
- (JA) `pytest-embedded` の log directory に結果ファイルを出力。各テスト directory に `PASSED.txt`/`FAILED.txt`/`ERROR.txt`/`SKIPPED.txt`/`XFAILED.txt`/`XPASSED.txt` のいずれか 1 つ、root には件数を名前に持つ 0 byte の marker（例: `FAILED-2_PASSED-7`）、加えて `SUMMARY.txt` と `summary.json` を出力。`--arduino-cli-no-log-summary` で無効化可能。

## 1.3.3
- (EN) Compile detected peer DUT sketches before primary upload so all compile work completes before any upload begins; peer upload/connect still only runs when the `peers` fixture is requested.
- (JA) 検出された peer DUT sketch を primary upload 前に compile し、すべての compile が終わってから upload に進むように変更。peer の upload / connect は引き続き `peers` fixture が要求された場合のみ実行。

## 1.3.2
- (EN) Keep the primary DUT device lock in the module-level lock manager so it remains held during test execution and is released at module teardown.
- (JA) primary DUT の device lock を module-level lock manager で保持し、テスト実行中も解放せず module teardown で解放するように修正。

## 1.3.1
- (EN) Fix peer DUT device locks so they are held until module teardown instead of being released at the end of the `peers` fixture call.
- (JA) peer DUT の device lock が `peers` fixture 呼び出し終了時に解放されず、module teardown まで保持されるように修正。
- (EN) Document the default device lock directory resolution order and how to override it with `--device-lock-dir`.
- (JA) device lock directory の既定解決順と、`--device-lock-dir` による上書き方法をドキュメントに追記。

## 1.3.0
- (EN) Add device locking for physical serial DUTs. The default `--device-lock=auto` lets builds run first, then waits before upload and holds each lock until that DUT use finishes; peer DUTs are locked by their resolved serial ports when the `peers` fixture is requested, and `socket://...` targets are left unlocked by default.
- (JA) 物理 serial DUT 向けの device lock を追加。既定値の `--device-lock=auto` では build を先に実行し、upload 直前で待機して各 DUT の利用終了まで lock を保持する。peer DUT は `peers` fixture が要求された時点で解決済み serial port により lock し、`socket://...` target は既定では lock しない。
- (EN) Add `--device-lock-timeout`, `--device-lock-dir`, and `--device-lock-key` options, and use OS file locking via `portalocker` so leftover lock files after forced termination do not keep devices locked by themselves.
- (JA) `--device-lock-timeout`、`--device-lock-dir`、`--device-lock-key` option を追加。`portalocker` による OS file lock を使うため、強制終了後に lock file が残っても、それだけで device が lock され続けることはない。

## 1.2.2
- (EN) Fall back to empty C/C++ compile properties (`compiler.cpp.extra_flags` and `compiler.c.extra_flags`) when auto-selecting the `build_config.toml` injection target, so ESP32 boards that populate both `build.extra_flags` and `build.defines` (for example PSRAM-enabled boards) no longer fail detection.
- (JA) `build_config.toml` の注入先自動選択で、`build.extra_flags` と `build.defines` の両方が埋まっている ESP32 board（PSRAM 有効 board など）向けに、空の C/C++ compile property（`compiler.cpp.extra_flags` / `compiler.c.extra_flags`）へ fallback するように変更。

## 1.2.1
- (EN) Drain any remaining received serial bytes when the connection closes, so `dut.log` is not cut mid-line and reaches roughly `-s` console completeness (best-effort, not a full guarantee). Document how to capture the full trailing output deterministically (device end marker or a `pexpect.TIMEOUT` drain).
- (JA) シリアル接続を閉じる際に受信済みの残りバイトをドレインし、`dut.log` が行の途中で切れず `-s` コンソール相当まで埋まるように改善（ベストエフォートで完全保証ではない）。末尾出力を確実に残す方法（終端マーカー / `pexpect.TIMEOUT` ドレイン）も README に追記。

## 1.2.0
- (EN) Auto-select the `--build-property` target for `build_config.toml` defines/flags by probing `arduino-cli compile --show-properties`: use `build.extra_flags` when empty (host / AVR) and `build.defines` on ESP32, instead of overwriting ESP32's platform-populated `build.extra_flags`. Fail with a clear error when no candidate is empty.
- (JA) `build_config.toml` の defines/flags を渡す `--build-property` の対象を `arduino-cli compile --show-properties` の検査で自動選択。空なら `build.extra_flags`（host / AVR）、ESP32 では platform が値を入れた `build.extra_flags` を上書きせず `build.defines` を使用。どの候補も空でない場合は明確なエラーで停止。
- (EN) Add a `build_property` override in `build_config.toml` (top-level and per-profile `[profiles.<name>].build_property`) to pin the injection target and skip the detection probe.
- (JA) 注入先を固定して検出プローブを省ける `build_property` override を `build_config.toml` に追加（トップレベルおよび profile 別 `[profiles.<name>].build_property`）。

## 1.1.7
- (EN) Add `arduino_test.reset()`, which sends the protocol `RESET_STATE` command, discards the cached test list, and re-synchronizes with `HELLO` on the next run.
- (JA) protocol の `RESET_STATE` を送信し、キャッシュした test 一覧を破棄して次回実行時に `HELLO` で再同期する `arduino_test.reset()` を追加。
- (EN) Add `ArduTestResult.duration`, a host-measured wall-clock time from `RUN` to `RESULT` (approximate; includes serial round-trip latency; `None` for skipped tests).
- (JA) `RUN` から `RESULT` までを host 側の壁時計時間で計測する `ArduTestResult.duration` を追加（概算で serial 往復遅延を含む。skip 時は `None`）。
- (EN) Add `ArduTestResult.artifact_files` and `arduino_test.artifact_files`, a unified accessor that lists both text and binary artifacts with filename, content type, `binary` flag, and saved path.
- (JA) text / binary 両方の artifact を、ファイル名・content type・`binary` flag・保存パス付きで列挙する統合アクセサ `ArduTestResult.artifact_files` / `arduino_test.artifact_files` を追加。
- (EN) Verify the device protocol version during `HELLO` and abort with an error on mismatch; record `device_protocol_version`, `device_library`, and `device_library_version` on the session.
- (JA) `HELLO` 時に device の protocol version を検証し、不一致ならエラーで中止。session に `device_protocol_version` / `device_library` / `device_library_version` を記録するように変更。

## 1.1.6
- (EN) Sort per-profile `tests` entries in `state.json` by pytest nodeid when saving.
- (JA) `state.json` 保存時に profile ごとの `tests` entry を pytest nodeid 順に並べるように変更。

## 1.1.5
- (EN) Add `--save-state` and `--save-state-dir` options to save test verification state to `state.json` for local development. State is recorded per profile with per-test timestamps. For peer tests, only the primary DUT state is recorded. Feature is disabled by default.
- (JA) ローカル開発用にテストの検証状態を `state.json` に記録する `--save-state` と `--save-state-dir` option を追加。Profile ごと、test ごとのタイムスタンプを記録。peer test では primary DUT のみ記録。既定値は無効。

## 1.1.4
- (EN) Fix peer DUT sending failure
- (JA) peer DUT に送信できなかったのを修正

## 1.1.3
- (EN) Add peer DUT support through `peer_<name>` sketch directories, the `peers` fixture, and per-peer `--peer-profile` / `--peer-port` options.
- (JA) `peer_<name>` sketch directory、`peers` fixture、peer ごとの `--peer-profile` / `--peer-port` option による peer DUT 対応を追加。
- (EN) Add `examples/12_peer_host_core` as a minimal host Arduino core peer DUT example without DUT-to-DUT communication.
- (JA) DUT 間通信を行わない最小の host Arduino core peer DUT 例として `examples/12_peer_host_core` を追加。
- (EN) Avoid completing peer `socket://` runtime ports in `--run-mode=build`, because upload has not generated host Arduino port metadata yet.
- (JA) `--run-mode=build` では upload 前で host Arduino の port 情報が未生成のため、peer の `socket://` runtime port 補完を行わないように修正。

## 1.1.2
- (EN) Add `arduino_test.set_config()` and `arduino_test.set_capability()` for fixed test-local ArduTest config and capability values without environment patching.
- (JA) 環境変数の patch なしで test-local な ArduTest config / capability 固定値を渡せる `arduino_test.set_config()` と `arduino_test.set_capability()` を追加。
- (EN) Add `--arduino-test-missing-config=skip|error` to choose whether missing required ArduTest config skips tests or raises an error.
- (JA) ArduTest の必須 config が未指定だった場合に test を skip するか error にするかを選べる `--arduino-test-missing-config=skip|error` を追加。
- (EN) Add `--arduino-test-artifact-dir` for ArduTest artifact output, defaulting to `ardutest` under pytest `rootdir`, with lazy directory creation and `--clean` removal.
- (JA) ArduTest artifact の保存先を指定する `--arduino-test-artifact-dir` を追加。既定値は pytest `rootdir` 配下の `ardutest` とし、保存時のみ directory を作成し、`--clean` 時に削除するように変更。
- (EN) Save ArduTest `ARTIFACT_BINARY` payloads as raw bytes without Base64 decoding, alongside existing text artifact saving.
- (JA) ArduTest の `ARTIFACT_BINARY` payload を Base64 ではなく raw bytes のまま保存するようにし、既存の text artifact 保存と併せて扱うように変更。

## 1.1.1
- (EN) Add pytest `--clean` option and pass it through to `arduino-cli compile --clean`.
- (JA) pytest の `--clean` option を追加し、`arduino-cli compile --clean` として渡すように変更。
- (EN) Add experimental `arduino_test` fixture support for sketches that declare the separate ArduTest Arduino library in `sketch.yaml`, including test listing, requirement/config handling, logs, metrics, text artifacts, and assertion failure collection.
- (JA) `sketch.yaml` で別管理の ArduTest Arduino ライブラリを宣言する sketch 向けに、実験的な `arduino_test` fixture を追加し、test 一覧取得、requirement/config 処理、log、metric、text artifact、assertion failure の収集に対応。
- (EN) Add `examples/11_ardutest` with split basic and metadata/config examples for the experimental `arduino_test` fixture.
- (JA) experimental な `arduino_test` fixture 向けに、basic と metadata/config を分けた `examples/11_ardutest` を追加。
- (EN) Update ArduTest protocol handling to use length-prefixed payloads for logs, text artifacts, failures, and protocol errors.
- (JA) ArduTest protocol の log、text artifact、failure、protocol error を length-prefixed payload 形式で扱うように更新。
- (EN) Batch `socket://` serial reads for host Arduino core runs to avoid very slow one-byte-at-a-time redirect behavior.
- (JA) host Arduino core の `socket://` 実行で 1 byte ずつ redirect されて遅くなる問題を避けるため、serial read を chunk 化。
- (EN) Reset internally completed host socket ports for each sketch so multi-sketch runs do not reuse the previous runtime port.
- (JA) 複数 sketch の実行で前の runtime port を再利用しないよう、内部補完した host socket port を sketch ごとにリセットするように修正。
- (EN) Auto-resolve host socket ports from `profiles.<profile>.port` in `sketch.yaml` when no CLI or environment port is specified.
- (JA) CLI または環境変数で port が未指定の場合に、`sketch.yaml` の `profiles.<profile>.port` から host socket port を自動解決するように変更。
- (EN) Add `examples/09_host_arduino_core` for host-machine Arduino core smoke tests with socket port auto-completion.
- (JA) host machine 上で Arduino core を実行する smoke test 例として、socket port の自動補完を含む `examples/09_host_arduino_core` を追加。
- (EN) Add `[flags]` support in `build_config.toml` for value-less compile-time defines and add `examples/10_build_flags`.
- (JA) `build_config.toml` の `[flags]` で値なし compile-time define を渡せるようにし、`examples/10_build_flags` を追加。

## 1.1.0
- (EN) Skip unsupported `--profile` values before build by treating profiles listed in `sketch.yaml` as the supported set for each sketch.
- (JA) `sketch.yaml` に定義された profile を各 sketch の対応 profile とみなし、未対応の `--profile` は build 前に skip するように変更。
- (EN) Expanded and reorganized `examples/` and related documentation, including basic usage samples, persistence / erase behavior, Unity-based testing, and independent project examples for both Arduino library-style and Arduino IDE-style layouts.
- (JA) `examples/` と関連ドキュメントを拡充・整理し、基本的な使い方のサンプル、永続領域と erase 挙動、Unity ベースのテストに加えて、Arduino ライブラリ形式と Arduino IDE 向け sketch 形式の独立した実プロジェクト例を追加・再構成。

## 1.0.0
- (EN) Changed README language links to absolute GitHub URLs to avoid 404 on PyPI.
- (JA) PyPI 上で 404 にならないよう、README の言語切り替えリンクを GitHub 絶対 URL に変更。

## 0.2.0
- (EN) Initial release.
- (JA) 初期リリース。
