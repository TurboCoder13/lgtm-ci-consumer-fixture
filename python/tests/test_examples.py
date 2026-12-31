"""Tests for the examples: one fails and one is skipped on purpose."""

import pytest

from fixture_py import add


def test_adds_negative_numbers() -> None:
    assert add(-2, 5) == 3


def test_total_of_an_order() -> None:
    order = {"apples": 3, "pears": 4}
    assert add(order["apples"], order["pears"]) == 8, "the order has 8 pieces"


@pytest.mark.skip(reason="waits for the price list")
def test_prices() -> None:
    raise AssertionError
