import pytest

from cinema.domain import SEATS, validate_reservation


def test_fixed_session_and_trimmed_name():
    assert len(SEATS) == len(set(SEATS)) == 48
    assert validate_reservation(dict(name="  Ana  ", seat="F8")) == ("Ana", "F8")


@pytest.mark.parametrize("data", [None, [], {}, {"name": 1, "seat": "A1"},
    {"name": " ", "seat": "A1"}, {"name": "a" * 81, "seat": "A1"},
    {"name": "Ana", "seat": "A9"}, {"name": "Ana", "seat": []}])
def test_invalid_reservations(data):
    with pytest.raises(ValueError):
        validate_reservation(data)
