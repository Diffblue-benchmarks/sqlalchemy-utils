import pytest
import sqlalchemy as sa
from unittest.mock import MagicMock
from sqlalchemy_utils.types.bit import BitType


class TestBitTypeInit:
    def test_default_length(self):
        bit_type = BitType()
        assert bit_type.length == 1

    def test_custom_length(self):
        bit_type = BitType(length=8)
        assert bit_type.length == 8

    def test_inherits_type_decorator(self):
        bit_type = BitType()
        assert isinstance(bit_type, sa.types.TypeDecorator)


class TestBitTypeLoadDialectImpl:
    def _make_dialect(self, name):
        dialect = MagicMock()
        dialect.name = name
        dialect.type_descriptor.side_effect = lambda x: x
        return dialect

    def test_postgresql_dialect(self):
        bit_type = BitType(length=4)
        dialect = self._make_dialect('postgresql')
        result = bit_type.load_dialect_impl(dialect)
        assert result is not None

    def test_sqlite_dialect(self):
        bit_type = BitType(length=4)
        dialect = self._make_dialect('sqlite')
        result = bit_type.load_dialect_impl(dialect)
        assert result is not None

    def test_other_dialect(self):
        bit_type = BitType(length=4)
        dialect = self._make_dialect('mysql')
        result = bit_type.load_dialect_impl(dialect)
        assert result is not None
