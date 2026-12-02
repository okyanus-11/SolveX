from __future__ import annotations

from solvex import __version__
from solvex.__main__ import main


def test_version_file_mode_writes_packaged_version(tmp_path) -> None:
    output = tmp_path / "version.txt"

    assert main(["--version-file", str(output)]) == 0
    assert output.read_text(encoding="utf-8") == f"SOLVEX {__version__}"


def test_version_file_mode_requires_a_path() -> None:
    assert main(["--version-file"]) == 2


def test_version_environment_mode_writes_packaged_version(tmp_path, monkeypatch) -> None:
    output = tmp_path / "version-from-environment.txt"
    monkeypatch.setenv("SOLVEX_VERSION_OUTPUT", str(output))

    assert main([]) == 0
    assert output.read_text(encoding="utf-8") == f"SOLVEX {__version__}"
