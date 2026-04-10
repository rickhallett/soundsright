from unittest.mock import patch

import pytest

from app.cost import check_cost_ceiling


@patch("app.cost._get_cumulative_cost", return_value=10.0)
def test_check_cost_ceiling_under_limit(mock_cumulative):
    """Should not raise when cumulative + estimated is under the ceiling."""
    # cumulative=10 + estimated=5 = 15 < ceiling=50
    check_cost_ceiling(estimated_cost=5.0, ceiling=50.0, db=None)


@patch("app.cost._get_cumulative_cost", return_value=45.0)
def test_check_cost_ceiling_over_limit(mock_cumulative):
    """Should raise RuntimeError when cumulative + estimated exceeds ceiling."""
    with pytest.raises(RuntimeError, match="Cost ceiling"):
        # cumulative=45 + estimated=10 = 55 > ceiling=50
        check_cost_ceiling(estimated_cost=10.0, ceiling=50.0, db=None)
