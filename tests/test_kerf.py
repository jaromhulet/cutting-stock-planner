
import pytest

from app import get_cut_patterns


def test_zero_kerf():
    """Verify that zero kerf preserves the original behavior."""

    patterns = get_cut_patterns(
        cuts=[4, 4],
        stock_length=10,
        kerf=0
    )

    assert [4, 4] in patterns


def test_kerf_reduces_available_stock_length():
    """Verify that kerf is accounted for when generating patterns."""

    patterns = get_cut_patterns(
        cuts=[4],
        stock_length=10,
        kerf=1
    )

    # Two cuts require 4 + 1 + 4 + 1 = 10
    assert [4, 4] in patterns


def test_kerf_prevents_additional_cut():
    """Verify that kerf can prevent another cut from fitting."""

    patterns = get_cut_patterns(
        cuts=[4],
        stock_length=10,
        kerf=1.1
    )

    # Two cuts require 4 + 1.1 + 4 + 1.1 = 10.2
    assert [4, 4] not in patterns
    assert [4] in patterns


def test_cut_plus_kerf_exceeds_stock_length():
    """Verify that a cut that cannot fit with kerf raises an error."""

    with pytest.raises(ValueError, match="exceed the stock length"):
        get_cut_patterns(
            cuts=[9.5],
            stock_length=10,
            kerf=0.6
        )


def test_default_kerf_is_zero():
    """Verify that kerf defaults to zero when not provided."""

    patterns_default = get_cut_patterns(
        cuts=[4],
        stock_length=10
    )

    patterns_zero = get_cut_patterns(
        cuts=[4],
        stock_length=10,
        kerf=0
    )

    assert patterns_default == patterns_zero
