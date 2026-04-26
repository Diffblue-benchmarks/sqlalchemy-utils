import pytest
from sqlalchemy_utils.primitives.weekday import WeekDay
from sqlalchemy_utils.primitives.weekdays import WeekDays


class TestWeekDaysInit:
    def test_init_from_valid_bit_string(self):
        wd = WeekDays('1010101')
        assert wd.as_bit_string() == '1010101'

    def test_init_from_all_zeros_bit_string(self):
        wd = WeekDays('0000000')
        assert wd.as_bit_string() == '0000000'

    def test_init_from_all_ones_bit_string(self):
        wd = WeekDays('1111111')
        assert wd.as_bit_string() == '1111111'

    def test_init_from_bit_string_wrong_length_raises(self):
        with pytest.raises(ValueError):
            WeekDays('101')

    def test_init_from_bit_string_invalid_chars_raises(self):
        with pytest.raises(ValueError):
            WeekDays('101a101')

    def test_init_from_weekdays_instance(self):
        original = WeekDays('1100000')
        copy = WeekDays(original)
        assert copy._days == original._days

    def test_init_from_iterable(self):
        days = [WeekDay(0), WeekDay(2)]
        wd = WeekDays(days)
        assert WeekDay(0) in wd._days
        assert WeekDay(2) in wd._days

    def test_init_from_empty_iterable(self):
        wd = WeekDays([])
        assert wd.as_bit_string() == '0000000'


class TestWeekDaysEq:
    def test_eq_weekdays_equal(self):
        assert WeekDays('1010000') == WeekDays('1010000')

    def test_eq_weekdays_not_equal(self):
        assert not (WeekDays('1010000') == WeekDays('0101000'))

    def test_eq_string_equal(self):
        assert WeekDays('1010000') == '1010000'

    def test_eq_string_not_equal(self):
        assert not (WeekDays('1010000') == '0000000')

    def test_eq_other_type_returns_not_implemented(self):
        result = WeekDays('1010000').__eq__(42)
        assert result is NotImplemented


class TestWeekDaysIter:
    def test_iter_yields_sorted_days(self):
        wd = WeekDays('1010100')
        days = list(wd)
        assert days == sorted(days)

    def test_iter_empty(self):
        wd = WeekDays('0000000')
        assert list(wd) == []


class TestWeekDaysContains:
    def test_contains_true(self):
        wd = WeekDays('1000000')
        assert WeekDay(0) in wd

    def test_contains_false(self):
        wd = WeekDays('1000000')
        assert WeekDay(1) not in wd


class TestWeekDaysRepr:
    def test_repr(self):
        wd = WeekDays('1010000')
        assert repr(wd) == "WeekDays('1010000')"


class TestWeekDaysUnicode:
    def test_unicode_returns_string(self):
        wd = WeekDays('1000000')
        result = wd.__unicode__()
        assert isinstance(result, str)

    def test_unicode_empty(self):
        wd = WeekDays('0000000')
        assert wd.__unicode__() == ''


class TestWeekDaysAsBitString:
    def test_as_bit_string_matches_input(self):
        wd = WeekDays('1100110')
        assert wd.as_bit_string() == '1100110'

    def test_as_bit_string_all_zeros(self):
        wd = WeekDays('0000000')
        assert wd.as_bit_string() == '0000000'
