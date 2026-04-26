import datetime

import pytest

pendulum = None
try:
    import pendulum
except ImportError:
    pass

pytestmark = pytest.mark.skipif(
    pendulum is None, reason="pendulum package is required"
)


from sqlalchemy_utils.types.enriched_datetime.pendulum_date import PendulumDate
from sqlalchemy_utils.exceptions import ImproperlyConfigured


class TestPendulumDateInit:
    def test_init_creates_instance_when_pendulum_available(self):
        obj = PendulumDate()
        assert obj is not None

    def test_init_raises_when_pendulum_missing(self, monkeypatch):
        import sqlalchemy_utils.types.enriched_datetime.pendulum_date as mod
        monkeypatch.setattr(mod, "pendulum", None)
        with pytest.raises(ImproperlyConfigured):
            PendulumDate()


class TestPendulumDateCoerce:
    def setup_method(self):
        self.obj = PendulumDate()

    def test_coerce_returns_none_for_falsy_value(self):
        result = self.obj._coerce(None, None)
        assert result is None

    def test_coerce_returns_same_pendulum_date_instance(self):
        d = pendulum.date(2023, 6, 15)
        result = self.obj._coerce(None, d)
        assert result == d
        assert isinstance(result, pendulum.Date)

    def test_coerce_converts_string_to_pendulum_date(self):
        result = self.obj._coerce(None, "2023-06-15")
        assert isinstance(result, pendulum.Date)
        assert result.year == 2023
        assert result.month == 6
        assert result.day == 15

    def test_coerce_converts_datetime_to_date(self):
        dt = datetime.datetime(2023, 6, 15, 12, 0, 0)
        result = self.obj._coerce(None, dt)
        assert isinstance(result, pendulum.Date)
        assert result.year == 2023
        assert result.month == 6
        assert result.day == 15


class TestPendulumDateProcessResultValue:
    def setup_method(self):
        self.obj = PendulumDate()

    def test_process_result_value_returns_pendulum_date(self):
        value = datetime.date(2023, 6, 15)
        result = self.obj.process_result_value(None, value, None)
        assert isinstance(result, pendulum.Date)
        assert result.year == 2023
        assert result.month == 6
        assert result.day == 15

    def test_process_result_value_returns_none_for_falsy(self):
        result = self.obj.process_result_value(None, None, None)
        assert result is None

    def test_process_result_value_returns_falsy_unchanged(self):
        result = self.obj.process_result_value(None, 0, None)
        assert result == 0


class TestPendulumDateProcessBindParam:
    def setup_method(self):
        self.obj = PendulumDate()

    def test_process_bind_param_returns_pendulum_date_for_valid_value(self):
        d = pendulum.date(2023, 6, 15)
        result = self.obj.process_bind_param(None, d, None)
        assert isinstance(result, pendulum.Date)

    def test_process_bind_param_returns_none_for_falsy(self):
        result = self.obj.process_bind_param(None, None, None)
        assert result is None

    def test_process_bind_param_coerces_string(self):
        result = self.obj.process_bind_param(None, "2023-06-15", None)
        assert isinstance(result, pendulum.Date)
        assert result.year == 2023
        assert result.month == 6
        assert result.day == 15
