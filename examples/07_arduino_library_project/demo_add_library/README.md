# demo_add_library

[日本語版 (Japanese)](README.ja.md)

This is a small Arduino library project used as a realistic test layout example.

Project root:

- `library.properties`
- `src/`
- `tests/`
- `.gitignore`

Test root:

- `tests/pyproject.toml`
- `tests/.env.example`
- `tests/run_wsl.sh`

`tests/pyproject.toml` defines the `uv` workspace used for this test setup.
This example also adds `pytest-html` as a regular dependency.
The tests can run without it, but it is useful in practice because it produces an HTML report as `report.html`.

`PYTEST_ADDOPTS` in `tests/.env.example` turns on that HTML report.
`tests/pyproject.toml` also ignores a warning from `pytest-embedded` that is usually not meaningful in day-to-day use.

The project-root `.gitignore` ignores Python local files, generated test results, the HTML report, and common caches, and adds `tests/**/build/` for per-runner Arduino CLI build output in this layout.
`uv.lock` is not ignored: commit it in a real project so that the environment can be reproduced. It is absent here only because this repository ignores it.

Run commands from `tests/`.

Example:

```bash
cd examples/07_arduino_library_project/demo_add_library/tests
cp .env.example .env
uv run --env-file .env pytest basic_runner --profile esp32 --port=/dev/ttyUSB0
```

The `basic_runner` sketch uses the library directly.

Each runner keeps its own `sketch.yaml` next to the `.ino` file.
In this example, `sketch.yaml` points back to the library root with `libraries: - dir: ../../`.

## run_wsl.sh

`run_wsl.sh` is an example script for building in WSL while performing upload and test on the Windows side.

- Build can be noticeably faster in WSL than in a native Windows environment
- Serial port handling is often simpler on Windows, so this example keeps flashing and runtime interaction there

You can also access Windows-side serial devices from WSL by using USB/IP or a similar setup.
That is fine too, but when USB/IP is unavailable or undesirable, splitting build and upload this way is a practical option.

When building in WSL, a path managed inside the WSL filesystem can also be faster than a Windows-managed path.
This example assumes the source tree is handled from the WSL side for that reason.

The WSL-side `.venv` and the Windows-side `.venv` also cannot safely share the same path.
If you use `uv` from both sides, keep them in separate locations.

In this example, WSL keeps using `tests/.venv`, while Windows uses `UV_PROJECT_ENVIRONMENT_WIN` from `.env` to place a separate environment at `%TEMP%/.venv.pytest`.
That is why the Windows-side `.venv` path is configurable through `.env`.
