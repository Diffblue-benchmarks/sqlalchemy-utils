import pytest
from unittest.mock import MagicMock

from sqlalchemy_utils import i18n
from sqlalchemy_utils.exceptions import ImproperlyConfigured
from sqlalchemy_utils.primitives import WeekDays
from sqlalchemy_utils.types.weekdays import WeekDaysType


class MockDialect:
    def __init__(self, name):
        self.name = name


class TestWeekDaysTypeInit:
    def test_init_raises_when_babel_not_installed(self, monkeypatch):
        monkeypatch.setattr(i18n, 'babel', None)
        with pytest.raises(ImproperlyConfigured):
            WeekDaysType()

    def test_init_succeeds_when_babel_installed(self):
        t = WeekDaysType()
        assert t is not None


class TestWeekDaysTypeComparatorFactory:
    def test_comparator_factory_returns_impl_comparator_factory(self):
        t = WeekDaysType()
        assert t.comparator_factory is not None
        assert t.comparator_factory.__name__ == t.impl.comparator_factory.__name__


class TestWeekDaysTypeProcessBindParam:
    def test_process_bind_param_with_weekdays_value_non_mysql(self):
        t = WeekDaysType()
        value = WeekDays('1010101')
        dialect = MockDialect('postgresql')
        result = t.process_bind_param(value, dialect)
        assert result == '1010101'

    def test_process_bind_param_with_string_value_non_mysql(self):
        t = WeekDaysType()
        dialect = MockDialect('postgresql')
        result = t.process_bind_param('1000001', dialect)
        assert result == '1000001'

    def test_process_bind_param_with_mysql_dialect_returns_bytes(self):
        t = WeekDaysType()
        value = WeekDays('1010101')
        dialect = MockDialect('mysql')
        result = t.process_bind_param(value, dialect)
        assert result == bytes('1010101', 'utf8')

    def test_process_bind_param_with_string_and_mysql_returns_bytes(self):
        t = WeekDaysType()
        dialect = MockDialect('mysql')
        result = t.process_bind_param('1100110', dialect)
        assert result == bytes('1100110', 'utf8')


class TestWeekDaysTypeProcessResultValue:
    def test_process_result_value_returns_none_for_none(self):
        t = WeekDaysType()
        result = t.process_result_value(None, MockDialect('postgresql'))
        assert result is None

    def test_process_result_value_returns_weekdays_for_bit_string(self):
        t = WeekDaysType()
        result = t.process_result_value('1010101', MockDialect('postgresql'))
        assert isinstance(result, WeekDays)
        assert result.as_bit_string() == '1010101'


class TestWeekDaysTypeCoerce:
    def test_coerce_returns_none_for_none(self):
        t = WeekDaysType()
        result = t._coerce(None)
        assert result is None

    def test_coerce_returns_weekdays_instance_unchanged(self):
        t = WeekDaysType()
        value = WeekDays('1100000')
        result = t._coerce(value)
        assert result is value

    def test_coerce_converts_string_to_weekdays(self):
        t = WeekDaysType()
        result = t._coerce('1100000')
        assert isinstance(result, WeekDays)
        assert result.as_bit_string() == '1100000'
