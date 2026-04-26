import pytest
from babel import Locale
from sqlalchemy_utils import i18n
from sqlalchemy_utils.primitives.country import Country


@pytest.fixture(autouse=True)
def set_locale():
    i18n.get_locale = lambda: Locale('en')


def test_init_with_string():
    c = Country('FI')
    assert c.code == 'FI'


def test_init_with_country():
    c = Country(Country('FI'))
    assert c.code == 'FI'


def test_init_with_invalid_type_raises_type_error():
    with pytest.raises(TypeError):
        Country(None)


def test_init_with_invalid_type_int_raises_type_error():
    with pytest.raises(TypeError):
        Country(123)


def test_name():
    c = Country('FI')
    assert c.name == 'Finland'


def test_validate_invalid_code_raises_value_error():
    with pytest.raises(ValueError):
        Country.validate('UnknownCode')


def test_validate_valid_code():
    Country.validate('FI')


def test_eq_country_equal():
    assert Country('FI') == Country('FI')


def test_eq_country_not_equal():
    assert not (Country('FI') == Country('US'))


def test_eq_string():
    assert Country('FI') == 'FI'


def test_eq_other_type_returns_not_implemented():
    result = Country('FI').__eq__(123)
    assert result is NotImplemented


def test_hash():
    assert hash(Country('FI')) == hash('FI')


def test_ne_equal():
    assert not (Country('FI') != Country('FI'))


def test_ne_not_equal():
    assert Country('FI') != Country('US')


def test_lt_country():
    assert Country('FI') < Country('US')


def test_lt_string():
    assert Country('FI') < 'US'


def test_lt_not_less():
    assert not (Country('US') < Country('FI'))


def test_lt_other_type_returns_not_implemented():
    result = Country('FI').__lt__(123)
    assert result is NotImplemented


def test_repr():
    assert repr(Country('FI')) == "Country('FI')"


def test_unicode():
    c = Country('FI')
    assert c.__unicode__() == 'Finland'
