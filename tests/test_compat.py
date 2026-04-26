import pytest
from sqlalchemy_utils.compat import get_sqlalchemy_version


def test_get_sqlalchemy_version_returns_tuple():
    result = get_sqlalchemy_version()
    assert isinstance(result, tuple)
    assert len(result) >= 1


def test_get_sqlalchemy_version_with_full_version():
    result = get_sqlalchemy_version("1.4.36")
    assert result == (1, 4, 36)


def test_get_sqlalchemy_version_with_major_minor():
    result = get_sqlalchemy_version("2.0")
    assert result == (2, 0)


def test_get_sqlalchemy_version_with_major_only():
    result = get_sqlalchemy_version("2")
    assert result == (2,)


def test_get_sqlalchemy_version_with_invalid_string():
    result = get_sqlalchemy_version("invalid")
    assert result == ()


def test_get_sqlalchemy_version_with_empty_string():
    result = get_sqlalchemy_version("")
    assert result == ()
