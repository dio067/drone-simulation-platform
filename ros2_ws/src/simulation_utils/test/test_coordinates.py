from simulation_utils.coordinates import (
    ned_to_enu,
    enu_to_ned,
)


def test_ned_to_enu():
    result = ned_to_enu(5, 10, -3)

    assert result == (10, 5, 3)


def test_enu_to_ned():
    result = enu_to_ned(10, 5, 3)

    assert result == (5, 10, -3)


def test_round_trip():
    original = (12.0, 7.0, -4.0)

    enu = ned_to_enu(*original)
    recovered = enu_to_ned(*enu)

    assert recovered == original


def test_origin():
    assert ned_to_enu(0, 0, 0) == (0, 0, 0)
