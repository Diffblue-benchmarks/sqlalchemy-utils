import datetime

import pendulum
import pytest

from sqlalchemy_utils.types.enriched_datetime.pendulum_datetime import PendulumDateTime


@pytest.fixture
def pdt():
    return PendulumDateTime()


def test_init_creates_instance():
    obj = PendulumDateTime()
    assert isinstance(obj, PendulumDateTime)


def test_coerce_returns_none_for_none(pdt):
    result = pdt._coerce(None, None)
    assert result is None


def test_coerce_passes_through_pendulum_datetime(pdt):
    dt = pendulum.from_timestamp(0)
    result = pdt._coerce(None, dt)
    assert result is dt


def test_coerce_from_int_timestamp(pdt):
    result = pdt._coerce(None, 1000000)
    assert isinstance(result, pendulum.DateTime)
    assert result == pendulum.from_timestamp(1000000)


def test_coerce_from_float_timestamp(pdt):
    result = pdt._coerce(None, 1000000.5)
    assert isinstance(result, pendulum.DateTime)


def test_coerce_from_digit_string(pdt):
    result = pdt._coerce(None, '1000000')
    assert isinstance(result, pendulum.DateTime)
    assert result == pendulum.from_timestamp(1000000)


def test_coerce_from_standard_datetime(pdt):
    std = datetime.datetime(2021, 6, 15, 12, 0, 0, tzinfo=datetime.timezone.utc)
    result = pdt._coerce(None, std)
    assert isinstance(result, pendulum.DateTime)


def test_coerce_from_iso_string(pdt):
    result = pdt._coerce(None, '2021-06-15T12:00:00')
    assert isinstance(result, pendulum.DateTime)


def test_process_bind_param_with_value(pdt):
    dt = pendulum.datetime(2021, 6, 15, 12, 0, 0, tz='America/New_York')
    result = pdt.process_bind_param(None, dt, None)
    assert result is not None
    assert isinstance(result, datetime.datetime)
    assert result.tzinfo is None  # naive


def test_process_bind_param_with_falsy_value(pdt):
    result = pdt.process_bind_param(None, None, None)
    assert result is None


def test_process_result_value_with_datetime(pdt):
    std = datetime.datetime(2021, 6, 15, 12, 0, 0)
    result = pdt.process_result_value(None, std, None)
    assert isinstance(result, pendulum.DateTime)
    assert result.timezone_name == 'UTC'


def test_process_result_value_with_none(pdt):
    result = pdt.process_result_value(None, None, None)
    assert result is None
