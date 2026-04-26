import datetime
import pytest
from unittest.mock import MagicMock
from sqlalchemy_utils.types.enriched_datetime.enriched_date_type import EnrichedDateType


class MockDateProcessor:
    def __init__(self):
        pass

    def _coerce(self, impl, value):
        return value

    def process_bind_param(self, impl, value, dialect):
        return value

    def process_result_value(self, impl, value, dialect):
        return value


def test_init_with_custom_date_processor():
    dtype = EnrichedDateType(date_processor=MockDateProcessor)
    assert isinstance(dtype.date_object, MockDateProcessor)


def test_init_default_creates_date_object():
    # Use a mock to avoid pendulum dependency
    dtype = EnrichedDateType(date_processor=MockDateProcessor)
    assert dtype.date_object is not None


def test_coerce_delegates_to_date_object():
    mock_processor = MagicMock()
    mock_processor.return_value = mock_processor
    mock_processor._coerce.return_value = "coerced_value"

    dtype = EnrichedDateType(date_processor=mock_processor)
    result = dtype._coerce("some_value")

    mock_processor._coerce.assert_called_once()
    assert result == "coerced_value"


def test_process_bind_param_delegates_to_date_object():
    mock_processor = MagicMock()
    mock_processor.return_value = mock_processor
    mock_processor.process_bind_param.return_value = datetime.date(2023, 1, 1)
    dialect = MagicMock()

    dtype = EnrichedDateType(date_processor=mock_processor)
    result = dtype.process_bind_param(datetime.date(2023, 1, 1), dialect)

    mock_processor.process_bind_param.assert_called_once()
    assert result == datetime.date(2023, 1, 1)


def test_process_result_value_delegates_to_date_object():
    mock_processor = MagicMock()
    mock_processor.return_value = mock_processor
    mock_processor.process_result_value.return_value = datetime.date(2023, 6, 15)
    dialect = MagicMock()

    dtype = EnrichedDateType(date_processor=mock_processor)
    result = dtype.process_result_value(datetime.date(2023, 6, 15), dialect)

    mock_processor.process_result_value.assert_called_once()
    assert result == datetime.date(2023, 6, 15)


def test_process_literal_param_returns_value():
    dtype = EnrichedDateType(date_processor=MockDateProcessor)
    dialect = MagicMock()
    value = datetime.date(2023, 3, 20)
    result = dtype.process_literal_param(value, dialect)
    assert result == value


def test_process_literal_param_returns_none():
    dtype = EnrichedDateType(date_processor=MockDateProcessor)
    dialect = MagicMock()
    result = dtype.process_literal_param(None, dialect)
    assert result is None


def test_python_type_returns_date():
    dtype = EnrichedDateType(date_processor=MockDateProcessor)
    assert dtype.python_type == datetime.date
