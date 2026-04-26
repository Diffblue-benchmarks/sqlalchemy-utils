import pytest

pytest.importorskip("babel")

from babel import Locale

from sqlalchemy_utils.types.locale import LocaleType


@pytest.fixture
def locale_type():
    return LocaleType()


def test_init_creates_instance():
    lt = LocaleType()
    assert lt is not None


def test_process_bind_param_with_locale_object(locale_type):
    locale = Locale.parse('en_US')
    result = locale_type.process_bind_param(locale, None)
    assert result == 'en_US'


def test_process_bind_param_with_string(locale_type):
    result = locale_type.process_bind_param('de_DE', None)
    assert result == 'de_DE'


def test_process_bind_param_with_none(locale_type):
    result = locale_type.process_bind_param(None, None)
    assert result is None


def test_process_result_value_with_string(locale_type):
    result = locale_type.process_result_value('en_US', None)
    assert isinstance(result, Locale)
    assert str(result) == 'en_US'


def test_process_result_value_with_none(locale_type):
    result = locale_type.process_result_value(None, None)
    assert result is None


def test_coerce_with_string(locale_type):
    result = locale_type._coerce('en_US')
    assert isinstance(result, Locale)
    assert str(result) == 'en_US'


def test_coerce_with_locale(locale_type):
    locale = Locale.parse('de_DE')
    result = locale_type._coerce(locale)
    assert result is locale


def test_coerce_with_none(locale_type):
    result = locale_type._coerce(None)
    assert result is None
