"""Test TOML lookups and output formatting."""

from __future__ import annotations

__all__: list[str] = ["Test_0"]

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Self

from toml_get import main, run


class Test_0(unittest.TestCase):
    """Check how run and main read and format TOML values."""

    def make_toml_file(
        self: Self, /, directory: Path, name: str, contents: str
    ) -> Path:
        """Write a TOML fixture and return its path."""
        path: Path
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        return path

    def capture_run_stdout(self: Self, /, **kwargs: object) -> str:
        """Return the text that run writes to standard output."""
        buffer: io.StringIO
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            run(**kwargs)  # type: ignore[arg-type]
        return buffer.getvalue()

    def test_run_reads_top_level_key_from_file(self: Self, /) -> None:
        """Check that a top-level key yields its value."""
        config: Path
        output: str
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "config.toml",
                'name = "toml-get"\n',
            )
            output = self.capture_run_stdout(
                infiles=[str(config)],
                keys=["name"],
            )
        self.assertEqual(output, "toml-get\n")

    def test_run_reads_nested_key_and_list_index_from_file(
        self: Self, /
    ) -> None:
        """Check that a numeric key selects an item in a nested array."""
        config: Path
        output: str
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "nested/settings.toml",
                """
                [server]
                host = "localhost"
                ports = [8000, 8001, 8002]
                """,
            )
            output = self.capture_run_stdout(
                infiles=[str(config)],
                keys=["server", "ports", "1"],
                outstring="port=%s\n",
            )
        self.assertEqual(output, "port=8001\n")

    def test_run_uses_default_when_key_is_missing(self: Self, /) -> None:
        """Check that a missing key yields the default."""
        config: Path
        output: str
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "config.toml",
                'name = "toml-get"\n',
            )
            output = self.capture_run_stdout(
                infiles=[str(config)],
                keys=["missing"],
                default="fallback\n",
            )
        self.assertEqual(output, "fallback\n")

    def test_run_tries_later_files_after_missing_key_in_first_file(
        self: Self,
        /,
    ) -> None:
        """Check that lookup continues after a file lacks the key."""
        first: Path
        output: str
        second: Path
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            first = self.make_toml_file(
                tmpdir,
                "first.toml",
                'other = "not it"\n',
            )
            second = self.make_toml_file(
                tmpdir,
                "second.toml",
                'name = "from second"\n',
            )
            output = self.capture_run_stdout(
                infiles=[str(first), str(second)],
                keys=["name"],
            )
        self.assertEqual(output, "from second\n")

    def test_run_writes_to_output_file_when_overwrite_is_true(
        self: Self,
        /,
    ) -> None:
        """Check that enabling overwrite allows writing to a new file."""
        config: Path
        output_file: Path
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "config.toml",
                'name = "toml-get"\n',
            )
            output_file = tmpdir / "out" / "result.txt"
            output_file.parent.mkdir(parents=True, exist_ok=True)
            run(
                infiles=[str(config)],
                keys=["name"],
                outfile=str(output_file),
                overwrite=True,
            )
            self.assertEqual(
                output_file.read_text(encoding="utf-8"), "toml-get\n"
            )

    def test_run_emits_nothing_without_value_or_default(self: Self, /) -> None:
        """Check that a missing key without a default produces no output."""
        config: Path
        output: str
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "config.toml",
                'name = "toml-get"\n',
            )
            output = self.capture_run_stdout(
                infiles=[str(config)],
                keys=["missing"],
            )
        self.assertEqual(output, "")

    def test_run_uses_default_when_outstring_formatting_fails(
        self: Self,
        /,
    ) -> None:
        """Check that a formatting error yields the default."""
        config: Path
        output: str
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "config.toml",
                'name = "toml-get"\n',
            )
            output = self.capture_run_stdout(
                infiles=[str(config)],
                keys=["name"],
                outstring="%(missing)s\n",
                default="format fallback\n",
            )
        self.assertEqual(output, "format fallback\n")

    def test_main_parses_arguments_and_prints_value(self: Self, /) -> None:
        """Check that main prints the version in the requested format."""
        args: list[str]
        buffer: io.StringIO
        config: Path
        tmp: str
        tmpdir: Path
        with TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            config = self.make_toml_file(
                tmpdir,
                "pyproject.toml",
                """
                [project]
                name = "toml_get"
                version = "1.0.14"
                """,
            )
            buffer = io.StringIO()
            args = [
                "--infile",
                str(config),
                "--key",
                "project",
                "--key",
                "version",
                "--outstring",
                "version=%s\n",
            ]
            with redirect_stdout(buffer):
                main(args)

        self.assertEqual(buffer.getvalue(), "version=1.0.14\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
