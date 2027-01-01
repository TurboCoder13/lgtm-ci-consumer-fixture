"""The first of two test files, each with coverage data of its own."""

from shapes import area


def test_area() -> None:
    """A rectangle of 2 by 3 has an area of 6."""
    assert area(2, 3) == 6  # nosec B101 - pytest assertion
