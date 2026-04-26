import pytest
from unittest.mock import patch

from sqlalchemy_utils.types.currency import CurrencyType
from sqlalchemy_utils.primitives import Currency
from sqlalchemy_utils import ImproperlyConfigured


class TestCurrencyTypeInit:
    def test_init_raises_when_babel_is_none(self):
        with patch('sqlalchemy_utils.types.currency.i18n') as mock_i18n:
            mock_i18n.babel = None
            with pytest.raises(ImproperlyConfigured):
                CurrencyType()

    def test_init_succeeds_when_babel_available(self):
        ct = CurrencyType()
        assert ct is not None

    def test_init_passes_args_to_super(self):
        ct = CurrencyType()
        assert isinstance(ct, CurrencyType)


class TestCurrencyTypeProcessBindParam:
    def setup_method(self):
        self.ct = CurrencyType()
        self.dialect = None

    def test_process_bind_param_with_currency_instance(self):
        currency = Currency('USD')
        result = self.ct.process_bind_param(currency, self.dialect)
        assert result == 'USD'

    def test_process_bind_param_with_string(self):
        result = self.ct.process_bind_param('EUR', self.dialect)
        assert result == 'EUR'

    def test_process_bind_param_with_none(self):
        result = self.ct.process_bind_param(None, self.dialect)
        assert result is None


class TestCurrencyTypeProcessResultValue:
    def setup_method(self):
        self.ct = CurrencyType()
        self.dialect = None

    def test_process_result_value_with_string(self):
        result = self.ct.process_result_value('USD', self.dialect)
        assert isinstance(result, Currency)
        assert result.code == 'USD'

    def test_process_result_value_with_none(self):
        result = self.ct.process_result_value(None, self.dialect)
        assert result is None


class TestCurrencyTypeCoerce:
    def setup_method(self):
        self.ct = CurrencyType()

    def test_coerce_with_string_returns_currency(self):
        result = self.ct._coerce('USD')
        assert isinstance(result, Currency)
        assert result.code == 'USD'

    def test_coerce_with_none_returns_none(self):
        result = self.ct._coerce(None)
        assert result is None

    def test_coerce_with_currency_returns_same(self):
        currency = Currency('EUR')
        result = self.ct._coerce(currency)
        assert result is currency
