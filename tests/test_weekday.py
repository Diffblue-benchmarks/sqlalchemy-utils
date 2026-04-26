import pytest

from sqlalchemy_utils.primitives.weekday import WeekDay


def test_init_valid_index():
    wd = WeekDay(0)
    assert wd.index == 0


def test_init_valid_index_max():
    wd = WeekDay(6)
    assert wd.index == 6


def test_init_invalid_index_negative():
    with pytest.raises(ValueError):
        WeekDay(-1)


def test_init_invalid_index_too_large():
    with pytest.raises(ValueError):
        WeekDay(7)


def test_eq_same_index():
    wd1 = WeekDay(0)
    wd2 = WeekDay(0)
    assert wd1 == wd2


def test_eq_different_index():
    wd1 = WeekDay(0)
    wd2 = WeekDay(1)
    assert not (wd1 == wd2)


def test_eq_non_weekday():
    wd = WeekDay(0)
    result = wd.__eq__(42)
    assert result is NotImplemented


def test_hash():
    wd = WeekDay(3)
    assert hash(wd) == hash(3)


def test_hash_used_in_set():
    wd1 = WeekDay(2)
    wd2 = WeekDay(2)
    s = {wd1, wd2}
    assert len(s) == 1


def test_lt():
    wd1 = WeekDay(0)
    wd2 = WeekDay(1)
    assert wd1 < wd2


def test_lt_not():
    wd1 = WeekDay(2)
    wd2 = WeekDay(1)
    assert not (wd1 < wd2)


def test_repr():
    wd = WeekDay(3)
    assert repr(wd) == 'WeekDay(3)'


def test_unicode():
    wd = WeekDay(0)
    result = wd.__unicode__()
    assert isinstance(result, str)
    assert len(result) > 0


def test_get_name_default():
    wd = WeekDay(0)
    name = wd.get_name()
    assert isinstance(name, str)
    assert len(name) > 0


def test_get_name_abbreviated():
    wd = WeekDay(1)
    name = wd.get_name(width='abbreviated')
    assert isinstance(name, str)
    assert len(name) > 0


def test_name_property():
    wd = WeekDay(0)
    assert wd.name == wd.get_name()


def test_position_property():
    wd = WeekDay(0)
    pos = wd.position
    assert isinstance(pos, int)
    assert 0 <= pos < WeekDay.NUM_WEEK_DAYS
