import pytest
from sqlalchemy_utils.types.scalar_list import ScalarListType, ScalarListException


class TestScalarListTypeInit:
    def test_default_coerce_and_separator(self):
        t = ScalarListType()
        assert t.separator == ','
        assert t.coerce_func is str

    def test_custom_separator(self):
        t = ScalarListType(separator='|')
        assert t.separator == '|'

    def test_custom_coerce_func(self):
        t = ScalarListType(coerce_func=int)
        assert t.coerce_func is int

    def test_separator_coerced_to_str(self):
        t = ScalarListType(separator=42)
        assert t.separator == '42'


class TestScalarListTypeProcessBindParam:
    def test_none_returns_none(self):
        t = ScalarListType()
        assert t.process_bind_param(None, None) is None

    def test_list_of_strings(self):
        t = ScalarListType()
        result = t.process_bind_param(['a', 'b', 'c'], None)
        assert result == 'a,b,c'

    def test_list_of_ints(self):
        t = ScalarListType(coerce_func=int)
        result = t.process_bind_param([1, 2, 3], None)
        assert result == '1,2,3'

    def test_custom_separator(self):
        t = ScalarListType(separator='|')
        result = t.process_bind_param(['x', 'y'], None)
        assert result == 'x|y'

    def test_raises_when_value_contains_separator(self):
        t = ScalarListType()
        with pytest.raises(ScalarListException):
            t.process_bind_param(['a,b', 'c'], None)

    def test_empty_list(self):
        t = ScalarListType()
        result = t.process_bind_param([], None)
        assert result == ''


class TestScalarListTypeProcessResultValue:
    def test_none_returns_none(self):
        t = ScalarListType()
        assert t.process_result_value(None, None) is None

    def test_empty_string_returns_empty_list(self):
        t = ScalarListType()
        assert t.process_result_value('', None) == []

    def test_string_of_values(self):
        t = ScalarListType()
        result = t.process_result_value('a,b,c', None)
        assert result == ['a', 'b', 'c']

    def test_coerce_to_int(self):
        t = ScalarListType(coerce_func=int)
        result = t.process_result_value('1,2,3', None)
        assert result == [1, 2, 3]

    def test_custom_separator(self):
        t = ScalarListType(separator='|')
        result = t.process_result_value('x|y|z', None)
        assert result == ['x', 'y', 'z']
