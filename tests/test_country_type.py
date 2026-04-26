import pytest
from unittest.mock import MagicMock

from sqlalchemy_utils.types.country import CountryType
from sqlalchemy_utils.primitives.country import Country


@pytest.fixture
def country_type():
    return CountryType()


@pytest.fixture
def dialect():
    return MagicMock()


class TestProcessBindParam:
    def test_with_country_object_returns_code(self, country_type, dialect):
        country = Country('US')
        result = country_type.process_bind_param(country, dialect)
        assert result == 'US'

    def test_with_string_returns_string(self, country_type, dialect):
        result = country_type.process_bind_param('FI', dialect)
        assert result == 'FI'

    def test_with_none_returns_none(self, country_type, dialect):
        result = country_type.process_bind_param(None, dialect)
        assert result is None


class TestProcessResultValue:
    def test_with_value_returns_country(self, country_type, dialect):
        result = country_type.process_result_value('US', dialect)
        assert isinstance(result, Country)
        assert result.code == 'US'

    def test_with_none_returns_none(self, country_type, dialect):
        result = country_type.process_result_value(None, dialect)
        assert result is None


class TestCoerce:
    def test_with_none_returns_none(self, country_type):
        result = country_type._coerce(None)
        assert result is None

    def test_with_string_returns_country(self, country_type):
        result = country_type._coerce('US')
        assert isinstance(result, Country)
        assert result.code == 'US'

    def test_with_country_returns_same(self, country_type):
        country = Country('FI')
        result = country_type._coerce(country)
        assert result is country
