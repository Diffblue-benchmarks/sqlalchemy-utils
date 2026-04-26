import pytest
from babel import Locale
from sqlalchemy_utils import i18n
from sqlalchemy_utils.primitives.currency import Currency


@pytest.fixture(autouse=True)
def set_locale():
    i18n.get_locale = lambda: Locale('en')


def test_init_with_valid_string():
    c = Currency('USD')
    assert c.code == 'USD'


def test_init_with_currency_instance():
    usd = Currency('USD')
    c = Currency(usd)
    assert c.code == usd


def test_init_with_invalid_type_raises_type_error():
    with pytest.raises(TypeError):
        Currency(123)


def test_validate_with_invalid_code_raises_value_error():
    with pytest.raises(ValueError):
        Currency.validate('INVALID')


def test_validate_with_valid_code():
    Currency.validate('EUR')


def test_symbol():
    c = Currency('USD')
    assert c.symbol == '$'


def test_name():
    c = Currency('USD')
    assert c.name == 'US Dollar'


def test_eq_same_currency():
    assert Currency('USD') == Currency('USD')


def test_eq_different_currency():
    assert not (Currency('USD') == Currency('EUR'))


def test_eq_with_string():
    assert Currency('USD') == 'USD'


def test_eq_with_non_currency_non_string():
    result = Currency('USD').__eq__(42)
    assert result is NotImplemented


def test_ne_different_currency():
    assert Currency('USD') != Currency('EUR')


def test_ne_same_currency():
    assert not (Currency('USD') != Currency('USD'))


def test_hash():
    assert hash(Currency('USD')) == hash('USD')


def test_hash_set():
    assert len({Currency('USD'), Currency('USD')}) == 1


def test_repr():
    assert repr(Currency('USD')) == "Currency('USD')"


def test_unicode():
    c = Currency('USD')
    assert c.__unicode__() == 'USD'
