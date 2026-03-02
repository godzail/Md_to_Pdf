"""Tests for the command-line entry point (_main.py)."""

import argparse
import sys
from pathlib import Path

import pytest

# importing here after patching in tests below to avoid import-time side
# effects; tests will call the main function via direct import
from _main import _build_parser, main
from src.config.config import Settings


def _write_config(path: Path, md: str, pdf: str, level: str = "INFO") -> None:
    """Helper that writes a minimal TOML settings file."""
    contents = f'version = "0.1"\nmd_folder_path = "{md}"\npdf_folder_path = "{pdf}"\n[logging]\nlevel = "{level}"\n'
    path.write_text(contents, encoding="utf-8")


@pytest.fixture(autouse=True)
def no_logger(monkeypatch):
    """Prevent the real logger from printing during tests."""
    monkeypatch.setattr("loguru.logger.info", lambda *_, **__: None)
    monkeypatch.setattr("loguru.logger.error", lambda *_, **__: None)
    monkeypatch.setattr("loguru.logger.warning", lambda *_, **__: None)
    monkeypatch.setattr("loguru.logger.success", lambda *_, **__: None)
    # fixture does not require teardown


def test_main_uses_configuration(tmp_path, monkeypatch):
    """Without CLI overrides the directories come straight from the TOML file."""
    cfg = tmp_path / "cfg.toml"
    # create real folders and then reference them with absolute paths in the
    # configuration so that main() resolves to the expected temporary tree.
    src = tmp_path / "foo"
    src.mkdir()
    dst = tmp_path / "bar"
    dst.mkdir()
    # use POSIX-style paths to avoid TOML escaping issues on Windows
    _write_config(cfg, src.as_posix(), dst.as_posix())

    # ensure our custom settings are returned regardless of the config path
    monkeypatch.setattr(
        "src.config.config.get_cached_settings",
        lambda *_: Settings.from_toml(str(cfg)),
    )
    # _main imported the function at module import time, patch that too
    monkeypatch.setattr(
        "_main.get_cached_settings",
        lambda *_: Settings.from_toml(str(cfg)),
    )

    # prepare the source tree (destination already exists from earlier)
    (src / "a.md").write_text("# hi", encoding="utf-8")

    calls: list[tuple[Path, Path | None]] = []

    def fake_convert(md_path, output_path=None, **_kwargs):
        calls.append((md_path, output_path))
        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text("x", encoding="utf-8")
        return output_path

    monkeypatch.setattr("src.md_to_pdf.convert_md_file", fake_convert)
    monkeypatch.setattr("_main.convert_md_file", fake_convert)

    monkeypatch.setattr(sys, "argv", ["_main.py"])
    main()

    assert calls, "convert_md_file should have been invoked"
    assert calls[0][0].resolve() == (src / "a.md").resolve()
    assert calls[0][1] is not None
    assert calls[0][1].resolve() == (dst / "a.pdf").resolve()


def test_parsers_share_common_args() -> None:
    """Both entry point parsers register the same set of conversion flags."""
    from src.md_to_pdf import _add_common_cli_args

    common_opts = [
        "--css-file",
        "--no-default-style",
        "--accessible",
        "--image-root",
        "--toc-level",
        "-n",
        "--non-recursive",
        "--no-optimize",
    ]

    # helper-only parser
    p = argparse.ArgumentParser()
    _add_common_cli_args(p)
    for opt in common_opts:
        assert any(opt in action.option_strings for action in p._actions), f"{opt} missing from helper parser"

    # main parser should also include the common options
    parser2 = _build_parser()
    for opt in common_opts:
        assert any(opt in action.option_strings for action in parser2._actions), f"{opt} missing from _main parser"


def test_main_overrides_paths(tmp_path, monkeypatch):
    """Positional CLI args should override the configured paths."""
    cfg = tmp_path / "cfg.toml"
    _write_config(cfg, "foo", "bar")

    monkeypatch.setattr(
        "src.config.config.get_cached_settings",
        lambda *_: Settings.from_toml(str(cfg)),
    )
    monkeypatch.setattr(
        "_main.get_cached_settings",
        lambda *_: Settings.from_toml(str(cfg)),
    )

    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "test.md").write_text("# hi", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()

    calls: list[tuple[Path, Path | None]] = []

    def fake_convert(md_path, output_path=None, **_kwargs):
        calls.append((md_path, output_path))
        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text("x", encoding="utf-8")
        return output_path

    monkeypatch.setattr("src.md_to_pdf.convert_md_file", fake_convert)
    monkeypatch.setattr("_main.convert_md_file", fake_convert)

    monkeypatch.setattr(sys, "argv", ["_main.py", str(docs), str(out)])
    main()

    assert calls, "convert_md_file should have been invoked when override provided"
    assert calls[0][0].resolve() == (docs / "test.md").resolve()
    assert calls[0][1] is not None
    assert calls[0][1].resolve() == (out / "test.pdf").resolve()
