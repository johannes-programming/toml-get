"""Test key iterators across multiple input files."""

from __future__ import annotations

__all__: list[str] = ["Test_1"]

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Self

from toml_get import run


class Test_1(unittest.TestCase):
    """Check that each file is searched with the full key sequence."""

    def capture_lookup(
        self: Self,
        /,
        contents: list[str],
        keys: list[str],
        default: object = None,
    ) -> str:
        """Run a lookup on temporary files with an iterator over the keys."""
        buffer: io.StringIO
        content: str
        i: int
        infiles: list[str]
        path: Path
        tmp: str
        with TemporaryDirectory() as tmp:
            infiles = []
            for i, content in enumerate(contents):
                path = Path(tmp) / f"config_{i}.toml"
                path.write_text(content, encoding="utf-8")
                infiles.append(str(path))
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                run(infiles=infiles, keys=iter(keys), default=default)
            return buffer.getvalue()

    def test_run_reuses_exhausted_key_iterator(self: Self, /) -> None:
        """Check that a single key is reused for the second file."""
        output: str
        output = self.capture_lookup(
            ['other = "not it"\n', 'name = "from second"\n'],
            ["name"],
        )
        self.assertEqual(output, "from second\n")

    def test_run_reuses_partially_consumed_key_iterator(self: Self, /) -> None:
        """Check that a partial match restarts lookup at the first key."""
        contents: list[str]
        output: str
        contents = [
            '[server]\nhost = "localhost"\n',
            "[server]\nports = [8000, 8001]\n",
        ]
        output = self.capture_lookup(contents, ["server", "ports", "1"])
        self.assertEqual(output, "8001\n")

    def test_run_uses_default_when_iterator_key_is_missing_everywhere(
        self: Self, /
    ) -> None:
        """Check that a key missing from every file yields the default."""
        output: str
        output = self.capture_lookup(
            ["other = 1\n", "another = 2\n"],
            ["missing"],
            default="fallback\n",
        )
        self.assertEqual(output, "fallback\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
