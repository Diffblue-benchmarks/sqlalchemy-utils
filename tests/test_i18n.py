import pytest
from unittest.mock import MagicMock
import sqlalchemy as sa
from sqlalchemy.ext.hybrid import hybrid_property

from sqlalchemy_utils.i18n import (
    get_locale,
    cast_locale,
    cast_locale_expr,
    compile_cast_locale_expr,
    TranslationHybrid,
)
from sqlalchemy_utils.exceptions import ImproperlyConfigured

try:
    import babel
    HAS_BABEL = True
except ImportError:
    HAS_BABEL = False


class MockAttr:
    def __init__(self, key):
        self.key = key


class MockObj:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_get_locale_returns_english_locale():
    result = get_locale()
    assert isinstance(result, babel.Locale)
    assert result == babel.Locale('en')


def test_get_locale_raises_when_babel_is_none(monkeypatch):
    import sqlalchemy_utils.i18n as i18n_module
    monkeypatch.setattr(i18n_module, 'babel', None)
    with pytest.raises(ImproperlyConfigured):
        i18n_module.get_locale()


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_cast_locale_with_string_returns_string():
    attr = MockAttr('name')
    result = cast_locale(None, 'en', attr)
    assert result == 'en'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_cast_locale_with_babel_locale_returns_str():
    attr = MockAttr('name')
    locale = babel.Locale('en')
    result = cast_locale(None, locale, attr)
    assert result == str(locale)


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_cast_locale_with_callable_two_args():
    attr = MockAttr('name')
    obj = object()

    def locale_func(o, key):
        return 'fr'

    result = cast_locale(obj, locale_func, attr)
    assert result == 'fr'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_cast_locale_with_callable_falls_back_to_one_arg():
    attr = MockAttr('name')
    obj = object()

    def locale_func(o):
        return 'de'

    result = cast_locale(obj, locale_func, attr)
    assert result == 'de'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_cast_locale_with_callable_falls_back_to_zero_args():
    attr = MockAttr('name')
    obj = object()

    def locale_func():
        return 'ja'

    result = cast_locale(obj, locale_func, attr)
    assert result == 'ja'


def test_cast_locale_expr_init():
    cls = object()
    locale = 'en'
    attr = MockAttr('translations')
    expr = cast_locale_expr(cls, locale, attr)
    assert expr.cls is cls
    assert expr.locale == 'en'
    assert expr.attr is attr


def test_compile_cast_locale_expr_with_string_locale():
    cls = object()
    attr = MockAttr('name')
    element = cast_locale_expr(cls, 'en', attr)
    compiler = MagicMock()
    result = compile_cast_locale_expr(element, compiler)
    assert result == "'en'"


def test_compile_cast_locale_expr_with_non_string_locale():
    cls = object()
    attr = MockAttr('name')
    non_string_locale = sa.literal('en')
    element = cast_locale_expr(cls, non_string_locale, attr)
    compiler = MagicMock()
    compiler.process.return_value = 'processed_locale'
    result = compile_cast_locale_expr(element, compiler)
    compiler.process.assert_called_once()
    assert result == 'processed_locale'


def test_translation_hybrid_init_raises_without_babel(monkeypatch):
    import sqlalchemy_utils.i18n as i18n_module
    monkeypatch.setattr(i18n_module, 'babel', None)
    with pytest.raises(ImproperlyConfigured):
        i18n_module.TranslationHybrid('en', 'fr')


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_init_stores_attributes():
    th = TranslationHybrid('en', 'fr', default_value='N/A')
    assert th.current_locale == 'en'
    assert th.default_locale == 'fr'
    assert th.default_value == 'N/A'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_init_default_value_is_none():
    th = TranslationHybrid('en', 'fr')
    assert th.default_value is None


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_getter_returns_current_locale_value():
    th = TranslationHybrid('en', 'fr')
    attr = MockAttr('translations')
    obj = MockObj(translations={'en': 'hello', 'fr': 'bonjour'})
    getter = th.getter_factory(attr)
    assert getter(obj) == 'hello'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_getter_falls_back_to_default_locale():
    th = TranslationHybrid('de', 'fr')
    attr = MockAttr('translations')
    obj = MockObj(translations={'en': 'hello', 'fr': 'bonjour'})
    getter = th.getter_factory(attr)
    assert getter(obj) == 'bonjour'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_getter_returns_default_value_when_no_match():
    th = TranslationHybrid('de', 'it', default_value='N/A')
    attr = MockAttr('translations')
    obj = MockObj(translations={'en': 'hello', 'fr': 'bonjour'})
    getter = th.getter_factory(attr)
    assert getter(obj) == 'N/A'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_getter_returns_default_value_when_translations_none():
    th = TranslationHybrid('en', 'fr', default_value='N/A')
    attr = MockAttr('translations')
    obj = MockObj(translations=None)
    getter = th.getter_factory(attr)
    assert getter(obj) == 'N/A'


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_setter_initializes_dict_when_none():
    th = TranslationHybrid('en', 'fr')
    attr = MockAttr('translations')
    obj = MockObj(translations=None)
    setter = th.setter_factory(attr)
    setter(obj, 'hello')
    assert obj.translations == {'en': 'hello'}


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_setter_updates_existing_dict():
    th = TranslationHybrid('en', 'fr')
    attr = MockAttr('translations')
    obj = MockObj(translations={'fr': 'bonjour'})
    setter = th.setter_factory(attr)
    setter(obj, 'hello')
    assert obj.translations == {'fr': 'bonjour', 'en': 'hello'}


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_expr_factory_returns_coalesce():
    th = TranslationHybrid('en', 'fr')
    attr = MockAttr('translations')
    mock_cls_attr = MagicMock()
    mock_cls = MagicMock()
    mock_cls.translations = mock_cls_attr
    expr_func = th.expr_factory(attr)
    result = expr_func(mock_cls)
    assert result is not None


@pytest.mark.skipif(not HAS_BABEL, reason="babel not installed")
def test_translation_hybrid_call_returns_hybrid_property():
    th = TranslationHybrid('en', 'fr')
    attr = MockAttr('translations')
    result = th(attr)
    assert isinstance(result, hybrid_property)
