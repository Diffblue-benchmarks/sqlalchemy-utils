import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy_utils.types.url import URLType


class TestURLTypeProcessBindParam:
    def setup_method(self):
        self.url_type = URLType()
        self.dialect = None

    def test_process_bind_param_with_string_returns_string(self):
        result = self.url_type.process_bind_param("http://example.com", self.dialect)
        assert result == "http://example.com"

    def test_process_bind_param_with_none_returns_none(self):
        result = self.url_type.process_bind_param(None, self.dialect)
        assert result is None

    def test_process_bind_param_with_furl_object_returns_string(self):
        class FakeFurl:
            def __init__(self, url):
                self._url = url

            def __str__(self):
                return self._url

        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', FakeFurl):
            url_type = URLType()
            furl_value = FakeFurl("http://example.com")
            result = url_type.process_bind_param(furl_value, self.dialect)
            assert result == "http://example.com"

    def test_process_bind_param_with_none_furl_and_string(self):
        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', None):
            url_type = URLType()
            result = url_type.process_bind_param("http://example.com", self.dialect)
            assert result == "http://example.com"

    def test_process_bind_param_with_none_furl_and_none_value(self):
        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', None):
            url_type = URLType()
            result = url_type.process_bind_param(None, self.dialect)
            assert result is None


class TestURLTypeProcessResultValue:
    def setup_method(self):
        self.url_type = URLType()
        self.dialect = None

    def test_process_result_value_with_none_furl_returns_value(self):
        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', None):
            url_type = URLType()
            result = url_type.process_result_value("http://example.com", self.dialect)
            assert result == "http://example.com"

    def test_process_result_value_with_none_value_returns_none(self):
        import sqlalchemy_utils.types.url as url_module
        mock_furl_class = MagicMock()
        with patch.object(url_module, 'furl', mock_furl_class):
            url_type = URLType()
            result = url_type.process_result_value(None, self.dialect)
            assert result is None

    def test_process_result_value_with_value_returns_furl_object(self):
        import sqlalchemy_utils.types.url as url_module
        mock_furl_class = MagicMock()
        mock_furl_instance = MagicMock()
        mock_furl_class.return_value = mock_furl_instance
        with patch.object(url_module, 'furl', mock_furl_class):
            url_type = URLType()
            result = url_type.process_result_value("http://example.com", self.dialect)
            mock_furl_class.assert_called_with("http://example.com")
            assert result == mock_furl_instance


class TestURLTypeCoerce:
    def setup_method(self):
        self.url_type = URLType()

    def test_coerce_with_none_furl_returns_value(self):
        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', None):
            url_type = URLType()
            result = url_type._coerce("http://example.com")
            assert result == "http://example.com"

    def test_coerce_with_none_value_returns_none(self):
        import sqlalchemy_utils.types.url as url_module
        mock_furl_class = MagicMock()
        with patch.object(url_module, 'furl', mock_furl_class):
            url_type = URLType()
            result = url_type._coerce(None)
            assert result is None

    def test_coerce_with_string_returns_furl_object(self):
        class FakeFurl:
            def __init__(self, url):
                self._url = url

        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', FakeFurl):
            url_type = URLType()
            result = url_type._coerce("http://example.com")
            assert isinstance(result, FakeFurl)

    def test_coerce_with_furl_instance_returns_same(self):
        class FakeFurl:
            def __init__(self, url):
                self._url = url

        import sqlalchemy_utils.types.url as url_module
        with patch.object(url_module, 'furl', FakeFurl):
            url_type = URLType()
            furl_instance = FakeFurl("http://example.com")
            result = url_type._coerce(furl_instance)
            assert result is furl_instance


class TestURLTypePythonType:
    def test_python_type_returns_impl_python_type(self):
        url_type = URLType()
        result = url_type.python_type
        assert result == str
