import uuid

import pytest

from sqlalchemy_utils.types.uuid import UUIDType


class MockDialect:
    def __init__(self, name):
        self.name = name

    def type_descriptor(self, type_):
        return type_


class TestUUIDTypeInit:
    def test_default_init(self):
        t = UUIDType()
        assert t.binary is True
        assert t.native is True

    def test_custom_init(self):
        t = UUIDType(binary=False, native=False)
        assert t.binary is False
        assert t.native is False


class TestUUIDTypeRepr:
    def test_repr(self):
        t = UUIDType()
        result = repr(t)
        assert "UUIDType" in result


class TestUUIDTypeLoadDialectImpl:
    def test_postgresql_native(self):
        t = UUIDType(native=True)
        dialect = MockDialect("postgresql")
        result = t.load_dialect_impl(dialect)
        from sqlalchemy.dialects.postgresql import UUID
        assert isinstance(result, UUID)

    def test_cockroachdb_native(self):
        t = UUIDType(native=True)
        dialect = MockDialect("cockroachdb")
        result = t.load_dialect_impl(dialect)
        from sqlalchemy.dialects.postgresql import UUID
        assert isinstance(result, UUID)

    def test_mssql_native(self):
        t = UUIDType(native=True)
        dialect = MockDialect("mssql")
        result = t.load_dialect_impl(dialect)
        from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
        assert isinstance(result, UNIQUEIDENTIFIER)

    def test_fallback_binary(self):
        t = UUIDType(native=False, binary=True)
        dialect = MockDialect("sqlite")
        result = t.load_dialect_impl(dialect)
        from sqlalchemy import types
        assert isinstance(result, types.BINARY)

    def test_fallback_char(self):
        t = UUIDType(native=False, binary=False)
        dialect = MockDialect("sqlite")
        result = t.load_dialect_impl(dialect)
        from sqlalchemy import types
        assert isinstance(result, types.CHAR)

    def test_non_native_sqlite(self):
        t = UUIDType(native=True, binary=True)
        dialect = MockDialect("sqlite")
        result = t.load_dialect_impl(dialect)
        from sqlalchemy import types
        assert isinstance(result, types.BINARY)


class TestUUIDTypeCoerce:
    def test_none_value(self):
        result = UUIDType._coerce(None)
        assert result is None

    def test_uuid_passthrough(self):
        val = uuid.uuid4()
        result = UUIDType._coerce(val)
        assert result is val

    def test_string_uuid(self):
        val = str(uuid.uuid4())
        result = UUIDType._coerce(val)
        assert isinstance(result, uuid.UUID)
        assert str(result) == val

    def test_bytes_uuid(self):
        val = uuid.uuid4()
        result = UUIDType._coerce(val.bytes)
        assert isinstance(result, uuid.UUID)
        assert result == val


class TestUUIDTypeProcessLiteralParam:
    def test_process_literal_param(self):
        t = UUIDType()
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_literal_param(val, dialect)
        # Depending on sqlalchemy version, result is either quoted or raw
        assert result == val or result == f"'{val}'"

    def test_process_literal_param_none(self):
        t = UUIDType()
        dialect = MockDialect("sqlite")
        result = t.process_literal_param(None, dialect)
        assert result is None


class TestUUIDTypeProcessBindParam:
    def test_none_value(self):
        t = UUIDType()
        dialect = MockDialect("sqlite")
        assert t.process_bind_param(None, dialect) is None

    def test_postgresql_native_uuid_object(self):
        t = UUIDType(native=True)
        dialect = MockDialect("postgresql")
        val = uuid.uuid4()
        result = t.process_bind_param(val, dialect)
        assert result == str(val)

    def test_postgresql_native_string_uuid(self):
        t = UUIDType(native=True)
        dialect = MockDialect("postgresql")
        val = uuid.uuid4()
        result = t.process_bind_param(str(val), dialect)
        assert result == str(val)

    def test_mssql_native(self):
        t = UUIDType(native=True)
        dialect = MockDialect("mssql")
        val = uuid.uuid4()
        result = t.process_bind_param(val, dialect)
        assert result == str(val)

    def test_binary_fallback(self):
        t = UUIDType(native=False, binary=True)
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_bind_param(val, dialect)
        assert result == val.bytes

    def test_char_fallback(self):
        t = UUIDType(native=False, binary=False)
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_bind_param(val, dialect)
        assert result == val.hex

    def test_non_native_sqlite_binary(self):
        t = UUIDType(native=True, binary=True)
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_bind_param(val, dialect)
        assert result == val.bytes


class TestUUIDTypeProcessResultValue:
    def test_none_value(self):
        t = UUIDType()
        dialect = MockDialect("sqlite")
        assert t.process_result_value(None, dialect) is None

    def test_postgresql_native_string(self):
        t = UUIDType(native=True)
        dialect = MockDialect("postgresql")
        val = uuid.uuid4()
        result = t.process_result_value(str(val), dialect)
        assert result == val

    def test_postgresql_native_uuid_object(self):
        t = UUIDType(native=True)
        dialect = MockDialect("postgresql")
        val = uuid.uuid4()
        result = t.process_result_value(val, dialect)
        assert result is val

    def test_mssql_native_string(self):
        t = UUIDType(native=True)
        dialect = MockDialect("mssql")
        val = uuid.uuid4()
        result = t.process_result_value(str(val), dialect)
        assert result == val

    def test_binary_fallback(self):
        t = UUIDType(native=False, binary=True)
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_result_value(val.bytes, dialect)
        assert result == val

    def test_char_fallback(self):
        t = UUIDType(native=False, binary=False)
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_result_value(val.hex, dialect)
        assert result == val

    def test_non_native_sqlite_binary(self):
        t = UUIDType(native=True, binary=True)
        dialect = MockDialect("sqlite")
        val = uuid.uuid4()
        result = t.process_result_value(val.bytes, dialect)
        assert result == val
