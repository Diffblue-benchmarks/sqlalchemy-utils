import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock

import arrow

from sqlalchemy_utils.types.enriched_datetime.arrow_datetime import ArrowDateTime
from sqlalchemy_utils.exceptions import ImproperlyConfigured


class TestArrowDateTimeInit:
    def test_init_raises_when_arrow_not_available(self, monkeypatch):
        import sqlalchemy_utils.types.enriched_datetime.arrow_datetime as mod
        monkeypatch.setattr(mod, 'arrow', None)
        with pytest.raises(ImproperlyConfigured):
            ArrowDateTime()

    def test_init_succeeds_when_arrow_available(self):
        obj = ArrowDateTime()
        assert obj is not None


class TestArrowDateTimeCoerce:
    def setup_method(self):
        self.adt = ArrowDateTime()
        self.impl = MagicMock()

    def test_coerce_string(self):
        result = self.adt._coerce(self.impl, "2023-01-01T00:00:00+00:00")
        assert isinstance(result, arrow.Arrow)

    def test_coerce_iterable(self):
        result = self.adt._coerce(self.impl, (2023, 1, 1))
        assert isinstance(result, arrow.Arrow)

    def test_coerce_datetime(self):
        dt = datetime(2023, 1, 1, tzinfo=timezone.utc)
        result = self.adt._coerce(self.impl, dt)
        assert isinstance(result, arrow.Arrow)

    def test_coerce_arrow_passthrough(self):
        a = arrow.get("2023-01-01T00:00:00+00:00")
        result = self.adt._coerce(self.impl, a)
        assert result == a


class TestArrowDateTimeProcessBindParam:
    def setup_method(self):
        self.adt = ArrowDateTime()
        self.dialect = MagicMock()

    def test_process_bind_param_none_returns_none(self):
        impl = MagicMock()
        result = self.adt.process_bind_param(impl, None, self.dialect)
        assert result is None

    def test_process_bind_param_with_timezone(self):
        impl = MagicMock()
        impl.timezone = True
        a = arrow.get("2023-06-15T12:00:00+05:00")
        result = self.adt.process_bind_param(impl, a, self.dialect)
        assert isinstance(result, datetime)
        assert result.tzinfo is not None

    def test_process_bind_param_without_timezone(self):
        impl = MagicMock()
        impl.timezone = False
        a = arrow.get("2023-06-15T12:00:00+05:00")
        result = self.adt.process_bind_param(impl, a, self.dialect)
        assert isinstance(result, datetime)
        assert result.tzinfo is None


class TestArrowDateTimeProcessResultValue:
    def setup_method(self):
        self.adt = ArrowDateTime()
        self.impl = MagicMock()
        self.dialect = MagicMock()

    def test_process_result_value_none_returns_none(self):
        result = self.adt.process_result_value(self.impl, None, self.dialect)
        assert result is None

    def test_process_result_value_with_datetime(self):
        dt = datetime(2023, 1, 1, tzinfo=timezone.utc)
        result = self.adt.process_result_value(self.impl, dt, self.dialect)
        assert isinstance(result, arrow.Arrow)
