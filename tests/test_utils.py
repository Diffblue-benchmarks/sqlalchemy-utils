import pytest
from sqlalchemy_utils.utils import str_coercible, is_sequence, starts_with


def test_str_coercible_adds_str_method():
    @str_coercible
    class MyClass:
        def __unicode__(self):
            return "hello"

    obj = MyClass()
    assert str(obj) == "hello"


def test_str_coercible_returns_class():
    class MyClass:
        def __unicode__(self):
            return "world"

    result = str_coercible(MyClass)
    assert result is MyClass


def test_is_sequence_with_list():
    assert is_sequence([1, 2, 3]) is True


def test_is_sequence_with_tuple():
    assert is_sequence((1, 2)) is True


def test_is_sequence_with_string():
    assert is_sequence("hello") is False


def test_is_sequence_with_generator():
    assert is_sequence(x for x in range(3)) is True


def test_starts_with_matching_prefix():
    assert starts_with([1, 2, 3], [1, 2]) is True


def test_starts_with_non_matching_prefix():
    assert starts_with([1, 2, 3], [2, 3]) is False


def test_starts_with_equal_sequences():
    assert starts_with([1, 2], [1, 2]) is True


def test_starts_with_empty_prefix():
    assert starts_with([1, 2, 3], []) is True
