"""Test file handling and standard streams."""

from __future__ import annotations

__all__: list[str] = ["Test_2"]

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Self

from toml_get import run


class Test_2(unittest.TestCase):
    """Check overwrite behavior and command-line input and output."""

    def call_cli(
        self: Self, /, *args: str, stdin: str = ""
    ) -> subprocess.CompletedProcess[str]:
        """Run the module with the given arguments and standard input."""
        return subprocess.run(
            [sys.executable, "-m", "toml_get", *args],
            input=stdin,
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )

    def assert_success(
        self: Self,
        /,
        result: subprocess.CompletedProcess[str],
        stdout: str = "",
    ) -> None:
        """Check for success, empty standard error and the expected output."""
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, stdout)

    def test_run_creates_missing_outfile_with_either_overwrite_value(
        self: Self, /
    ) -> None:
        """Check that either overwrite setting allows creating a file."""
        config: Path
        outfile: Path
        overwrite: bool
        tmp: str
        for overwrite in (False, True):
            with (
                TemporaryDirectory() as tmp,
                self.subTest(overwrite=overwrite),
            ):
                config = Path(tmp) / "config.toml"
                config.write_text('name = "new"\n', encoding="utf-8")
                outfile = Path(tmp) / f"result_{overwrite}.txt"
                self.assertFalse(outfile.exists())
                run(
                    infiles=[str(config)],
                    keys=["name"],
                    outfile=str(outfile),
                    overwrite=overwrite,
                )
                self.assertEqual(outfile.read_text(encoding="utf-8"), "new\n")

    def test_run_refuses_existing_outfile_without_overwrite(
        self: Self, /
    ) -> None:
        """Check that an existing file is protected unless overwrite is set."""
        config: Path
        outfile: Path
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text('name = "new"\n', encoding="utf-8")
            outfile = Path(tmp) / "result.txt"
            outfile.write_bytes(b"original contents\n")
            with self.assertRaises(FileExistsError):
                run(infiles=[str(config)], keys=["name"], outfile=str(outfile))
            self.assertEqual(outfile.read_bytes(), b"original contents\n")
            with self.assertRaises(FileExistsError):
                run(
                    infiles=[str(config)],
                    keys=["name"],
                    outfile=str(outfile),
                    overwrite=False,
                )
            self.assertEqual(outfile.read_bytes(), b"original contents\n")

    def test_run_overwrite_truncates_existing_outfile(self: Self, /) -> None:
        """Check that overwriting removes any trailing bytes."""
        config: Path
        outfile: Path
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text('name = "new"\n', encoding="utf-8")
            outfile = Path(tmp) / "result.txt"
            outfile.write_bytes(b"much longer original contents\n")
            run(
                infiles=[str(config)],
                keys=["name"],
                outfile=str(outfile),
                overwrite=True,
                outstring="%s",
            )
            self.assertEqual(outfile.read_bytes(), b"new")

    def test_run_missing_value_does_not_touch_outfile(self: Self, /) -> None:
        """Check that a missing value leaves files untouched in both modes."""
        config: Path
        existing: Path
        missing: Path
        overwrite: bool
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text("other = 1\n", encoding="utf-8")
            existing = Path(tmp) / "existing.txt"
            existing.write_bytes(b"original\n")
            missing = Path(tmp) / "missing.txt"
            for overwrite in (False, True):
                self._test_run_missing_value_does_not_touch_outfile(
                    overwrite=overwrite,
                    config=config,
                    missing=missing,
                    existing=existing,
                )

    def _test_run_missing_value_does_not_touch_outfile(
        self: Self,
        /,
        *,
        config: Path,
        existing: Path,
        missing: Path,
        overwrite: bool,
    ) -> None:
        """Check both existing and absent files for one overwrite setting."""
        outfile: Path
        for outfile in (existing, missing):
            with self.subTest(overwrite=overwrite, outfile=outfile.name):
                run(
                    infiles=[str(config)],
                    keys=["name"],
                    outfile=str(outfile),
                    overwrite=overwrite,
                )
                self.assertEqual(existing.read_bytes(), b"original\n")
                self.assertFalse(missing.exists())

    def test_run_default_respects_overwrite(self: Self, /) -> None:
        """Check that the overwrite setting also applies to default values."""
        outfile: Path
        tmp: str
        with TemporaryDirectory() as tmp:
            outfile = Path(tmp) / "result.txt"
            run(default="first", outfile=str(outfile))
            self.assertEqual(outfile.read_bytes(), b"first")
            with self.assertRaises(FileExistsError):
                run(default="second", outfile=str(outfile))
            self.assertEqual(outfile.read_bytes(), b"first")
            run(default="x", outfile=str(outfile), overwrite=True)
            self.assertEqual(outfile.read_bytes(), b"x")

    def test_cli_overwrite_flag_for_regular_files(self: Self, /) -> None:
        """Check that replacing an existing file requires --overwrite."""
        args: list[str]
        config: Path
        outfile: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text('name = "new"\n', encoding="utf-8")
            outfile = Path(tmp) / "result.txt"
            args = [
                "--infile",
                str(config),
                "--key",
                "name",
                "--outfile",
                str(outfile),
            ]
            self.assert_success(self.call_cli(*args))
            self.assertEqual(outfile.read_text(encoding="utf-8"), "new\n")
            outfile.write_bytes(b"original contents\n")
            result = self.call_cli(*args)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("FileExistsError", result.stderr)
            self.assertEqual(outfile.read_bytes(), b"original contents\n")
            self.assert_success(self.call_cli(*args, "--overwrite"))
            self.assertEqual(outfile.read_text(encoding="utf-8"), "new\n")

    def test_cli_stdin_to_stdout_with_either_overwrite_value(
        self: Self, /
    ) -> None:
        """Check standard input and output with and without --overwrite."""
        flags: tuple[str, ...]
        result: subprocess.CompletedProcess[str]
        for flags in ((), ("--overwrite",)):
            with self.subTest(flags=flags):
                result = self.call_cli(
                    "--infile",
                    "-",
                    "--key",
                    "server",
                    "--key",
                    "ports",
                    "--key",
                    "1",
                    "--outfile",
                    "-",
                    "--outstring",
                    "port=%s",
                    *flags,
                    stdin="[server]\nports = [8000, 8001]\n",
                )
                self.assert_success(result, "port=8001")

    def test_cli_file_to_explicit_stdout_with_either_overwrite_value(
        self: Self, /
    ) -> None:
        """Check that an explicit dash sends file results to stdout."""
        config: Path
        flags: tuple[str, ...]
        length: int
        result: subprocess.CompletedProcess[str]
        tmp: str
        for length in range(2):
            flags = ("--overwrite",)[:length]
            with TemporaryDirectory() as tmp, self.subTest(flags=flags):
                config = Path(tmp) / "config.toml"
                config.write_text('name = "from file"\n', encoding="utf-8")
                result = self.call_cli(
                    "--infile",
                    str(config),
                    "--key",
                    "name",
                    "--outfile",
                    "-",
                    *flags,
                    stdin='name = "not from file"\n',
                )
                self.assert_success(result, "from file\n")

    def test_cli_stdin_to_default_stdout(self: Self, /) -> None:
        """Check that results from stdin go to stdout by default."""
        flags: tuple[str, ...]
        result: subprocess.CompletedProcess[str]
        for flags in ((), ("--overwrite",)):
            with self.subTest(flags=flags):
                result = self.call_cli(
                    "--infile",
                    "-",
                    "--key",
                    "name",
                    *flags,
                    stdin='name = "from stdin"\n',
                )
                self.assert_success(result, "from stdin\n")

    def test_cli_stdin_to_new_outfile_with_either_overwrite_value(
        self: Self, /
    ) -> None:
        """Check that stdin results can create a file in either mode."""
        args: list[str]
        flags: tuple[str, ...]
        outfile: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        for flags in ((), ("--overwrite",)):
            with TemporaryDirectory() as tmp, self.subTest(flags=flags):
                outfile = Path(tmp) / "result.txt"
                self.assertFalse(outfile.exists())
                args = [
                    "--infile",
                    "-",
                    "--key",
                    "name",
                    "--outfile",
                    str(outfile),
                ]
                result = self.call_cli(*args, *flags, stdin='name = "new"\n')
                self.assert_success(result)
                self.assertEqual(outfile.read_text(encoding="utf-8"), "new\n")
                outfile.unlink()

    def test_cli_stdin_to_existing_outfile_respects_overwrite(
        self: Self, /
    ) -> None:
        """Check that replacing a file from stdin requires --overwrite."""
        args: list[str]
        outfile: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        with TemporaryDirectory() as tmp:
            outfile = Path(tmp) / "result.txt"
            outfile.write_bytes(b"original contents\n")
            args = [
                "--infile",
                "-",
                "--key",
                "name",
                "--outfile",
                str(outfile),
            ]
            result = self.call_cli(*args, stdin='name = "new"\n')
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("FileExistsError", result.stderr)
            self.assertEqual(outfile.read_bytes(), b"original contents\n")
            result = self.call_cli(
                *args, "--overwrite", stdin='name = "new"\n'
            )
            self.assert_success(result)
            self.assertEqual(outfile.read_text(encoding="utf-8"), "new\n")

    def test_cli_stdin_fallback_after_file(self: Self, /) -> None:
        """Check that stdin can supply a key missing from a file."""
        config: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text("other = 1\n", encoding="utf-8")
            result = self.call_cli(
                "--infile",
                str(config),
                "--infile",
                "-",
                "--key",
                "name",
                stdin='name = "from stdin"\n',
            )
            self.assert_success(result, "from stdin\n")

    def test_cli_file_fallback_after_stdin(self: Self, /) -> None:
        """Check that a file can supply a key missing from stdin."""
        config: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text('name = "from file"\n', encoding="utf-8")
            result = self.call_cli(
                "--infile",
                "-",
                "--infile",
                str(config),
                "--key",
                "name",
                stdin="other = 1\n",
            )
            self.assert_success(result, "from file\n")

    def test_cli_first_matching_input_wins(self: Self, /) -> None:
        """Check that input order breaks ties between a file and stdin."""
        config: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text('name = "from file"\n', encoding="utf-8")
            result = self.call_cli(
                "--infile",
                str(config),
                "--infile",
                "-",
                "--key",
                "name",
                stdin='name = "from stdin"\n',
            )
            self.assert_success(result, "from file\n")
            result = self.call_cli(
                "--infile",
                "-",
                "--infile",
                str(config),
                "--key",
                "name",
                stdin='name = "from stdin"\n',
            )
            self.assert_success(result, "from stdin\n")

    def test_cli_missing_stdin_value_and_default_on_stdout(
        self: Self, /
    ) -> None:
        """Check stdout for a missing key with and without a default."""
        args: list[str]
        flags: tuple[str, ...]
        result: subprocess.CompletedProcess[str]
        for flags in ((), ("--overwrite",)):
            with self.subTest(flags=flags):
                args = [
                    "--infile",
                    "-",
                    "--key",
                    "missing",
                    "--outfile",
                    "-",
                    *flags,
                ]
                result = self.call_cli(*args, stdin="other = 1\n")
                self.assert_success(result)
                result = self.call_cli(
                    *args, "--default", "fallback", stdin=""
                )
                self.assert_success(result, "fallback")

    def test_cli_invalid_stdin_does_not_overwrite_outfile(
        self: Self, /
    ) -> None:
        """Check that malformed TOML on stdin leaves the file intact."""
        outfile: Path
        result: subprocess.CompletedProcess[str]
        tmp: str
        with TemporaryDirectory() as tmp:
            outfile = Path(tmp) / "result.txt"
            outfile.write_bytes(b"original contents\n")
            result = self.call_cli(
                "--infile",
                "-",
                "--key",
                "name",
                "--outfile",
                str(outfile),
                "--overwrite",
                stdin="invalid = [\n",
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("TOMLDecodeError", result.stderr)
            self.assertEqual(outfile.read_bytes(), b"original contents\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
