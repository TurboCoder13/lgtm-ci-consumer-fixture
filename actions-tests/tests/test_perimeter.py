"""The second of two test files, each with coverage data of its own."""

from shapes import perimeter


def test_perimeter() -> None:
    """A rectangle of 2 by 3 has a border of 10."""
    assert perimeter(2, 3) == 10  # nosec B101 - pytest assertion
