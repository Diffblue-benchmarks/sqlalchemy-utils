import datetime

import pytest
from sqlalchemy import types

from sqlalchemy_utils.types.enriched_datetime.enriched_datetime_type import EnrichedDateTimeType


class MockDatetimeProcessor:
    def __init__(self):
        self.coerce_called_with = None
        self.bind_called_with = None
        self.result_called_with = None

    def _coerce(self, impl, value):
        self.coerce_called_with = (impl, value)
        return value

    def process_bind_param(self, impl, value, dialect):
        self.bind_called_with = (impl, value, dialect)
        return value

    def process_result_value(self, impl, value, dialect):
        self.result_called_with = (impl, value, dialect)
        return value


class TestEnrichedDateTimeType:
    def test_init_uses_provided_processor(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        assert isinstance(etype.dt_object, MockDatetimeProcessor)

    def test_init_default_processor_raises_without_pendulum(self):
        import sqlalchemy_utils.types.enriched_datetime.pendulum_datetime as pdm
        orig = pdm.pendulum
        pdm.pendulum = None
        try:
            with pytest.raises(Exception):
                EnrichedDateTimeType()
        finally:
            pdm.pendulum = orig

    def test_coerce_delegates_to_dt_object(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        value = datetime.datetime(2023, 1, 1)
        result = etype._coerce(value)
        assert result == value
        assert etype.dt_object.coerce_called_with is not None
        assert etype.dt_object.coerce_called_with[1] == value

    def test_process_bind_param_delegates(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        value = datetime.datetime(2023, 6, 15)
        dialect = object()
        result = etype.process_bind_param(value, dialect)
        assert result == value
        assert etype.dt_object.bind_called_with is not None
        assert etype.dt_object.bind_called_with[1] == value
        assert etype.dt_object.bind_called_with[2] is dialect

    def test_process_result_value_delegates(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        value = datetime.datetime(2023, 6, 15)
        dialect = object()
        result = etype.process_result_value(value, dialect)
        assert result == value
        assert etype.dt_object.result_called_with is not None
        assert etype.dt_object.result_called_with[1] == value
        assert etype.dt_object.result_called_with[2] is dialect

    def test_process_literal_param_returns_value(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        value = datetime.datetime(2023, 3, 10)
        result = etype.process_literal_param(value, dialect=None)
        assert result == value

    def test_process_literal_param_none(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        assert etype.process_literal_param(None, dialect=None) is None

    def test_python_type(self):
        etype = EnrichedDateTimeType(datetime_processor=MockDatetimeProcessor)
        assert etype.python_type is datetime.datetime
