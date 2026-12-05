"""Export directed name pairs to a text file."""

from collections.abc import Iterable
from os import PathLike


def export_pairs_file(
    pairs: Iterable[tuple[str, str]], file_path: str | PathLike[str]
) -> None:
    """Write UTF-8 ``first : second`` lines, replacing any existing file.

    Pair order, repeated pairs, and names are preserved as supplied.
    """
    with open(file_path, "w", encoding="utf-8", newline="\n") as output:
        for first, second in pairs:
            output.write(f"{first} : {second}\n")
