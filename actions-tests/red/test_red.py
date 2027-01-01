"""Fails on purpose, and runs only when it is named."""

from shapes import area


def test_wrong_on_purpose() -> None:
    """The actions have to show this one as failed."""
    assert area(2, 3) == 7  # nosec B101 - pytest assertion
