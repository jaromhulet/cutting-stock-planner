from app import get_cut_patterns


def test_get_cut_patterns():

    cuts = [2, 3]
    stock_length = 6

    patterns = get_cut_patterns(cuts, stock_length)

    expected_patterns = {
        (2, 2, 2),
        (2, 3),
        (3, 3)
    }

    actual_patterns = {
        tuple(sorted(pattern))
        for pattern in patterns
    }

    assert actual_patterns == expected_patterns