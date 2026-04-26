import json
import pytest
from unittest.mock import MagicMock

import sqlalchemy as sa
from sqlalchemy_utils.types.json import JSONType, has_postgres_json


def make_dialect(name):
    dialect = MagicMock()
    dialect.name = name
    dialect.type_descriptor = lambda t: t
    return dialect


# Tests for PostgresJSONType.get_col_spec (lines 17-18)
def test_postgres_json_type_get_col_spec():
    from sqlalchemy_utils.types import json as json_module
    if not json_module.has_postgres_json:
        pjt = json_module.PostgresJSONType()
        assert pjt.get_col_spec() == 'json'
    else:
        pytest.skip("PostgresJSONType only defined when has_postgres_json is False")


# Tests for JSONType.__init__ (lines 56-57)
def test_json_type_init():
    json_type = JSONType()
    assert json_type is not None
    assert isinstance(json_type, sa.types.TypeDecorator)


def test_json_type_init_hashable_false():
    json_type = JSONType()
    assert json_type.hashable is False


# Tests for JSONType.load_dialect_impl (lines 59-67)
def test_load_dialect_impl_postgresql():
    json_type = JSONType()
    dialect = make_dialect('postgresql')
    result = json_type.load_dialect_impl(dialect)
    assert result is not None


def test_load_dialect_impl_non_postgresql():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    result = json_type.load_dialect_impl(dialect)
    assert result is not None


def test_load_dialect_impl_mysql():
    json_type = JSONType()
    dialect = make_dialect('mysql')
    result = json_type.load_dialect_impl(dialect)
    assert result is not None


# Tests for JSONType.process_bind_param (lines 69-74)
def test_process_bind_param_none_value_non_pg():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    result = json_type.process_bind_param(None, dialect)
    assert result is None


def test_process_bind_param_dict_non_pg():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    data = {'key': 'value', 'number': 42}
    result = json_type.process_bind_param(data, dialect)
    assert result == json.dumps(data)


def test_process_bind_param_list_non_pg():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    data = [1, 2, 3]
    result = json_type.process_bind_param(data, dialect)
    assert result == json.dumps(data)


def test_process_bind_param_postgresql_returns_value():
    json_type = JSONType()
    dialect = make_dialect('postgresql')
    data = {'key': 'value'}
    result = json_type.process_bind_param(data, dialect)
    if has_postgres_json:
        assert result == data
    else:
        assert result == json.dumps(data)


def test_process_bind_param_postgresql_none():
    json_type = JSONType()
    dialect = make_dialect('postgresql')
    result = json_type.process_bind_param(None, dialect)
    if has_postgres_json:
        assert result is None
    else:
        assert result is None


# Tests for JSONType.process_result_value (lines 76-81)
def test_process_result_value_postgresql():
    json_type = JSONType()
    dialect = make_dialect('postgresql')
    data = {'key': 'value'}
    result = json_type.process_result_value(data, dialect)
    assert result == data


def test_process_result_value_postgresql_none():
    json_type = JSONType()
    dialect = make_dialect('postgresql')
    result = json_type.process_result_value(None, dialect)
    assert result is None


def test_process_result_value_none_non_pg():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    result = json_type.process_result_value(None, dialect)
    assert result is None


def test_process_result_value_json_string_non_pg():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    data = {'key': 'value', 'number': 42}
    result = json_type.process_result_value(json.dumps(data), dialect)
    assert result == data


def test_process_result_value_list_non_pg():
    json_type = JSONType()
    dialect = make_dialect('sqlite')
    data = [1, 2, 3]
    result = json_type.process_result_value(json.dumps(data), dialect)
    assert result == data
