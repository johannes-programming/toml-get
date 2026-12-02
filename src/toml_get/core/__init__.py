from __future__ import annotations

__all__: list[str] = ["main", "run"]

import argparse
import tomllib
from typing import TYPE_CHECKING, Any

from open_arg import open_arg

if TYPE_CHECKING:
    from collections import abc


def get_from_file(
    *,
    infile: str,
    keys: abc.Iterable[str],
) -> Any:
    data: dict[str, Any]
    stream: Any
    x: str
    y: int | str
    with open_arg(infile, "rb") as stream:
        data = tomllib.load(stream)
    for x in keys:
        try:
            y = str(x) if isinstance(data, dict) else int(x)
            data = data[y]
        except Exception:
            return None
    return data


def main(args: abc.Iterable[str] | None = None, /) -> None:
    parser: argparse.ArgumentParser
    space: argparse.Namespace
    parser = argparse.ArgumentParser(
        description="Get from TOML.",
        fromfile_prefix_chars="@",
        prog="toml_get",
    )
    parser.add_argument(
        "--default",
    )
    parser.add_argument(
        "--infile",
        action="append",
        default=[],
        dest="infiles",
    )
    parser.add_argument(
        "--key",
        action="append",
        default=[],
        dest="keys",
    )
    parser.add_argument(
        "--outfile",
        default="-",
    )
    parser.add_argument(
        "--outstring",
        default="%s\n",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
    )
    space = parser.parse_args(args)
    run(**vars(space))


def run(
    *,
    default: object = None,
    infiles: abc.Iterable[str] = (),
    keys: abc.Iterable[str] = (),
    outfile: str = "-",
    outstring: str = "%s\n",
    overwrite: bool = False,
) -> None:
    ans: object
    infile: str
    keys_: list[str]
    stream: Any
    ans = None
    keys_ = list(keys)
    for infile in infiles:
        ans = get_from_file(
            infile=infile,
            keys=keys_,
        )
        if ans is not None:
            break
    if ans is not None:
        try:
            ans = outstring % ans
        except Exception:
            ans = None
    if ans is None:
        ans = default
    if ans is None:
        return
    with open_arg(outfile, "w" if overwrite else "x") as stream:
        print(ans, end="", file=stream)
