"""Three functions; the tests leave one out, so the coverage is a known part."""


def area(width: int, height: int) -> int:
    """Return the area of a rectangle."""
    return width * height


def perimeter(width: int, height: int) -> int:
    """Return the length of its border."""
    both = width + height
    return 2 * both


def diagonal(width: int, height: int) -> float:
    """Return the distance between two corners; no test calls it."""
    length: float = float(width**2 + height**2) ** 0.5
    return length
