import io

import pytest
import sqlalchemy as sa

from sqlalchemy_utils.functions.render import render_expression, render_statement


def test_render_expression_creates_stream_when_none():
    result = render_expression(
        "sa.Table('test', sa.MetaData(), sa.Column('id', sa.Integer)).create(engine)",
        'sqlite://',
    )
    assert hasattr(result, 'getvalue')


def test_render_expression_uses_provided_stream():
    stream = io.StringIO()
    result = render_expression(
        "sa.Table('test', sa.MetaData(), sa.Column('id', sa.Integer)).create(engine)",
        'sqlite://',
        stream=stream,
    )
    assert result is stream


def test_render_expression_with_engine_bind():
    engine = sa.create_engine('sqlite://')
    result = render_expression(
        "sa.Table('mytest', sa.MetaData(), sa.Column('id', sa.Integer)).create(engine)",
        engine,
    )
    assert 'mytest' in result.getvalue().lower()


def test_render_expression_generates_create_table_sql():
    stream = io.StringIO()
    render_expression(
        "sa.Table('mytable', sa.MetaData(), sa.Column('id', sa.Integer)).create(engine)",
        'sqlite://',
        stream=stream,
    )
    content = stream.getvalue()
    assert 'mytable' in content


def test_render_expression_raises_for_unresolvable_expression():
    with pytest.raises(ValueError):
        render_expression('__this_var_does_not_exist_anywhere_12345__', 'sqlite://')


@pytest.mark.skip(reason="render_statement uses engine.execute() removed in SQLAlchemy 2.0")
def test_render_statement_with_core_statement():
    engine = sa.create_engine('sqlite://')
    metadata = sa.MetaData()
    table = sa.Table('foo', metadata, sa.Column('id', sa.Integer))
    stmt = sa.select(table)
    result = render_statement(stmt, bind=engine)
    assert isinstance(result, str)


@pytest.mark.skip(reason="render_statement uses engine.execute() removed in SQLAlchemy 2.0")
def test_render_statement_returns_string_with_sql():
    engine = sa.create_engine('sqlite://')
    metadata = sa.MetaData()
    table = sa.Table('bar', metadata, sa.Column('id', sa.Integer))
    stmt = sa.select(table)
    result = render_statement(stmt, bind=engine)
    assert 'bar' in result


@pytest.mark.skip(reason="render_statement uses engine.execute() removed in SQLAlchemy 2.0")
def test_render_statement_with_query_object():
    engine = sa.create_engine('sqlite://')
    Session = sa.orm.sessionmaker(bind=engine)
    session = Session()

    class User(sa.orm.DeclarativeBase):
        __tablename__ = 'users'
        id = sa.Column(sa.Integer, primary_key=True)

    query = session.query(User)
    result = render_statement(query, bind=engine)
    assert isinstance(result, str)
    session.close()
