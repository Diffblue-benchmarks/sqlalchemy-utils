import io
import datetime
from unittest.mock import patch, MagicMock
import pytest
import sqlalchemy as sa

from sqlalchemy_utils.functions.mock import create_mock_engine, mock_engine


def get_test_engine_url():
    return "postgresql://user:pass@localhost/testdb"


def test_create_mock_engine_with_url_string():
    engine = create_mock_engine("sqlite://")
    assert engine is not None


def test_create_mock_engine_with_engine_object():
    real_engine = sa.create_engine("sqlite://")
    engine = create_mock_engine(real_engine)
    assert engine is not None


def test_create_mock_engine_without_stream():
    engine = create_mock_engine("sqlite://")
    assert engine is not None


def test_create_mock_engine_with_stream():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    assert engine is not None


def test_create_mock_engine_stream_receives_ddl():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    tbl = sa.Table("test_table", meta, sa.Column("id", sa.Integer, primary_key=True))
    meta.create_all(engine)
    output = stream.getvalue()
    assert "test_table" in output


def test_create_mock_engine_no_stream_dump_returns_none():
    engine = create_mock_engine("sqlite://")
    meta = sa.MetaData()
    tbl = sa.Table("test_table2", meta, sa.Column("id", sa.Integer, primary_key=True))
    # No stream - should silently not write anything, no exception
    meta.create_all(engine)


def test_create_mock_engine_with_stream_integer_column_default():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    tbl = sa.Table(
        "test_int_table",
        meta,
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("value", sa.Integer, default=42),
    )
    meta.create_all(engine)
    output = stream.getvalue()
    assert output is not None


def test_create_mock_engine_render_literal_integer():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    tbl = sa.Table(
        "test_lit_int",
        meta,
        sa.Column("id", sa.Integer, primary_key=True),
    )
    meta.create_all(engine)


def test_create_mock_engine_render_literal_date():
    stream = io.StringIO()
    engine = create_mock_engine("postgresql://user:pass@localhost/testdb", stream=stream)
    meta = sa.MetaData()
    tbl = sa.Table(
        "test_lit_date",
        meta,
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("created", sa.Date, default=datetime.date.today),
    )
    # Just check it doesn't raise on DDL
    meta.create_all(engine)


def test_create_mock_engine_render_literal_string():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    tbl = sa.Table(
        "test_lit_str",
        meta,
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String, default="hello"),
    )
    meta.create_all(engine)


def test_mock_engine_context_manager_basic():
    engine = sa.create_engine("sqlite://")
    with mock_engine("engine") as stream:
        meta = sa.MetaData()
        tbl = sa.Table("mock_tbl", meta, sa.Column("id", sa.Integer, primary_key=True))
        meta.create_all(engine)
    assert stream is not None


def test_mock_engine_context_manager_with_existing_stream():
    engine = sa.create_engine("sqlite://")
    my_stream = io.StringIO()
    with mock_engine("engine", stream=my_stream) as stream:
        assert stream is my_stream


def test_mock_engine_context_manager_restores_engine():
    engine = sa.create_engine("sqlite://")
    original_url = str(engine.url)
    with mock_engine("engine") as stream:
        pass
    assert str(engine.url) == original_url


def test_mock_engine_invalid_expression_raises():
    with pytest.raises(ValueError):
        with mock_engine("__totally_nonexistent_variable_xyz__") as stream:
            pass


def test_create_mock_engine_from_engine_url():
    real_engine = sa.create_engine("sqlite://")
    stream = io.StringIO()
    engine = create_mock_engine(real_engine, stream=stream)
    meta = sa.MetaData()
    tbl = sa.Table("url_tbl", meta, sa.Column("id", sa.Integer, primary_key=True))
    meta.create_all(engine)
    output = stream.getvalue()
    assert "url_tbl" in output


def test_render_literal_value_integer_bindparam():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    t = sa.Table("t_int_bp", meta, sa.Column("x", sa.Integer))
    stmt = t.insert().values(x=42)
    engine.execute(stmt)
    assert "42" in stream.getvalue()


def test_render_literal_value_date_bindparam():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    t = sa.Table("t_date_bp", meta, sa.Column("d", sa.Date))
    d = datetime.date(2023, 6, 15)
    stmt = t.insert().values(d=d)
    engine.execute(stmt)
    assert "2023-06-15" in stream.getvalue()


def test_render_literal_value_datetime_bindparam():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    t = sa.Table("t_dt_bp", meta, sa.Column("dt", sa.DateTime))
    dt = datetime.datetime(2023, 6, 15, 10, 30, 0)
    stmt = t.insert().values(dt=dt)
    engine.execute(stmt)
    assert "2023-06-15" in stream.getvalue()


def test_render_literal_value_string_fallback_bindparam():
    stream = io.StringIO()
    engine = create_mock_engine("sqlite://", stream=stream)
    meta = sa.MetaData()
    t = sa.Table("t_str_bp", meta, sa.Column("name", sa.String))
    stmt = t.insert().values(name="hello")
    engine.execute(stmt)
    assert "hello" in stream.getvalue()


def test_create_mock_engine_old_sqlalchemy_fallback():
    """Test that AttributeError on sa.create_mock_engine falls back to sa.create_engine (lines 52-53)."""
    fake_engine = MagicMock()
    with patch.object(sa, 'create_mock_engine', side_effect=AttributeError("old SA")):
        with patch.object(sa, 'create_engine', return_value=fake_engine) as mock_create_engine:
            result = create_mock_engine("sqlite://")
            mock_create_engine.assert_called_once()
            call_kwargs = mock_create_engine.call_args
            assert call_kwargs[1].get('strategy') == 'mock' or 'mock' in str(call_kwargs)
            assert result is fake_engine
