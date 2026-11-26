from app import get_cut_patterns, solve_cutting_stock


def test_solve_cutting_stock():

    cuts = [2, 2, 3, 4]
    stock_length = 6

    patterns = get_cut_patterns(cuts, stock_length)

    result = solve_cutting_stock(cuts, patterns)

    assert result["objective_value"] == 2

    assert result["cuts_produced"] == {
        2: 2,
        3: 1,
        4: 1
    }

    assert result["solver_status"] == "Optimal"